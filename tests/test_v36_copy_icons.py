"""v3.5 refine: plain consistent copy, drawn icons, a card-local test error and
a help link (v3-35, Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34).

F18 the card actions mixed a symbol glyph and a colour emoji with a text
    "Test"; F24 the card meta said "90% min" / "Auto-refire: 3s silence";
F25 message constants started in lower case; F26 a failed Test painted its raw
    exception on the tab notice, far from the card; F27 nothing said how the
    app works; F28 the master switch had no label; F29 the sound subtitle named
    the wrong cue; F34 the refresh control was an icon-only glyph.
F22 a low-confidence Recent row showed only its own "%" and was inert.

Level B: the REAL StatusWindow on the ONE session root (tests/conftest.py
`shared_root`, v3-18: no new Tcl interpreter) and a REAL AppController, with
the injected `open_url` seam so no browser is opened and the injected action
runner so no real action is fired. Tk is never mapped (L27).

Everything this item ADDS is reached through `getattr` / `require(...)` here
and `app_helpers.tray_module("ui_icons")`, which turns a missing module or
attribute into a PLAIN assertion failure, so the pre-fix tree fails as an
assertion, never as a load error (L18).
"""

import inspect
import time

import pytest

import app_helpers
import editor_helpers
import ui_theme

PHRASE = "discord clip that"
OTHER_PHRASE = "the weather is nice today"
ONE_COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
               "cooldown_sec": 3, "apps": ["Wow.exe"],
               "action_type": "hotkey", "action_value": "", "action_args": "",
               "enabled": True, "aliases": [], "refire_on_silence": True,
               "silence_delay_sec": 3.0}
SECOND_COMMAND = {"phrase": OTHER_PHRASE, "hotkey": "ctrl+f1",
                  "min_confidence": 0.9, "cooldown_sec": 3}
COMMANDS_LEAD = ("Only these phrases are recognised. Any other speech, in any "
                 "language, is ignored.")
# Every glyph window.py used as an icon before this item (the measured fallback
# set: absent from segoeui.ttf, present in the colour emoji font seguiemj.ttf).
GLYPH_ICONS = "\u270e\U0001f5d1\u21bb\u25b8\u25be\u2713\u2715"
MESSAGE_CONSTANTS = (
    "CHECKING_MODEL", "MODEL_FAILED", "VOCABULARY_WARNING",
    "THEME_NOT_SAVED", "THEME_BROKEN_SETTINGS", "THEME_SAVE_RUNNING",
    "THEME_NOT_LOADED",
    "SOUND_NOT_SAVED", "SOUND_BROKEN_SETTINGS", "SOUND_SAVE_RUNNING",
    "SOUND_NOT_LOADED",
    "PAUSE_NOT_SAVED", "PAUSE_BROKEN_SETTINGS", "PAUSE_SAVE_RUNNING",
    "PAUSE_NOT_LOADED", "PAUSE_NOT_ACTIVE",
    "SETTINGS_EXPORTED", "SETTINGS_IMPORTED", "SETTINGS_EXPORT_FAILED",
    "SETTINGS_IMPORT_FAILED",
    "MIC_REFRESHED", "MIC_UNREADABLE", "COOLDOWN_EXTRA",
    "SOUND_SUBTITLE", "COMMANDS_LEAD")


@pytest.fixture(scope="session")
def copy_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(copy_root):
    with app_helpers.windows_on(copy_root) as build:
        yield build


def require(window, name):
    """A window attribute this item adds, or a plain assertion (L18)."""
    value = getattr(window, name, None)
    if value is None:
        pytest.fail(f"the window's {name} is not built yet", pytrace=False)
    return value


def settings_file(tmp_path, commands=None):
    return app_helpers.write_settings(
        tmp_path / "settings.json", commands or [ONE_COMMAND, SECOND_COMMAND])


def run_action(window, index=0):
    """Click a card's Run action and let its countdown finish (v3-37, F8).

    The old Test is "Run action" now: it counts down 3 s before sending. The
    step is an instance attribute so a test never sleeps, and the shared root
    is pumped because that is what runs an `after` job.
    """
    window.run_action_step_ms = 1
    window.editor_rows[index]["test_button"].invoke()

    def finished():
        window.root.update()
        return window._run_countdown is None

    assert app_helpers.wait_until(finished, timeout=5.0), \
        "the Run action countdown never finished"
    return window


def test_V335_REG_copy_icons_help_and_local_test_error(tmp_path, model, windows):
    """REGRESSION: V335_REG - drawn icons with labels, plain copy, help, F26."""
    window_module = app_helpers.tray_module("window")
    opened = []
    controller = app_helpers.make_controller(settings_file(tmp_path), model)
    window = windows(controller, open_url=opened.append)
    try:
        # ---- F18/F34: no glyph is used as an icon anywhere in the window
        source = inspect.getsource(window_module)
        assert [glyph for glyph in GLYPH_ICONS if glyph in source] == []

        # ---- F28: the master switch carries its visible label
        label = require(window, "listening_label")
        assert label.cget("text") == "Listening"
        assert int(label.grid_info()["row"]) == 0
        assert int(label.grid_info()["column"]) == 2
        assert int(window.listening_switch.grid_info()["column"]) == 3

        # ---- F27: the Commands tab leads with the recognition rule
        lead = require(window, "commands_lead_label")
        assert lead.cget("text") == COMMANDS_LEAD
        assert lead.cget("text_color") == ui_theme.MUTED

        # ---- F18/F24: the card's actions and its plain meta line
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        first, second = window.editor_rows[:2]
        assert first["edit"].cget("text") == "Edit"
        assert first["delete"].cget("text") == "Delete"
        assert first["test_button"].cget("text") == "Run action"
        assert first["voice_test_button"].cget("text") == "Test voice"
        assert first["voice_test_button"].cget("text_color") == ui_theme.ACCENT_TEXT
        for name in ("edit", "delete", "test_button", "voice_test_button"):
            assert first[name].cget("image") is not None, name
        assert first["confidence"].cget("text") == "fires at 90%+"
        assert first["cooldown"].cget("text") == "3 s cooldown"
        assert first["apps"].cget("text") == "Only in Wow.exe"
        assert first["refire"].cget("text") == "Repeats after 3 s silence"
        # F26: every card has its own error line, empty until a Test fails
        error = first.get("test_error")
        assert error is not None, "the card has no local Test error line"
        assert error.cget("text") == ""
        assert error.winfo_manager() == ""
        # the Delete hover is the BAD TEXT token, on the label and the icon
        hover = require(window, "_delete_hover")
        hover(first["delete"], True)
        assert first["delete"].cget("text_color") == ui_theme.BAD_TEXT
        hover(first["delete"], False)
        assert first["delete"].cget("text_color") == ui_theme.MUTED

        # ---- F34: the mic refresh is a drawn icon with a tooltip
        refresh = window.mic_refresh_button
        assert refresh.cget("image") is not None
        assert refresh.cget("text") == ""
        tooltip = require(window, "mic_refresh_tooltip")
        assert tooltip.text == "Refresh the microphone list"

        # ---- F29 + F27: the Settings copy and the About Help row
        assert window_module.SOUND_SUBTITLE == \
            "A short chime when a command fires"
        about_help = require(window, "about_help_label")
        assert about_help.cget("text") == "How it works and FAQ"
        help_button = require(window, "help_button")
        assert help_button.cget("text") == "Open on GitHub"
        help_button.invoke()
        assert opened == ["https://github.com/LRGEX/Voice-Commands#readme"]

        # ---- F25: every user-facing message constant is sentence case
        lower = [name for name in MESSAGE_CONSTANTS
                 if not getattr(window_module, name)[:1].isupper()]
        assert lower == []

        # ---- F22: a low-confidence row names the threshold and opens the fix
        moment = time.time()
        with controller._run_lock:
            controller.history.extend([
                {"time": moment, "phrase": "a phrase that was deleted",
                 "hotkey": "alt+c", "confidence": 0.5,
                 "outcome": "ignored: low-confidence"},
                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
                 "confidence": 0.84, "outcome": "ignored: low-confidence"},
            ])
        window.drain()
        newest, deleted = window.recent_rows[0], window.recent_rows[1]
        assert newest["chip"].canvas.itemcget("chip_text", "text") == \
            "84% \u00b7 needs 90%"
        assert newest["frame"].bind("<Button-1>") != ""
        assert str(newest["frame"].cget("cursor")) == "hand2"
        # a row whose command is gone keeps today's chip and no link
        assert deleted["chip"].canvas.itemcget("chip_text", "text") == \
            "Low confidence"
        assert deleted["frame"].bind("<Button-1>") == ""
        assert str(deleted["frame"].cget("cursor")) == ""
        # clicking the row opens THAT command's editor on the Commands tab
        require(window, "_recent_row_clicked")(newest)
        assert window.current_tab == "Commands"
        assert window.form_open is True
        assert window.editing_index == 0
    finally:
        app_helpers.close_controller(controller)


def test_the_tooltip_is_a_drawn_popup_that_never_takes_the_focus(
        tmp_path, model, windows):
    """F34: 500 ms hover, a borderless Toplevel, theme colours, no focus grab."""
    widgets = app_helpers.tray_module("widgets")
    tooltip_class = getattr(widgets, "Tooltip", None)
    assert tooltip_class is not None, "the tooltip is not built yet"
    controller = app_helpers.make_controller(settings_file(tmp_path), model)
    window = windows(controller)
    try:
        assert tooltip_class.DELAY_MS == 500
        tooltip = tooltip_class(window.mic_refresh_button,
                                "Refresh the microphone list")
        assert tooltip.text == "Refresh the microphone list"
        assert tooltip.delay == 500
        before = window.root.focus_get()
        tooltip.show()
        toplevel = tooltip._window
        assert toplevel is not None and toplevel.winfo_exists()
        assert toplevel.overrideredirect() == 1
        assert window.root.focus_get() is before
        tooltip.hide()
        assert tooltip._window is None
        assert not toplevel.winfo_exists()
        # a second hide is a no-op (the leave/destroy paths both call it)
        tooltip.hide()
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_test_shows_under_its_own_card_only(tmp_path, model, windows):
    """F26: a plain sentence under THAT card; the raw cause goes to error_log."""
    controller_module = app_helpers.tray_module("controller")
    error_log = app_helpers.tray_module("error_log")
    log_path = tmp_path / "error.log"
    error_log.install(path=log_path)
    failures = []

    def failing_runner(command):
        failures.append(command.phrase)
        raise RuntimeError("the media key was refused")

    controller = controller_module.AppController(
        settings_path=settings_file(tmp_path), action_runner=failing_runner)
    controller.use_model(model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        first, second = window.editor_rows[:2]
        run_action(window)

        def painted():
            window.drain()
            label = window.editor_rows[0].get("test_error")
            return label is not None and label.cget("text") != ""

        assert app_helpers.wait_until(painted, timeout=5.0), (
            window.editor_notice_label.cget("text"))
        shown = window.editor_rows[0]["test_error"].cget("text")
        assert shown == controller_module.ACTION_TEST_FAILED
        assert "the media key was refused" not in shown
        assert window.editor_rows[0]["test_error"].winfo_manager() == "grid"
        assert second["test_error"].cget("text") == ""
        assert second["test_error"].winfo_manager() == ""
        # the tab notice below all the cards no longer carries it
        assert window.editor_notice_label.cget("text") == ""
        assert "the media key was refused" in log_path.read_text(
            encoding="utf-8")
        assert failures == [PHRASE]
        # the next Test clears it again
        run_action(window)
        assert window.editor_rows[0]["test_error"].cget("text") == ""
        assert window.editor_rows[0]["test_error"].winfo_manager() == ""
    finally:
        error_log.reset(None)
        app_helpers.close_controller(controller)


