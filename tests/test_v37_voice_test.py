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
    """REGRESSION: V337_VOICE_TEST_REG - the hold reports and presses nothing.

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

