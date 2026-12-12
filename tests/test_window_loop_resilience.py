"""v3-30: the window's drain loop survives one exception, and a second start shows.

The measured incident (2026-12-12, installed 2.4.1): `StatusWindow.drain()` is
the ONLY consumer of `self.requests` (tray "open", "exit", `--quit`, worker
results), and its 100 ms timer was re-armed as the last statement of a pass that
did not raise. One raising pass (`_render`, `show`, `_finish_*`, …) unwound out
of `drain()` into Tk's `report_callback_exception`, and in the `--windowed` build
that reporter writes to a `sys.stderr` that is `None`: the chain was gone, the
mainloop stayed idle, and every later request queued forever.

These tests sit at level A (a direct call into `error_log.py`) and level B (the
real `StatusWindow`/`app.main()` with recording fakes). Everything new is
imported through `app_helpers.tray_module`, never at module level, so the
fail-before run reads a plain assertion instead of a load error (L18/RL10).
"""

import inspect
import json
import os
import threading
import time
import uuid
from pathlib import Path

import pytest

import app_helpers
import instance_lock
import quit_request

ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]


@pytest.fixture(scope="session")
def shared_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(tmp_path / "settings.json", model)
    yield made
    app_helpers.close_controller(made)


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


# ---- small helpers: the armed drain timer lives in Tk's job list -----------

def drain_job_ids(window):
    """The IDs of the LIVE jobs whose script is `drain` (measured `'<ms>drain'`)."""
    root = window.root
    ids = []
    for job in root.tk.splitlist(root.tk.call("after", "info")):
        info = root.tk.call("after", "info", job)
        script = info[0] if isinstance(info, (tuple, list)) else info
        if "drain" in str(script):
            ids.append(job)
    return ids


def cancel_drain_jobs(window):
    """No drain timer left from a previous test: the test arms its own."""
    for job in drain_job_ids(window):
        window.root.after_cancel(job)


def pump(root, predicate, timeout=3.0):
    """Run Tk's events (the drain timer lives there) until `predicate()` holds."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        root.update()
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


# ---- the defect itself: one raising pass must not end the chain ------------

def test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG(controller, windows,
                                                               tmp_path):
    """REGRESSION: VC330A_REG - a raising pass is logged and the timer re-arms."""
    error_log = app_helpers.tray_module("error_log")
    log_path = tmp_path / "logs" / "error.log"
    window = windows(controller)
    cancel_drain_jobs(window)
    assert drain_job_ids(window) == []

    def raising_render():
        raise RuntimeError("simulated _render failure")

    # The LOGGING WIRING is the pin, not just error_log.py in isolation (v3-30
    # audit: deleting `error_log.log_exception("drain")` left this test green).
    error_log.install(path=log_path)
    try:
        window._render = raising_render
        window._dirty = True
        window._running = True
        raised = []
        try:
            window.drain()
        except Exception as error:      # pre-fix the raise unwinds out of drain()
            raised.append(error)
        jobs = drain_job_ids(window)
        cancel_drain_jobs(window)
    finally:
        window._running = False
        error_log.reset(None)

    assert raised == [], "drain() must contain a failing pass and log it"
    assert len(jobs) == 1, f"the 100 ms drain chain was not re-armed: {jobs}"
    assert log_path.is_file(), "the raising drain pass wrote no error log"
    text = log_path.read_text(encoding="utf-8")
    assert "simulated _render failure" in text, \
        "the drain pass's exception never reached the error log"
    assert "drain" in text, "the log record does not say where it came from"


def test_later_requests_are_still_handled_after_a_raise_VC330B_REG(controller, windows):
    """REGRESSION: VC330B_REG - a poisoned item is dropped, later ones still run."""
    window = windows(controller)
    cancel_drain_jobs(window)
    exits, shown = [], []
    window.on_exit = lambda: exits.append(1)
    window._running = True

    def raising_show():
        shown.append("raised")
        raise RuntimeError("simulated show failure")

    window.show = raising_show
    window.request("open")
    raised = []
    try:
        window.drain()
    except Exception as error:
        raised.append(error)

    assert raised == [], "drain() leaked the failing queue item"
    assert shown == ["raised"], "the raising item was handled more than once"
    assert window.requests.empty(), "the raising item was put back in the queue"

    # Everything a user could still ask for arrives AFTER the raise.
    window.show = lambda: shown.append("opened")
    window.request("open")
    window.request("exit")
    handled = pump(window.root, lambda: exits == [1])
    window._running = False
    cancel_drain_jobs(window)

    assert handled, "the requests queued after the raise were never handled"
    assert shown == ["raised", "opened"], shown
    assert window.requests.empty()


def test_a_raising_on_exit_is_logged_and_the_loop_is_quit_VC330H(
        controller, windows, tmp_path, monkeypatch):
    """A raising on_exit sets `_running = False`, so nothing would re-arm.

    The guarded `_shutdown()` block is the only thing that ends that stranded
    `mainloop()` (window.py:826-840): the cause goes to the log and the
    best-effort `root.quit()` lets app.py's idempotent `finally` finish.
    """
    error_log = app_helpers.tray_module("error_log")
    log_path = tmp_path / "logs" / "error.log"
    window = windows(controller)
    cancel_drain_jobs(window)
    quits = []

    def raising_exit():
        raise RuntimeError("simulated shutdown failure")

    window.on_exit = raising_exit
    window._running = True
    window._exit_requested = True
    monkeypatch.setattr(window.root, "quit", lambda: quits.append(1))
    error_log.install(path=log_path)
    try:
        window.drain()
    finally:
        cancel_drain_jobs(window)
        window._running = False
        window._exit_requested = False
        error_log.reset(None)

    assert quits == [1], "a raising on_exit stranded a timerless mainloop"
    text = log_path.read_text(encoding="utf-8")
    assert "drain shutdown" in text
    assert "simulated shutdown failure" in text


# ---- the error log: bounded, de-duplicated, never raising ------------------

def test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG(tmp_path):
    """REGRESSION: VC330C_REG - one block per traceback, a repeat count, a bound."""
    error_log = app_helpers.tray_module("error_log")
    path = tmp_path / "logs" / "error.log"

    def log(message):
        try:
            raise ValueError(message)
        except ValueError:
            error_log.log_exception("drain")

    try:
        error_log.install(path=path)

        # 10 Hz for 20 s: the file must not grow per pass.
        for _ in range(200):
            log("same failure")
        text = path.read_text(encoding="utf-8")
        assert text.count("ValueError: same failure") == 1
        assert text.count("Traceback (most recent call last):") == 1

        log("a different failure")
        text = path.read_text(encoding="utf-8")
        assert text.count("Traceback (most recent call last):") == 2
        assert "repeated 199 more times" in text
        assert "drain" in text, "the record does not say where it came from"

        # Different tracebacks keep coming: the file stays bounded.
        for index in range(300):
            log("failure number " + str(index) + " " + "x" * 2000)
        assert path.stat().st_size <= error_log.MAX_BYTES

        # A path that cannot be written never raises into the app.
        error_log.install(path=tmp_path)
        log("unwritable failure")
        assert path.is_file(), "the earlier log was replaced by the failed write"
    finally:
        error_log.reset(None)


# ---- app.py: the handlers, and the show request of a second start ----------

def test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG(
        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
    """REGRESSION: VC330D_REG - app.main() installs both reporters and resets them."""
    app = app_helpers.tray_module("app")
    assert "error_log_path" in inspect.signature(app.main).parameters, \
        "app.main() cannot be told where to log"

    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    log_path = tmp_path / "logs" / "error.log"
    appdata = os.environ.get("APPDATA")
    appdata_log = (Path(appdata) / "VoiceCommands" / "error.log"
                   if appdata else None)
    appdata_existed = bool(appdata_log is not None and appdata_log.exists())
    original_hook = threading.excepthook
    controllers, windows, observed = [], [], {}

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        controllers.append(made)
        return made

    class RecordingWindow(app.StatusWindow):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            windows.append(self)

    class RecordingTray:
        """No icon in the user's tray: it pokes both reporters, then clicks Exit."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.on_exit = on_exit

        def run(self):
            root = windows[0].root
            observed["tk"] = "report_callback_exception" in vars(root)
            observed["thread"] = threading.excepthook is not original_hook
            root.report_callback_exception(
                ValueError, ValueError("tk callback boom"), None)
            threading.excepthook(threading.ExceptHookArgs(
                (ValueError, ValueError("thread boom"), None,
                 threading.current_thread())))
            threading.Timer(0.2, self.on_exit).start()

        def stop(self):
            pass

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    code = app.main(start_listening=False, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name,
                    error_log_path=log_path)

    assert code == 0
    assert observed == {"tk": True, "thread": True}, observed
    text = log_path.read_text(encoding="utf-8")
    assert "tk callback boom" in text
    assert "thread boom" in text
    assert "tk callback" in text
    assert windows and "report_callback_exception" not in vars(windows[0].root), \
        "the Tk reporter was left installed"
    assert threading.excepthook is original_hook, \
        "the thread hook was left installed"
    assert appdata_log is None or appdata_log.exists() == appdata_existed, \
        "a test wrote the real APPDATA error log"


def test_a_second_start_asks_the_running_window_to_show_VC330E_REG(
        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
    """REGRESSION: VC330E_REG - a second start asks the running window to show."""
    app = app_helpers.tray_module("app")
    show_request = app_helpers.tray_module("show_request")
    assert "quit_event_name" in inspect.signature(app.main).parameters
    show_name = show_request.name_for(unique_quit_event_name)
    assert show_name != show_request.EVENT_NAME, "the test uses a real event name"

    # (1) the lock is really held: app.main() asks the holder and still exits 0.
    holder = instance_lock.InstanceLock(unique_lock_name)
    assert holder.acquire() is True
    listening = show_request.create(show_name)
    try:
        code = app.main(start_listening=False, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name)
        asked = show_request.wait(listening, 1000)
    finally:
        show_request.close(listening)
        holder.release()

    assert code == 0
    assert asked is True, "the second start never signalled the show event"

    # (2) the running app turns that signal into exactly ONE main-thread "open".
    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    controllers, windows = [], []

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        controllers.append(made)
        return made

    class RecordingWindow(app.StatusWindow):
        """The real window; show() is recorded, so nothing is mapped on screen."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.shown_from = []
            windows.append(self)

        def show(self):
            self.shown_from.append(threading.current_thread().name)
            self._assert_main_thread()

    class RecordingTray:
        """No icon: the second start's poke, then the Exit click."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.on_exit = on_exit

        def run(self):
            show_request.request_show(show_name)
            threading.Timer(0.2, self.on_exit).start()

        def stop(self):
            pass

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    code = app.main(start_listening=False, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name)

    assert code == 0
    assert windows, "app.main() did not build the window"
    window = windows[0]
    assert window.shown_from == ["MainThread"], window.shown_from
    assert window.tk_violations == []
    assert window._closed is True
    assert [thread for thread in threading.enumerate()
            if thread.name == app.SHOW_WATCHER_THREAD] == []


def test_every_second_start_asks_the_window_to_show_VC330G_REG(
        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
    """REGRESSION: VC330G_REG - EVERY second start shows it, not only the first.

    The user's normal loop: hide the window with the X, start the exe again --
    again and again. A watcher that answers one signal and returns makes every
    later start a silent no-op (the auto-reset event then stays signalled with
    no waiter), which is the reported symptom coming back after one use.
    """
    app = app_helpers.tray_module("app")
    show_request = app_helpers.tray_module("show_request")
    assert "quit_event_name" in inspect.signature(app.main).parameters
    show_name = show_request.name_for(unique_quit_event_name)
    assert show_name != show_request.EVENT_NAME, "the test uses a real event name"
    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    controllers, windows = [], []

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        controllers.append(made)
        return made

    class RecordingWindow(app.StatusWindow):
        """The real window; show() is recorded, so nothing is mapped on screen."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.shown_from = []
            windows.append(self)

        def show(self):
            self.shown_from.append(threading.current_thread().name)
            self._assert_main_thread()

    class RecordingTray:
        """No icon: two second-start pokes, then the Exit click."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.on_exit = on_exit

        def run(self):
            threading.Thread(target=self.poke_twice, name="vcv-test-poke",
                             daemon=True).start()

        def poke_twice(self):
            try:
                # Exit may only be queued once the Tk loop is really up (the
                # CTk titlebar prelude race pinned in tests/test_app.py).
                app_helpers.wait_until(
                    lambda: bool(windows) and getattr(
                        windows[0].root, "_window_exists", False), timeout=10)
                for expected in (1, 2):
                    show_request.request_show(show_name)
                    app_helpers.wait_until(
                        lambda: len(windows[0].shown_from) >= expected, timeout=3)
            finally:
                self.on_exit()

        def stop(self):
            pass

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    code = app.main(start_listening=False, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name)

    assert code == 0
    assert windows, "app.main() did not build the window"
    window = windows[0]
    assert window.shown_from == ["MainThread", "MainThread"], \
        f"a second start was ignored after the first: {window.shown_from}"
    assert window.tk_violations == []
    assert window._closed is True
    assert [thread for thread in threading.enumerate()
            if thread.name == app.SHOW_WATCHER_THREAD] == []


def test_a_test_may_not_touch_the_production_show_event_VC330F_REG():
    """REGRESSION: VC330F_REG - the suite guard refuses the user's show event.

    The same canary shape as `test_quit.py`'s quit-event one: it never signals
    anything -- it only CREATES or OPENS a handle, and if the guard regresses
    the handle it leaves is closed here at once (create/open + close neither
    signals nor removes the user's event, L42). `request_show()` is therefore
    NOT probed with the production name: a regressed guard would SetEvent the
    user's live event and pop their window onto the desktop (v3-30 audit); its
    `_open()` call is the case just above.
    """
    show_request = app_helpers.tray_module("show_request")

    def refused(call):
        try:
            result = call()
        except AssertionError as error:
            assert "production show event" in str(error), error
            return True
        if result and not isinstance(result, bool):
            show_request.close(result)     # L42: a regressed guard must not leak it
        return False

    assert refused(show_request.create) is True, \
        "a test may create the user's real show event"
    assert refused(lambda: show_request._open(show_request.SYNCHRONIZE,
                                              show_request.EVENT_NAME)) is True, \
        "a test may open the user's real show event"
    assert refused(lambda: show_request.create(
        show_request.name_for(quit_request.EVENT_NAME))) is True, \
        "a test may create the app's derived show event"

    own = show_request.create(f"Local\\VoiceCommands.Test.Show.{uuid.uuid4().hex}")
    try:
        assert own, "the guard also refused a test-unique event name"
    finally:
        show_request.close(own)
