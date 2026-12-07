"""Layout-independent hotkey recording (v3-17).

The pure mapper is exercised with the Win32 virtual-key codes Tk really puts in
`event.keycode` (MEASURED with a Tk 8.6 `event_generate` round trip), and the
two recorders with an injected `read_modifiers` seam, so no test reads the real
OS key state or delivers a global hotkey.

The window tests call the recorder handlers with a small event object: Tk cannot
`event_generate` a keysym it has no keycode for ("no keycode for keysym"), which
is exactly the Arabic-layout case (`keysym="??"`, `char="\\x03"`).
"""

import json

import pytest

import app_helpers
import editor_helpers
import listener
import widgets

ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
CTRL = widgets.MOD_CTRL


class FakeEvent:
    """The Tk KeyPress/KeyRelease attributes the recorders read."""

    def __init__(self, keysym, char="", state=0, keycode=0):
        self.keysym = keysym
        self.char = char
        self.state = state
        self.keycode = keycode


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger):
        self.hotkey = hotkey
        self.registered = False

    def start(self):
        self.registered = True
        return True, None

    def stop(self):
        self.registered = False


class SilentPlayer:
    def play_click(self):
        pass

    def play_pause(self):
        pass

    def play_resume(self):
        pass


def build_controller(path, model):
    """A real AppController with every seam injected (no OS hotkey, no mic)."""
    controller_module = app_helpers.tray_module("controller")

    def listener_factory(config, events, stop_event):
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands, mic_device=config.mic_device)

    def hotkey_factory(hotkey, on_trigger):
        return FakeHotkey(hotkey, on_trigger)

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=hotkey_factory)
    controller.use_model(model)
    controller.use_sound_player(SilentPlayer())
    return controller


@pytest.fixture(scope="module")
def recorder_root():
    """The module's ONE root; the handlers run directly (no real key event)."""
    root = app_helpers.tk_root()
    try:
        root.withdraw()
        yield root
    finally:
        try:
            root.destroy()
        except Exception:                  # noqa: BLE001 - already destroyed
            pass


@pytest.fixture
def make_window(recorder_root, tmp_path, model):
    made = []

    def build(**extra):
        path = app_helpers.write_settings(
            tmp_path / "settings.json", commands=ONE_COMMAND, **extra)
        controller = build_controller(path, model)
        window = app_helpers.make_window(controller, root=recorder_root)
        window._read_modifiers = lambda: ()
        made.append((window, controller))
        return window, controller, path

    try:
        yield build
    finally:
        for window, controller in made:
            window._stop_pause_recording()
            window._stop_recording()
            app_helpers.discard_window(window, recorder_root)
            app_helpers.close_controller(controller)


def body_texts(body):
    return [child.cget("text") for child in body.winfo_children()]


def open_commands(window):
    window.show_commands_tab()
    window.add_command_clicked()
    assert window.form_open


def open_settings(window):
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    window.drain()


# ---- the pure mapper -----------------------------------------------------

def test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record():
    """REGRESSION: ARABIC_LAYOUT_REG - layout-independent names and modifiers.

    The 3-argument fallback assertions run first (they fail today by assertion,
    not by a TypeError), then the Win32 keycode path that fixes the Arabic
    layout, F13-F24, Pause, Scroll_Lock and the Win modifier.
    """
    assert widgets.hotkey_from_event("F13", "", 0) == "f13"
    assert widgets.hotkey_from_event("F24", "", 0) == "f24"
    assert widgets.hotkey_from_event("Pause", "", 0) == "pause"
    assert widgets.hotkey_from_event("Scroll_Lock", "", 0) == "scroll lock"

    # Arabic layout Ctrl+C: Tk sends keysym "??" and the control char "\x03";
    # the Win32 VK is the only layout-independent source.
    assert widgets.hotkey_from_event(
        "??", "\x03", widgets.MOD_CTRL, keycode=0x43) == "ctrl+c"
    assert widgets.hotkey_from_event("??", "", 0, keycode=0x7B) == "f12"
    assert widgets.hotkey_from_event("??", "", 0, keycode=0x7C) == "f13"
    assert widgets.hotkey_from_event("??", "", 0, keycode=0x13) == "pause"
    assert widgets.hotkey_from_event("??", "", 0, keycode=0x91) == "scroll lock"
    # The OEM table's one alias: comma must parse through keyboard.parse_hotkey.
    assert widgets.hotkey_from_event("??", "", 0, keycode=0xBC) == "comma"

    # Win is not a Tk state bit; it comes from the pressed-modifier probe.
    assert widgets.hotkey_from_event(
        "c", "c", 0, keycode=0x43,
        pressed_modifiers=("ctrl", "win")) == "ctrl+win+c"
    assert widgets.is_modifier_key("??", keycode=0x11) is True
    assert widgets.is_modifier_key("??", keycode=0x5B) is True
    assert widgets.is_modifier_key("c", keycode=0x43) is False
    assert widgets.win32_pressed_modifiers() == tuple(
        widgets.win32_pressed_modifiers())      # never raises, stable type


# ---- the Commands recorder ----------------------------------------------

def test_commands_recorder_shows_held_ctrl_and_records_arabic_ctrl_c(
        make_window):
    window, controller, path = make_window()
    open_commands(window)
    held = ["ctrl"]
    window._read_modifiers = lambda: tuple(held)
    window.start_recording()

    assert window._on_recorder_key(
        FakeEvent("Control_L", keycode=0x11)) == "break"
    assert window.recording is True
    assert any("Ctrl + \u2026" in text
               for text in body_texts(window.recorder_body))

    assert window._on_recorder_key(
        FakeEvent("??", "\x03", state=CTRL, keycode=0x43)) == "break"
    assert window.hotkey_var.get() == "ctrl+c"
    assert window.recording is False


def test_commands_recorder_records_f12_and_f13(make_window):
    window, controller, path = make_window()
    open_commands(window)
    window._read_modifiers = lambda: ()

    window.start_recording()
    assert window._on_recorder_key(
        FakeEvent("??", "", keycode=0x7B)) == "break"
    assert window.hotkey_var.get() == "f12"

    window.start_recording()
    assert window._on_recorder_key(
        FakeEvent("??", "", keycode=0x7C)) == "break"
    assert window.hotkey_var.get() == "f13"


def test_commands_recorder_swallows_releases_and_unbinds_both(make_window):
    window, controller, path = make_window()
    open_commands(window)
    held = ["ctrl"]
    window._read_modifiers = lambda: tuple(held)
    window.start_recording()

    assert window.root.bind("<KeyRelease>") not in ("", None)
    assert window._on_recorder_key(
        FakeEvent("Control_L", keycode=0x11)) == "break"
    held.clear()
    assert window._on_recorder_release(
        FakeEvent("Control_L", keycode=0x11)) == "break"
    assert window.recording is True
    assert any("Press the keys\u2026" in text
               for text in body_texts(window.recorder_body))

    window._stop_recording()
    assert window.root.bind("<KeyPress>") in ("", None)
    assert window.root.bind("<KeyRelease>") in ("", None)


# ---- the Settings Pause recorder ----------------------------------------

def test_pause_recorder_shows_held_ctrl_and_records_arabic_ctrl_c(make_window):
    window, controller, path = make_window()
    open_settings(window)
    held = ["ctrl"]
    window._read_modifiers = lambda: tuple(held)

    assert window.pause_recorder_clicked() == "break"
    assert window.pause_recording is True
    assert window._on_pause_recorder_key(
        FakeEvent("Control_L", keycode=0x11)) == "break"
    assert window.pause_recording is True
    assert any("Ctrl + \u2026" in text
               for text in body_texts(window.pause_recorder_body))

    assert window._on_pause_recorder_key(
        FakeEvent("??", "\x03", state=CTRL, keycode=0x43)) == "break"
    assert window.pause_recording is False
    assert window.pause_hotkey_var.get() == "ctrl+c"
    editor_helpers.wait_for_apply(window, controller)
    assert json.loads(path.read_text(encoding="utf-8"))["pause_hotkey"] == \
        "ctrl+c"


def test_pause_recorder_keeps_armed_while_focus_moves_inside_or_alt_held(
        make_window):
    window, controller, path = make_window()
    open_settings(window)
    field = window.pause_recorder_field
    original_focus_get = window.root.focus_get
    try:
        # Focus moved to a CHILD of the field: Tk still sends <FocusOut> to it.
        window.root.focus_get = lambda: window.pause_recorder_body
        assert window.pause_recorder_clicked() == "break"
        window._on_pause_recorder_focus_out()
        window.root.update()
        assert window.pause_recording is True, "a child focus disarmed it"

        # Focus is gone but Alt is down for an Alt+F10 combo.
        window.root.focus_get = lambda: None
        window._read_modifiers = lambda: ("alt",)
        window._on_pause_recorder_focus_out()
        window.root.update()
        assert window.pause_recording is True, "a held modifier disarmed it"

        # Really clicking away (no focus, no modifier) does disarm.
        window._read_modifiers = lambda: ()
        window._on_pause_recorder_focus_out()
        window.root.update()
        assert window.pause_recording is False
    finally:
        window.root.focus_get = original_focus_get
        assert field is window.pause_recorder_field
