"""Multi-command tests: every phrase presses its own hotkey, with its own
confidence and cooldown, and phrases the model cannot decode are reported.

Real Vosk model, Windows-TTS WAV fixtures from tests/fixtures/make_fixtures.ps1.
tests/conftest.py forbids the real keyboard, microphone and APPDATA path, so the
injected sender records the hotkeys and the injected source feeds the audio.

Measured on the real `vosk-model-small-en-us-0.15` with the grammar
["discord clip that", "the weather is nice today", "[unk]"]: phrase.wav decodes
"discord clip that" (min conf 1.0), other.wav decodes "the weather is nice today"
(1.0) -- under the single-phrase grammar other.wav decodes "that [unk]", so the
two-command regression test cannot fire the second command before the fix.
"""

import itertools
import queue
import wave
from pathlib import Path

import discord_clip_voice
import settings
from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Listener

# settings.Command pre-dates this item (listener.py re-exports the same class), so
# this module still imports on a tree without the multi-command listener.
Command = settings.Command

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers


def wav_chunks(name):
    """Yield one fixture's WAV body in the mic's chunk size."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def chained(*names):
    """One audio stream: the fixtures played back to back."""
    return itertools.chain.from_iterable(wav_chunks(name) for name in names)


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


def commands(a_hotkey=HOTKEY, b_hotkey="ctrl+f1", b_min_confidence=MIN_CONFIDENCE):
    """Command A (today's trigger) and command B: two phrases, two hotkeys."""
    return [Command(PHRASE, a_hotkey, MIN_CONFIDENCE, COOLDOWN_SEC),
            Command("the weather is nice today", b_hotkey, b_min_confidence, COOLDOWN_SEC)]


def run_commands(chunks, model, command_list):
    """Drive the real listener through the console wrapper's build_listener."""
    config = settings.Settings(commands=command_list)
    events = queue.Queue()
    sender = Sender()
    listen = discord_clip_voice.build_listener(
        config, events=events, send_key=sender, audio_source=chunks, model=model)
    listen.run()
    return sender, drain(events)


def of_type(events, kind):
    return [event for event in events if event["type"] == kind]


def test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey(model):
    """REGRESSION: ITEM03_REG - saying A then B presses each command's own hotkey."""
    sender, events = run_commands(chained("phrase.wav", "other.wav"), model, commands())

    triggered = of_type(events, "triggered")
    # event.get: a missing key must fail the assertion, not raise KeyError.
    assert [(event["phrase"], event.get("hotkey")) for event in triggered] == [
        ("discord clip that", "alt+c"),
        ("the weather is nice today", "ctrl+f1"),
    ]
    assert [event["confidence"] for event in triggered] == [1.0, 1.0]
    assert sender.calls == ["alt+c", "ctrl+f1"]
    listening = of_type(events, "listening")
    assert listening[0].get("commands") == [
        {"phrase": "discord clip that", "hotkey": "alt+c"},
        {"phrase": "the weather is nice today", "hotkey": "ctrl+f1"},
    ]


def test_command_b_alone_presses_only_its_hotkey(model):
    """B on its own: B's hotkey, never A's."""
    sender, events = run_commands(
        wav_chunks("phrase_b.wav"), model,
        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])

    triggered = of_type(events, "triggered")
    assert [(event["phrase"], event["hotkey"]) for event in triggered] == [
        ("play some music", "ctrl+f1")]
    assert sender.calls == ["ctrl+f1"]


def test_command_b_right_after_a_inside_as_cooldown_both_fire(model):
    """Per-command cooldown: B fires 2.7 s after A, inside A's 3 s window."""
    sender, events = run_commands(
        wav_chunks("phrase_then_b.wav"), model,
        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])

    assert [event["phrase"] for event in of_type(events, "triggered")] == [
        "discord clip that", "play some music"]
    assert of_type(events, "ignored") == []
    assert sender.calls == ["alt+c", "ctrl+f1"]


def test_same_phrase_twice_inside_its_cooldown_ignored(model):
    """A twice: one fire, the second one ignored for cooldown, carrying its hotkey."""
    sender, events = run_commands(wav_chunks("phrase_twice.wav"), model, commands())

    assert len(of_type(events, "triggered")) == 1
    ignored = of_type(events, "ignored")
    assert len(ignored) == 1
    assert ignored[0]["reason"] == "cooldown"
    assert ignored[0]["phrase"] == "discord clip that"
    assert ignored[0]["hotkey"] == "alt+c"
    assert sender.calls == ["alt+c"]


def test_command_b_above_its_own_confidence_ignored_a_still_fires(model):
    """B's threshold above the measured 1.0: B ignored, A still fires.

    The model gives the TTS phrase confidence 1.0, so B's threshold must be above
    1.0 (a value like 0.95 would pass and prove nothing).
    """
    sender, events = run_commands(chained("phrase.wav", "other.wav"), model,
                                  commands(b_min_confidence=1.01))

    assert [event["phrase"] for event in of_type(events, "triggered")] == [
        "discord clip that"]
    ignored = of_type(events, "ignored")
    assert len(ignored) == 1
    assert ignored[0]["reason"] == "low-confidence"
    assert ignored[0]["phrase"] == "the weather is nice today"
    assert ignored[0]["hotkey"] == "ctrl+f1"
    assert ignored[0]["confidence"] == 1.0
    assert sender.calls == ["alt+c"]


def test_unknown_word_warns_and_other_commands_still_fire(model):
    """A phrase with a word this model does not know: warning, left out, A still fires."""
    bogus = Command("zorbnic play music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)
    sender, events = run_commands(wav_chunks("phrase.wav"), model,
                                  [commands()[0], bogus])

    warnings = of_type(events, "warning")
    assert len(warnings) == 1
    assert warnings[0]["phrase"] == "zorbnic play music"
    assert "zorbnic" in warnings[0]["message"]
    listening = of_type(events, "listening")
    assert listening[0]["commands"] == [{"phrase": "discord clip that",
                                         "hotkey": "alt+c"}]
    assert [event["phrase"] for event in of_type(events, "triggered")] == [
        "discord clip that"]
    assert sender.calls == ["alt+c"]


def test_every_command_unknown_warns_then_errors_and_stops(model):
    """No usable command: one warning each, then error, then stopped -- no listening."""
    config = settings.Settings(commands=[
        Command("zorbnic clip that", "alt+c", MIN_CONFIDENCE, COOLDOWN_SEC),
        Command("lorem ipsum dolor", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])
    events = queue.Queue()
    sender = Sender()
    listen = discord_clip_voice.build_listener(
        config, events=events, send_key=sender, audio_source=iter([]), model=model)

    listen.run()

    seen = drain(events)
    assert [event["type"] for event in seen] == ["warning", "warning", "error", "stopped"]
    assert [event["phrase"] for event in seen if event["type"] == "warning"] == [
        "zorbnic clip that", "lorem ipsum dolor"]
    assert sender.calls == []


def test_unrelated_sentence_ignored_with_two_commands(model):
    """The [unk] trick with two phrases: "the weather ..." is not a command here."""
    sender, events = run_commands(
        wav_chunks("other.wav"), model,
        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])

    assert of_type(events, "triggered") == []
    assert of_type(events, "ignored") == []
    assert sender.calls == []


def test_default_listener_command_matches_the_settings_default():
    """No commands given: today's single command, identical to the settings default."""
    listen = Listener(send_key=Sender(), audio_source=iter([]))

    assert listen.commands == settings.default_commands()
    assert listen.commands == [Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]
