"""The status window: real CustomTkinter on the pytest main thread, real pystray
menu objects, real Listener on the WAV fixtures.

The root is created once per SESSION and withdrawn before it is ever mapped, so
no window reaches the user's screen; `run()` / `run_detached()` is never called and
no icon becomes visible. tests/conftest.py forbids the real keyboard, microphone
and APPDATA path, so every run presses a recording sender and reads a fixture.

The window module is imported through tests/app_helpers.py (`tray_module`), so a
tree without window.py fails this file as an assertion ("not built yet"), never
as a load error. Measure facts this file pins down:

* Tk may only be used from the thread that created it (local docs,
  C:\\Program Files\\Python312\\Doc\\html\\library\\tkinter.html, section
  "Threading model"): the tray and the dispatcher may only put a request into
  `window.requests`; `drain()` on the main thread paints.
* CTk 6.0.0 `CTkSwitch.toggle()` runs the switch's `command`; `select()` /
  `deselect()` do not (ctk_switch.py:407-427) -- so a test "clicks" with toggle()
  and the window renders with select()/deselect().
* `root.protocol("WM_DELETE_WINDOW", handler)` returns the Tcl command name that
  the window manager runs; `root.tk.call(name)` runs the close handler.
"""

import re
import sys
import threading
import time
import tkinter

import customtkinter as ctk
import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
HISTORY_WAIT = 10.0   # two utterances of a 5 s fixture, decoded faster than real time

ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                               "hotkey": "ctrl+f1",
                               "min_confidence": 0.9, "cooldown_sec": 3}]


write_settings = app_helpers.write_settings


def one_command_settings(tmp_path, name="settings.json"):
    """v3-38 (I67): a settings file starts empty, so create its command here."""
    return write_settings(tmp_path / name, ONE_COMMAND)


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(one_command_settings(tmp_path), model)
    yield made
    app_helpers.close_controller(made)


@pytest.fixture(scope="session")
def shared_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(shared_root):
    """Build windows on the shared root; `own_root=True` gives one its own root."""
    with app_helpers.windows_on(shared_root) as build:
        yield build


def make_controller(tmp_path, model, settings, chunks):
    return app_helpers.make_controller(settings, model, chunks=chunks)


def snapshot_of(controller):
    return controller.snapshot()


def wait_for_history(controller, count, timeout=HISTORY_WAIT):
    return app_helpers.wait_until(
        lambda: len(snapshot_of(controller)["history"]) >= count, timeout=timeout)


def settle(window, controller):
    """Drain on the main thread until the window shows the controller's status."""
    def agreed():
        window.drain()
        return window.status_text == controller.status_text

    return app_helpers.wait_until(agreed)


# ---- the command list -----------------------------------------------------

def test_window_lists_every_command_from_settings(tmp_path, model, windows):
    """Two commands in the settings file: two rows, phrase and hotkey.

    v2-02 moved the command list off the Activity tab (the design has no such
    card there): the Commands tab is where the app shows them, so this reads its
    rows. Word for word the same fields as before.
    """
    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
    controller = make_controller(
        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True

        window.drain()
        editor_helpers.open_commands(window)

        rows = editor_helpers.row_texts(window)
        assert len(rows) == 2, rows
        assert PHRASE in rows[0] and "Alt + C" in rows[0]
        assert "\u201cthe weather is nice" in rows[1]
        assert "Ctrl + F1" in rows[1]
        # confidence and cooldown are the settings' numbers, read-only.
        assert "fires at 90%+" in rows[0] and "3 s cooldown" in rows[0]
        assert all(row.strip() for row in rows)
    finally:
        app_helpers.close_controller(controller)


def test_window_says_so_before_any_command_is_loaded(controller, windows):
    """Never started (`--paused`): no settings load, the tab counts 0 commands.

    Pre-v2 the Activity tab showed a "no commands loaded yet" placeholder row;
    the v2 shell says the same thing as the Commands segment's count and shows
    no editor row before the file is read.
    """
    window = windows(controller)

    window.drain()

    assert list(window.tabs.cget("values"))[1] == "Commands (0)"
    assert window.editor_rows == []
    assert controller.commands == ()
    assert controller.settings is None


def test_an_unchanged_recent_list_is_not_rebuilt(tmp_path, model, windows):
    """The drain repaints only what changed: same row widgets, no new ones.

    v2-02 reuses the Recent rows (the v1 window rebuilt them, measured 61.3 ms
    and 0 of 20 kept); the same rule the old command list followed.
    """
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(
        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_history(controller, 1)
        window.drain()
        first = [id(row["frame"]) for row in window.recent_rows]
        assert len(first) == 1, first

        window.request("refresh")
        window.drain()

        assert [id(row["frame"]) for row in window.recent_rows] == first
    finally:
        app_helpers.close_controller(controller)


def test_an_idle_drain_reads_no_state(controller, windows):
    """Nothing queued: drain does no work at all (no snapshot, no paint)."""
    window = windows(controller)
    window.drain()                            # the first paint is not "idle"
    calls = []
    real_snapshot = controller.snapshot
    controller.snapshot = lambda: (calls.append(1), real_snapshot())[1]
    try:
        assert window.requests.empty()
        window.drain()
        assert calls == []
        assert window.requests.empty()
    finally:
        controller.snapshot = real_snapshot


# ---- recent triggers ------------------------------------------------------

def test_a_trigger_shows_the_newest_recent_row_as_fired(tmp_path, model, windows):
    """A real WAV run: time, phrase, 100% and the "Pressed Alt+C" chip (ok)."""
    ui_theme = app_helpers.tray_module("ui_theme")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(
        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_history(controller, 1)

        window.drain()

        assert len(window.recent_rows) == 1, window.recent_rows
        row = window.recent_rows[0]
        assert row["phrase"].cget("text") == PHRASE
        assert row["confidence"].cget("text") == "100%"   # Windows TTS is 1.0 (L1)
        assert re.match(r"\d\d:\d\d:\d\d", row["time"].cget("text"))
        # v3-03: the chip is a Tk canvas (`widgets.Chip`); its DRAWN fills are
        # the same two tokens the CTkLabel used to report.
        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
        chip = row["chip"].canvas
        assert chip.itemcget("chip_text", "text") == "Pressed Alt+C"
        assert chip.itemcget("inner_parts", "fill") == ui_theme.CHIP_BG["ok"][mode]
        assert chip.itemcget("chip_text", "fill") == \
            ui_theme.TEXT_TOKENS["ok"][mode]
        assert row["phrase"].cget("fg") == ui_theme.TEXT[mode]
    finally:
        app_helpers.close_controller(controller)


def test_a_cooldown_repeat_shows_as_an_ignored_row(tmp_path, model, windows):
    """A twice: newest row's "Cooldown" chip (warn), the fired one below it."""
    ui_theme = app_helpers.tray_module("ui_theme")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(
        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase_twice.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_history(controller, 2)

        window.drain()

        # Newest first: the ignored repeat, then the fire (L12: events, not a clock).
        outcomes = [entry["outcome"] for entry in snapshot_of(controller)["history"]]
        assert outcomes == ["fired", "ignored: cooldown"]
        rows = window.recent_rows
        assert len(rows) == 2, rows
        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
        assert rows[0]["chip"].canvas.itemcget("chip_text", "text") == "Cooldown"
        assert (rows[0]["chip"].canvas.itemcget("inner_parts", "fill")
                == ui_theme.CHIP_BG["warn"][mode])
        assert (rows[0]["chip"].canvas.itemcget("chip_text", "fill")
                == ui_theme.TEXT_TOKENS["warn"][mode])
        assert rows[0]["phrase"].cget("fg") == ui_theme.MUTED[mode]
        assert (rows[1]["chip"].canvas.itemcget("chip_text", "text")
                == "Pressed Alt+C")
    finally:
        app_helpers.close_controller(controller)


def test_only_the_last_twenty_history_entries_are_shown(controller, windows):
    """History keeps 50 (controller) and the window shows the newest 20."""
    with controller._run_lock:
        for index in range(60):
            controller.history.append({"time": 0.0, "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})
    assert len(controller.history) == 50

    window = windows(controller)
    window.drain()

    rows = window.recent_rows
    assert len(rows) == 20, len(rows)
    assert rows[0]["phrase"].cget("text") == "phrase 59"
    assert rows[-1]["phrase"].cget("text") == "phrase 40"


# ---- warnings and errors --------------------------------------------------

def test_the_banners_are_hidden_until_there_is_something_to_say(tmp_path, model,
                                                                windows):
    """No warning or error: no banner. A dead phrase: the skipped and error ones."""
    empty = app_helpers.make_controller(tmp_path / "settings.json", model)
    try:
        window = windows(empty)
        window.drain()
        assert window.banner_texts == []
    finally:
        app_helpers.close_controller(empty)

    unknown = write_settings(tmp_path / "unknown.json", [
        {"phrase": "zorbnic clip that", "hotkey": "alt+c",
         "min_confidence": 0.9, "cooldown_sec": 3}])
    controller = make_controller(tmp_path, model, unknown, app_helpers.never_ending_audio)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error", timeout=5)

        window.drain()

        texts = window.banner_texts
        assert any("zorbnic" in text for text in texts), texts
        assert any("no command left" in text for text in texts), texts
        assert any(text.startswith("Listening stopped.") for text in texts), texts
    finally:
        app_helpers.close_controller(controller)


# ---- state agreement and the thread rule (L19) ----------------------------

def test_status_agrees_after_a_listener_ends_on_its_own(tmp_path, model, windows):
    """EOF: window status == controller status == tray title (L19)."""
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(
        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
    tray_module = app_helpers.tray_module("tray")
    window = windows(controller)
    tray = app_helpers.make_tray(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "paused", timeout=5)
        assert settle(window, controller)

        assert window.status_text == controller.status_text
        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
        assert "paused (listener ended)" in window.status_text
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


def test_status_agrees_after_an_error(tmp_path, model, windows):
    """A listener error: red V mark, error line, same text everywhere (L19)."""
    path = write_settings(tmp_path / "unknown.json", [
        {"phrase": "zorbnic clip that", "hotkey": "alt+c",
         "min_confidence": 0.9, "cooldown_sec": 3}])
    controller = make_controller(tmp_path, model, path, app_helpers.never_ending_audio)
    tray_module = app_helpers.tray_module("tray")
    window = windows(controller)
    tray = app_helpers.make_tray(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error", timeout=5)
        assert settle(window, controller)

        assert window.status_text == controller.status_text
        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
        assert window.status_text.startswith("error: ")
        assert window.mark_state == "error"
        assert window.mark_colour == (239, 93, 93, 255)
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


def test_the_switch_click_returns_at_once_and_follows_the_state(controller, windows,
                                                                monkeypatch):
    """The switch toggles on a worker thread: the Tk main thread never waits.

    Machine-independent: the controller's toggle is held on an Event the test
    owns, so the click must return while the worker is still blocked. The old
    0.2 s bound measured 1-8 ms here, but on a loaded PC it is a wall-clock
    bet on someone else's scheduler. The positive control releases the toggle
    and asserts the state still follows.
    """
    real_toggle = controller.toggle
    toggling = threading.Event()
    release = threading.Event()

    def blocked_toggle():
        toggling.set()
        release.wait()
        return real_toggle()

    monkeypatch.setattr(controller, "toggle", blocked_toggle)
    window = windows(controller)
    window.drain()

    app_helpers.returns_while_blocked(
        release, window.listening_switch.toggle,     # what a real click runs
        what="the switch click blocked Tk on the toggle")
    assert toggling.wait(10.0), "the click never started the toggle worker"
    assert controller.listening is False, "the toggle ran on the Tk thread"

    release.set()                            # positive control: it still toggles
    assert app_helpers.wait_until(lambda: controller.listening)
    assert settle(window, controller)
    assert window.listening_switch.get() == 1
    assert window.status_text == controller.status_text

    # Toggled from the tray (its own thread in the app): the switch follows it.
    tray_module = app_helpers.tray_module("tray")
    tray = app_helpers.make_tray(controller)
    try:
        listening_item = next(entry for entry in tray.icon.menu
                              if entry.text == "Listening")
        worker = threading.Thread(target=listening_item, args=(tray.icon,))
        worker.start()
        worker.join(timeout=10)
        assert app_helpers.wait_until(lambda: controller.listening is False)
        assert settle(window, controller)
        assert window.listening_switch.get() == 0
        assert window.status_text == controller.status_text
        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


def test_the_switch_follows_a_refused_start(tmp_path, model, windows, monkeypatch):
    """A refused start leaves the app paused: the switch must show OFF again.

    A click flips the switch before the controller answers. The refused start
    here is v0-04's L18 state: a run that missed its 2 s join budget stays
    registered, so the next start is refused and `listening` stays False.
    """
    controller_module = app_helpers.tray_module("controller")
    real_join_timeout = controller_module.JOIN_TIMEOUT
    monkeypatch.setattr(controller_module, "JOIN_TIMEOUT", 0.25)
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_stuck_controller(path)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        window.drain()
        assert window.listening_switch.get() == 1
        assert window.status_text == controller.status_text

        # Out of join budget: still registered, so the app is paused and the
        # next start is refused (the run is never stopped twice). The wedged run
        # emits no "stopped" event, so the test wakes the window itself.
        assert controller.stop_listener() is False
        window.request("refresh")
        window.drain()
        assert window.listening_switch.get() == 0
        assert window.status_text == controller.status_text

        window.listening_switch.toggle()            # the user clicks ON

        def settled():
            window.drain()
            return window.listening_switch.get() == 0

        assert app_helpers.wait_until(settled, timeout=5), (
            f"switch shows {window.listening_switch.get()}, "
            f"listening {controller.listening}, errors {controller.errors}")
        assert controller.listening is False
        assert "not stopped yet" in controller.errors[0]
        assert window.status_text == controller.status_text
    finally:
        controller_module.JOIN_TIMEOUT = real_join_timeout
        app_helpers.release_stuck(controller)
        app_helpers.close_controller(controller)


def test_worker_thread_requests_only_queue(tmp_path, model, windows):
    """The tray handler and the dispatcher only queue; Tk stays on the main thread.

    A worker thread runs the tray's "Open window" handler and starts a listener,
    so the dispatcher notifies the window from ITS thread. Every Tk-touching
    method records an off-main call in `window.tk_violations` and raises, so a
    design that calls Tk (or `after`) from the tray/dispatcher thread fails here;
    a subscriber that raises is swallowed into `controller.errors` (L20), which
    is asserted empty too, AFTER the dispatcher has notified.
    """
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(tmp_path, model, path, app_helpers.never_ending_audio)
    window = windows(controller)
    tray = app_helpers.make_tray(controller,
                                 on_open=lambda: window.request("open"),
                                 on_exit=lambda: window.request("exit"))
    notified, failures = [], []
    controller.subscribe(lambda: notified.append(threading.current_thread().name))

    def worker():
        try:
            items = {item.text: item for item in tray.icon.menu}
            items["Open window"](tray.icon)      # the tray's handler, off the main thread
            controller.start_listener()          # the dispatcher then notifies the window
        except BaseException as exc:             # noqa: BLE001 - reported as a failure
            failures.append(exc)

    try:
        worker_thread = threading.Thread(target=worker, name="vcv-test-worker")
        worker_thread.start()
        worker_thread.join(timeout=10)

        assert not worker_thread.is_alive()
        assert failures == []
        # Wait for the dispatcher's own notify before judging any Tk call.
        dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
        assert app_helpers.wait_until(
            lambda: dispatch_thread in notified, timeout=10), notified
        assert window.tk_violations == []
        assert controller.errors == []           # L20: a raising subscriber lands here
        assert app_helpers.wait_until(lambda: controller.listening)
        assert settle(window, controller)
        assert window.status_text == controller.status_text
        assert window.listening_switch.get() == 1
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


# ---- close hides, exit ends everything ------------------------------------

def test_the_close_button_hides_the_window_and_keeps_listening(controller, windows):
    """WM_DELETE_WINDOW withdraws; the listener and the controller keep running."""
    window = windows(controller)
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.listening)
    # v3-01 mapping rule: mapped off every monitor and fully transparent. The
    # shared session root is restored afterwards, so later tests can still top
    # it (it was left at alpha 0 / +32000+32000 before).
    saved_geometry = window.root.wm_geometry()
    try:
        window.root.geometry("480x660+32000+32000")
        window.root.attributes("-alpha", 0.0)
        window.show()
        assert window.root.wm_state() != "withdrawn"
        assert window.root.winfo_x() >= window.root.winfo_screenwidth()

        close_command = window.root.protocol("WM_DELETE_WINDOW")
        assert close_command
        window.root.tk.call(close_command)    # the window manager's close button

        assert window.root.wm_state() == "withdrawn"
        assert controller.listening is True
        assert app_helpers.listener_threads() != [] or controller.listening
    finally:
        # Finding 2/4: RAW pixels back (CTk.geometry() re-scales) and end the
        # mapped root withdrawn at alpha 0, as the v3-01 mapping rule requires.
        window.root.wm_geometry(saved_geometry)
        window.root.attributes("-alpha", 0.0)
        window.root.withdraw()
    app_helpers.close_controller(controller)


def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, windows):
    """Exit: on_exit runs on the main thread, all threads are gone within 3 s.

    Kept wall-clock budget: this is a real join of the listener and the
    dispatcher, so there is no event barrier to hold. Measured 1.507 s idle and
    0.562 s under 31 CPU hogs (cores-1); the worst is ~2x under the bound.
    """
    ended = []
    # Its OWN root: this test exercises the production close()/destroy path.
    window = windows(controller, own_root=True,
                     on_exit=lambda: (ended.append("exit"),
                                      controller.exit(),
                                      window.close()))
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.listening)
    window.drain()

    started = time.perf_counter()
    window.request("exit")
    window.drain()
    elapsed = time.perf_counter() - started

    print(f"\nexit request: {elapsed:.3f} s")
    assert ended == ["exit"]
    assert elapsed < 3.0, f"exit took {elapsed:.2f}s"
    assert controller.listening is False
    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
    assert window._closed is True
    with pytest.raises(tkinter.TclError):     # the Tk app itself is gone
        window.root.winfo_exists()


def test_the_switch_reason_names_another_copy(autostart_test_key, tmp_path, model,
                                             windows, monkeypatch):
    """N1: a value that points at another copy shows unchecked and names it."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    other = r"D:\old\VoiceCommands.exe"
    autostart.enable(exe_path=other, key_path=autostart_test_key)
    controller = app_helpers.make_controller(
        one_command_settings(tmp_path), model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()
    window = windows(controller)
    try:
        window.show_commands_tab()
        window.drain()

        assert window.autostart_switch.get() == 0
        text = window.autostart_reason_label.cget("text")
        assert "points at another copy" in text
        assert other in text
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_write_shows_why_next_to_the_switch(autostart_test_key, tmp_path,
                                                     model, windows, monkeypatch):
    """Minor 3: the window explains a write that reverted the switch."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)

    def refuse(**kwargs):
        raise OSError("access denied")

    monkeypatch.setattr(autostart, "enable", refuse)
    controller = app_helpers.make_controller(
        one_command_settings(tmp_path), model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()
    window = windows(controller)
    try:
        window.show_commands_tab()
        window.drain()
        assert window.autostart_switch.get() == 0

        window.autostart_switch.toggle()          # what a real click runs

        def explained():
            window.drain()
            text = window.autostart_reason_label.cget("text")
            return "could not change Start with Windows" in text

        assert app_helpers.wait_until(explained, timeout=5), "the failure is silent"
        assert "access denied" in window.autostart_reason_label.cget("text")
        assert window.autostart_switch.get() == 0, "the switch follows the registry"
    finally:
        app_helpers.close_controller(controller)


# ---- the App section: Start with Windows ----------------------------------

def test_the_autostart_switch_follows_the_registry_both_ways(
        autostart_test_key, tmp_path, model, windows, monkeypatch):
    """v1-03: the switch writes the Run key on a worker and shows the REAL state.

    A click flips the switch before the write answers, so the paint must compare
    with the widget; a change made OUTSIDE the app (the Run key itself) must be
    picked up by the next drain, after the controller notified (L19).
    """
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = make_controller(tmp_path, model, path,
                                 app_helpers.never_ending_audio)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()
    window = windows(controller)
    try:
        window.show_commands_tab()
        window.drain()
        assert window.autostart_switch.cget("state") == "normal"
        assert window.autostart_switch.get() == 0
        assert window.autostart_reason_label.cget("text") == ""

        real_set = controller.set_autostart
        writing = threading.Event()
        release = threading.Event()

        def blocked_set(wanted):
            writing.set()
            release.wait()
            return real_set(wanted)

        monkeypatch.setattr(controller, "set_autostart", blocked_set)
        app_helpers.returns_while_blocked(
            release, window.autostart_switch.toggle,     # what a real click runs
            what="the autostart write blocked Tk")
        assert writing.wait(10.0), "the click never started the write worker"
        assert controller.autostart_enabled is False, "the write ran on the Tk thread"
        release.set()                            # positive control: it still writes

        def on():
            window.drain()
            return window.autostart_switch.get() == 1

        # Wait for the WRITE (the switch already flipped on the click), then for
        # the paint: the registry is the truth, the widget only follows it.
        assert app_helpers.wait_until(lambda: controller.autostart_enabled,
                                      timeout=5), "the Run value was not written"
        assert app_helpers.wait_until(on, timeout=5), "the switch never turned on"
        assert autostart.is_enabled(exe_path=sys.executable,
                                    key_path=autostart_test_key) is True

        # The tray's own item reads the same state (the drawn menu is rebuilt on
        # the next tray click only: tray.py's docstring, v1-03 N2).
        tray = app_helpers.make_tray(controller)
        try:
            item = next(item for item in tray.icon.menu
                        if item.text == "Start with Windows")
            assert item.enabled is True
            assert item.checked is True
        finally:
            tray.stop()

        # The other side: the registry changes outside the app (a reinstall, or
        # the tray's own item); the app start / next change reads it back.
        autostart.disable(key_path=autostart_test_key)
        controller.refresh_autostart()

        def off():
            window.drain()
            return window.autostart_switch.get() == 0

        assert app_helpers.wait_until(off, timeout=5), "the switch never followed"
        assert controller.snapshot()["autostart_message"] is None
    finally:
        app_helpers.close_controller(controller)


def test_a_tray_side_toggle_shows_in_the_window_switch(
        autostart_test_key, tmp_path, model, windows, monkeypatch):
    """L19/audit minor 4: the OTHER direction -- tray click, window follows.

    The tray item writes the registry on its own thread and notifies; the window
    only reads the controller's snapshot on the next drain. Without that notify
    the switch would stay off until some unrelated event repainted it.
    """
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    controller = app_helpers.make_controller(
        one_command_settings(tmp_path), model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()
    window = windows(controller)
    tray = app_helpers.make_tray(controller)
    try:
        window.show_commands_tab()
        window.drain()
        assert window.autostart_switch.get() == 0
        item = next(item for item in tray.icon.menu
                    if item.text == "Start with Windows")
        assert item.checked is False

        item(tray.icon)                 # exactly what a real menu click runs

        def on():
            window.drain()
            return window.autostart_switch.get() == 1

        assert app_helpers.wait_until(lambda: controller.autostart_enabled,
                                      timeout=5), "the Run value was not written"
        assert app_helpers.wait_until(on, timeout=5), "the window never followed"
        assert item.checked is True
        assert autostart.is_enabled(exe_path=sys.executable,
                                    key_path=autostart_test_key) is True
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


def test_the_autostart_switch_is_disabled_from_source(controller, windows):
    """From source there is no .exe to start: disabled, and the reason says so."""
    window = windows(controller)
    window.show_commands_tab()
    window.drain()

    assert controller.autostart_available is False
    assert window.autostart_switch.cget("state") == "disabled"
    assert window.autostart_switch.get() == 0
    assert window.autostart_reason_label.cget("text") == (
        "Only in the installed app")
