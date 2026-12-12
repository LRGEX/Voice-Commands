"""v3.6 refine state cues (v3-31, I66): the window tells the truth from the
FIRST paint, and a paused app says it is paused.

One test per finding of the 2026-12-12 Impeccable critique (design/ui-v3-refine
scene 1 "Paused start" + scene 2):

F1   the Commands segment counts the loaded commands on the first paint, and a
     lazy settings load never leaves the window inconsistent;
F2   Activity > Microphone names the saved device from that same first paint;
F3   not listening: the Last-trigger card says so and offers "Start listening";
F9   a meter that is off shows the track colour only (no green fill at 0);
F10  Settings > Microphone help says to turn Listening on while it is off;
F21  listening with no trigger yet names up to three ENABLED phrases;
F35  saving an EDITED command flashes that card's border in ACCENT;
F36  the paused subtitle keeps the "<n> commands · <mic>" context.

Level B: the REAL StatusWindow on the session root (L68) with the REAL
AppController, an injected Vosk model and the injected listener seams of
tests/app_helpers.py, so no microphone, key or network is touched. Every
assertion reads a PRE-EXISTING observable (the segmented values, a label's text,
`progress_color`, `grid_info()`, the card's border), never a new attribute, so
the regression test fails as an assertion on the pre-fix tree (L62/L18).
"""

import json

import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
SECOND = "clip this"
THIRD = "listen now"
FOURTH = "stop listening"
DISABLED = "never say this"
MIC_DEVICE = "Microphone (HyperX QuadCast S)"
MIC_NAME = "HyperX QuadCast S"
COMMANDS_TAB_INDEX = 1

COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
           "action_value": "", "action_args": "", "enabled": True,
           "aliases": [], "refire_on_silence": False, "silence_delay_sec": 2.0}
SECOND_COMMAND = dict(COMMAND, phrase=SECOND, hotkey="alt+v")


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


def settings_file(tmp_path, commands=None, name="settings.json"):
    """A settings.json with two commands and a saved (named) microphone."""
    data = {"commands": (list(commands) if commands is not None
                         else [COMMAND, SECOND_COMMAND]),
            "mic_device": MIC_DEVICE}
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def tab_label(window):
    """The Commands segment's own value, "Commands (n)"."""
    return window.tabs.cget("values")[COMMANDS_TAB_INDEX]


def drained(window, predicate, timeout=10.0):
    """Drain on the main thread until `predicate()` holds."""
    def check():
        window.drain()
        return predicate()

    return app_helpers.wait_until(check, timeout=timeout, step=0.02)


def first_paint(window):
    """The paint `app.main()` gets: start() arms the after(0) drain, the loop runs it."""
    window.start()
    window.root.update()


def find_label_texts(widget):
    """Every CTkLabel's text under `widget` (a widget-class filter finds none:
    CTkLabel reports winfo_class() == "Frame")."""
    found = []
    for child in widget.winfo_children():
        found.extend(find_label_texts(child))
        if type(child).__name__ == "CTkLabel":
            found.append(child.cget("text"))
    return found


def row_for(window, index):
    return next(row for row in window.editor_rows if row["index"] == index)


# ---- F1: the tab count is true from the first paint ----------------------

def test_v36_state_F1_REG_first_paint_counts_the_loaded_commands(
        tmp_path, model, windows):
    """REGRESSION: V36_STATE_REG -- a paused start's first paint shows the truth.

    Pre-fix the lazy settings load is armed only when a tab is opened, so the
    first paint draws "Commands (0)" above the two loaded command cards and the
    Microphone card says "Windows default" (measured on the base commit).
    """
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)

        assert tab_label(window) == "Commands (2)", tab_label(window)
        assert controller.settings is not None, (
            "start() painted before the saved settings were loaded")
    finally:
        app_helpers.close_controller(controller)


def test_v36_state_f1_lazy_load_keeps_the_tab_label_and_the_mic_name(
        tmp_path, model, windows):
    """A lazy load (the first Commands selection) leaves the window consistent."""
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        window.drain()                           # nothing loaded yet
        assert controller.settings is None
        assert tab_label(window) == "Commands (0)"

        editor_helpers.open_commands(window)     # the lazy load
        assert controller.settings is not None
        window.drain()

        assert tab_label(window) == "Commands (2)", tab_label(window)
        assert window.mic_name_label.cget("text") == MIC_NAME
        assert [row["command"].phrase for row in window.editor_rows] == [
            PHRASE, SECOND]
    finally:
        app_helpers.close_controller(controller)


# ---- F2: the Activity microphone card names the saved device ------------

def test_v36_state_f2_first_paint_names_the_saved_microphone(
        tmp_path, model, windows):
    """The first paint's Activity card names the device the settings saved."""
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)

        assert window.mic_name_label.cget("text") == MIC_NAME
    finally:
        app_helpers.close_controller(controller)


# ---- F3: not listening says so, and offers the fix ----------------------

def test_v36_state_f3_paused_empty_says_paused_and_offers_start_listening(
        tmp_path, model, windows):
    """Paused: the Last-trigger card says paused and its button starts the run."""
    window_module = app_helpers.tray_module("window")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)

        assert window.last_detail.grid_info() == {}
        assert window.last_empty_label.grid_info() != {}
        assert window.last_empty_label.cget("text") == (
            "Paused. Your commands do nothing until you turn on Listening.")
        assert window.last_start_button.grid_info() != {}
        assert window.last_start_button.cget("state") == "normal"

        # the button runs the SAME toggle as the header switch
        window.last_start_button.invoke()
        assert app_helpers.wait_until(lambda: controller.listening, timeout=15)
        assert drained(window, lambda: window.header_title.cget("text")
                       == "Listening")
        assert window.listening_switch.get() == 1
        assert window.last_start_button.grid_info() == {}
        assert window.last_empty_label.cget("text") != (
            window_module.LAST_PAUSED)
    finally:
        app_helpers.close_controller(controller)


# ---- F21: listening with no trigger yet names the phrases ---------------

def test_v36_state_f21_listening_empty_names_up_to_three_enabled_phrases(
        tmp_path, model, windows):
    """Listening: the invitation names 3 ENABLED phrases, then "…"."""
    commands = [dict(COMMAND, phrase=DISABLED, hotkey="alt+x", enabled=False),
                COMMAND,
                dict(COMMAND, phrase=SECOND, hotkey="alt+v"),
                dict(COMMAND, phrase=THIRD, hotkey="alt+n"),
                dict(COMMAND, phrase=FOURTH, hotkey="alt+s")]
    path = settings_file(tmp_path, commands)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.header_title.cget("text")
                       == "Listening")

        assert window.last_detail.grid_info() == {}
        assert window.last_empty_label.cget("text") == (
            'Say \u201cdiscord clip that\u201d, \u201cclip this\u201d or '
            '\u201clisten now\u201d\u2026 The result shows here.')
        assert window.last_start_button.grid_info() == {}
    finally:
        app_helpers.close_controller(controller)


# ---- F9: an off meter shows no coloured fill ----------------------------

def test_v36_state_f9_off_meter_has_no_coloured_fill(tmp_path, model, windows):
    """Both meters draw the track colour only while not listening."""
    ui_theme = app_helpers.tray_module("ui_theme")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)

        for bar in (window.level_bar, window.settings_level_bar):
            assert bar.get() == 0
            assert bar.cget("progress_color") == ui_theme.SURFACE_2, (
                bar.cget("progress_color"))

        # listening is unchanged: the level fills it, the off colour waits
        window._listening = True                 # what _render_status sets
        window._render_level()
        assert window.level_bar.cget("progress_color") == ui_theme.OK
        controller.level = 0.5
        window._render_level()
        assert window.level_bar.get() > 0
        assert window.level_bar.cget("progress_color") == ui_theme.OK
    finally:
        app_helpers.close_controller(controller)


# ---- F10: the Settings help follows the listening state -----------------

def test_v36_state_f10_mic_help_says_to_turn_listening_on(
        tmp_path, model, windows):
    """Paused: the meter cannot move, so the help says how to enable it."""
    window_module = app_helpers.tray_module("window")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)
        texts = find_label_texts(window.settings_tab)
        assert "Turn on Listening to test the microphone." in texts
        assert window_module.SETTINGS_HELP not in texts

        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window_module.SETTINGS_HELP
                       in find_label_texts(window.settings_tab))
        assert "Turn on Listening to test the microphone." not in (
            find_label_texts(window.settings_tab))
    finally:
        app_helpers.close_controller(controller)


# ---- F35: saving an edited command flashes its card ---------------------

def test_v36_state_f35_saved_edit_flashes_the_card_border(
        tmp_path, model, windows):
    """After Save of an EDIT, that card shows ACCENT for ~1.5 s, then returns."""
    ui_theme = app_helpers.tray_module("ui_theme")
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)
        editor_helpers.open_commands(window)
        window.drain()
        assert len(window.editor_rows) == 2

        editor_helpers.edit_command(window, 0, "discord clip this", "alt+c",
                                    0.9, "3")
        editor_helpers.save_form(window, controller)
        assert window.apply_message == ""

        row = row_for(window, 0)
        assert row["command"].phrase == "discord clip this"
        assert row["card"].cget("border_width") == 1
        assert row["card"].cget("border_color") == ui_theme.ACCENT

        def settled():
            window.root.update()                 # the after(1500) restore job
            card = row_for(window, 0)["card"]
            return (card.cget("border_width") == 0
                    and card.cget("border_color") == ui_theme.BORDER)

        assert app_helpers.wait_until(settled, timeout=4.0)
    finally:
        app_helpers.close_controller(controller)


# ---- F36: the paused subtitle keeps the count and the mic ---------------

def test_v36_state_f36_paused_subtitle_names_count_and_microphone(
        tmp_path, model, windows):
    """Paused shows "Paused · <n> commands · <mic>", like the listening copy."""
    path = settings_file(tmp_path)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        first_paint(window)

        assert window.header_subtitle.cget("text") == (
            "Paused \u00b7 2 commands \u00b7 " + MIC_NAME)
    finally:
        app_helpers.close_controller(controller)
