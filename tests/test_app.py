"""The app layer's regressions: ten fast on/off cycles leave no second listener,
`--paused` brings up a tray with no listener, and app.py's OWN tray-to-window
bridge keeps every Tk call on the main thread.

Two listeners alive at once means double hotkeys (two Discord clips), so a pause
must join the running listener before the next resume starts one. The modules
this item adds are imported through tests/app_helpers.py, so on a tree without
them the test fails as an assertion ("not built yet"), never as a load error.
"""

import json
import sys
import threading

import app_helpers

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]


def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
    """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    try:
        for cycle in range(10):
            assert controller.toggle() is True
            live = app_helpers.listener_threads()
            assert len(live) == 1, f"cycle {cycle}: {len(live)} listener threads"
            assert controller.toggle() is False
            dead = app_helpers.wait_until(
                lambda: app_helpers.listener_threads() == [], timeout=2.0)
            assert dead, f"cycle {cycle}: the listener thread outlived the pause"
            assert controller.listening is False
    finally:
        app_helpers.close_controller(controller)

    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []


def test_paused_mode_brings_up_a_tray_with_no_listener(
        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
    """`--paused`: the tray runs with no Listener, no mic and no settings file."""
    app = app_helpers.tray_module("app")
    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    controllers = []

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        controllers.append(made)
        return made

    class RecordingTray:
        """Stand-in for the real icon: run() must not put one in the user's tray."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.controller = controller
            self.on_exit = on_exit
            self.on_open = on_open
            self.stopped = False

        def run(self):
            threading.Timer(0.2, self.on_exit).start()   # a click on Exit

        def stop(self):
            self.stopped = True

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    paused = app._parse_args(["--paused"]).paused
    code = app.main(start_listening=not paused, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name)

    assert paused is True
    assert code == 0
    assert controllers and controllers[0].listening is False
    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
    assert not settings_path.exists(), "--paused must not even load the settings"

    probe = app_helpers.tray_module("instance_lock").InstanceLock(unique_lock_name)
    assert probe.acquire() is True, "Exit must release the single-instance lock"
    probe.release()


def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
    """REGRESSION: ITEM05_REG - app.py's own bridge never touches Tk off the main thread.

    The REAL `app.main()` builds the window on the main thread, the REAL tray menu
    and app.py's own `on_open` / `on_exit` callbacks (the wired lambdas, not a
    callback this test supplies). A worker thread -- pystray's thread in the app --
    clicks "Open window" (the default item) and starts the listener, so the
    dispatcher notifies the window from ITS thread; then it clicks Exit.

    Every Tk-touching window method records an off-main call in `tk_violations`
    and raises, and a subscriber that raises is swallowed into `controller.errors`
    (L20). Both are asserted AFTER `main()` returns, i.e. after the dispatcher
    notified and the main thread drained, so `on_open=window.show` (Tk off the
    tray thread) or a Tk call in `on_state_changed` cannot pass here. `show()` is
    overridden only to record its thread: a test must not map a window.
    """
    app = app_helpers.tray_module("app")
    settings_path = tmp_path / "VoiceCommands" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    controllers, windows, notified, drains, failures = [], [], [], [], []

    def make_controller():
        made = app_helpers.make_controller(settings_path, model)
        made.subscribe(lambda: notified.append(threading.current_thread().name))
        controllers.append(made)
        return made

    class RecordingWindow(app.StatusWindow):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.shown_from = []
            windows.append(self)

        def show(self):
            """The open request: still main-thread-only, but never mapped."""
            self.shown_from.append(threading.current_thread().name)
            self._assert_main_thread()

        def drain(self):
            drains.append(threading.current_thread().name)
            return super().drain()

    def run_with_a_worker(self):
        threading.Thread(target=worker, args=(self,), name="vcv-test-tray",
                         daemon=True).start()

    def worker(tray):
        items = {item.text: item for item in tray.icon.menu}
        try:
            items["Open window"](tray.icon)      # app.py's on_open, off the main thread
            tray.controller.start_listener()      # the dispatcher then notifies
            dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
            assert app_helpers.wait_until(
                lambda: dispatch_thread in notified, timeout=10), notified
            assert app_helpers.wait_until(lambda: drains, timeout=10)
        except BaseException as exc:             # noqa: BLE001 - reported as a failure
            failures.append(exc)
        finally:
            try:
                # Exit only once the Tk loop is really up. CTk.mainloop() first
                # runs a Windows titlebar prelude on a root it has not seen:
                # withdraw + update(), and that update() dispatches the pending
                # `after(0)` drain. An Exit processed by THAT drain destroys the
                # root while CTk is still in the prelude, and its next line
                # (`self.state(...)`) raises `TclError: can't invoke "wm"
                # command: application has been destroyed` (measured on
                # 3c9fcc5; the audit saw the same failure at 9b43003, so this
                # race is pre-existing). CTk sets its root's `_window_exists`
                # right after the prelude and before Tk's own loop, so that is
                # the barrier (missing attribute: no wait, Exit still follows).
                app_helpers.wait_until(
                    lambda: bool(windows) and getattr(
                        windows[0].root, "_window_exists", False),
                    timeout=10)
                items["Exit"](tray.icon)          # app.py's on_exit, ALWAYS
            except BaseException as exc:         # noqa: BLE001 - reported as a failure
                failures.append(exc)

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
    monkeypatch.setattr(app.TrayIcon, "run", run_with_a_worker)

    code = app.main(start_listening=False, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name)

    assert code == 0
    assert failures == []
    assert controllers, "app.main() did not build the controller"
    assert windows, "app.main() did not build the window"
    controller, window = controllers[0], windows[0]
    dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
    assert dispatch_thread in notified, "the dispatcher never notified the window"
    assert drains and set(drains) == {"MainThread"}, drains
    assert window.shown_from == ["MainThread"], window.shown_from
    assert window.tk_violations == []
    assert controller.errors == []            # L20: a raising subscriber lands here
    assert controller.listening is False
    assert window._closed is True
    assert app_helpers.dispatcher_threads() == []
    assert app_helpers.listener_threads() == []


def test_app_main_migrates_the_old_start_bat_vbs(
        autostart_test_key, tmp_path, unique_lock_name, unique_quit_event_name,
        monkeypatch):
    """app.main() itself moves the old Startup .vbs (the wiring pin).

    The migration has exactly ONE production caller: `app.main()` calls
    `controller.migrate_autostart()` after the controller exists and before the
    tray and the window do. Nothing else in the suite fails if that call is
    deleted (audit v1-03: the item's headline behaviour would regress silently),
    so this test drives the REAL `app.main()` with a frozen build, a tmp Startup
    folder and a throwaway Run key, then asserts the artifacts: the .vbs is gone,
    the Run value points at the running .exe and the status line is kept.

    The item's REGRESSION test is the migration unit test in test_autostart.py
    (one labelled test only); this one keeps the call site pinned.

    Only `frozen` is a declared seam; everything else is the production code.
    """
    app = app_helpers.tray_module("app")
    autostart = app_helpers.tray_module("autostart")
    folder = tmp_path / "Startup"
    folder.mkdir()
    vbs = folder / "DiscordClipVoice.vbs"
    vbs.write_text('CreateObject("WScript.Shell").Run """C:\\\\repo\\\\Start.bat"" '
                   '/hidden", 0, False\r\n', encoding="utf-8")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    monkeypatch.setattr(autostart, "startup_folder", lambda: str(folder))
    monkeypatch.setattr(autostart, "RUN_KEY", autostart_test_key)
    controllers = []
    real_controller = app.AppController

    def make_controller():
        """The REAL AppController, its Run key taken from the patched RUN_KEY.

        v3-31: an explicit `settings_path` (the window's start() now loads the
        saved settings, and a path-less controller would resolve the real
        %APPDATA% file the suite forbids).
        """
        made = real_controller(settings_path=tmp_path / "settings.json")
        controllers.append(made)
        return made

    class RecordingTray:
        """No icon in the user's tray: run() only schedules the Exit click."""

        def __init__(self, controller, on_exit=None, on_open=None):
            self.controller = controller
            self.on_exit = on_exit
            self.on_open = on_open

        def run(self):
            threading.Timer(0.2, self.on_exit).start()

        def stop(self):
            pass

    monkeypatch.setattr(app, "AppController", make_controller)
    monkeypatch.setattr(app, "TrayIcon", RecordingTray)

    code = app.main(start_listening=False, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name)

    assert code == 0
    assert controllers, "app.main() did not build the controller"
    assert not vbs.exists(), "app.main() never migrated the old Startup .vbs"
    assert autostart.read_value(autostart_test_key) == f'"{sys.executable}"'
    assert controllers[0].snapshot()["autostart_message"] == (
        "moved autostart to VoiceCommands.exe")
