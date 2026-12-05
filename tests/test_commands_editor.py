"""The Commands tab (v1-01a): add, edit and delete a voice command in the window.

Real CustomTkinter on the pytest main thread (one withdrawn root per session),
real settings files under tmp_path, the session's real Vosk model and a real
Listener on the Windows-TTS WAV fixtures with an injected sender. tests/
conftest.py forbids the real keyboard, microphone and APPDATA path.

The editor is reached through tests/editor_helpers.py: the fail-before run copies
this file (and the helper) onto the pre-fix tree, where `require_editor` fails the
test as a plain assertion, never as a load error (L18).

Everything below is driven the way the user drives it: a variable write is a
keystroke or a slider drag, Save is the button, and the apply runs on
window.APPLY_THREAD while `drain()` paints the result on the main thread (L22).
"""

import json

import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
                               "min_confidence": 0.9, "cooldown_sec": 3}]
HISTORY_WAIT = 20.0   # a 5 s fixture decodes faster than real time, then a restart
GAP_BLOCKS = 10       # 1 s of silence: the utterance boundary between two fixtures


def write_settings(path, commands, **extra):
    data = {"commands": commands}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


def stream_forever(*names):
    """The named WAV fixtures, then silence: one fresh iterator per listener run.

    A one-second silent block goes between two fixtures: without a pause the two
    utterances merge into one and neither phrase matches (measured).
    """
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
def editor_root():
    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
    return app_helpers.tk_root()


@pytest.fixture
def windows(editor_root):
    """Build real windows on the shared root and tear their rows down afterwards."""
    made = []

    def build(made_controller, **kwargs):
        window = app_helpers.make_window(made_controller, root=editor_root, **kwargs)
        made.append(window)
        return window

    yield build
    for window in made:
        app_helpers.discard_window(window, editor_root)


# ---- the regression: add a second command through the form ----------------

def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windows):
    """REGRESSION: EDITOR_REG - Save adds a row to settings.json and the run.

    A running listener first fires command A only (other.wav is "[unk]" under the
    one-phrase grammar). The form adds command B, Save writes the file and the
    controller restarts the listener with BOTH commands, so the same audio now
    fires B's hotkey and then A's.
    """
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    sender = app_helpers.Sender()
    controller = app_helpers.make_controller(
        path, model, sender=sender, chunks=lambda: stream_forever("other.wav",
                                                                 "phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_history(controller, 1)
        assert wait_for_status(controller, "listening")
        assert sender.calls == ["alt+c"], sender.calls
        sender.calls.clear()

        editor_helpers.open_commands(window)          # the tab: loads file + model
        assert len(window.editor_rows) == 1
        assert "alt+c" in editor_helpers.row_texts(window)[0]

        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        assert window.form_save_button.cget("state") == "normal"
        assert editor_helpers.save_form(window, controller) == ""

        on_disk = written(path)
        assert [entry["phrase"] for entry in on_disk["commands"]] == [PHRASE,
                                                                     EDITOR_PHRASE]
        assert [entry["hotkey"] for entry in on_disk["commands"]] == ["alt+c",
                                                                     "ctrl+f1"]
        # the controller's own view (the Status tab's source) follows the file
        assert [row["phrase"] for row in controller.commands] == [PHRASE,
                                                                 EDITOR_PHRASE]
        # the listener restarted with both: B fires, then A (both from the fixtures)
        assert app_helpers.wait_until(
            lambda: sender.calls[:2] == ["ctrl+f1", "alt+c"], timeout=HISTORY_WAIT
        ), sender.calls
        window.drain()
        rows = [label.cget("text") for label in window.command_labels]
        assert len(rows) == 2, rows
        assert EDITOR_PHRASE in rows[1] and "ctrl+f1" in rows[1]
        assert window.form_open is False
    finally:
        controller.exit()


# ---- edit -----------------------------------------------------------------

def test_edit_changes_the_hotkey_that_a_phrase_fires(tmp_path, model, windows):
    """Editing A's hotkey and saving makes a WAV of A press the NEW hotkey."""
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    sender = app_helpers.Sender()
    controller = app_helpers.make_controller(
        path, model, sender=sender, chunks=lambda: stream_forever("phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_history(controller, 1)
        assert sender.calls == ["alt+c"], sender.calls

        editor_helpers.open_commands(window)
        window.edit_command_clicked(0)
        assert window.form_open
        assert window.phrase_var.get() == PHRASE      # the form shows the command
        assert window.hotkey_var.get() == "alt+c"
        editor_helpers.fill_form(window, PHRASE, "ctrl+f2", 0.9, "3")
        sender.calls.clear()

        assert editor_helpers.save_form(window, controller) == ""

        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"
        assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
                                      timeout=HISTORY_WAIT), sender.calls
    finally:
        controller.exit()


# ---- delete ---------------------------------------------------------------

def test_delete_removes_a_command_and_the_last_row_cannot_be_deleted(tmp_path, model,
                                                                     windows):
    """Delete asks in the tab, saves the shorter file, and the last row is locked."""
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
    controller = app_helpers.make_controller(path, model,
                                             chunks=lambda: stream_forever("other.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening (2 commands)")
        editor_helpers.open_commands(window)
        assert len(window.editor_rows) == 2
        assert [state for state in editor_helpers.states(window)] == [("normal", "normal"),
                                                                      ("normal", "normal")]

        editor_helpers.require_editor(window)
        window.delete_command_clicked(1)
        # the confirm lives in the tab: a label names the command, no OS dialog
        assert window.pending_delete == 1
        assert window.confirm_label.cget("text") == f"Delete {EDITOR_PHRASE!r}?"
        window.confirm_delete_clicked()
        assert window.apply_running is True
        editor_helpers.wait_for_apply(window, controller)

        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
        assert [row["phrase"] for row in controller.commands] == [PHRASE]
        assert controller.command_count == 1
        assert len(window.editor_rows) == 1
        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
        assert window.delete_reason_label.cget("text") == window_module.DELETE_LAST_REASON

        # Cancel leaves everything as it was; the click cannot delete the last row
        editor_helpers.edit_command(window, 0, PHRASE, "alt+c", 0.9, "3")
        window.form_cancel_clicked()
        window.delete_command_clicked(0)
        assert window.pending_delete is None
        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
    finally:
        controller.exit()


# ---- live validation ------------------------------------------------------

def test_each_bad_field_is_shown_under_it_and_disables_save(tmp_path, model, windows):
    """Every rule shows its own message under its field; fixing it enables Save."""
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        assert window.form_save_button.cget("state") == "normal"

        # phrase: a double space can never match Vosk's single-spaced text
        window.phrase_var.set("discord  clip that")
        assert "must use single spaces" in window.phrase_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.phrase_var.set(EDITOR_PHRASE)
        assert window.form_save_button.cget("state") == "normal"

        # hotkey: the REAL keyboard.parse_hotkey rejects it
        window.hotkey_var.set("alt+nope")
        assert "not a keyboard shortcut" in window.hotkey_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.hotkey_var.set("ctrl+f1")
        assert window.form_save_button.cget("state") == "normal"

        # duplicate: command A already uses that phrase
        window.phrase_var.set(PHRASE)
        assert "duplicate phrase" in window.phrase_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.phrase_var.set(EDITOR_PHRASE)
        assert window.form_save_button.cget("state") == "normal"

        # cooldown: not a number
        window.cooldown_var.set("soon")
        assert "must be a number" in window.cooldown_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.cooldown_var.set("2.5")
        assert window.form_save_button.cget("state") == "normal"

        # vocabulary: the SAME rule the listener's grammar uses ("zzqx" is -1 in
        # this model, measured; "banana"/"kitchen" are in it)
        window.phrase_var.set("zzqx clip that")
        assert "zzqx" in window.phrase_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
        window.phrase_var.set("clip the kitchen")
        assert window.phrase_problem_label.cget("text") == ""
        assert window.form_save_button.cget("state") == "normal"

        # a valid form is not saved by looking at it
        assert len(written(path)["commands"]) == 1
    finally:
        controller.exit()


# ---- a broken settings file ----------------------------------------------

def test_a_broken_settings_file_is_shown_and_never_saved_over(tmp_path, model, windows):
    """load() errors: the tab says how to fix it and every edit control is off."""
    window_module = app_helpers.tray_module("window")
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    before = path.read_bytes()
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        notice = window.editor_notice_label.cget("text")
        assert str(path) in notice
        assert window_module.SETTINGS_BROKEN in notice
        assert window.add_button.cget("state") == "disabled"
        assert editor_helpers.states(window) and all(
            state == ("disabled", "disabled")
            for state in editor_helpers.states(window)), editor_helpers.states(window)

        window.add_command_clicked()              # a disabled button does nothing
        assert window.form_open is False
        window.form_save_clicked()
        assert window.apply_running is False

        assert path.read_bytes() == before        # not one byte changed
        assert controller.settings_errors
    finally:
        controller.exit()


# ---- the model cannot be loaded ------------------------------------------

def test_save_stays_disabled_while_the_model_cannot_be_loaded(tmp_path, windows):
    """No vocabulary check, no save: the tab names the failure (never silently)."""
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND,
                          model_path=str(tmp_path / "no-such-model"))
    controller_module = app_helpers.tray_module("controller")
    controller = controller_module.AppController(settings_path=path)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        assert editor_helpers.wait_for_model(controller), controller.model_error
        window.check_model()                      # what the after timer would do
        assert controller.model is None
        assert controller.model_error

        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        message = window.phrase_problem_label.cget("text")
        assert "the model could not be loaded" in message
        assert window.form_save_button.cget("state") == "disabled"
        assert written(path)["commands"] == ONE_COMMAND
    finally:
        controller.exit()


# ---- restart safety -------------------------------------------------------

def test_ten_fast_saves_never_leave_two_listeners(tmp_path, model, windows):
    """Ten appliest in a row while listening: exactly one listener thread all along."""
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening")
        editor_helpers.open_commands(window)

        for cycle in range(10):
            confidence = 0.90 + cycle / 100.0
            editor_helpers.edit_command(window, 0, PHRASE, "alt+c", confidence, "3")
            assert window.form_save_button.cget("state") == "normal"
            window.form_save_clicked()
            # a second click while the first apply runs must not queue another
            window.form_save_clicked()
            assert len(app_helpers.listener_threads()) <= 1
            editor_helpers.wait_for_apply(window, controller)
            assert len(app_helpers.listener_threads()) == 1, cycle
            assert controller.listening is True
            assert written(path)["commands"][0]["min_confidence"] == pytest.approx(
                confidence)
        assert wait_for_status(controller, "listening (1 command)")
        assert window.status_text == controller.status_text
    finally:
        controller.exit()


def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, model,
                                                                    windows):
    """A run that misses the join budget: the apply says so and never doubles it."""
    window_module = app_helpers.tray_module("window")
    restart_message = app_helpers.tray_module("controller").RESTART_MESSAGE
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_stuck_controller(path)
    controller.use_model(model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert len(app_helpers.listener_threads()) == 1
        editor_helpers.open_commands(window)
        editor_helpers.edit_command(window, 0, PHRASE, "ctrl+f2", 0.9, "3")

        assert editor_helpers.save_form(window, controller, timeout=30.0) == \
            restart_message
        assert len(app_helpers.listener_threads()) == 1     # the old run, not a second
        assert controller.listening is False
        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"   # saved first
        assert window.apply_message == restart_message
        assert window.editor_notice_label.cget("text") == restart_message
        assert window.form_open is True                    # nothing was lost
    finally:
        app_helpers.release_stuck(controller)
        controller.exit()


# ---- paused ---------------------------------------------------------------

def test_a_save_while_paused_keeps_paused_and_the_status_tab_follows(tmp_path, model,
                                                                     windows):
    """Paused: the file is saved, nothing starts, the next toggle uses it (L19)."""
    tray_module = app_helpers.tray_module("tray")
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    tray = app_helpers.make_tray(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        assert editor_helpers.save_form(window, controller) == ""

        assert controller.listening is False
        assert controller.state == "paused"
        assert app_helpers.listener_threads() == []
        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE,
                                                                           EDITOR_PHRASE]
        window.drain()
        rows = [label.cget("text") for label in window.command_labels]
        assert len(rows) == 2, rows
        assert EDITOR_PHRASE in rows[1]
        # L19 after an apply made outside the dispatcher: tray and window agree
        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
        assert window.status_text == controller.status_text

        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening (2 commands)")
    finally:
        tray.stop()
        controller.exit()


def test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab(tmp_path, model,
                                                                  windows, monkeypatch):
    """A refused write: the tab says so, the file keeps its bytes, nothing restarts."""
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    before = path.read_bytes()
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")

        def boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr("settings.json.dump", boom)   # the atomic save's write
        message = editor_helpers.save_form(window, controller)

        assert "disk full" in message
        assert path.read_bytes() == before
        assert list(tmp_path.glob("*.tmp")) == []
        assert window.form_open is True                    # the form keeps its values
        assert controller.listening is False
        assert written(path)["commands"] == ONE_COMMAND
    finally:
        controller.exit()


# ---- the thread rule (L22) ------------------------------------------------

def test_the_apply_never_touches_tk_from_the_worker_thread(tmp_path, model, windows):
    """The apply runs on vcv-apply and only queues its result (L22)."""
    controller_module = app_helpers.tray_module("controller")
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.edit_command(window, 0, PHRASE, "ctrl+f2", 0.9, "3")
        window.form_save_clicked()
        editor_helpers.wait_for_apply(window, controller)

        assert window.tk_violations == []
        assert controller.errors == []            # L20: a raising subscriber lands here
        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"
        # and no call site can hide from the guard (a raw self.root.* call, L22)
        assert editor_helpers.unguarded_root_calls() == []

    finally:
        controller.exit()


# ---- lazy loading (gate 1) ------------------------------------------------

def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path, model,
                                                                     windows):
    """Only the first Commands selection loads settings.json (and the model)."""
    path = tmp_path / "VoiceCommands" / "settings.json"
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        window.drain()
        assert not path.exists()
        assert controller.settings is None

        editor_helpers.open_commands(window)
        assert path.exists()
        assert controller.settings is not None
        assert [command.phrase for command in controller.settings.commands] == [PHRASE]
    finally:
        controller.exit()
