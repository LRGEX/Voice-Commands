"""The Commands tab's hotkey recorder (v2-03, design .recorder).

The recorder reads Tk key events only; it never installs a `keyboard` hook, so
nothing here can press a key on the desktop (the suite's `no_real_io` guard
forbids `keyboard.press_and_release` anyway).

Gate 1 grants THIS module the one exception to the withdrawn root: Tk delivers a
KeyPress only to the FOCUS window, and a withdrawn toplevel can never take the
focus (measured: `focus -force` on it leaves `focus` = ''). The module therefore
maps its own CTk root as a 1x1 `overrideredirect` window far off-screen
(+32000+32000, so no taskbar or Alt-Tab entry), calls `focus_force()` and
asserts that the focus was really taken. Every other test module keeps the
withdrawn root.

The modules this item's edit touches are reached through `app_helpers` /
`editor_helpers`, and the v2 recorder attributes through
`editor_helpers.require_recorder`: on the pre-fix tree that is the plain
assertion "the commands recorder is not built yet", never a load error (L18).
"""

import keyboard
import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
# Measured Tk modifier state bits on this PC (widgets.MOD_*):
CTRL = 0x4
SHIFT = 0x1
ALT = 0x20000


def write_settings(path):
    import json

    path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    return path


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
def recorder(recorder_root, tmp_path, model):
    """A real window on the mapped root, on the Commands tab, Add form open."""
    controller = app_helpers.make_controller(write_settings(
        tmp_path / "settings.json"), model)
    window = app_helpers.make_window(controller, root=recorder_root)
    try:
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
        editor_helpers.open_commands(window)
        window.add_command_clicked()
        assert window.form_open, "the Add command click opened no editor card"
        yield window, recorder_root
    finally:
        app_helpers.discard_window(window, recorder_root)
        app_helpers.close_controller(controller)


def arm(window):
    """Arm the recorder through the command its field's <Button-1> runs.

    The field's binding is asserted first: a real click cannot reach a clipped
    child of the 1x1 root (measured: an unmapped widget drops events), so the
    bound command is run directly -- exactly like the suite runs
    `form_save_clicked` for the Save button.
    """
    binding = window.recorder_field._canvas.bind("<Button-1>")
    assert binding and "recorder_clicked" in binding, binding
    assert window.recorder_clicked() == "break"
    assert window.recording is True
    assert window.phrase_entry.cget("state") == "disabled"
    return window


def press(root, keysym, state=0):
    root.event_generate("<KeyPress>", keysym=keysym, state=state)
    root.update()


def no_hook_installed():
    """The real `keyboard` package has no hooks (its private names, cited).

    keyboard/__init__.py:598 `_hotkeys = {}` is what add_hotkey fills and what
    `unhook_all()` empties; keyboard/__init__.py:296 `_listener` starts its
    listener thread only inside `start_if_necessary` (keyboard/_generic.py:16
    sets `listening = False`, :37 sets it True). The recorder must touch neither.
    """
    assert keyboard._hotkeys == {}
    assert not getattr(keyboard._listener, "listening", False)


# ---- the regression: "alt+c" comes from a real Tk key event --------------

def test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG(
        recorder):
    """REGRESSION: COMMANDS_RECORDER_REG - a real KeyPress becomes alt+c.

    The form is on the Commands tab with the Add card open. The recorder is
    armed, focus is away from every text field, and a real Tk KeyPress for c
    with the Alt state bit is delivered to the window: the field must hold
    alt+c, the phrase must be untouched, and no keyboard hook may exist.
    """
    window, root = recorder
    editor_helpers.require_recorder(window)
    # the design's idle state: no hotkey yet
    assert window.recorder_placeholder.cget("text") == "Click, then press the keys"
    window.phrase_var.set("clip the kitchen")

    arm(window)
    press(root, "c", ALT)

    assert window.hotkey_var.get() == "alt+c"
    assert window.recording is False
    assert window.phrase_var.get() == "clip the kitchen"   # the key never landed
    assert window.phrase_entry.cget("state") == "normal"
    widgets = app_helpers.tray_module("widgets")
    keys = window.recorder_body.winfo_children()[0]
    assert widgets.keycap_texts(keys) == ["Alt", "C"]
    keyboard.parse_hotkey("alt+c")            # the REAL parser accepts it
    no_hook_installed()


# ---- the measured key map ------------------------------------------------

def test_the_recorder_maps_letters_function_keys_and_modifiers(recorder):
    """ctrl+shift+k, f5 and m are built from real events and pass the parser."""
    window, root = recorder
    editor_helpers.require_recorder(window)
    for keysym, state, expected in (("K", CTRL | SHIFT, "ctrl+shift+k"),
                                    ("F5", 0, "f5"),
                                    ("m", 0, "m"),
                                    ("0", CTRL | ALT, "ctrl+alt+0")):
        arm(window)
        press(root, keysym, state)
        assert window.hotkey_var.get() == expected
        keyboard.parse_hotkey(expected)
        no_hook_installed()


def test_space_is_recorded_as_the_named_key(recorder):
    """A real Space press carries keysym 'space' AND char ' ' (measured).

    The `keyboard` name is 'space', never the character ' ': the recorder must
    show a Space keycap and must never store a binary-looking " " hotkey.
    """
    window, root = recorder
    editor_helpers.require_recorder(window)
    widgets = app_helpers.tray_module("widgets")
    for state, expected, caps in ((0, "space", ["Space"]),
                                  (CTRL, "ctrl+space", ["Ctrl", "Space"]),
                                  (ALT, "alt+space", ["Alt", "Space"])):
        arm(window)
        press(root, "space", state)
        assert window.hotkey_var.get() == expected
        keyboard.parse_hotkey(expected)
        assert widgets.keycap_texts(
            window.recorder_body.winfo_children()[0]) == caps
        no_hook_installed()


def test_clear_hide_and_save_each_disarm_the_recorder(recorder):
    """Every exit path unbinds: the Clear link, Save's apply and hide()."""
    window, root = recorder
    editor_helpers.require_recorder(window)
    window.phrase_var.set("clip the kitchen")
    window.hotkey_var.set("alt+m")

    arm(window)
    window.clear_hotkey_clicked()
    assert window.recording is False
    assert window.root.bind("<KeyPress>") in ("", None)
    assert window.hotkey_var.get() == ""
    assert window.form_save_button.cget("state") == "disabled"

    window.hotkey_var.set("alt+m")
    arm(window)
    assert editor_helpers.save_form(window, window.controller) == ""
    assert window.recording is False
    assert window.root.bind("<KeyPress>") in ("", None)

    window.add_command_clicked()
    arm(window)
    window.hide()
    assert window.recording is False
    assert window.root.bind("<KeyPress>") in ("", None)
    root.deiconify()                           # the module root stays mapped
    no_hook_installed()


def test_escape_cancels_and_keeps_the_old_hotkey(recorder):
    """Esc disarms the recorder without touching the value."""
    window, root = recorder
    editor_helpers.require_recorder(window)
    window.hotkey_var.set("alt+m")

    arm(window)
    press(root, "Escape")

    assert window.recording is False
    assert window.hotkey_var.get() == "alt+m"
    # a KeyPress after Esc is not captured any more
    press(root, "z", CTRL)
    assert window.hotkey_var.get() == "alt+m"
    assert window.phrase_var.get() == ""
    no_hook_installed()


def test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint(recorder):
    """Execute has no printable char and no `keyboard` name; Pause now does."""
    window, root = recorder
    editor_helpers.require_recorder(window)
    window.hotkey_var.set("alt+m")

    arm(window)
    press(root, "Execute")

    assert window.hotkey_var.get() == "alt+m"
    assert window.recorder_hint_label.cget("text") == \
        "That key cannot be recorded. Try another one, or type it instead."

    # v3-17: Pause is a named Win32 VK now, so it records instead of hinting.
    press(root, "Pause")
    assert window.hotkey_var.get() == "pause"
    assert window.recording is False
    no_hook_installed()


def test_cancel_and_a_tab_switch_both_disarm_the_recorder(recorder):
    """No exit path may leave the window's KeyPress binding behind."""
    window, root = recorder
    editor_helpers.require_recorder(window)

    arm(window)
    window.form_cancel_clicked()               # Cancel closes the card
    press(root, "z", CTRL)
    assert window.hotkey_var.get() == ""
    assert window.recording is False
    # and the root binding is really gone, not just ignored
    assert window.root.bind("<KeyPress>") in ("", None)

    window.add_command_clicked()
    arm(window)
    window.show_commands_tab()                 # a tab switch disarms too
    assert window.recording is False
    assert window.root.bind("<KeyPress>") in ("", None)
    press(root, "z", CTRL)
    assert window.hotkey_var.get() == ""
    no_hook_installed()


# ---- "Type it instead" ---------------------------------------------------

def test_type_it_instead_switches_to_an_entry_that_validates(recorder):
    """The link shows the text entry; a bad typed hotkey disables Save."""
    window, root = recorder
    editor_helpers.require_recorder(window)
    window.phrase_var.set("clip the kitchen")

    window.type_instead_button.invoke()
    assert window.hotkey_mode == "type"
    assert window.hotkey_entry.grid_info() != {}
    assert window.recorder_field.grid_info() == {}

    window.hotkey_var.set("alt+nope")          # the REAL parser rejects it
    assert "not a keyboard shortcut" in window.hotkey_problem_label.cget("text")
    assert window.form_save_button.cget("state") == "disabled"

    window.hotkey_var.set("alt+m")
    assert window.hotkey_problem_label.cget("text") == ""
    assert window.form_save_button.cget("state") == "normal"

    window.type_instead_button.invoke()        # back to the recorder field
    assert window.hotkey_mode == "record"
    assert window.recorder_field.grid_info() != {}
    no_hook_installed()
