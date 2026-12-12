"""v3.6 refine layout gaps (v3-33, I66): no empty gaps, ONE control column, a
scrollbar only when needed, and the version shown once.

Impeccable F11-F17, F31-F33, F38 and F40 of the 2026-12-12 critique, against the
approved mockup (design/ui-v3-refine.html scenes 3, 4 and 7):

F11  an empty notice label reserved ~35 px of dead space on the Settings tab;
F12  the same in the inline editor (6 empty message rows, 450 px);
F13  a ScrollFrame showed its scrollbar (full-height thumb) while the content
     fits;
F14  the version was drawn three times (Updates "v2.4.1", "Current version:
     v2.4.1", About "Version 2.4.1");
F15  the pause hotkey field's inner frame cut a notch in its 1 px border;
F16  "Type it instead" was a centred MUTED button off its field's left edge;
F17  no common control column (the Sound switch sat 73 px left of the others
     because of its Test button);
F31  the Commands header repeated the tab's own count;
F32  Recent "Clear" was active on an empty list;
F33  the settings path lost its file name to a tail ellipsis ("Open" button);
F38  "available in VoiceCommands.exe" read like debug text;
F40  the editor's Cancel/Save sat left-aligned under the form.

Level B: the REAL StatusWindow on the session root (L68) with the REAL
AppController, an injected Vosk model and the injected listener seams of
tests/app_helpers.py, so no microphone, key or network is touched. Every
assertion reads a PRE-EXISTING observable (a label's text or `winfo_manager()`,
`grid_info()`, the canvas' own `yview()`, a token colour), so the regression
test fails as an assertion on the pre-fix tree (L18); the two NEW helpers are
reached behind a `hasattr` check. The ScrollFrame test is level B on a bare
`widgets.ScrollFrame` (no window): the defect is the frame's own wiring.
"""

import customtkinter as ctk
import pytest

import app_helpers
import editor_helpers
import ui_theme
import version

PHRASE = "discord clip that"
COMMANDS_TAB_INDEX = 1
SETTINGS_TAB_INDEX = 2
UPDATE_IDLE = "You're on the latest version"
# v3-32 (F6) tokens: the notice/help text and the link text this item rides on.
ACCENT_TEXT = ui_theme.ACCENT_TEXT
EMPTY_NOTICES = ("mic_notice_label", "sound_notice_label", "theme_notice_label",
                 "pause_hotkey_message_label", "settings_notice_label")
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
                "cooldown_sec": 3}]


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


def settings_file(tmp_path):
    return app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)


def open_settings(window):
    """Click the Settings segment the way a real click does."""
    window.tabs.set(window.tabs.cget("values")[SETTINGS_TAB_INDEX],
                    from_button_callback=True)
    return window


def open_commands(window):
    window.show_commands_tab()
    return window


def find_widgets(widget, kind):
    """Every descendant of `widget` that is an instance of `kind`."""
    found = []
    for child in widget.winfo_children():
        found.extend(find_widgets(child, kind))
        if isinstance(child, kind):
            found.append(child)
    return found


def find_label_texts(widget):
    """Every CTkLabel's text under `widget` (CTkLabel's winfo_class is Frame)."""
    found = []
    for child in widget.winfo_children():
        found.extend(find_label_texts(child))
        if type(child).__name__ == "CTkLabel":
            found.append(child.cget("text"))
    return found


# ---- the regression: every layout gap of the critique is closed -----------

def test_V336_REG_layout_gaps_are_closed(tmp_path, model, windows):
    """REGRESSION: V336_REG -- no dead rows, one control column, version once.

    Pre-fix, on the base commit: five empty Settings notice labels are `grid`ped
    (35 px each), the Commands header reads "Commands" + a separate "1", the
    version appears three times, the pause row keeps its Save/Clear in columns
    2-3 so its field ends 48 design px left of every other row's control (and
    the Appearance column measures 182 px behind a 170 px minsize), the pause
    field's inner frame sits at pady 0 (the border notch), "Type it instead" is
    MUTED, Clear is gridded on an empty history, the About path ends in an
    ellipsis, the Commands scrollbar is gridded with a full-height thumb, and
    the editor's empty message rows and left-aligned button row are unchanged.
    """
    window_module = app_helpers.tray_module("window")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        open_settings(window)
        window.drain()
        window.root.update_idletasks()

        # F17 -- ONE right-aligned control column, the same width on every row,
        # read from the LIVE geometry (grid_bbox / winfo_x), never from the
        # configured minsize/sticky: a trailing column that only one row owned
        # moved the pause field 48 design px left while `sticky="e"` still read
        # as "right-aligned" (audit r2).
        frames = {key: window.setting_rows[key][0].master
                  for key in ("autostart", "sound", "appearance",
                              "pause_hotkey")}
        columns = {}
        for key, row in frames.items():
            column = row.grid_bbox(1, 0)
            trailing = [row.grid_bbox(index, 0) for index in range(2, 5)]
            assert [box[2] for box in trailing] == [0, 0, 0], (
                f"{key} still keeps a column right of its control: {trailing}")
            columns[key] = column[0] + column[2]
        assert len(set(columns.values())) == 1, columns
        assert columns["autostart"] > 0, "the control column has no width"
        for key, control in (("autostart", window.autostart_switch),
                             ("sound", window.sound_switch),
                             ("appearance", window.theme_selector),
                             ("pause_hotkey", window.pause_recorder_field)):
            right = control.winfo_x() + control.winfo_width()
            assert right == columns[key], (
                f"{key}'s control ends at {right} px, its column at "
                f"{columns[key]} px")
        # the Sound Test is a link inside the Sound subtitle line now
        subtitle = window.setting_rows["sound"][1]
        assert window.sound_test_button.cget("text") == "Play sample"
        assert window.sound_test_button.cget("text_color") == ACCENT_TEXT
        assert window.sound_test_button.master is subtitle.master
        assert int(window.sound_test_button.grid_info()["row"]) == int(
            subtitle.grid_info()["row"])
        assert int(window.sound_test_button.grid_info()["column"]) == int(
            subtitle.grid_info()["column"]) + 1

        # F15 -- the pause field's content is inset, so the border is unbroken
        children = window.pause_recorder_field.winfo_children()
        assert children, "the pause field draws nothing"
        for child in children:
            info = child.grid_info()
            assert info, (child, "the field's content is not gridded")
            assert int(info["pady"]) >= 2, (child, info)
        assert window.pause_recorder_placeholder.cget("text") == "Click to record"
        # ... in every state, not just the empty placeholder (audit r2)
        window.pause_hotkey_var.set("ctrl+alt+p")
        window._refresh_pause_recorder()
        window.root.update_idletasks()
        keycaps = window.pause_recorder_field.winfo_children()[0]
        assert int(keycaps.grid_info()["pady"]) >= 2, keycaps.grid_info()
        assert int(keycaps.grid_info()["padx"]) >= 2, keycaps.grid_info()
        window.start_pause_recording()
        window.root.update_idletasks()
        assert window.pause_recording is True
        armed = window.pause_recorder_field.winfo_children()[0]
        assert int(armed.grid_info()["pady"]) >= 2, armed.grid_info()
        assert int(armed.grid_info()["padx"]) >= 2, armed.grid_info()
        window._stop_pause_recording()
        window.pause_hotkey_var.set("")
        window._refresh_pause_recorder()
        window.root.update_idletasks()

        # F11 -- an empty notice takes no row at all
        for name in EMPTY_NOTICES:
            label = getattr(window, name)
            assert label.cget("text") == "", name
            assert label.winfo_manager() == "", f"{name} still reserves its row"

        # F38 -- from source the reason reads as a sentence and stays shown
        assert window.autostart_reason_label.cget("text") == (
            "Only in the installed app")
        assert window.autostart_reason_label.winfo_manager() == "grid"

        # F14 -- the version appears ONCE, in About
        texts = find_label_texts(window.settings_tab)
        assert [text for text in texts if version.VERSION in text] == [
            version.VERSION], [text for text in texts if version.VERSION in text]
        assert window.update_status_label.cget("text") == UPDATE_IDLE

        # F16 -- the link is ACCENT text on the field's left edge
        link = window.pause_type_instead_button
        assert link.cget("text_color") == ACCENT_TEXT
        assert link.cget("cursor") == "hand2"      # CTkButton's own default
        assert link.winfo_x() == window.pause_recorder_field.winfo_x()

        # F32 -- Clear is inactive while the list is empty
        assert window.clear_button.winfo_manager() == ""

        # F33 -- the path keeps its file name, and the button says what it does
        shown = window.about_path_label.cget("text")
        assert shown.endswith("settings.json"), shown
        assert window.about_path_label.cget("font").measure(shown) <= (
            window_module.ABOUT_PATH_WIDTH)
        assert window.open_settings_button.cget("text") == "Show in folder"

        # F13 -- a frame that fits reports (0.0, 1.0) and must lose its bar
        open_commands(window)
        window.drain()
        window.root.update_idletasks()
        scroller = find_widgets(window.commands_tab, ctk.CTkScrollableFrame)[0]
        canvas = scroller._parent_canvas
        canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 1.0)
        assert scroller._scrollbar.winfo_manager() == "", (
            "the scrollbar still shows while the whole content fits")
        canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 0.5)
        assert scroller._scrollbar.winfo_manager() == "grid", (
            "the scrollbar stayed hidden while the content overflows")

        # F31 -- the header names the list once; the tab keeps the count
        texts = find_label_texts(window.commands_tab)
        assert "Your commands" in texts
        assert "Commands" not in texts, texts
        assert window.tabs.cget("values")[COMMANDS_TAB_INDEX] == "Commands (1)"

        # F12 + F40 -- the editor's empty rows are gone and its actions sit right
        window.add_command_clicked()
        assert window.form_open
        window.root.update_idletasks()
        assert window.hotkey_problem_label.cget("text") == ""
        assert window.hotkey_problem_label.winfo_manager() == "", (
            "an empty editor message still reserves its row")
        assert window.type_instead_button.cget("text_color") == ACCENT_TEXT
        row = window.form_save_button.master
        assert str(row.grid_info()["sticky"]).endswith("e"), row.grid_info()
        assert int(window.form_save_button.grid_info()["column"]) > int(
            window.form_cancel_button.grid_info()["column"])
    finally:
        app_helpers.close_controller(controller)


# ---- the notice helper never swallows a real message ---------------------

def test_V336_a_notice_still_appears_in_place(tmp_path, model, windows):
    """A notice with text is shown again, in place, without a rebuild (F11/F12).

    The control for the whole item: hiding the empty rows must not hide the
    real ones (a refused pause hotkey, a bad cooldown).
    """
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        open_settings(window)
        window.drain()
        window.root.update_idletasks()

        window.pause_hotkey_var.set("ctrl+")
        window._on_pause_hotkey_save()
        window.root.update_idletasks()
        message = window.pause_hotkey_message_label
        assert message.cget("text"), "the refused hotkey said nothing"
        assert message.winfo_manager() == "grid"

        # the editor's own field line comes back the same way
        editor_helpers.add_command(window, PHRASE, "alt+c")
        window.root.update_idletasks()
        window.cooldown_var.set("70")
        window.root.update_idletasks()
        assert "60" in window.cooldown_problem_label.cget("text")
        assert window.cooldown_problem_label.winfo_manager() == "grid"
    finally:
        app_helpers.close_controller(controller)


def test_V336_the_notice_helper_hides_an_empty_line(tmp_path, model, windows):
    """The ONE helper: text gridds the line, no text removes its row."""
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        window.drain()
        notice = getattr(window, "_notice", None)
        assert notice is not None, "the shared notice helper is not built yet"
        label = window.mic_notice_label

        notice(label, "no microphone was found")
        window.root.update_idletasks()
        assert label.cget("text") == "no microphone was found"
        assert label.winfo_manager() == "grid"

        notice(label, "")
        window.root.update_idletasks()
        assert label.cget("text") == ""
        assert label.winfo_manager() == ""
    finally:
        app_helpers.close_controller(controller)


# ---- the scrollbar follows the content, in both directions ----------------

def test_V336_scrollbar_shows_only_while_the_content_overflows(shared_root):
    """A ScrollFrame hides its bar while the content fits and shows it again.

    Level B on the frame alone: the defect is the wrapper's own yscrollcommand
    (CTk grids the bar unconditionally and starts at start/end = (0, 1)).
    """
    widgets = app_helpers.tray_module("widgets")
    box = ctk.CTkFrame(shared_root, width=240, height=120)
    box.grid_propagate(False)
    box.grid(row=0, column=0, sticky="nsew")
    frame = widgets.ScrollFrame(box, width=240, height=120,
                               fg_color="transparent")
    frame.grid(row=0, column=0, sticky="nsew")
    frame.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(frame, text="one line that fits").grid(row=0, column=0,
                                                       sticky="ew")
    try:
        shared_root.update_idletasks()
        shared_root.update()
        assert frame._parent_canvas.yview() == (0.0, 1.0), (
            "the fixture content no longer fits")
        assert frame._scrollbar.winfo_manager() == ""

        tall = ctk.CTkFrame(frame, fg_color="transparent", height=600)
        tall.grid(row=1, column=0, sticky="ew")
        shared_root.update_idletasks()
        shared_root.update()
        assert frame._parent_canvas.yview()[1] < 1.0, "the content did not grow"
        assert frame._scrollbar.winfo_manager() == "grid", (
            "the scrollbar stayed hidden while the content overflows")

        tall.destroy()
        shared_root.update_idletasks()
        shared_root.update()
        assert frame._parent_canvas.yview() == (0.0, 1.0)
        assert frame._scrollbar.winfo_manager() == ""
    finally:
        box.destroy()


# ---- the About path keeps the file name ----------------------------------

def test_V336_the_path_ellipsis_keeps_the_file_name(tmp_path, model, windows):
    """A middle ellipsis: the name stays readable inside the same 240 px."""
    window_module = app_helpers.tray_module("window")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        open_settings(window)
        window.drain()
        font = window.about_path_label.cget("font")
        middle = getattr(window, "_ellipsize_middle_px", None)
        assert middle is not None, "the middle ellipsis is not built yet"

        short = "%APPDATA%\\VoiceCommands\\settings.json"
        assert middle(short, font, window_module.ABOUT_PATH_WIDTH) == short

        long_text = ("C:\\Users\\n1a1b1\\AppData\\Roaming\\VoiceCommands"
                     "\\settings.json")
        shown = middle(long_text, font, window_module.ABOUT_PATH_WIDTH)
        assert shown.endswith("settings.json"), shown
        assert "\u2026" in shown, shown
        assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
        assert shown.startswith("C:"), shown
    finally:
        app_helpers.close_controller(controller)
