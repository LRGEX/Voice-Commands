"""The app layer's regression: ten fast on/off cycles leave no second listener.

Two listeners alive at once means double hotkeys (two Discord clips), so a pause
must join the running listener before the next resume starts one. The modules
this item adds are imported through tests/app_helpers.py, so on a tree without
them the test fails as an assertion ("not built yet"), never as a load error.
"""

import threading

import app_helpers


def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
    """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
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
        controller.exit()

    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []


def test_paused_mode_brings_up_a_tray_with_no_listener(
        tmp_path, model, unique_lock_name, monkeypatch):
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
    code = app.main(start_listening=not paused, lock_name=unique_lock_name)

    assert paused is True
    assert code == 0
    assert controllers and controllers[0].listening is False
    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
    assert not settings_path.exists(), "--paused must not even load the settings"

    probe = app_helpers.tray_module("instance_lock").InstanceLock(unique_lock_name)
    assert probe.acquire() is True, "Exit must release the single-instance lock"
    probe.release()
