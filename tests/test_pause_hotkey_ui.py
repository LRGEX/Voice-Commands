"""The pause/resume hotkey row in Settings -> General (v3-13).

Real CustomTkinter on the pytest main thread with a withdrawn root, real files
under tmp_path, the real controller and the REAL settings.validate_pause_hotkey.
The controller's `hotkey_factory` is injected (and tests/conftest.py's
`no_real_hotkey` guard is the safety net), so no test ever calls the real
RegisterHotKey; no mic, no key, no visible window.
"""

import json
import threading

import pytest

import app_helpers
import editor_helpers
import listener
import settings
import ui_theme

try:
    import global_hotkey
except Exception:                      # noqa: BLE001 - a tree without the module
    global_hotkey = None


def require_hotkey_module():
    """The v3-12 module, or a plain assertion (never an import failure)."""
    assert global_hotkey is not None, "global_hotkey.py is not built yet"
    return global_hotkey


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger, start_ok=True):
        self.hotkey = hotkey
        self.on_trigger = on_trigger
        self.start_ok = start_ok
        self.start_calls = 0
        self.stop_calls = 0
        self.registered = False

    def start(self):
        self.start_calls += 1
        self.registered = self.start_ok
        if self.start_ok:
            return True, None
        return False, (f"could not register pause hotkey {self.hotkey!r} "
                       "(it may be in use by another program)")

    def stop(self):
        self.stop_calls += 1
        self.registered = False


def build_controller(path, model, start_ok=True):
    """(controller, made_hotkeys, listener_starts): real AppController, both seams."""
    controller_module = app_helpers.tray_module("controller")
    made = []
    starts = []

    def listener_factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands, mic_device=config.mic_device)

    def hotkey_factory(hotkey, on_trigger):
        # The real contract: only a string the real parser accepts may pass.
        require_hotkey_module().parse_pause_hotkey(hotkey)
        item = FakeHotkey(hotkey, on_trigger, start_ok=start_ok)
        made.append(item)
        return item

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=hotkey_factory)
    controller.use_model(model)
    return controller, made, starts


def write_settings(path, **extra):
    return app_helpers.write_settings(path, **extra)


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


def open_settings_tab(window):
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    return window


def require_row(window):
    """The row's widgets, or a plain assertion (L18)."""
    for name in ("pause_hotkey_entry", "pause_hotkey_var",
                 "pause_hotkey_save_button", "pause_hotkey_clear_button",
                 "pause_hotkey_message_label"):
        if not hasattr(window, name) or getattr(window, name) is None:
            pytest.fail("the pause hotkey row is not built yet", pytrace=False)
    return window


@pytest.fixture(scope="session")
def settings_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(settings_root):
    with app_helpers.windows_on(settings_root) as build:
        yield build


# ---- REGRESSION: every window apply keeps the saved hotkey ----------------

def test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG(
        tmp_path, model, windows):
    """Toggling Sound on trigger must not erase pause_hotkey (then "")."""
    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model)
    window = windows(controller)
    try:
        window.drain()
        open_settings_tab(window)
        window.drain()
        assert [item.hotkey for item in made] == ["ctrl+alt+p"]
        assert made[0].registered is True

        window.sound_switch.toggle()             # what a real click runs
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["pause_hotkey"] == "ctrl+alt+p"
        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"
        assert made[0].registered is True
    finally:
        app_helpers.close_controller(controller)


# ---- the row ------------------------------------------------------------

def test_the_row_shows_the_saved_hotkey_and_its_wording(tmp_path, model, windows):
    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model)
    window = windows(controller)
    try:
        open_settings_tab(window)
        window.drain()
        require_row(window)

        assert window.pause_hotkey_var.get() == "ctrl+alt+p"
        assert window.pause_hotkey_entry.get() == "ctrl+alt+p"
        assert window.setting_rows["pause_hotkey"][0].cget("text") == "Pause hotkey"
        assert window.pause_hotkey_save_button.cget("text") == "Save"
        assert window.pause_hotkey_clear_button.cget("text") == "Clear"
        assert window.pause_hotkey_message_label.cget("text") == ""
    finally:
        app_helpers.close_controller(controller)


def test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener(
        tmp_path, model, windows):
    path = write_settings(tmp_path / "settings.json")
    controller, made, starts = build_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(starts) == 1
        open_settings_tab(window)
        window.drain()
        require_row(window)
        assert window.pause_hotkey_var.get() == ""

        window.pause_hotkey_var.set("f9")
        window._on_pause_hotkey_save()           # what a real press runs
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["pause_hotkey"] == "f9"
        assert controller.editor_state()["pause_hotkey"] == "f9"
        assert controller.snapshot()["pause_hotkey"] == "f9"
        assert [item.hotkey for item in made] == ["f9"]
        assert made[0].registered is True
        assert len(starts) == 1, "a pause-hotkey-only save restarted the listener"
    finally:
        app_helpers.close_controller(controller)


def test_clear_persists_and_unregisters(tmp_path, model, windows):
    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model)
    window = windows(controller)
    try:
        open_settings_tab(window)
        window.drain()
        require_row(window)
        assert made[0].registered is True

        window._on_pause_hotkey_clear()          # what a real press runs
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["pause_hotkey"] == ""
        assert controller.editor_state()["pause_hotkey"] == ""
        assert controller.snapshot()["pause_hotkey"] == ""
        assert made[0].registered is False
        assert made[0].stop_calls >= 1
        assert window.pause_hotkey_var.get() == ""
    finally:
        app_helpers.close_controller(controller)


def test_invalid_input_shows_the_parser_error_and_saves_nothing(
        tmp_path, model, windows):
    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
    before = path.read_bytes()
    controller, made, starts = build_controller(path, model)
    window = windows(controller)
    try:
        open_settings_tab(window)
        window.drain()
        require_row(window)

        for bad in ("p", "ctrl+bogus"):
            window.pause_hotkey_var.set(bad)
            window._on_pause_hotkey_save()

            expected = settings.validate_pause_hotkey(bad)
            assert expected is not None
            assert window.pause_hotkey_message_label.cget("text") == expected
            assert window.pause_hotkey_message_label.cget("text_color") == \
                ui_theme.BAD_TEXT
            assert window.apply_running is False
            assert path.read_bytes() == before
            assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
    finally:
        app_helpers.close_controller(controller)


def test_a_refused_registration_is_surfaced_on_the_row(tmp_path, model, windows):
    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model, start_ok=False)
    window = windows(controller)
    try:
        open_settings_tab(window)
        window.drain()
        require_row(window)

        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
        assert controller.snapshot()["pause_hotkey"] == ""
        text = window.pause_hotkey_message_label.cget("text")
        assert "could not register pause hotkey" in text
        assert window.pause_hotkey_message_label.cget("text_color") == \
            ui_theme.BAD_TEXT
    finally:
        app_helpers.close_controller(controller)
