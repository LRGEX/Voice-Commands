"""The click-to-record Pause hotkey row in Settings -> General (v3-14).

Real CustomTkinter, real files under tmp_path, the real controller, the REAL
settings rule (`settings.validate_pause_hotkey`) and the real
`widgets.hotkey_from_event`. Only the controller's `hotkey_factory` and its
sound player are injected, so no test calls the real RegisterHotKey or plays
audio (L27/L42).

Gate 1's one exception to the withdrawn root is repeated here for the reason
tests/test_commands_recorder.py documents: Tk only delivers a KeyPress to the
FOCUS window, and a withdrawn toplevel can never take it. The module maps its
own 1x1 overrideredirect root far off-screen (+32000+32000, no taskbar entry).
"""

import json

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


ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
CTRL = 0x4
ALT = 0x20000


def require_hotkey_module():
    assert global_hotkey is not None, "global_hotkey.py is not built yet"
    return global_hotkey


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger):
        self.hotkey = hotkey
        self.on_trigger = on_trigger
        self.start_calls = 0
        self.stop_calls = 0
        self.registered = False

    def start(self):
        self.start_calls += 1
        self.registered = True
        return True, None

    def stop(self):
        self.stop_calls += 1
        self.registered = False


class SilentPlayer:
    """The injected player: the recorder tests never need a cue."""

    def play_click(self):
        pass

    def play_pause(self):
        pass

    def play_resume(self):
        pass


def build_controller(path, model):
    """A real AppController with every seam injected (no OS hotkey, no mic)."""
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
        require_hotkey_module().parse_pause_hotkey(hotkey)
        item = FakeHotkey(hotkey, on_trigger)
        made.append(item)
        return item

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=hotkey_factory)
    controller.use_model(model)
    controller.use_sound_player(SilentPlayer())
    return controller, made, starts


def require_pause_recorder(window):
    """The row's v3-14 widgets, or a plain assertion (L18)."""
    for name in ("pause_recorder_field", "pause_recorder_body",
                 "pause_type_instead_button", "pause_hotkey_entry",
                 "pause_hotkey_var", "pause_hotkey_save_button",
                 "pause_hotkey_clear_button", "pause_hotkey_message_label"):
        if not hasattr(window, name) or getattr(window, name) is None:
            pytest.fail("the pause hotkey recorder is not built yet",
                        pytrace=False)
    if not hasattr(window, "pause_recording"):
        pytest.fail("the pause hotkey recorder is not built yet", pytrace=False)
    return window


def open_settings_tab(window):
    """Select Settings the way the user's click does (from_button_callback)."""
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    window.drain()
    return window


def arm_pause(window):
    """Arm the recorder through the command the field's <Button-1> runs."""
    binding = window.pause_recorder_field._canvas.bind("<Button-1>")
    assert binding and "pause_recorder_clicked" in binding, binding
    assert window.pause_recorder_clicked() == "break"
    assert window.pause_recording is True
    return window


def press(root, keysym, state=0):
    root.event_generate("<KeyPress>", keysym=keysym, state=state)
    root.update()


@pytest.fixture(scope="module")
def recorder_root():
    """The ONE mapped root of this module (gate 1's documented exception)."""
    root = app_helpers.tk_root()
    try:
        root.overrideredirect(True)
        root.geometry("1x1+32000+32000")
        root.deiconify()
        root.update()
        yield root
    finally:
        try:
            for job in root.tk.splitlist(root.tk.call("after", "info")):
                try:
                    root.after_cancel(job)
                except Exception:              # noqa: BLE001 - the job already ran
                    pass
            root.withdraw()
        finally:
            root.destroy()


@pytest.fixture
def make_window(recorder_root, tmp_path, model):
    """Build one real window on the mapped root; tear it down after the test."""
    made = []

    def build(**extra):
        path = app_helpers.write_settings(
            tmp_path / "settings.json", commands=ONE_COMMAND, **extra)
        controller, hotkeys, starts = build_controller(path, model)
        window = app_helpers.make_window(controller, root=recorder_root)
        made.append((window, controller))
        # StatusWindow withdraws its root; this module re-maps it ON PURPOSE.
        recorder_root.overrideredirect(True)
        recorder_root.geometry("1x1+32000+32000")
        recorder_root.deiconify()
        recorder_root.update()
        recorder_root.focus_force()
        recorder_root.update()
        if recorder_root.focus_get() is None:
            pytest.fail("the off-screen root could not take the focus, so real "
                        "Tk key events cannot be delivered (gate 1)")
        return window, controller, hotkeys, starts, path

    try:
        yield build
    finally:
        for window, controller in made:
            window._stop_pause_recording()      # never leave a root binding
            window._stop_recording()
            app_helpers.discard_window(window, recorder_root)
            app_helpers.close_controller(controller)


# ---- the row's two modes -------------------------------------------------

def test_the_row_defaults_to_the_recorder_field_and_swaps_to_the_entry(
        make_window):
    """Record mode shows the field; Type it instead shows entry + Save; back."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)

    assert window.pause_hotkey_mode == "record"
    assert window.pause_recorder_field.grid_info() != {}
    assert window.pause_hotkey_entry.grid_info() == {}
    assert window.pause_hotkey_save_button.grid_info() == {}
    assert window.pause_type_instead_button.cget("text") == "Type it instead"

    window.pause_type_instead_button.invoke()
    assert window.pause_hotkey_mode == "type"
    assert window.pause_recorder_field.grid_info() == {}
    assert window.pause_hotkey_entry.grid_info() != {}
    assert window.pause_hotkey_save_button.grid_info() != {}
    assert window.pause_type_instead_button.cget("text") == "Record it instead"

    window.pause_type_instead_button.invoke()
    assert window.pause_hotkey_mode == "record"
    assert window.pause_recorder_field.grid_info() != {}
    assert window.pause_hotkey_entry.grid_info() == {}


# ---- recording -----------------------------------------------------------

def test_recording_a_valid_combo_saves_without_restarting_the_listener(
        make_window):
    """A real F9 KeyPress saves pause_hotkey and leaves the run alone."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.listening)
    assert len(starts) == 1
    open_settings_tab(window)
    require_pause_recorder(window)

    arm_pause(window)
    press(window.root, "F9")
    editor_helpers.wait_for_apply(window, controller)

    assert window.pause_recording is False
    assert json.loads(path.read_text(encoding="utf-8"))["pause_hotkey"] == "f9"
    assert controller.editor_state()["pause_hotkey"] == "f9"
    assert controller.snapshot()["pause_hotkey"] == "f9"
    assert hotkeys[-1].hotkey == "f9"
    assert hotkeys[-1].registered is True
    assert len(starts) == 1, "a pause-hotkey-only save restarted the listener"


def test_a_bare_key_shows_the_rules_error_and_saves_nothing(make_window):
    """'p' is refused by the REAL rule, with its own sentence, and no write."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)
    before = path.read_bytes()
    made_before = len(hotkeys)

    arm_pause(window)
    press(window.root, "p")

    expected = settings.validate_pause_hotkey("p")
    assert expected is not None
    assert window.pause_recording is False
    assert window.pause_hotkey_message_label.cget("text") == expected
    assert window.pause_hotkey_message_label.cget("text_color") == \
        ui_theme.BAD_TEXT
    assert path.read_bytes() == before
    assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
    assert len(hotkeys) == made_before


def test_escape_cancels_recording_and_keeps_the_saved_hotkey(make_window):
    """Esc disarms without touching the value; a later key is not captured."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)
    before = path.read_bytes()

    arm_pause(window)
    press(window.root, "Escape")

    assert window.pause_recording is False
    assert window.root.bind("<KeyPress>") in ("", None)
    press(window.root, "F9", CTRL | ALT)
    assert window.pause_hotkey_var.get() == "ctrl+alt+p"
    assert path.read_bytes() == before


# ---- both modes keep Clear ----------------------------------------------

def test_clear_works_in_record_mode_and_in_type_mode(make_window):
    """Clear saves '' from the recorder field and from the typed entry."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)

    window.pause_hotkey_clear_button.invoke()
    editor_helpers.wait_for_apply(window, controller)
    assert controller.editor_state()["pause_hotkey"] == ""
    assert controller.snapshot()["pause_hotkey"] == ""
    assert '"ctrl+alt+p"' not in path.read_text(encoding="utf-8")

    window.pause_type_instead_button.invoke()      # type mode
    window.pause_hotkey_var.set("ctrl+alt+p")
    window.pause_hotkey_save_button.invoke()
    editor_helpers.wait_for_apply(window, controller)
    assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"

    window.pause_hotkey_clear_button.invoke()
    editor_helpers.wait_for_apply(window, controller)
    assert controller.editor_state()["pause_hotkey"] == ""
    assert controller.snapshot()["pause_hotkey"] == ""


# ---- one recorder at a time ---------------------------------------------

def test_arming_either_recorder_disarms_the_other(make_window):
    """The pause field and the Commands card share the window's KeyPress."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)

    arm_pause(window)
    window.add_command_clicked()               # the Commands card opens
    assert window.form_open is True
    window.start_recording()
    assert window.recording is True
    assert window.pause_recording is False, "two recorders armed at once"

    window.start_pause_recording()
    assert window.pause_recording is True
    assert window.recording is False, "two recorders armed at once"


def test_a_tab_switch_cancels_pause_recording(make_window):
    """No exit path may leave the window's KeyPress binding behind."""
    window, controller, hotkeys, starts, path = make_window(
        pause_hotkey="ctrl+alt+p")
    open_settings_tab(window)
    require_pause_recorder(window)

    arm_pause(window)
    window.show_commands_tab()

    assert window.pause_recording is False
    assert window.root.bind("<KeyPress>") in ("", None)
