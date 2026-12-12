"""v3.6 refine: the editor's "More options" disclosure, visible keyboard focus
and the window's keyboard accelerators (v3-34, Impeccable F4, F5, F23).

F4  the inline editor showed ~14 controls (grid rows 0..30) at once; a first
    command needs only a phrase and an action.
F5  no CTk control could take the keyboard focus (every outer frame reports
    `-takefocus 0`), so there was no focus ring and the two hotkey recorders
    could not be reached or armed from the keyboard.
F23 the window had no accelerators: no Esc, Enter, Ctrl+N, Ctrl+1-3.

Level B: the REAL StatusWindow on the ONE session root tests/conftest.py shares
(`shared_root`, v3-18: a new module never creates a 19th Tcl interpreter), a
REAL AppController with the injected Vosk model and the injected listener seams
of tests/app_helpers.py, so no microphone, no real key, no network. Tk delivers
a KeyPress and a FocusIn only to a MAPPED toplevel (measured: `focus -force` on
a withdrawn one leaves `focus` = ''), so this module maps that shared root as a
1x1 `overrideredirect` window far off-screen for its own duration and puts it
back (tests/test_commands_recorder.py maps its own root for the same reason).
Every assertion reads a PRE-EXISTING observable (a widget's
`cget("takefocus")`/`cget("border_color")`, `grid_info()`, `winfo_ismapped()`,
`root.bind(...)`, the Tcl focus chain), and the new attributes are reached
through `getattr`, so the regression test fails on the pre-fix tree as a plain
assertion (L18), never as a load error.
"""

import dataclasses
import json
import tkinter

import pytest

import app_helpers
import editor_helpers
import listener
import settings
import ui_theme

PHRASE = "clip the kitchen"          # two known words, unlike ONE_COMMAND's
ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
# A command that USES every advanced field, so Edit must open the section.
ADVANCED_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                     "min_confidence": 0.8, "cooldown_sec": 5,
                     "apps": ["Discord.exe"], "aliases": ["clip that"]}]
RING_WIDTH = 2                       # the item's 2 px ACCENT focus indicator
# v3-35 (F18): the disclosure's state is a DRAWN chevron, never a glyph; its
# label stays "More options" in both states.
MORE_TEXT = "More options"
SUMMARY = "\u00b7 fires at 90%+ \u00b7 3 s cooldown \u00b7 any app"
COMMANDS_TAB_INDEX = 1
SETTINGS_TAB_INDEX = 2
CTRL = 0x4                          # the Tk state bit a real Ctrl press sets
HIDDEN_WIDGETS = ("confidence_slider", "cooldown_entry", "apps_entry",
                  "pick_app_button", "aliases_entry", "refire_checkbox")
HIDDEN_LABELS = ("confidence_problem_label", "cooldown_problem_label",
                 "apps_problem_label", "aliases_problem_label")


def map_root(root):
    """Map the shared root off-screen and assert it really took the focus.

    Tk delivers a KeyPress only to the FOCUS window and a FocusIn only to a
    widget of a MAPPED toplevel; a withdrawn toplevel can never take the focus
    (measured: `focus -force` on it leaves `focus` = ''). 1x1 far off-screen and
    `overrideredirect` so the window has no taskbar or Alt-Tab entry.
    """
    root.overrideredirect(True)
    root.geometry("1x1+32000+32000")
    root.deiconify()
    root.update()
    root.focus_force()
    root.update()
    if root.focus_get() is None:
        pytest.fail("the off-screen root could not take the focus, so real "
                    "Tk key and focus events cannot be delivered")
    return root


@pytest.fixture(scope="module")
def key_root(shared_root):
    """The ONE session root, mapped for this module and put back afterwards.

    L68/v3-18: no test module builds its own Tk root (tests/test_suite_hygiene
    scans for that), so the module borrows `shared_root` and gives back every
    attribute this module changes at the end (geometry through `wm_geometry`,
    L56), leaving the withdrawn root the modules after it expect.
    """
    saved = (shared_root.wm_geometry(), shared_root.overrideredirect(),
             shared_root.attributes("-alpha"))
    try:
        yield shared_root
    finally:
        try:
            shared_root.withdraw()
        finally:
            shared_root.overrideredirect(saved[1])
            shared_root.wm_geometry(saved[0])
            shared_root.attributes("-alpha", saved[2])


@pytest.fixture(scope="module")
def key_window(key_root, model, tmp_path_factory):
    """ONE real StatusWindow for the module (L68: no window per test)."""
    folder = tmp_path_factory.mktemp("v336")
    path = app_helpers.write_settings(folder / "settings.json", ONE_COMMAND)
    controller = make_controller(path, model)
    window = app_helpers.make_window(controller, root=key_root)
    try:
        map_root(key_root)              # StatusWindow withdraws its root
        yield window, key_root, controller, path
    finally:
        window._stop_recording()
        window._stop_pause_recording()
        app_helpers.discard_window(window, key_root)
        app_helpers.close_controller(controller)


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering.

    A recorded pause hotkey goes through the app's one apply path and would
    otherwise reach the REAL `RegisterHotKey` (tests/conftest.py forbids it).
    """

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


def make_controller(path, model):
    """A real AppController with every seam injected (no OS hotkey, no mic)."""
    controller_module = app_helpers.tray_module("controller")

    def listener_factory(config, events, stop_event):
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands, mic_device=config.mic_device)

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=lambda hotkey, on_trigger: FakeHotkey(hotkey,
                                                            on_trigger))
    controller.use_model(model)
    controller.use_sound_player(SilentPlayer())
    return controller


@pytest.fixture
def window(key_window):
    """The module window, reset to a fresh Commands tab and ONE_COMMAND."""
    window, root, controller, path = key_window
    window._stop_recording()
    window._stop_pause_recording()
    if window.form_open:
        window.form_cancel_clicked()
    if window._visible:
        window.hide()
    window.pending_delete = None
    window.apply_message = ""
    window.action_test_message = ""
    window.touched = {}
    controller.clear_history()
    reset_commands(controller, window, path)
    open_commands(window)
    map_root(root)                     # a previous test may have hidden it
    try:
        yield window, root, controller, path
    finally:
        window._stop_recording()
        window._stop_pause_recording()


# ---- helpers -------------------------------------------------------------

def commands_state(commands):
    """The comparable form of a list of settings.Command rows."""
    return [dataclasses.asdict(command) for command in commands]


def reset_commands(controller, window, path):
    """Put ONE_COMMAND back, through the real apply path, if a test moved it.

    A fresh window per test used to pay a whole settings load (a listener
    restart, ~2 s); the module-scoped window pays it only for the two tests
    that really change the stored commands.
    """
    path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
    config, errors = settings.load(str(path))
    assert errors == [], errors
    if commands_state(controller.editor_state()["commands"]) == \
            commands_state(config.commands):
        return
    ok, message = controller.apply_settings(config)
    assert ok, message
    window._editor_key = None
    window.drain()


def open_commands(window):
    """Select the Commands tab the way a real click does."""
    window.show_commands_tab()
    window.drain()
    window.root.update_idletasks()
    return window


def canvases(widget):
    """Every Tk canvas under `widget` (a ScrollFrame's viewport)."""
    if isinstance(widget, tkinter.Canvas):
        yield widget
    for child in widget.winfo_children():
        yield from canvases(child)


def open_settings(window):
    """Click the Settings segment the way a real click does."""
    window.tabs.set(window.tabs.cget("values")[SETTINGS_TAB_INDEX],
                    from_button_callback=True)
    window.drain()
    window.root.update()
    # MEASURED (customtkinter 6.0.0, ctk_scrollable_frame.py:79/252-254): a
    # canvas re-maps its embedded window item only on its next <Configure>. The
    # Settings tab starts `grid_remove`d, so its cards stay UNVIEWABLE and Tk
    # refuses them the focus (tk8.6/focus.tcl:143). A real click gets that
    # <Configure> from the window manager; a hidden test window does not.
    for canvas in canvases(window.settings_tab):
        canvas.event_generate("<Configure>")
    window.root.update()
    return window


def load_commands(controller, window, path, commands):
    """Write the file, load it through the real apply path, and repaint."""
    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
    config, errors = settings.load(str(path))
    assert errors == [], errors
    ok, message = controller.apply_settings(config)
    assert ok, message
    window._editor_key = None
    window.drain()
    return window


def show(window, root):
    """Map the window and assert the accelerators are live (F23's condition)."""
    window.show()
    root.update()
    assert window._visible, "the window did not become visible"
    return window


def press(root, spec, **kwargs):
    """A real Tk key event on the FOCUSED toplevel, as the OS delivers it."""
    root.focus_force()
    root.update()
    root.event_generate(spec, **kwargs)
    root.update()


def press_on(root, widget, spec, **kwargs):
    """A real Tk key event delivered to `widget` (so its own tag runs first)."""
    widget.focus_set()
    root.update()
    widget.event_generate(spec, **kwargs)
    root.update()


def ring_state(carrier):
    """The two border attributes a focus ring changes."""
    return carrier.cget("border_width"), carrier.cget("border_color")


def card_row(window, widget):
    """The editor-card grid row of the card-level frame that holds `widget`."""
    node = widget
    while node is not None and node.master is not window.form_frame:
        node = node.master
    assert node is not None, "the widget is not inside the editor card"
    return int(node.grid_info()["row"])


def takefocus(widget):
    """`-takefocus` of a plain Tk widget, a CTk widget's inner one, or a frame.

    A CTkFrame keeps only `cursor` from tkinter.Frame (ctk_base_class.py:28), so
    its own Tk option is read through the base class; Tk returns 1 as an int for
    a label and "1" for an entry, so the value is compared as a string.
    """
    if isinstance(widget, tkinter.Frame):
        try:
            return str(tkinter.Frame.cget(widget, "takefocus"))
        except tkinter.TclError:
            return ""
    return str(widget.cget("takefocus"))


def focus_next(root, path):
    """One `tk_focusNext` step, retried over the measured Tcl file-read flake.

    MEASURED (Tk 8.6.15, Windows): `tk_focusNext` is not defined by tk.tcl -- it
    is auto-loaded from `tcl/tk8.6/focus.tcl` on FIRST use in an interpreter, so
    the first call really reads that file, and a transient sharing violation (a
    scanner holding it) surfaces as `TclError: couldn't read file ... No error`.
    Only that transient form is retried; every other Tcl error still fails.
    """
    for attempt in range(5):
        try:
            return str(root.tk.call("tk_focusNext", path))
        except tkinter.TclError as error:
            if "couldn't read file" not in str(error) or attempt == 4:
                raise
            root.update()
    return ""


def focus_chain(root, start, limit=400):
    """The Tab path Tk really walks (`tk_focusNext`), as widget paths."""
    seen = []
    first = None
    for _ in range(limit):
        name = focus_next(root, str(start) if not seen else seen[-1])
        if not name:
            break
        if first is None:
            first = name
        elif name == first:
            break
        seen.append(name)
    return seen


# ---- the regression: F4, F5 and F23 in one measured pass -----------------

def test_V336_REG_editor_more_options_focus_and_keys(window):
    """REGRESSION: V336_REG -- no disclosure, no focus, no window keys.

    Pre-fix, on the base commit: the Add card grids all ~22 controls (no
    "More options" widget exists), every control's `-takefocus` is 0 so Tab
    never reaches one and nothing draws a focus cue, and `root.bind` returns ""
    for <Escape>, <Control-Key-n> and <Control-Key-1/2/3>. Every assertion below
    reads one of those pre-existing observables.

    The collapse pin (v3-34 audit r2): Tk keeps the focus on a `grid_remove`d
    widget, so a section collapsed under the user's cursor must hand the
    keyboard (and the ring) to the disclosure button.
    """
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    assert window.form_open, "the Add command click opened no editor card"
    root.update_idletasks()

    # ---- F4: phrase + action first, the advanced fields behind the button
    more_button = getattr(window, "more_options_button", None)
    assert more_button is not None, (
        "the More options disclosure is not built yet")
    more_frame = getattr(window, "more_frame", None)
    assert more_frame is not None, "the hidden section is not built yet"
    assert more_button.cget("text") == MORE_TEXT
    closed_icon = more_button.cget("image")
    assert closed_icon is not None, "the disclosure draws no icon"
    assert more_button.cget("text_color") == ui_theme.ACCENT_TEXT
    assert more_frame.grid_info() == {}, (
        "a fresh editor still shows every advanced control")
    for name in HIDDEN_WIDGETS:
        assert getattr(window, name).winfo_ismapped() == 0, name
    for name in HIDDEN_LABELS:
        assert getattr(window, name).winfo_ismapped() == 0, name
    summary = getattr(window, "more_summary_label", None)
    assert summary is not None, "the closed section's summary is not built yet"
    assert summary.cget("text") == SUMMARY
    assert summary.winfo_manager() == "grid"
    # the visible order: Phrase -> Action -> More options -> Cancel/Save
    assert card_row(window, window.phrase_entry) < card_row(
        window, window.action_type_menu) < card_row(
        window, more_button) < card_row(
        window, window.form_save_button)
    # opening keeps every typed value and the Save state, and shows the fields
    window.phrase_var.set(PHRASE)
    window.hotkey_var.set("alt+k")
    save_state = window.form_save_button.cget("state")
    more_button.invoke()
    root.update_idletasks()
    assert window.more_open is True and more_frame.grid_info() != {}
    assert summary.winfo_manager() == "", "the summary still shows while open"
    assert more_button.cget("text") == MORE_TEXT
    assert more_button.cget("image") is not closed_icon, (
        "the open and the closed disclosure show the same icon")
    for name in HIDDEN_WIDGETS:
        assert getattr(window, name).winfo_ismapped() == 1, name
    assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
    assert window.form_save_button.cget("state") == save_state
    more_button.invoke()
    root.update_idletasks()
    assert more_frame.grid_info() == {}
    assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
    assert window.form_save_button.cget("state") == save_state

    # collapsing while a HIDDEN field holds the focus must move the keyboard (and
    # its ring) onto the visible disclosure: Tk keeps the focus on a
    # `grid_remove`d widget, so the keystrokes would land in a field the user
    # cannot see.
    more_button.invoke()
    root.update_idletasks()
    cooldown_baseline = ring_state(window.cooldown_entry)
    window.cooldown_entry._entry.focus_set()
    root.update()
    assert int(window.cooldown_entry.cget("border_width")) == RING_WIDTH
    more_button.invoke()
    root.update()
    assert window.more_open is False
    assert window.cooldown_var.get() == "3", "the collapse changed a hidden value"
    focused = root.focus_get()
    assert focused is not None
    assert str(focused).startswith(str(more_button)), (
        "the collapsed section kept the keyboard focus in a hidden field",
        focused)
    assert ring_state(window.cooldown_entry) == cooldown_baseline, (
        "the hidden field kept its focus ring", ring_state(window.cooldown_entry))

    # ---- F5: Tab reaches the controls and the keyboard draws the ring
    assert takefocus(window.phrase_entry._entry) == "1"
    assert takefocus(window.action_type_menu._text_label) == "1"
    assert takefocus(window.recorder_field) == "1"
    assert takefocus(window.listening_switch._canvas) == "1"
    for segment in window.tabs._buttons_dict.values():
        assert takefocus(segment._text_label) == "1"
    before = ring_state(window.phrase_entry)
    window.phrase_entry._entry.focus_set()
    root.update()
    assert int(window.phrase_entry.cget("border_width")) == RING_WIDTH
    assert window.phrase_entry.cget("border_color") == ui_theme.ACCENT
    root.focus_force()
    root.update()
    assert ring_state(window.phrase_entry) == before

    # ---- F23: the window's keys exist and act while the window is visible
    assert root.bind("<Escape>") != ""
    assert root.bind("<Control-Key-n>") != ""
    assert root.bind("<Control-N>") != ""
    for index in (1, 2, 3):
        assert root.bind(f"<Control-Key-{index}>") != ""
    show(window, root)
    press(root, "<Escape>")
    assert window.form_open is False, "Esc did not cancel the open editor"
    press(root, "<Control-Key-n>")
    assert window.form_open is True, "Ctrl+N opened no editor"
    assert window.current_tab == "Commands"
    press(root, "<Control-Key-1>")
    assert window.current_tab == "Activity"
    press(root, "<Control-Key-3>")
    assert window.current_tab == "Settings"
    press(root, "<Control-Key-2>")
    assert window.current_tab == "Commands"


# ---- F4: when the section opens, and that it never loses anything --------

def test_V336_more_options_opens_on_a_stored_value_and_on_a_field_error(
        window):
    """A stored non-default value opens the section; so does a hidden error."""
    window, root, controller, path = window
    open_commands(window)
    window.edit_command_clicked(0)
    assert window.form_open
    root.update_idletasks()
    # the stored command is the default in every hidden field
    assert window.more_open is False
    assert getattr(window, "more_frame").grid_info() == {}

    # a stored command that USES the advanced fields opens them on Edit
    window.form_cancel_clicked()
    load_commands(controller, window, path, ADVANCED_COMMAND)
    window.edit_command_clicked(0)
    assert window.form_open
    root.update_idletasks()
    assert window.more_open is True, (
        "a stored 0.8 confidence / 5 s cooldown / apps / aliases stayed hidden")
    assert getattr(window, "more_frame").grid_info() != {}
    assert getattr(window, "more_summary_label").winfo_manager() == ""
    assert window.apps_var.get() == "Discord.exe"

    # the closed summary follows a value that is still valid
    window.form_cancel_clicked()
    window.add_command_clicked()
    root.update_idletasks()
    assert window.more_open is False, "an empty Add form opened the section"
    window.cooldown_var.set("5")
    root.update_idletasks()
    assert window.more_open is False, (
        "a valid hidden value opened the section by itself")
    summary = getattr(window, "more_summary_label")
    assert summary.cget("text") == (
        "\u00b7 fires at 90%+ \u00b7 5 s cooldown \u00b7 any app")
    assert summary.winfo_manager() == "grid"

    # a hidden field's ERROR opens the section at once
    window.cooldown_var.set("70")
    root.update_idletasks()
    assert "60" in window.cooldown_problem_label.cget("text")
    assert window.more_open is True, (
        "a hidden field's error left the section closed")
    assert window.cooldown_problem_label.winfo_ismapped() == 1
    for name in HIDDEN_WIDGETS:
        assert getattr(window, name).winfo_ismapped() == 1, name
    window.cooldown_var.set("3")
    root.update_idletasks()
    assert window.more_open is True, (
        "the section closed itself under the user's cursor")


def test_V336_more_options_survives_a_structural_rebuild(window):
    """\"Type it instead\" rebuilds the card; the section stays as it was."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    window.phrase_var.set(PHRASE)
    window._toggle_more_options()
    root.update_idletasks()
    assert window.more_open is True
    frame = getattr(window, "more_frame")

    window.type_instead_clicked()          # a structural rebuild (hotkey_mode)
    root.update_idletasks()
    assert window.more_open is True, "the rebuild collapsed the open section"
    assert window.more_frame is not frame, "the card was not rebuilt"
    assert window.more_frame.grid_info() != {}
    assert window.phrase_var.get() == PHRASE
    assert window.hotkey_entry.winfo_manager() == "grid"

    window.record_instead_clicked()
    root.update_idletasks()
    assert window.more_open is True
    assert window.more_frame.grid_info() != {}
    assert window.recorder_field.winfo_manager() == "grid"


# ---- F5: the ring follows the focus, on every control class --------------

def test_V336_the_focus_ring_follows_focus_and_restores_the_baseline(window):
    """Every control class draws a 2 px ACCENT ring in and removes it out."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    window._toggle_more_options()          # the checkbox and slider are visible
    root.update_idletasks()

    pairs = [
        ("header switch", window.listening_switch._canvas,
         window.listening_switch),
        ("tab segment", window.tabs._buttons_dict[
            window.tabs.cget("values")[COMMANDS_TAB_INDEX]]._text_label,
         window.tabs._buttons_dict[window.tabs.cget("values")[
             COMMANDS_TAB_INDEX]]),
        ("card switch", window.editor_rows[0]["switch"]._canvas,
         window.editor_rows[0]["switch"]),
        ("card button", window.editor_rows[0]["edit"]._text_label,
         window.editor_rows[0]["edit"]),
        ("phrase entry", window.phrase_entry._entry, window.phrase_entry),
        ("action menu", window.action_type_menu._text_label,
         window.action_type_menu.master),
        ("recorder field", window.recorder_field, window.recorder_field),
        ("confidence slider", window.confidence_slider._canvas,
         window.confidence_slider),
        ("refire checkbox", window.refire_checkbox._text_label,
         window.refire_checkbox),
        ("more options", window.more_options_button._text_label,
         window.more_options_button),
        ("save button", window.form_save_button._text_label,
         window.form_save_button),
    ]
    settings_pairs = [
        ("mic menu", window.mic_menu._text_label, window.mic_menu.master),
        ("sound switch", window.sound_switch._canvas, window.sound_switch),
        ("appearance segment", window.theme_selector._buttons_dict[
            window.theme_selector.cget("values")[0]]._text_label,
         window.theme_selector._buttons_dict[
             window.theme_selector.cget("values")[0]]),
        ("pause recorder", window.pause_recorder_field,
         window.pause_recorder_field),
    ]

    def check(pairs, where):
        for name, target, carrier in pairs:
            baseline = ring_state(carrier)
            target.focus_set()
            root.update()
            assert int(carrier.cget("border_width")) == RING_WIDTH, (where, name)
            assert carrier.cget("border_color") == ui_theme.ACCENT, (where, name)
            root.focus_force()             # a neutral blur: the toplevel
            root.update()
            assert ring_state(carrier) == baseline, (where, name, baseline,
                                                    ring_state(carrier))

    check(pairs, "commands")
    # the Media key selector's carrier (a CTkOptionMenu cannot ring itself)
    window.action_type_var.set("Media key")
    root.update_idletasks()
    check([("media menu", window.media_key_menu._text_label,
            window.media_key_menu.master)], "media")
    open_settings(window)
    check(settings_pairs, "settings")
    # the switch ring must leave NO border behind (v3-04's ring assertion)
    assert window.sound_switch.cget("border_width") == 0
    assert window.sound_switch._canvas.find_withtag("border_parts") == ()


def test_V336_the_tab_rail_keeps_its_ring_after_a_value_rebuild(window):
    """`configure(values=...)` re-creates every segment; they stay focusable."""
    window, root, controller, path = window
    open_commands(window)
    window._sync_commands_tab(3)           # what the count change really runs
    root.update_idletasks()
    segments = list(window.tabs._buttons_dict.values())
    assert len(segments) == 3, segments
    for segment in segments:
        assert takefocus(segment._text_label) == "1"
    segment = segments[COMMANDS_TAB_INDEX]
    baseline = ring_state(segment)
    segment._text_label.focus_set()
    root.update()
    assert segment.cget("border_color") == ui_theme.ACCENT
    assert int(segment.cget("border_width")) == RING_WIDTH
    root.focus_force()
    root.update()
    assert ring_state(segment) == baseline


# ---- F5: Tab order, and hidden fields drop out of it --------------------

def test_V336_tab_reaches_the_editor_in_visual_order(window):
    """The real Tcl focus chain: phrase -> action -> recorder -> Save."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    root.update_idletasks()
    start = window.phrase_entry._entry
    # the chain is walked FROM the phrase entry, so it comes back to it last
    order = [str(widget) for widget in (
        window.action_type_menu._text_label, window.recorder_field,
        window.type_instead_button._text_label,
        window.more_options_button._text_label,
        window.form_cancel_button._text_label,
        window.form_save_button._text_label)]
    chain = focus_chain(root, start)
    assert chain and chain[-1] == str(start), (
        "the Tab chain does not come back to the phrase entry", chain)
    indices = [chain.index(item) for item in order if item in chain]
    assert len(indices) == len(order), (
        "a visible editor control is not in the Tab chain",
        [(item, item in chain) for item in order])
    assert indices == sorted(indices), (indices, order)
    # a closed section is skipped for free (tk8.6/focus.tcl:143)
    assert str(window.cooldown_entry._entry) not in chain
    assert str(window.refire_checkbox._text_label) not in chain
    window._toggle_more_options()
    root.update_idletasks()
    chain = focus_chain(root, start)
    assert chain[-1] == str(start), chain
    for name in ("cooldown_entry", "apps_entry", "aliases_entry"):
        assert str(getattr(window, name)._entry) in chain, name
    assert str(window.refire_checkbox._text_label) in chain
    assert str(window.confidence_slider._canvas) in chain
    # the re-fire delay row is its own disclosure (v3-20): shown only when on
    assert str(window.silence_delay_entry._entry) not in chain
    window.refire_on_silence_var.set(True)
    root.update_idletasks()
    assert str(window.silence_delay_entry._entry) in focus_chain(root, start)
    indices = [chain.index(item) for item in order if item in chain]
    assert indices == sorted(indices), indices


# ---- F5: Space/Enter arm a focused recorder, and stay recordable ---------

def test_V336_space_and_enter_arm_a_focused_recorder(window):
    """Space/Enter on the recorder arm it; once armed they RECORD as keys."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    root.update_idletasks()
    assert takefocus(window.recorder_field) == "1"

    press_on(root, window.recorder_field, "<space>")
    assert window.recording is True, "Space on the focused recorder armed nothing"
    assert window.hotkey_var.get() == "", "the arming key was recorded"
    press_on(root, window.recorder_field, "<KeyPress>", keysym="space")
    assert window.hotkey_var.get() == "space"
    assert window.recording is False

    press_on(root, window.recorder_field, "<Return>")
    assert window.recording is True, "Enter on the focused recorder armed nothing"
    assert window.hotkey_var.get() == "space"
    press_on(root, window.recorder_field, "<KeyPress>", keysym="Return")
    assert window.hotkey_var.get() == "enter"
    assert window.recording is False

    # the Settings pause recorder takes the same two keys; its own rule refuses
    # a bare key (global_hotkey.parse_pause_hotkey), so the recorded one has a
    # modifier. `_read_modifiers` is the recorder's own seam (no real key state).
    open_settings(window)
    root.update_idletasks()
    window._read_modifiers = lambda: ()
    assert takefocus(window.pause_recorder_field) == "1"
    press_on(root, window.pause_recorder_field, "<space>")
    assert window.pause_recording is True
    press_on(root, window.pause_recorder_field, "<KeyPress>", keysym="space",
             state=CTRL)
    assert window.pause_hotkey_var.get() == "ctrl+space"
    assert window.pause_recording is False
    editor_helpers.wait_for_apply(window, controller)
    window._stop_pause_recording()


# ---- F23: the window's keys ---------------------------------------------

def test_V336_window_keys_esc_ctrl_n_and_ctrl_digits(window):
    """The accelerators act only while visible, and never while armed."""
    window, root, controller, path = window
    open_commands(window)
    show(window, root)

    # hidden window: nothing happens (the item's "only while visible")
    window.hide()
    root.update()
    press(root, "<Control-Key-n>")
    assert window.form_open is False, "Ctrl+N acted on a hidden window"
    assert window.current_tab == "Commands"

    show(window, root)
    press(root, "<Control-Key-n>")
    assert window.form_open is True, "Ctrl+N opened no editor"
    assert window.current_tab == "Commands"
    window.phrase_var.set(PHRASE)
    # Ctrl+N with the editor already open keeps it (its Add button is disabled)
    press(root, "<Control-Key-n>")
    assert window.form_open is True
    assert window.phrase_var.get() == PHRASE, "Ctrl+N discarded typed input"

    press(root, "<Control-Key-1>")
    assert window.current_tab == "Activity"
    assert window.form_open is True, "switching tabs lost the open editor"
    press(root, "<Control-Key-3>")
    assert window.current_tab == "Settings"
    press(root, "<Control-Key-2>")
    assert window.current_tab == "Commands"

    press(root, "<Escape>")
    assert window.form_open is False, "Esc did not cancel the editor"
    press(root, "<Escape>")                     # nothing open: no error
    assert window.form_open is False

    # armed recorder: the accelerators are unbound so the key is RECORDABLE
    press(root, "<Control-Key-n>")
    assert window.form_open is True
    press_on(root, window.recorder_field, "<space>")
    assert window.recording is True
    assert root.bind("<Escape>") == "" and root.bind("<Control-Key-n>") == "", (
        "a root accelerator would shadow the recorder's <KeyPress> capture")
    press_on(root, window.recorder_field, "<Control-Key-n>")
    assert window.hotkey_var.get() == "ctrl+n", (
        "Ctrl+N was not recordable as a hotkey")
    assert window.form_open is True
    assert root.bind("<Escape>") != "" and root.bind("<Control-Key-n>") != ""

    # an armed recorder's own Esc cancels the recording, not the editor
    press_on(root, window.recorder_field, "<space>")
    assert window.recording is True
    press_on(root, window.recorder_field, "<Escape>")
    assert window.recording is False
    assert window.form_open is True, "the recorder's Esc cancelled the editor"


def test_V336_enter_in_a_text_entry_saves_only_when_save_is_enabled(window):
    """Enter in an editor entry is Save; never with Save disabled or recording."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    show(window, root)
    root.update_idletasks()

    # Save disabled (the phrase duplicates the stored one): Enter changes nothing
    window.phrase_var.set("discord clip that")
    window.hotkey_var.set("alt+c")
    root.update_idletasks()
    assert window.form_save_button.cget("state") == "disabled"
    press_on(root, window.phrase_entry._entry, "<Return>")
    assert window.apply_running is False, "Enter saved with Save disabled"
    assert window.form_open is True

    # a valid command: Enter in a text entry saves through the real apply path
    window.phrase_var.set(PHRASE)
    window.hotkey_var.set("alt+k")
    root.update_idletasks()
    assert window.form_save_button.cget("state") == "normal"
    press_on(root, window.phrase_entry._entry, "<Return>")
    assert window.apply_running is True, "Enter started no apply"
    editor_helpers.wait_for_apply(window, controller)
    assert window.form_open is False, "the saved editor stayed open"
    assert window.apply_message == ""
    saved = controller.editor_state()["commands"]
    assert [command.phrase for command in saved] == ["discord clip that", PHRASE]

    # an armed recorder owns the key: Enter records instead of saving
    open_commands(window)
    window.add_command_clicked()
    root.update_idletasks()
    press_on(root, window.recorder_field, "<space>")
    assert window.recording is True
    press_on(root, window.recorder_field, "<KeyPress>", keysym="Return")
    assert window.apply_running is False, "an armed recorder let Enter save"
    assert window.hotkey_var.get() == "enter"
    assert window.form_open is True


def test_V336_more_options_survives_a_tab_switch(window):
    """Leaving and re-entering Commands keeps the expanded section open (F4).

    The audit's coverage gap: only a structural rebuild was pinned, not the
    tab-rail route, which repaints the editor through `_paint_editor`.
    """
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    window._toggle_more_options()
    root.update_idletasks()
    assert window.more_open is True
    window.phrase_var.set(PHRASE)
    save_state = window.form_save_button.cget("state")

    show(window, root)
    press(root, "<Control-Key-3>")
    assert window.current_tab == "Settings"
    press(root, "<Control-Key-2>")
    assert window.current_tab == "Commands"
    root.update_idletasks()
    assert window.form_open is True, "the tab switch closed the editor"
    assert window.more_open is True, "the tab switch collapsed the section"
    assert window.more_frame.grid_info() != {}
    assert window.phrase_var.get() == PHRASE
    assert window.form_save_button.cget("state") == save_state


def test_V336_esc_disarms_the_pause_recorder(window):
    """Esc on an armed Settings pause recorder disarms it and saves nothing."""
    window, root, controller, path = window
    open_settings(window)
    root.update_idletasks()
    window._read_modifiers = lambda: ()
    saved = window.pause_hotkey_var.get()
    press_on(root, window.pause_recorder_field, "<space>")
    assert window.pause_recording is True
    press_on(root, window.pause_recorder_field, "<Escape>")
    assert window.pause_recording is False, "Esc left the pause recorder armed"
    assert window.pause_hotkey_var.get() == saved, "Esc saved a hotkey"
    assert window.apply_running is False
    # the window's own keys are back once the recorder is disarmed
    assert root.bind("<Escape>") != ""
    assert root.bind("<Control-Key-n>") != ""
    window._stop_pause_recording()


def test_V336_a_ctrl_chord_on_an_idle_recorder_arms_nothing(window):
    """Ctrl+Space on a focused but idle recorder belongs to the window (F5)."""
    window, root, controller, path = window
    open_commands(window)
    window.add_command_clicked()
    root.update_idletasks()
    before = window.hotkey_var.get()
    press_on(root, window.recorder_field, "<space>", state=CTRL)
    assert window.recording is False, "Ctrl+Space armed the recorder"
    assert window.hotkey_var.get() == before
