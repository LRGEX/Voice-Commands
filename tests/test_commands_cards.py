"""The Commands tab's cards, inline delete, editor card, slider and stepper.

Real CustomTkinter on the pytest main thread (one withdrawn root per module),
real settings files under tmp_path, the session's real Vosk model and a real
Listener on the Windows-TTS WAV fixtures with an injected sender. No window is
ever shown (L27) and no real key or microphone is touched.

The v2-03 card entries are reached through `editor_helpers.require_cards`,
which fails the pre-fix tree as a plain assertion, never a load error (L18).
"""

import json

import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                "action_type": "hotkey", "action_value": "", "action_args": "",
                "enabled": True, "aliases": [],
                "refire_on_silence": False, "silence_delay_sec": 2.0}]
TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                               "hotkey": "ctrl+f1",
                               "min_confidence": 0.9, "cooldown_sec": 3,
                               "apps": []}]
HISTORY_WAIT = 20.0
GAP_BLOCKS = 10


def write_settings(path, commands, **extra):
    data = {"commands": commands}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


def stream_forever(*names):
    """The named WAV fixtures, then silence: one fresh iterator per listener run."""
    def pieces():
        for name in names:
            yield from app_helpers.wav_chunks(name)
            for _ in range(GAP_BLOCKS):
                yield bytes(app_helpers.BLOCK)
        yield from app_helpers.never_ending_audio()

    return pieces()


def wait_for_history(controller, count, timeout=HISTORY_WAIT):
    return app_helpers.wait_until(
        lambda: len(controller.snapshot()["history"]) >= count, timeout=timeout)


def wait_for_status(controller, status, timeout=HISTORY_WAIT):
    return app_helpers.wait_until(
        lambda: controller.status_text.startswith(status), timeout=timeout)


@pytest.fixture(scope="session")
def cards_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(cards_root):
    with app_helpers.windows_on(cards_root) as build:
        yield build


def widgets_module():
    return app_helpers.tray_module("widgets")


# ---- the cards -----------------------------------------------------------

def test_the_cards_show_the_phrase_keycaps_and_meta(tmp_path, model, windows):
    """Two commands: a quoted phrase, keycaps, "fires at 90%+" and "3 s cooldown"."""
    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert len(window.editor_rows) == 2

        first, second = window.editor_rows
        assert first["phrase"].cget("text") == "\u201cdiscord clip that\u201d"
        assert widgets_module().keycap_texts(first["keys"]) == ["Alt", "C"]
        assert first["confidence"].cget("text") == "fires at 90%+"
        assert first["cooldown"].cget("text") == "3 s cooldown"
        assert widgets_module().keycap_texts(second["keys"]) == ["Ctrl", "F1"]
        assert first["warn"] is None
        assert first["card"].cget("border_width") == 0
        assert first["edit"].cget("state") == "normal"
        assert first["delete"].cget("state") == "normal"
        assert window.delete_reason_label.cget("text") == ""
    finally:
        app_helpers.close_controller(controller)


def test_an_unknown_word_gets_the_warn_outline_and_the_skip_line(tmp_path, model,
                                                                 windows):
    """A phrase the model cannot hear: warn outline + "Skipped: ..." line."""
    window_module = app_helpers.tray_module("window")
    tokens = app_helpers.tray_module("ui_theme")
    path = write_settings(tmp_path / "warn.json",
                          [{"phrase": "zzqx clip that", "hotkey": "alt+c",
                            "min_confidence": 0.9, "cooldown_sec": 3}])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        card = window.editor_rows[0]
        assert card["card"].cget("border_width") == 1
        assert card["card"].cget("border_color") == tokens.CMD_WARN_OUTLINE
        assert card["warn"].cget("text") == \
            "Skipped: the model does not know \u201czzqx\u201d"
        assert card["warn"].cget("text_color") == tokens.WARN_TEXT
        # the SAME phrase in the activity banner rule, one wording
        assert window_module.SKIPPED_PREFIX in card["warn"].cget("text")
    finally:
        app_helpers.close_controller(controller)


def test_the_last_command_can_be_deleted_and_no_reason_is_shown(tmp_path,
                                                                 model,
                                                                 windows):
    """v3-38 (I67): one command left, Delete stays enabled and asks inline."""
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert window.editor_rows[0]["delete"].cget("state") == "normal"
        assert window.delete_reason_label.cget("text") == ""

        window.delete_command_clicked(0)          # allowed: it is the last one
        assert window.pending_delete == 0
        assert written(path)["commands"] == ONE_COMMAND   # nothing saved yet
        window.cancel_delete_clicked()
        assert window.pending_delete is None
    finally:
        app_helpers.close_controller(controller)


def test_delete_asks_inline_keep_restores_and_delete_removes(tmp_path, model,
                                                            windows):
    """Delete -> "Delete?" in that card; Keep changes nothing; Delete applies."""
    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
    sender = app_helpers.Sender()
    controller = app_helpers.make_controller(
        path, model, sender=sender,
        chunks=lambda: stream_forever("other.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening (2 commands)")
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        window.delete_command_clicked(1)
        assert window.pending_delete == 1
        assert window.editor_rows[1]["confirm"].cget("text") == "Delete?"
        assert window.editor_rows[1]["confirm_delete"] is not None
        assert window.editor_rows[1]["confirm_keep"] is not None
        assert window.editor_rows[0]["confirm"] is None

        window.cancel_delete_clicked()            # Keep
        assert window.pending_delete is None
        assert window.editor_rows[1]["confirm"] is None
        assert window.editor_rows[1]["edit"].cget("state") == "normal"
        assert [entry["phrase"] for entry in written(path)["commands"]] == [
            PHRASE, "the weather is nice today"]

        window.delete_command_clicked(1)
        window.confirm_delete_clicked()
        assert window.apply_running is True
        editor_helpers.wait_for_apply(window, controller)

        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
        assert len(window.editor_rows) == 1
        # v3-38 (I67): the last command stays deletable.
        assert window.editor_rows[0]["delete"].cget("state") == "normal"
        assert window.delete_reason_label.cget("text") == ""
        # ONE listener thread all along (L18): the apply restarted, not doubled
        assert len(app_helpers.listener_threads()) == 1
        assert controller.command_count == 1
    finally:
        app_helpers.close_controller(controller)


def test_add_opens_the_editor_card_at_the_top_and_add_is_disabled(tmp_path, model,
                                                                  windows):
    """Add -> the card is the list's first child; Save adds it and it fires."""
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    sender = app_helpers.Sender()
    controller = app_helpers.make_controller(
        path, model, sender=sender,
        chunks=lambda: stream_forever("phrase_b.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening (1 command)")
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        window.add_command_clicked()
        assert window.form_frame is not None
        assert window.editor_list.winfo_children()[0] is window.form_frame
        assert window.add_button.cget("state") == "disabled"
        assert window.form_title.cget("text") == "New command"

        editor_helpers.fill_form(window, ADDED_PHRASE, "ctrl+f2", 0.9, "3")
        assert editor_helpers.save_form(window, controller) == ""

        assert [entry["phrase"] for entry in written(path)["commands"]] == [
            PHRASE, ADDED_PHRASE]
        assert window.form_open is False
        assert window.add_button.cget("state") == "normal"
        # the restarted listener knows the new phrase: its WAV fires its hotkey
        assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
                                      timeout=HISTORY_WAIT), sender.calls
    finally:
        app_helpers.close_controller(controller)


def test_edit_takes_the_cards_place_and_keeps_the_order(tmp_path, model, windows):
    """Edit -> the editor card replaces that command's card, in place."""
    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        window.edit_command_clicked(1)
        children = window.editor_list.winfo_children()
        # the unedited command keeps its place and its card
        assert children[0] is window.editor_rows[0]["card"]
        assert children[1] is window.form_frame
        assert window.form_title.cget("text") == "Edit command"
        assert window.phrase_var.get() == "the weather is nice today"
        assert window.hotkey_var.get() == "ctrl+f1"

        window.form_cancel_clicked()
        assert [row["command"].phrase for row in window.editor_rows] == [
            PHRASE, "the weather is nice today"]
    finally:
        app_helpers.close_controller(controller)


def test_the_card_phrase_is_truncated_only_past_the_cards_width(tmp_path, model,
                                                                windows):
    """The design's .cmd .phrase ellipsizes on OVERFLOW, not at 24 characters.

    Tk has no text-overflow, so the card uses its own, wider limit; the Recent
    tab's 24-character rule must not cut a 25-character command phrase.
    """
    window_module = app_helpers.tray_module("window")
    limit = window_module.CARD_PHRASE_MAX
    assert limit > len("the weather is nice today"), limit
    long_phrase = ("the weather is nice today so clip that moment for me "
                   "please right now")
    assert len(long_phrase) > limit, len(long_phrase)
    path = write_settings(tmp_path / "phrases.json", TWO_COMMANDS + [
        {"phrase": long_phrase, "hotkey": "ctrl+f2",
         "min_confidence": 0.9, "cooldown_sec": 3}])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert window.editor_rows[1]["phrase"].cget("text") == \
            "\u201cthe weather is nice today\u201d"
        shown = window.editor_rows[2]["phrase"].cget("text")
        assert shown == "\u201c" + long_phrase[:limit - 1] + "\u2026\u201d"
    finally:
        app_helpers.close_controller(controller)


# ---- the slider and the stepper -----------------------------------------

def test_the_slider_and_stepper_hold_the_designs_bounds(tmp_path, model, windows):
    """Slider 50-100 % in 1 % steps; cooldown 0-60 s in 0.5 s steps."""
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        editor_helpers.require_form(window)

        assert window.confidence_slider.cget("from_") == 50
        assert window.confidence_slider.cget("to") == 100
        assert window.confidence_slider.cget("number_of_steps") == 50
        assert window.confidence_value_label.cget("text") == "90%"
        window.confidence_pct_var.set(76)          # what a drag writes
        assert window.confidence_var.get() == pytest.approx(0.76)
        assert window.confidence_value_label.cget("text") == "76%"
        window.confidence_var.set(0.42)            # below the design's floor
        assert window.confidence_var.get() == pytest.approx(0.5)
        assert window.confidence_value_label.cget("text") == "50%"

        assert window.cooldown_var.get() == "3"
        window.step_cooldown(window_module.COOLDOWN_STEP)
        assert window.cooldown_var.get() == "3.5"
        window.step_cooldown(-window_module.COOLDOWN_STEP)
        assert window.cooldown_var.get() == "3"
        for _ in range(200):                       # clamps at 60
            window.step_cooldown(window_module.COOLDOWN_STEP)
        assert float(window.cooldown_var.get()) == 60
        for _ in range(200):                       # clamps at 0
            window.step_cooldown(-window_module.COOLDOWN_STEP)
        assert float(window.cooldown_var.get()) == 0

        window.cooldown_var.set("abc")             # a typed non-number
        assert "must be a number" in window.cooldown_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.cooldown_var.set("61")              # the window's own cap
        assert window_module.COOLDOWN_EXTRA in \
            window.cooldown_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.cooldown_var.set("3")
        window.phrase_var.set("clip the kitchen")
        window.hotkey_var.set("alt+m")
        assert window.form_save_button.cget("state") == "normal"
    finally:
        app_helpers.close_controller(controller)


def test_a_stored_cooldown_above_the_cap_is_an_error_on_open(tmp_path, model,
                                                             windows):
    """Gate 1 note 2: a stored 90 s cooldown shows the field error at once.

    The window's 0-60 s cap is a window rule (settings.py keeps its 0-or-more
    rule), so a file the window cannot show must be reported up front -- not
    only after the field is touched -- and never rewritten silently.
    """
    window_module = app_helpers.tray_module("window")
    tokens = app_helpers.tray_module("ui_theme")
    commands = [dict(ONE_COMMAND[0], cooldown_sec=90)]
    path = write_settings(tmp_path / "hot.json", commands)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.edit_command_clicked(0)
        editor_helpers.require_form(window)

        assert window.cooldown_var.get() == "90"
        assert window.cooldown_problem_label.cget("text") == \
            window_module.COOLDOWN_EXTRA
        assert window.cooldown_problem_label.cget("text_color") == tokens.BAD_TEXT
        assert window.form_save_button.cget("state") == "disabled"
        assert written(path)["commands"][0]["cooldown_sec"] == 90

        window.cooldown_var.set("60")             # the user fixes it
        assert window.cooldown_problem_label.cget("text") == \
            window_module.COOLDOWN_HELP
        assert window.form_save_button.cget("state") == "normal"
        assert written(path)["commands"][0]["cooldown_sec"] == 90
    finally:
        app_helpers.close_controller(controller)


def test_a_stored_confidence_below_half_is_raised_with_a_warning(tmp_path, model,
                                                                windows):
    """A stored 42 % cannot sit on a 50-100 slider: say so, never silently."""
    path = write_settings(tmp_path / "low.json",
                          [{"phrase": PHRASE, "hotkey": "alt+c",
                            "min_confidence": 0.42, "cooldown_sec": 3}])
    sender = app_helpers.Sender()
    controller = app_helpers.make_controller(path, model, sender=sender,
                                             chunks=lambda: stream_forever(
                                                 "phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening")
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        window.edit_command_clicked(0)
        editor_helpers.require_form(window)
        assert window.confidence_var.get() == pytest.approx(0.5)
        assert window.confidence_notice_label.cget("text") == \
            "Stored 42% raised to 50% on save"
        assert window.confidence_notice_label.grid_info() != {}

        sender.calls.clear()                      # only the restarted run counts
        assert editor_helpers.save_form(window, controller) == ""
        assert written(path)["commands"][0]["min_confidence"] == \
            pytest.approx(0.5)
        assert app_helpers.wait_until(lambda: sender.calls == ["alt+c"],
                                      timeout=HISTORY_WAIT), sender.calls
    finally:
        app_helpers.close_controller(controller)
