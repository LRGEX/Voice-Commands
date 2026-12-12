"""v3.7 "Test voice" (v3-37, Impeccable F8): say a command's phrase and see the
confidence against that command's threshold, with nothing pressed; the old key
test becomes "Run action" with a 3 s countdown.

Level A first: the defect lives in `listener._accept`, where a recognition is
either ACTED on or `_ignore`d -- nothing can report one command's confidence
without pressing its key and spending its cooldown. The regression test drives
the REAL `Listener` through the REAL Vosk model with the WAV fixtures (L69),
never the microphone and never a real key, and proves the hold REPORTS while
another command still fires normally.

The UI tests are level B on the session root (`shared_root`, L68) with a REAL
AppController whose Listener is a recording fake (the mic is never opened), so
the panel, the countdown and the cancellation paths are measured on real
widgets.

Everything this item ADDS is reached through `getattr` / a `require_...`
helper that turns a missing seam into a PLAIN assertion (L18), so a pre-fix run
fails as an assertion and never as a load error.
"""

import queue
import wave
from pathlib import Path

import pytest

import app_helpers
import editor_helpers
import settings
import ui_theme
import widgets
from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Listener

Command = settings.Command
FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers
OTHER = "the weather is nice today"
OTHER_HOTKEY = "ctrl+f1"


def wav_chunks(name):
    """One fixture's WAV body in the mic's chunk size."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def chained(*names):
    """One audio stream: the fixtures played back to back."""
    for name in names:
        yield from wav_chunks(name)


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def of_type(events, kind):
    return [event for event in events if event["type"] == kind]


def commands(a_min_confidence=MIN_CONFIDENCE):
    """Command A (today's trigger) and command B: two phrases, two hotkeys."""
    return [Command(PHRASE, HOTKEY, a_min_confidence, COOLDOWN_SEC),
            Command(OTHER, OTHER_HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]


def run_held(chunks, model, command_list, hold_phrases, token=7):
    """Run the real Listener with ONE voice-test hold armed before the audio."""
    events = queue.Queue()
    sender = Sender()
    listen = Listener(events=events, send_key=sender, audio_source=chunks,
                      model=model, commands=command_list)
    begin = getattr(listen, "begin_voice_test", None)
    assert begin is not None, "the listener's voice-test hold is not built yet"
    begin(tuple(hold_phrases), token=token)
    listen.run()
    return sender, drain(events), listen


# ---- the regression: a report, never an action ----------------------------

def test_V337_VOICE_TEST_REG_reports_confidence_without_acting(model):
    """The listener's hold reports one command and presses nothing (round 1).

    Pre-fix the phrase is ACTED on: `alt+c` is pressed, a `triggered` event is
    queued and the cooldown is spent -- there is no report at all.
    """
    sender, events, listen = run_held(chained("phrase.wav", "other.wav"), model,
                                      commands(), (PHRASE,))

    heard = of_type(events, "voice-test")
    assert len(heard) == 1, events
    assert heard[0].get("token") == 7
    assert heard[0].get("phrase") == PHRASE
    assert heard[0].get("spoken") == PHRASE
    assert heard[0].get("confidence") == 1.0
    # the tested command never acts, and writes no row of any kind for it
    assert [(event["phrase"], event.get("hotkey"))
            for event in of_type(events, "triggered")] == [(OTHER, OTHER_HOTKEY)]
    assert of_type(events, "ignored") == []
    assert sender.calls == [OTHER_HOTKEY]
    # the hold is finished once it heard, so nothing is left armed
    assert getattr(listen, "_voice_test", None) is None


def test_the_hold_spends_no_cooldown_the_next_utterance_fires(model):
    """Heard once, cleared at once: the SAME phrase 2 s later fires normally."""
    sender, events, _ = run_held(wav_chunks("phrase_twice.wav"), model,
                                 commands(), (PHRASE,))

    assert len(of_type(events, "voice-test")) == 1, events
    assert [event["phrase"] for event in of_type(events, "triggered")] == [PHRASE]
    assert sender.calls == [HOTKEY]


def test_a_below_threshold_result_is_still_reported(model):
    """A threshold above the measured 1.0 must not become low-confidence noise."""
    sender, events, _ = run_held(wav_chunks("phrase.wav"), model,
                                 commands(a_min_confidence=1.01), (PHRASE,))

    heard = of_type(events, "voice-test")
    assert len(heard) == 1, events
    assert heard[0].get("confidence") == 1.0
    assert of_type(events, "ignored") == []
    assert of_type(events, "triggered") == []
    assert sender.calls == []


def test_an_alias_that_was_heard_reports_the_spoken_text(model):
    """The hold covers the command's aliases and says which one was spoken."""
    alias_command = [Command("play some music", OTHER_HOTKEY, MIN_CONFIDENCE,
                             COOLDOWN_SEC, aliases=(PHRASE,))]
    sender, events, _ = run_held(wav_chunks("phrase.wav"), model, alias_command,
                                 ("play some music", PHRASE))

    heard = of_type(events, "voice-test")
    assert [(event.get("phrase"), event.get("spoken")) for event in heard] == [
        ("play some music", PHRASE)]
    assert of_type(events, "triggered") == []
    assert sender.calls == []


def test_nothing_heard_in_five_seconds_of_audio_times_out(model):
    """5 s = 50 level blocks of the audio, never a wall clock."""
    sender, events, _ = run_held(chained("other.wav", "other.wav"), model,
                                 commands(), (PHRASE,))

    assert of_type(events, "voice-test") == []
    assert [event.get("token") for event in of_type(events, "voice-test-timeout")] \
        == [7]
    # the OTHER command behaves exactly as always during the test
    assert [event["phrase"] for event in of_type(events, "triggered")] == [OTHER]
    assert sender.calls == [OTHER_HOTKEY]


# ---- level B: the card's two actions on real widgets ----------------------

ALIAS = "clip that now"
COMMANDS = [
    {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
     "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
     "action_value": "", "action_args": "", "enabled": True,
     "aliases": [ALIAS], "refire_on_silence": False, "silence_delay_sec": 2.0},
    {"phrase": OTHER, "hotkey": OTHER_HOTKEY, "min_confidence": 0.9,
     "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
     "action_value": "", "action_args": ""},
]


@pytest.fixture
def voice_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(voice_root):
    with app_helpers.windows_on(voice_root) as build:
        yield build


def require_voice_test(window):
    """This item's card panel and its window seams, or a PLAIN assertion (L18)."""
    for name in ("voice_test_clicked", "_paint_voice_tests",
                 "_on_window_escape", "_run_countdown_tick"):
        if getattr(window, name, None) is None:
            pytest.fail("the card's voice test is not built yet", pytrace=False)
    for entry in window.editor_rows:
        for key in ("voice_test_button", "voice_test", "vt_head", "vt_body",
                    "vt_dot", "vt_gauge", "vt_bar", "vt_marker", "vt_verdict",
                    "vt_link"):
            if entry.get(key) is None:
                pytest.fail("the card's voice test panel is not built yet",
                            pytrace=False)
    return window


def _idle_audio(stop_event):
    """No audio at all: the listener emits "listening" and never ages a hold.

    `app_helpers.never_ending_audio()` feeds 0.5 s of audio every 50 ms, so the
    hold's 50-block (5 s of AUDIO) clock would expire in ~0.5 s of WALL clock
    under a UI assertion. This source never yields a block, so a UI test owns
    the hold's whole life; `stop_event.set()` still ends its feeder thread.
    """
    stop_event.wait()
    if False:
        yield b""


def make_voice_controller(tmp_path, model, runner=None, commands=None):
    """A real AppController with injected listener seams and action runner.

    The mic is never opened (_idle_audio), no real key is pressed
    (app_helpers.Sender) and no real action runs: `runner` records instead.
    """
    controller_module = app_helpers.tray_module("controller")
    path = app_helpers.write_settings(tmp_path / "voice.json",
                                      commands or COMMANDS)

    def factory(config, events, stop_event):
        return Listener(events=events, stop_event=stop_event,
                        send_key=app_helpers.Sender(),
                        audio_source=_idle_audio(stop_event),
                        model=model, commands=config.commands)

    controller = controller_module.AppController(
        settings_path=path, listener_factory=factory, action_runner=runner)
    controller.use_model(model)
    return controller


def opened_windows(tmp_path, model, windows, runner=None, commands=None):
    """(controller, window) with the Commands tab open and its cards built."""
    controller = make_voice_controller(tmp_path, model, runner=runner,
                                       commands=commands)
    window = windows(controller)
    editor_helpers.open_commands(window)
    editor_helpers.require_cards(window)
    return controller, require_voice_test(window)


def result_event(controller, confidence, spoken=PHRASE):
    """The listener's own `voice-test` event for the session in flight."""
    session = controller.snapshot()["voice_test"]
    assert session is not None, "the controller holds no voice-test session"
    controller.events.put({"type": "voice-test", "token": session["token"],
                           "phrase": session["phrase"], "spoken": spoken,
                           "confidence": confidence})
    return session


def pump(window, predicate, timeout=5.0):
    """Wait for `predicate` with Tk pumped (an `after` job needs it)."""
    def check():
        window.root.update()
        window.drain()
        return predicate()

    assert app_helpers.wait_until(check, timeout=timeout), predicate()


# ---- REGRESSION: Test voice reports through the RUNNING listener ----------

def test_V337_VTUI_REG_test_voice_reports_the_confidence_and_presses_nothing(
        tmp_path, model, windows):
    """REGRESSION: V337_VTUI_REG - one card's test reports; nothing is pressed.

    Pre-fix (round 1 committed only the listener's hold) a card has ONE action,
    "Test": clicking it runs the action at once -- there is no panel, no session
    and no way to learn a confidence. The head line, the held phrase and the
    verdict below are all absent, and the action runner is called instead.
    """
    calls = []
    controller, window = opened_windows(
        tmp_path, model, windows,
        runner=lambda command: calls.append(command.phrase))
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        assert card["voice_test_button"].cget("text") == "Test voice"
        assert card["test_button"].cget("text") == "Run action"

        card["voice_test_button"].invoke()
        session = controller.snapshot()["voice_test"]
        assert session is not None, "Test voice started no session"
        assert session["phase"] == "listening"
        assert session["phrase"] == PHRASE
        # the RUNNING listener holds this command's phrase and its alias
        hold = getattr(controller._listener, "_voice_test", None)
        assert hold is not None, "the running listener holds nothing"
        assert set(hold["phrases"]) == {PHRASE, ALIAS}
        assert hold["token"] == session["token"]
        # the panel says what to do, with the pulsing record dot
        panel = card["voice_test"]
        assert panel.winfo_manager() == "grid"
        assert card["vt_head"].cget("text") == 'Say \u201c%s\u201d now' % PHRASE
        assert card["vt_body"].cget("text") == (
            "Listening for 5 s. Nothing is pressed during a test.")
        assert card["vt_dot"].winfo_manager() == "grid"
        # nothing was pressed and no verdict is claimed yet
        assert calls == []
        assert card["vt_verdict"].winfo_manager() == ""
        assert card["vt_link"].winfo_manager() == ""

        # the listener's own report: 95 % against a 90 % threshold
        result_event(controller, 0.95)
        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
        assert card["vt_verdict"].cget("text") == (
            "Heard \u201c%s\u201d at 95%%. It would fire." % PHRASE)
        assert card["vt_verdict"].cget("text_color") == ui_theme.OK_TEXT
        assert float(card["vt_bar"].place_info()["relwidth"]) == pytest.approx(0.95)
        assert float(card["vt_marker"].place_info()["relx"]) == pytest.approx(0.9)
        assert card["vt_dot"].winfo_manager() == ""      # the pulse stopped
        assert calls == []                               # STILL nothing pressed
        assert controller.snapshot()["history"] == ()
    finally:
        app_helpers.close_controller(controller)


def test_a_below_threshold_verdict_offers_lowering_the_threshold(
        tmp_path, model, windows):
    """84 % under a 90 % threshold: BAD TEXT and a link to that command's editor."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        result_event(controller, 0.84)
        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")

        assert card["vt_verdict"].cget("text") == (
            "Heard \u201c%s\u201d at 84%%, below 90%%. It would NOT fire." % PHRASE)
        assert card["vt_verdict"].cget("text_color") == ui_theme.BAD_TEXT
        assert card["vt_bar"].cget("fg_color") == ui_theme.BAD
        assert float(card["vt_bar"].place_info()["relwidth"]) == pytest.approx(0.84)
        # the marker stays ON the threshold, clamped inside the track
        assert float(card["vt_marker"].place_info()["relx"]) == pytest.approx(0.9)
        assert card["vt_link"].winfo_manager() == "grid"
        assert card["vt_link"].cget("text") == "Lower the threshold"

        card["vt_link"].invoke()
        assert window.form_open is True, "the link opened no editor"
        assert window.editing_index == 0
        assert window.more_open is True, "the threshold slider stayed hidden"
        assert controller.snapshot()["voice_test"] is None
    finally:
        app_helpers.close_controller(controller)


def test_nothing_heard_says_so_in_a_muted_line(tmp_path, model, windows):
    """A 5 s timeout is a MUTED sentence, never a fake confidence."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        session = controller.snapshot()["voice_test"]
        controller.events.put({"type": "voice-test-timeout",
                               "token": session["token"]})
        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")

        assert card["vt_verdict"].cget("text") == (
            "Nothing heard. Check the microphone or speak closer.")
        assert card["vt_verdict"].cget("text_color") == ui_theme.MUTED
        assert card["vt_link"].winfo_manager() == ""
        assert float(card["vt_bar"].place_info()["relwidth"]) == 0.0
    finally:
        app_helpers.close_controller(controller)


def test_while_listening_is_off_the_panel_offers_start_listening(
        tmp_path, model, windows):
    """Paused: the panel explains it and the mic is NOT opened by the test."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.snapshot()["listening"] is False
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()

        session = controller.snapshot()["voice_test"]
        assert session is not None and session["phase"] == "no-listening"
        assert card["vt_head"].cget("text") == "Turn on Listening to test your voice."
        assert card["vt_head"].cget("text_color") == ui_theme.MUTED
        assert card["vt_link"].cget("text") == "Start listening"
        assert card["vt_link"].winfo_manager() == "grid"
        assert card["vt_gauge"].winfo_manager() == ""
        assert card["vt_dot"].winfo_manager() == ""
        assert controller._listener is None, "the test opened the microphone"
        assert len(app_helpers.listener_threads()) == 0
    finally:
        app_helpers.close_controller(controller)


def test_start_listening_arms_the_pending_test_on_the_new_run(
        tmp_path, model, windows):
    """The USER's click starts the run; only then is the hold armed (F9 path)."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        card["vt_link"].invoke()
        pump(window, lambda: controller.snapshot()["voice_test"] is not None
             and controller.snapshot()["voice_test"]["phase"] == "listening",
             timeout=10.0)
        session = controller.snapshot()["voice_test"]
        assert session["phase"] == "listening"
        assert controller.snapshot()["listening"] is True
        hold = getattr(controller._listener, "_voice_test", None)
        assert hold is not None and hold["token"] == session["token"]
        assert card["vt_head"].cget("text") == 'Say \u201c%s\u201d now' % PHRASE
    finally:
        app_helpers.close_controller(controller)


def test_a_microphone_error_turns_the_panel_back_to_turn_on_listening(
        tmp_path, model, windows):
    """A recoverable mic error mid-test closes the panel's promise (EXPECTED 3).

    The run can no longer hear the phrase, so the panel offers Listening again
    and the run's hold is dropped -- a stale hold would keep reporting on the
    next session's token.
    """
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        hold = getattr(controller._listener, "_voice_test", None)
        assert hold is not None, "the running listener holds nothing"
        assert card["vt_dot"].winfo_manager() == "grid"
        assert window._pulse_job is not None

        controller.events.put({"type": "error", "recoverable": True,
                               "message": "microphone unplugged"})
        pump(window, lambda: card["vt_head"].cget("text")
             == "Turn on Listening to test your voice.")

        session = controller.snapshot()["voice_test"]
        assert session is not None and session["phase"] == "no-listening"
        assert card["vt_link"].cget("text") == "Start listening"
        assert card["vt_link"].winfo_manager() == "grid"
        assert card["vt_gauge"].winfo_manager() == ""
        assert card["vt_dot"].winfo_manager() == ""
        assert window._pulse_job is None
        assert getattr(controller._listener, "_voice_test", None) is None
    finally:
        app_helpers.close_controller(controller)


def test_a_late_result_never_rewrites_a_finished_test(tmp_path, model, windows):
    """A stale timeout/result after "heard" leaves the shown verdict alone."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        result_event(controller, 0.84)
        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
        session = controller.snapshot()["voice_test"]
        assert session["phase"] == "heard"
        verdict = card["vt_verdict"].cget("text")

        # a same-token timeout and a same-token result, both LATE
        controller.events.put({"type": "voice-test-timeout",
                               "token": session["token"]})
        controller.events.put({"type": "voice-test", "token": session["token"],
                               "phrase": session["phrase"], "spoken": PHRASE,
                               "confidence": 0.99})
        controller.events.put({"type": "warning", "message": "vt sentinel"})
        assert app_helpers.wait_until(
            lambda: "vt sentinel" in controller.warnings, timeout=5.0)
        pump(window, lambda: True)

        assert controller.snapshot()["voice_test"]["phase"] == "heard"
        assert card["vt_verdict"].cget("text") == verdict
    finally:
        app_helpers.close_controller(controller)


def test_esc_closes_the_voice_test_panel(tmp_path, model, windows):
    """Esc ends the session and hides the panel (countdown handled above)."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        assert card["voice_test"].winfo_manager() == "grid"
        window._visible = True
        assert window._on_window_escape() == "break"
        assert controller.snapshot()["voice_test"] is None
        assert card["voice_test"].winfo_manager() == ""
        assert window._pulse_job is None
        assert getattr(controller._listener, "_voice_test", None) is None
    finally:
        app_helpers.close_controller(controller)


def test_both_card_actions_are_tab_reachable_with_the_focus_ring(
        tmp_path, model, windows):
    """Test voice and Run action follow the v3-34 focus ring."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        card = window.editor_rows[0]
        for name in ("voice_test_button", "test_button"):
            target = widgets.focus_target(card[name])
            assert target.cget("takefocus") == 1, f"{name} is not Tab-reachable"
            assert str(target) in window.focus_rings._targets, (
                f"{name} has no focus ring")
    finally:
        app_helpers.close_controller(controller)


def test_a_switched_off_command_asks_to_be_turned_on(tmp_path, model, windows):
    """A disabled phrase is not in the grammar: say so, never "nothing heard"."""
    disabled = [dict(COMMANDS[0], enabled=False)]
    controller, window = opened_windows(tmp_path, model, windows,
                                        commands=disabled)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        session = controller.snapshot()["voice_test"]
        assert session is not None and session["phase"] == "disabled"
        assert card["vt_head"].cget("text") == "Turn this command on to test it."
        assert card["vt_head"].cget("text_color") == ui_theme.MUTED
        assert card["vt_link"].winfo_manager() == ""
        assert card["vt_gauge"].winfo_manager() == ""
        assert getattr(controller._listener, "_voice_test", None) is None
    finally:
        app_helpers.close_controller(controller)


# ---- Run action: the 3 s countdown ----------------------------------------

def tick_countdown(window):
    """Advance the countdown by one second WITHOUT a real 1 s wait."""
    job = window._run_countdown_job
    assert job is not None, "the countdown armed no `after` job"
    window.root.after_cancel(job)
    window._run_countdown_tick()


def test_run_action_counts_down_three_seconds_then_sends_once(
        tmp_path, model, windows):
    """Send Alt+C (pressing 3, 2, 1) -- one action, never on the click."""
    calls = []
    controller, window = opened_windows(
        tmp_path, model, windows,
        runner=lambda command: calls.append(command.phrase))
    try:
        card = window.editor_rows[0]
        card["test_button"].invoke()
        assert card["test_button"].cget("text") == "Pressing in 3\u2026"
        assert calls == []
        tick_countdown(window)
        assert card["test_button"].cget("text") == "Pressing in 2\u2026"
        assert calls == []
        tick_countdown(window)
        assert card["test_button"].cget("text") == "Pressing in 1\u2026"
        assert calls == []
        tick_countdown(window)
        assert app_helpers.wait_until(lambda: calls == [PHRASE], timeout=5.0), calls
        pump(window, lambda: card["test_button"].cget("text") == "Sent Alt+C")
        assert window._run_countdown is None
    finally:
        app_helpers.close_controller(controller)


def test_esc_cancels_a_running_countdown_with_nothing_sent(tmp_path, model,
                                                           windows):
    """Esc during the countdown sends nothing and restores the button."""
    calls = []
    controller, window = opened_windows(
        tmp_path, model, windows,
        runner=lambda command: calls.append(command.phrase))
    try:
        card = window.editor_rows[0]
        card["test_button"].invoke()
        assert card["test_button"].cget("text") == "Pressing in 3\u2026"
        window._visible = True                 # a real window is on screen
        assert window._on_window_escape() == "break"
        assert window._run_countdown is None
        assert card["test_button"].cget("text") == "Run action"
        window.root.update()
        assert calls == []
    finally:
        app_helpers.close_controller(controller)


def test_a_successful_run_action_shows_sent_alt_c(tmp_path, model, windows):
    """A success confirms itself on the card; Esc/tab restore the label."""
    controller, window = opened_windows(tmp_path, model, windows,
                                        runner=lambda command: None)
    try:
        card = window.editor_rows[0]
        card["test_button"].invoke()
        tick_countdown(window)
        tick_countdown(window)
        tick_countdown(window)
        pump(window, lambda: card["test_button"].cget("text") == "Sent Alt+C")
        assert card["test_button"].cget("text_color") == ui_theme.OK_TEXT
        # the card-local error line stays empty on a success
        assert card["test_error"].cget("text") == ""
    finally:
        app_helpers.close_controller(controller)


def test_a_tab_change_or_an_editor_closes_the_panel(tmp_path, model, windows):
    """The panel closes on a tab change and on an editor (its session ends)."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        assert card["voice_test"].winfo_manager() == "grid"
        window.tabs.set("Activity")
        window._on_tab_changed("Activity")
        assert controller.snapshot()["voice_test"] is None
        assert card["voice_test"].winfo_manager() == ""

        window.show_commands_tab()
        editor_helpers.require_cards(window)
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        assert card["voice_test"].winfo_manager() == "grid"
        window.edit_command_clicked(1)
        assert window.form_open is True
        assert controller.snapshot()["voice_test"] is None
    finally:
        app_helpers.close_controller(controller)


def test_the_record_dot_pulses_with_one_job_only(tmp_path, model, windows):
    """At most ONE live pulse job while listening; none once the test ends."""
    controller, window = opened_windows(tmp_path, model, windows)
    try:
        assert controller.start_listener() is True
        card = window.editor_rows[0]
        card["voice_test_button"].invoke()
        job = window._pulse_job
        assert job is not None, "the record dot does not pulse"
        window._paint_voice_tests()
        window._paint_voice_tests()
        assert window._pulse_job == job, "a repaint armed a second pulse job"
        result_event(controller, 0.95)
        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
        assert window._pulse_job is None, "the pulse outlived the test"
    finally:
        app_helpers.close_controller(controller)
