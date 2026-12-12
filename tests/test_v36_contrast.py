"""v3.6 refine text contrast (v3-32, I66): every text and button label meets
WCAG AA in both themes, and the selected tab/segment reads by its TEXT.

Impeccable F6, F7, F19, F20 and F37 of the 2026-12-12 critique:

F6   FAINT text failed AA in BOTH themes (measured 3.18:1 light / 3.41:1 dark
     on SURFACE) and is a text colour in 18 places;
F7   the light theme's OK/WARN/BAD/ACCENT FILLS used as TEXT read 2.15 / 1.89 /
     3.28 / 2.75:1 on SURFACE;
F20  a primary button's white label on ACCENT is only 2.75:1;
F19  the tab rail's selected tab showed its state only through a 1.22:1
     (light) / 1.27:1 (dark) fill, in the same MUTED text as the others;
F37  the Appearance segmented selector had the same problem.

The ratios are COMPUTED here with the WCAG 2.x relative-luminance formula
(https://www.w3.org/TR/WCAG21/#dfn-relative-luminance), never hard-coded, so a
token edit that lowers a ratio fails the pin instead of silently shipping.

Level A for the token arithmetic (a direct call, no Tk) and level B for the
F19/F37/label tests: the REAL StatusWindow on the session root (L68) with the
REAL AppController, an injected Vosk model and the injected seams of
tests/app_helpers.py (no microphone, key or network). Every assertion reads a
PRE-EXISTING observable -- a token, a `text_color`, a drawn label's colour --
so each test fails as an assertion on the pre-fix tree (L18).
"""

import json

import customtkinter as ctk
import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
COMMANDS_TAB_INDEX = 1
AA_TEXT = 4.5
WHITE = "#ffffff"

# Every token that is painted as TEXT. The first three pre-date this item (the
# regression test must fail on the MEASUREMENT, not on a missing name); the
# four *_TEXT tokens are new and guarded (a pre-fix tree has none).
BASE_TEXT_TOKENS = ("TEXT", "MUTED", "FAINT")
SEMANTIC_TEXT_TOKENS = ("OK_TEXT", "WARN_TEXT", "BAD_TEXT", "ACCENT_TEXT")

COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
           "action_value": "", "action_args": "", "enabled": True,
           "aliases": [], "refire_on_silence": False, "silence_delay_sec": 2.0}
UNKNOWN_COMMAND = {"phrase": "zzqx clip that", "hotkey": "alt+c",
                   "min_confidence": 0.9, "cooldown_sec": 3}


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


# ---- the WCAG 2.x arithmetic --------------------------------------------

def luminance(colour):
    """The WCAG 2.x relative luminance of one "#rrggbb" colour."""
    channels = [int(colour.lstrip("#")[index:index + 2], 16) / 255
                for index in (0, 2, 4)]
    linear = [channel / 12.92 if channel <= 0.03928
              else ((channel + 0.055) / 1.055) ** 2.4
              for channel in channels]
    return (0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2])


def contrast(foreground, background):
    """The contrast ratio of two "#rrggbb" colours (1:1 .. 21:1)."""
    high, low = sorted((luminance(foreground), luminance(background)),
                       reverse=True)
    return (high + 0.05) / (low + 0.05)


def token(ui_theme, name):
    """One token from ui_theme, or a plain assertion when it is not built yet.

    `getattr` + `pytest.fail` keeps the pre-fix run an ASSERTION failure: a
    module-level `ui_theme.OK_TEXT` would be an AttributeError, which the
    runner reads as a load error, not as a failing test (L18).
    """
    value = getattr(ui_theme, name, None)
    if value is None:
        pytest.fail(f"the ui_theme {name} colour is not built yet",
                    pytrace=False)
    return value


def assert_aa(colour, surface, label):
    """Pin one text colour on one surface at WCAG AA's 4.5:1."""
    ratio = contrast(colour, surface)
    assert ratio >= AA_TEXT, (
        f"{label}: {colour} on {surface} = {ratio:.2f}:1, below AA {AA_TEXT}:1")
    return ratio


def drawn_segment(segmented, value):
    """(drawn text colour, font weight) of ONE segment of a CTkSegmentedButton.

    customtkinter 6.0.0 keeps a CTkButton per value in `_buttons_dict`
    (ctk_segmented_button.py:70) and the DRAWN text is that CTkButton's
    `tkinter.Label` (`_text_label`, ctk_button.py:74,225,242). Both are private:
    a customtkinter upgrade that renames them fails this test loudly instead of
    losing the cue silently.
    """
    buttons = getattr(segmented, "_buttons_dict", None)
    if not isinstance(buttons, dict) or value not in buttons:
        pytest.fail("customtkinter's segmented buttons moved "
                    "(ctk_segmented_button.py:70)", pytrace=False)
    button = buttons[value]
    label = getattr(button, "_text_label", None)
    if label is None:
        pytest.fail("customtkinter's button text label moved "
                    "(ctk_button.py:74)", pytrace=False)
    return label.cget("fg"), button.cget("font").cget("weight")


def settings_file(tmp_path, commands, name="settings.json"):
    path = tmp_path / name
    path.write_text(json.dumps({"commands": list(commands)}), encoding="utf-8")
    return path


def mode_index():
    return 0 if ctk.get_appearance_mode() == "Light" else 1


def themes():
    """The (index, name) pair of each theme a colour tuple holds."""
    return ((0, "light"), (1, "dark"))


# ---- F6, F7, F20: the token arithmetic ----------------------------------

def test_v36_contrast_REG_every_text_token_meets_aa():
    """REGRESSION: V36_CONTRAST_REG -- the ratio, measured, not declared.

    Pre-fix FAINT is #8a919c on SURFACE #ffffff = 3.18:1 (dark 3.41:1) and the
    light OK/WARN/BAD/ACCENT texts are 2.15 / 1.89 / 3.28 / 2.75:1: the first
    assertion below fails on the measurement, before any new token is read.
    After the fix every text token clears 4.5:1 on all three surfaces it is
    painted on, in both themes, and a primary button's white label clears it
    on PRIMARY and PRIMARY_HOVER.
    """
    ui_theme = app_helpers.tray_module("ui_theme")

    for name in BASE_TEXT_TOKENS:
        colour = token(ui_theme, name)
        for index, theme in themes():
            for surface_name in ("WIN", "SURFACE", "SURFACE_2"):
                surface = token(ui_theme, surface_name)
                assert_aa(colour[index], surface[index],
                          f"{name} on {surface_name} ({theme})")

    for name in SEMANTIC_TEXT_TOKENS:
        colour = token(ui_theme, name)
        for index, theme in themes():
            for surface_name in ("WIN", "SURFACE", "SURFACE_2"):
                surface = token(ui_theme, surface_name)
                assert_aa(colour[index], surface[index],
                          f"{name} on {surface_name} ({theme})")

    for name in ("PRIMARY", "PRIMARY_HOVER"):
        fill = token(ui_theme, name)
        for index, theme in themes():
            assert_aa(WHITE, fill[index],
                      f"a primary button's white text on {name} ({theme})")


def test_v36_contrast_f20_the_primary_buttons_use_primary(tmp_path, model,
                                                          windows):
    """Add command, form Save, Update and Start listening: PRIMARY, not ACCENT."""
    ui_theme = app_helpers.tray_module("ui_theme")
    primary = token(ui_theme, "PRIMARY")
    hover = token(ui_theme, "PRIMARY_HOVER")
    path = settings_file(tmp_path, [COMMAND])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        window.drain()
        editor_helpers.open_commands(window)
        editor_helpers.add_command(window, PHRASE, "alt+c")
        editor_helpers.require_form(window)

        for name, button in (
                ("Add command", window.add_button),
                ("form Save", window.form_save_button),
                ("Update", window.install_update_button),
                ("Start listening", window.last_start_button)):
            assert button.cget("fg_color") == primary, name
            assert button.cget("hover_color") == hover, name
            assert button.cget("text_color") == WHITE, name
    finally:
        app_helpers.close_controller(controller)


# ---- F6, F7: the labels really are painted with the text tokens ---------

def test_v36_contrast_f6_f7_labels_use_the_text_tokens(tmp_path, model, windows):
    """FAINT and the semantic text tokens are what the real labels report."""
    ui_theme = app_helpers.tray_module("ui_theme")
    faint = token(ui_theme, "FAINT")
    ok_text = token(ui_theme, "OK_TEXT")
    warn_text = token(ui_theme, "WARN_TEXT")
    bad_text = token(ui_theme, "BAD_TEXT")
    accent_text = token(ui_theme, "ACCENT_TEXT")
    path = settings_file(tmp_path, [UNKNOWN_COMMAND])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        window.drain()
        # Activity: the confidence figure (ok) and its two captions (faint)
        assert window.last_pct_label.cget("text_color") == ok_text
        assert window.last_conf_caption.cget("text_color") == faint
        assert window.commands_count_label.cget("text_color") == faint
        # Settings > About: the open-folder link is ACCENT text
        assert window.open_settings_button.cget("text_color") == accent_text

        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        # a phrase the model cannot hear: the skip line is WARN text
        assert window.editor_rows[0]["warn"].cget("text_color") == warn_text

        editor_helpers.add_command(window, PHRASE, "alt+c")
        editor_helpers.require_form(window)
        window.apps_var.set("C:\\Wow.exe")        # not a plain executable name
        assert window.apps_problem_label.cget("text_color") == bad_text
        window.apps_var.set("Wow.exe")             # fixed: the help line returns
        assert window.apps_problem_label.cget("text_color") == faint
    finally:
        app_helpers.close_controller(controller)


def test_v36_contrast_f7_recent_chip_text_uses_the_text_tokens(shared_root):
    """A Recent row's chip label reads OK/WARN/BAD_TEXT over its own tint."""
    ui_theme = app_helpers.tray_module("ui_theme")
    widgets = app_helpers.tray_module("widgets")
    for mode in ("Light", "Dark"):
        ctk.set_appearance_mode(mode)
        index = mode_index()
        for name, token_name in (("ok", "OK_TEXT"), ("warn", "WARN_TEXT"),
                                 ("bad", "BAD_TEXT")):
            chip = widgets.chip(shared_root, "Pressed Alt+C", name)
            try:
                colour = token(ui_theme, token_name)
                assert chip.cget("text_color") == colour
                assert_aa(colour[index], ui_theme.CHIP_BG[name][index],
                          f"{token_name} on CHIP_BG[{name}] ({mode})")
            finally:
                chip.destroy()
    ctk.set_appearance_mode("dark")


# ---- F19: the selected tab reads by its text ----------------------------

def test_v36_contrast_f19_the_selected_tab_reads_by_its_text(tmp_path, model,
                                                             windows):
    """The selected tab is TEXT + bold in every path that changes the selection.

    Pre-fix every segment draws MUTED (#5d6573 / #9ba2ae): the selection shows
    only through the 1.22:1 (light) / 1.27:1 (dark) fill, which fails AA's 3:1
    non-text minimum, so the current tab is not knowable from the text.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window_module = app_helpers.tray_module("window")
    text = token(ui_theme, "TEXT")
    muted = token(ui_theme, "MUTED")
    path = settings_file(tmp_path, [COMMAND])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)

    def check(selected, why):
        index = mode_index()
        for value in window.tabs.cget("values"):
            colour, weight = drawn_segment(window.tabs, value)
            if value == selected:
                assert colour == text[index], f"{why}: {value} draws {colour}"
                assert weight == "bold", f"{why}: {value} is not bold"
                # and the selected label clears AA on its own selected fill
                assert_aa(colour, ui_theme.SURFACE_3[index],
                          f"the selected tab's text ({why})")
            else:
                assert colour == muted[index], f"{why}: {value} draws {colour}"
                assert weight == "normal", f"{why}: {value} is bold"

    try:
        window.drain()
        check(window_module.ACTIVITY_TAB, "the first paint")

        editor_helpers.open_commands(window)      # a click: set() + the command
        window.drain()
        selected = window.tabs.cget("values")[COMMANDS_TAB_INDEX]
        assert selected.startswith("Commands ("), selected
        check(selected, "after a selection change")

        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            check(selected, f"after apply_theme({mode})")

        # the stale-label rebuild of "Commands (n)" destroys and re-creates
        # every segment: the CURRENT tab must be re-painted, not left MUTED
        window._sync_commands_tab(4)
        rebuilt = window.tabs.cget("values")[COMMANDS_TAB_INDEX]
        assert rebuilt == "Commands (4)", rebuilt
        check(rebuilt, "after the values rebuild")
    finally:
        ctk.set_appearance_mode("dark")
        app_helpers.close_controller(controller)


# ---- F37: the selected Appearance segment reads by its text -------------

def test_v36_contrast_f37_the_selected_appearance_segment_reads_by_its_text(
        tmp_path, model, windows):
    """The Appearance selector's selected segment is TEXT + bold in both themes."""
    ui_theme = app_helpers.tray_module("ui_theme")
    window_module = app_helpers.tray_module("window")
    text = token(ui_theme, "TEXT")
    muted = token(ui_theme, "MUTED")
    path = settings_file(tmp_path, [COMMAND])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)

    def check(why):
        index = mode_index()
        selected = window.theme_selector.get()
        for value in window.theme_selector.cget("values"):
            colour, weight = drawn_segment(window.theme_selector, value)
            if value == selected:
                assert colour == text[index], f"{why}: {value} draws {colour}"
                assert weight == "bold", f"{why}: {value} is not bold"
            else:
                assert colour == muted[index], f"{why}: {value} draws {colour}"
                assert weight == "normal", f"{why}: {value} is bold"
        return selected

    try:
        window.drain()
        assert check("the first paint") == window_module.THEME_LABELS[
            window.current_theme]

        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            assert check(f"after apply_theme({mode})") == (
                window_module.THEME_LABELS[mode])
    finally:
        ctk.set_appearance_mode("dark")
        app_helpers.close_controller(controller)
