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
import threading
import time

import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                "action_type": "hotkey", "action_value": "", "action_args": "",
                "enabled": True, "aliases": [],
                "refire_on_silence": False, "silence_delay_sec": 2.0}]
TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
                               "min_confidence": 0.9, "cooldown_sec": 3,
                               "apps": []}]
HISTORY_WAIT = 20.0   # a 5 s fixture decodes faster than real time, then a restart
GAP_BLOCKS = 10       # 1 s of silence: the utterance boundary between two fixtures


write_settings = app_helpers.write_settings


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
def editor_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(editor_root):
    """Build real windows on the shared root and tear their rows down afterwards."""
    with app_helpers.windows_on(editor_root) as build:
        yield build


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
        assert "Alt + C" in editor_helpers.row_texts(window)[0]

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
        rows = editor_helpers.row_texts(window)
        assert len(rows) == 2, rows
        assert "\u201cthe weather is nice" in rows[1]
        assert "Ctrl + F1" in rows[1]
        assert window.form_open is False
    finally:
        app_helpers.close_controller(controller)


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
        app_helpers.close_controller(controller)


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
        # the confirm lives in the card: "Delete?" beside Delete/Keep, no dialog
        assert window.pending_delete == 1
        assert window.editor_rows[1]["confirm"].cget("text") == "Delete?"
        assert window.editor_rows[0]["confirm"] is None
        window.confirm_delete_clicked()
        assert window.apply_running is True
        editor_helpers.wait_for_apply(window, controller)

        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
        assert [row["phrase"] for row in controller.commands] == [PHRASE]
        assert controller.command_count == 1
        assert len(window.editor_rows) == 1
        # v3-38 (I67): the last command stays deletable, with no reason line.
        assert window.editor_rows[0]["delete"].cget("state") == "normal"
        assert window.delete_reason_label.cget("text") == ""

        # Cancel leaves everything as it was; Delete asks inline for the last row
        editor_helpers.edit_command(window, 0, PHRASE, "alt+c", 0.9, "3")
        window.form_cancel_clicked()
        window.delete_command_clicked(0)
        assert window.pending_delete == 0
        window.cancel_delete_clicked()
        assert window.pending_delete is None
        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
    finally:
        app_helpers.close_controller(controller)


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
        assert window.phrase_problem_label.cget("text") == \
            "All words known to the speech model"
        assert window.form_save_button.cget("state") == "normal"

        # a valid form is not saved by looking at it
        assert len(written(path)["commands"]) == 1
    finally:
        app_helpers.close_controller(controller)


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
        # v3-38 (I67): a broken file has no command cards (its own errors stay)
        # and the 0-command empty-state card is NOT offered.
        assert editor_helpers.states(window) == []
        assert getattr(window, "empty_state_frame", None) is None

        window.add_command_clicked()              # a disabled button does nothing
        assert window.form_open is False
        window.form_save_clicked()
        assert window.apply_running is False

        assert path.read_bytes() == before        # not one byte changed
        assert controller.settings_errors
    finally:
        app_helpers.close_controller(controller)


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
        assert "The model could not be loaded" in message
        assert window.form_save_button.cget("state") == "disabled"
        assert written(path)["commands"] == ONE_COMMAND
    finally:
        app_helpers.close_controller(controller)


# ---- restart safety -------------------------------------------------------

def test_ten_fast_saves_never_leave_two_listeners(tmp_path, model, windows):
    """Ten appliest in a row while listening: exactly one listener all along.

    The 10->3 cut was rejected: the second-click-applies mutation passed 10/10
    with three cycles (no cycle saw the queued apply), so the ten-cycle stress
    stays (Gate 1 note 4).
    """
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
        app_helpers.close_controller(controller)


def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, model,
                                                                    windows,
                                                                    monkeypatch):
    """A run that misses the join budget: the apply says so and never doubles it."""
    window_module = app_helpers.tray_module("window")
    controller_module = app_helpers.tray_module("controller")
    restart_message = controller_module.RESTART_MESSAGE
    real_join_timeout = controller_module.JOIN_TIMEOUT
    monkeypatch.setattr(controller_module, "JOIN_TIMEOUT", 0.25)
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

        # A retry must stop that same run: `listening` is already False, so
        # reporting success here would leave the OLD hotkey firing (gate 2).
        assert editor_helpers.save_form(window, controller, timeout=30.0) == \
            restart_message
        assert len(app_helpers.listener_threads()) == 1

        # Cancel clears the failed apply's notice instead of leaving it stale.
        window.form_cancel_clicked()
        assert window.editor_notice_label.cget("text") == ""
    finally:
        controller_module.JOIN_TIMEOUT = real_join_timeout
        app_helpers.release_stuck(controller)
        app_helpers.close_controller(controller)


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
        rows = editor_helpers.row_texts(window)
        assert len(rows) == 2, rows
        assert "\u201cthe weather is nice" in rows[1]
        # L19 after an apply made outside the dispatcher: tray and window agree
        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
        assert window.status_text == controller.status_text

        assert controller.start_listener() is True
        assert wait_for_status(controller, "listening (2 commands)")
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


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
        assert window.mic_message == ""                     # not the mic's notice
        assert controller.listening is False
        assert written(path)["commands"] == ONE_COMMAND
    finally:
        app_helpers.close_controller(controller)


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
        app_helpers.close_controller(controller)


# ---- lazy loading (gate 1) ------------------------------------------------

class SlowModel:
    """The REAL Vosk model behind a delay, so a load stays in flight on purpose.

    controller.py builds its model with `Model(model_path)`; this wrapper records
    every construction and returns the session's real Model, so a test can
    measure "ONE model built" without holding a second 121 MB copy.
    """

    def __init__(self, model, delay=0.5, release=None):
        self.model = model
        self.delay = delay
        self.release = release
        self.calls = []
        self.started = threading.Event()

    def __call__(self, model_path):
        self.calls.append(model_path)
        self.started.set()
        if self.release is not None:
            self.release.wait()          # the TEST decides when the load ends
        else:
            time.sleep(self.delay)
        return self.model


def plain_controller(controller_module, path, model):
    """A real controller that LOADS its model (no injected one) but no real mic."""
    sender = app_helpers.Sender()

    def factory(config, events, stop_event):
        return app_helpers.tray_module("listener").Listener(
            events=events, stop_event=stop_event, send_key=sender,
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands)

    return controller_module.AppController(settings_path=path,
                                           listener_factory=factory)


def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model,
                                                                windows, monkeypatch):
    """The Tk thread never blocks on a load that a start already began (gate 2).

    A listener start loads the model on `vcv-model`; opening the Commands tab
    while that load runs must return at once (design cap: 100 ms) and must share
    that ONE load. Measured before the fix: 421-517 ms blocked on the caller
    thread and `Model(...)` constructed twice.
    """
    controller_module = app_helpers.tray_module("controller")
    release = threading.Event()
    slow = SlowModel(model, release=release)
    monkeypatch.setattr(controller_module, "Model", slow)
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = plain_controller(controller_module, path, model)
    window = windows(controller)
    try:
        starter = threading.Thread(target=controller.start_listener,
                                   name="vcv-start", daemon=True)
        starter.start()
        assert slow.started.wait(10.0), "the start never began its model load"
        assert not release.is_set()

        # The worker is BLOCKED on the load, so a caller that queued the work
        # returns; one that joined it would only return once released (watchdog).
        app_helpers.returns_while_blocked(
            release, controller.ensure_editor_ready,
            what="the Commands tab waited for a model load that was already running")
        assert len(slow.calls) == 1, slow.calls      # never a second Model
        app_helpers.returns_while_blocked(
            release, lambda: editor_helpers.open_commands(window),
            what="opening the Commands tab waited for the model load")
        assert len(slow.calls) == 1, slow.calls

        # positive control: releasing the load lets the start finish normally
        release.set()
        starter.join(10.0)
        assert controller.model is model             # the editor's model
        assert app_helpers.wait_until(lambda: controller.listening, timeout=10.0)
        # the editor validates against the model the listener runs with
        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        assert window.form_save_button.cget("state") == "normal"
        assert window.phrase_problem_label.cget("text") == \
            "All words known to the speech model"
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_the_model_poll_adds_no_second_timer(tmp_path, model, windows,
                                             monkeypatch):
    """One `after` chain only, and none at all while no load can ever finish.

    A broken settings file starts no model load (gate 1), so re-selecting the tab
    used to add another 200 ms chain every time; a running load must keep exactly
    ONE pending job, the one that replaced the previous.
    """
    controller_module = app_helpers.tray_module("controller")
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    controller = plain_controller(controller_module, broken, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        assert window._poll_job is None          # no load was started, none polls
        window.show_commands_tab()
        assert window._poll_job is None
        assert controller.model is None and controller.model_error is None
    finally:
        app_helpers.close_controller(controller)

    slow = SlowModel(model)
    monkeypatch.setattr(controller_module, "Model", slow)
    path = write_settings(tmp_path / "ok.json", ONE_COMMAND)
    controller = plain_controller(controller_module, path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        first = window._poll_job
        assert first is not None                 # the load is in flight
        window.show_commands_tab()
        assert window._poll_job is not None and window._poll_job != first
        pending = window.root.tk.splitlist(window.root.tk.call("after", "info"))
        assert first not in pending              # the old chain was cancelled
        assert slow.started.wait(10.0)
        assert app_helpers.wait_until(
            lambda: controller.model is not None or controller.model_error, timeout=10.0)
        window.check_model()
        assert window._poll_job is None          # the load is over, nothing polls
    finally:
        app_helpers.close_controller(controller)


class FlakyModel:
    """A load that fails once, then hands back the session's real Model."""

    def __init__(self, model):
        self.model = model
        self.calls = 0

    def __call__(self, model_path):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("model folder is not there yet")
        return self.model


def test_a_failed_model_load_is_retried_without_a_restart(tmp_path, model, windows,
                                                         monkeypatch):
    """A load failure is not cached forever: the next tab select retries it.

    The listener's own fallback can succeed later (a model folder that appeared),
    and the editor must then check the vocabulary with the SAME model instead of
    showing "could not be loaded" until the app restarts (gate 2 minor).
    """
    controller_module = app_helpers.tray_module("controller")
    flaky = FlakyModel(model)
    monkeypatch.setattr(controller_module, "Model", flaky)
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = plain_controller(controller_module, path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        assert editor_helpers.wait_for_model(controller)
        window.check_model()
        assert controller.model is None and controller.model_error
        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
        assert "The model could not be loaded" in \
            window.phrase_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"

        window.show_commands_tab()               # a later selection retries
        assert app_helpers.wait_until(
            lambda: controller.model is not None, timeout=10.0)
        assert controller.model_error is None
        assert flaky.calls == 2
        window.check_model()                     # the painter the timer would run
        assert window.phrase_problem_label.cget("text") == \
            "All words known to the speech model"
        assert window.form_save_button.cget("state") == "normal"
    finally:
        app_helpers.close_controller(controller)


def test_a_repaint_finalizes_tk_fonts_on_the_main_thread(tmp_path, model, windows,
                                                        monkeypatch):
    """Destroyed labels' fonts must die on the Tk thread, never on a worker.

    Every CTkLabel owns a CTkFont, and `tkinter.font.Font.__del__` calls Tcl
    (font.py:121) on whichever thread collects the cycle. Measured in this suite:
    `vcv-apply` inside `settings.save()` was stuck in that call for seconds while
    the listener starved, so a repaint collects its own Tk garbage at the destroy
    site (`_clear`). This fails if `_clear` leaves the fonts to the next
    collection: the probe thread below would be the one deleting them (L22).
    """
    import gc
    import tkinter.font

    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    window = windows(controller)
    try:
        gc.collect()                   # a clean heap: only this test's fonts
        labels = [window._label(window.recent_frame, f"row {index}")
                  for index in range(5)]
        # The old `_place` helper was only ever used HERE (dead in the app): grid
        # the probe labels directly, so a repaint still has widgets to destroy.
        for index, label in enumerate(labels):
            label.grid(row=index, column=0, sticky="w", pady=1)
        del labels                     # the only reference to the new widgets

        finalized = []
        real_del = tkinter.font.Font.__del__

        def record(self):
            finalized.append(threading.current_thread().name)
            try:
                real_del(self)
            except Exception:          # noqa: BLE001 - a destroyed interpreter
                pass

        monkeypatch.setattr(tkinter.font.Font, "__del__", record)
        window._clear(window.recent_frame)
        assert finalized, "the destroyed labels' fonts were never finalized"
        assert set(finalized) == {"MainThread"}, finalized

        probe = threading.Thread(target=gc.collect, name="vcv-gc-probe")
        probe.start()
        probe.join(10.0)
        assert "vcv-gc-probe" not in finalized, finalized
    finally:
        app_helpers.close_controller(controller)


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
        # v3-38 (I67): the created file has NO command until the user adds one.
        assert controller.settings.commands == []
    finally:
        app_helpers.close_controller(controller)
