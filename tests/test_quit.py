"""`--quit`: another process asks a RUNNING instance to end through its own Exit.

The app has exactly one exit path (listener joined, Tk destroyed on the main
thread, tray stopped, lock released). `--quit` only SETS a named event; the app's
watcher thread queues the same exit request the tray's Exit item does, so no
second exit route exists. The event name is per test (the user's own app is
running on this PC under the real name).

Pre-fix there is no --quit (argparse exits 2) and `app.main` has no
`quit_event_name` seam: the test asserts the seam first, so the pre-fix run fails
as a plain assertion, never as a load error. `quit_request` is imported inside
the test only.
"""

import inspect
import json
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import app_helpers
import instance_lock

REPO = Path(__file__).resolve().parent.parent
APP = REPO / "app.py"
QUIT_DEADLINE = 5.0        # the design's budget: a quit request ends the app
FALLBACK_SEC = 15.0        # a broken fix must fail the test, never block the suite
CLI_TIMEOUT = 60
ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
WATCHER_THREAD = "vcv-quit-watch"


def unique_event_name():
    """A per-test event name: the real one belongs to the user's running app."""
    return f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}"


def run_quit(lock_name, event_name):
    """The REAL CLI: `py -3 app.py --quit --quit-event <name>`."""
    return subprocess.run(
        [sys.executable, str(APP), "--quit", "--quit-event", event_name],
        cwd=str(REPO), capture_output=True, text=True, timeout=CLI_TIMEOUT)


def test_quit_with_no_running_instance_exits_0_at_once():
    """No instance at all: nothing to ask, no wait, exit 0.

    The name is unique to this test, so the answer cannot come from the user's
    app. Measured budget: the CLI's own startup (imports) is the whole cost.
    """
    started = time.monotonic()
    completed = run_quit(None, unique_event_name())
    elapsed = time.monotonic() - started

    assert completed.returncode == 0, completed.stderr
    print(f"no-instance --quit: {elapsed:.2f} s")
    assert elapsed < 2.0, elapsed


def test_quit_exits_a_running_instance_VC200_REG(
        tmp_path, model, unique_lock_name, monkeypatch):
    """REGRESSION: VC200_REG - --quit ends a running instance through its Exit path.

    The REAL `app.main()` runs on this (main) thread with a test-unique mutex and
    quit event, no listener and no tray icon (a recording `run()` starts the REAL
    CLI once the app is up). The CLI's return code 0 means the event object is
    GONE, i.e. the app closed its handle; `request_quit` only returns 0 when its
    OpenEventW probe reports ERROR_FILE_NOT_FOUND.

    After `main()` returns, the artifacts of the normal exit are asserted: the
    window destroyed its root, the tray was stopped, the mutex is free, no
    watcher thread is left, and `tk_violations` is empty (the watcher never
    touched Tk). A fallback timer ends a hung run so a broken fix fails the test
    instead of hanging the suite.
    """
    app = app_helpers.tray_module("app")
    assert "quit_event_name" in inspect.signature(app.main).parameters

    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    event_name = unique_event_name()
    controllers, windows, tracers, cli_threads = [], [], [], []
    result = {}

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        controllers.append(made)
        return made

    class RecordingWindow(app.StatusWindow):
        """The real window (withdrawn: `show` is never asked) plus a list entry."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            windows.append(self)

    class RecordingTray:
        """No icon in the user's tray; run() starts the requester and returns."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.on_exit = on_exit
            self.on_open = on_open
            self.stopped = False
            tracers.append(self)

        def run(self):
            thread = threading.Thread(target=run_the_cli, name="vcv-test-quit",
                                      daemon=True)
            cli_threads.append(thread)
            thread.start()

        def stop(self):
            self.stopped = True

    def run_the_cli():
        started = time.monotonic()
        completed = run_quit(unique_lock_name, event_name)
        result["elapsed"] = time.monotonic() - started
        result["returncode"] = completed.returncode
        result["stderr"] = completed.stderr

    def fallback():
        """A fix that does not end the app must fail the test, not hang it."""
        result["fallback"] = True
        for window in windows:
            window.request("exit")
        for tray in tracers:
            tray.on_exit()

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    timer = threading.Timer(FALLBACK_SEC, fallback)
    timer.daemon = True
    timer.start()
    try:
        code = app.main(start_listening=False, lock_name=unique_lock_name,
                        quit_event_name=event_name)
    finally:
        timer.cancel()
        for thread in cli_threads:
            thread.join(timeout=CLI_TIMEOUT)

    assert result.get("fallback") is not True, "the instance never ended on its own"
    print(f"quit round trip: {result.get('elapsed'):.2f} s")
    assert result.get("returncode") == 0, result.get("stderr")
    assert result.get("elapsed") < QUIT_DEADLINE, result.get("elapsed")
    assert code == 0

    assert controllers, "app.main() did not build the controller"
    assert controllers[0].listening is False
    assert controllers[0]._closed is True, "the controller was not exited"
    assert windows and windows[0]._closed is True, "the window was not closed"
    assert windows[0].tk_violations == []
    assert tracers and tracers[0].stopped is True, "the tray was not stopped"
    assert [thread for thread in threading.enumerate()
            if thread.name == WATCHER_THREAD] == []

    probe = instance_lock.InstanceLock(unique_lock_name)
    assert probe.acquire() is True, "Exit must release the single-instance lock"
    probe.release()


def test_a_test_may_not_touch_the_production_quit_event_VC200B_REG():
    """REGRESSION: VC200B_REG - no test process may create or open the real event.

    The production event name belongs to the user's running app. A test that holds
    a handle to it keeps the object alive, so a `--quit` probe never sees it gone
    and the installer cannot prove the app finished (L46). The suite-wide guard
    refuses the production name BEFORE the Win32 call. This is the canary: it never
    signals anything -- if the guard regresses, the call leaves only a handle,
    which is closed here at once (create/open + close neither signals nor removes
    the user's event, L42).
    """
    import quit_request

    def refused(call):
        """True when the guard refused `call`; a real handle is closed instead."""
        try:
            handle = call()
        except AssertionError as error:
            assert "production quit event" in str(error), error
            return True
        quit_request.close(handle)     # L42: a regressed guard must not leak it
        return False

    assert refused(quit_request.create) is True, \
        "a test may create the user's real quit event"
    assert refused(lambda: quit_request._open(quit_request.SYNCHRONIZE,
                                              quit_request.EVENT_NAME)) is True, \
        "a test may open the user's real quit event"
    own = quit_request.create(f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}")
    try:
        assert own, "the guard also refused a test-unique event name"
    finally:
        quit_request.close(own)
