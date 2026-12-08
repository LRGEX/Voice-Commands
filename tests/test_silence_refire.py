"""Per-command "fire again after silence" (v3-20) against the REAL Vosk model.

The listener counts 0.1 s LEVEL_BYTES blocks of the RMS stream it already
produces: NEVER a wall clock, so a WAV fixture that decodes ~46x faster than
real time stays 100% deterministic (L49). Every Listener here gets an injected
bytes source and an injected action runner: no microphone, no key press, no
window (tests/conftest.py turns the real ones into a hard failure).

Top-level imports stay PRE-EXISTING names only (L18): the new
settings.validate_silence_refire is reached through the module object inside
the tests, so the fail-before run fails on an assertion, not an ImportError.
"""

import json
import math
import queue
import struct
import threading
import wave
from pathlib import Path

import settings
from listener import HOTKEY, PHRASE, Command, Listener

FIXTURES = Path(__file__).parent / "fixtures"
MIC_CHUNK = 16000       # bytes per fed chunk: 0.5 s of 16 kHz int16 mono
RATE = 16000
TONE_AMPLITUDE = 8000   # rms ~0.17, far above the default 0.02 threshold


def wav_bytes(name):
    """The body of one fixture, exactly as the mic stream would deliver it."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        assert handle.getnchannels() == 1
        assert handle.getframerate() == RATE
        assert handle.getsampwidth() == 2
        return handle.readframes(handle.getnframes())


def tone(seconds, amplitude=TONE_AMPLITUDE, frequency=440.0):
    """`seconds` of a loud sine: audio clearly above the silence threshold."""
    frames = int(RATE * seconds)
    return b"".join(struct.pack("<h", int(amplitude * math.sin(
        2.0 * math.pi * frequency * index / RATE))) for index in range(frames))


def silence(seconds):
    """`seconds` of digital silence: rms 0.0, below any threshold."""
    return b"\x00\x00" * int(RATE * seconds)


def feed(*parts):
    """Split the concatenated stream into mic-sized chunks."""
    data = b"".join(parts)
    return [data[start:start + MIC_CHUNK]
            for start in range(0, len(data), MIC_CHUNK)]


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def triggered(events):
    return [event for event in events if event["type"] == "triggered"]


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def run_listener(chunks, model, run_action=None, stop_event=None, **kwargs):
    """Run one real Listener over `chunks`; return (triggers, all events)."""
    events = queue.Queue()
    if stop_event is None:
        stop_event = threading.Event()
    listener = Listener(events=events, stop_event=stop_event, model=model,
                        audio_source=chunks, run_action=run_action,
                        send_key=Sender(), **kwargs)
    listener.run()
    collected = drain(events)
    return triggered(collected), collected


def write_settings(path, **overrides):
    """A settings.json with one voice command; overrides are extra JSON keys."""
    entry = {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
             "cooldown_sec": 3}
    entry.update(overrides)
    path.write_text(json.dumps({"commands": [entry]}), encoding="utf-8")
    return path


def loaded_command(path):
    """The ONE command the REAL settings.load builds from `path`."""
    config, errors = settings.load(path)
    assert errors == []
    assert len(config.commands) == 1
    return config.commands[0]


# ---- the regression: a fire, then one automatic re-fire after the silence --

def test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay(tmp_path, model):
    """REGRESSION: SILENCE_REFIRE_REG - 1.0 s of quiet re-fires the action once.

    The command comes from the REAL settings.load (a pre-fix loader drops the
    two new keys, so the silence never re-fires), the audio is the phrase
    fixture followed by 0.5 s of loud audio and 2.2 s of silence.
    """
    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence=True, silence_delay_sec=1.0)
    command = loaded_command(path)
    fires, events = run_listener(
        feed(wav_bytes("phrase.wav"), tone(0.5), silence(2.2)), model,
        commands=[command])

    assert len(fires) == 2
    assert fires[0]["phrase"] == PHRASE
    assert "auto_refire" not in fires[0]
    assert fires[1]["phrase"] == PHRASE
    assert fires[1]["auto_refire"] is True
    assert fires[1]["confidence"] == 1.0
    # single-shot: the trailing 2.2 s of silence never fires a third time.
    assert [event["type"] for event in events].count("triggered") == 2


def test_speech_resets_the_quiet_counter(tmp_path, model):
    """Two 0.6 s quiet gaps split by speech never reach the 1.0 s delay."""
    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence=True, silence_delay_sec=1.0)
    command = loaded_command(path)
    fires, _ = run_listener(
        feed(wav_bytes("phrase.wav"), silence(0.6), tone(0.3), silence(0.6)),
        model, commands=[command])

    assert len(fires) == 1
    assert "auto_refire" not in fires[0]


def test_manual_repeat_cancels_the_pending_refire(tmp_path, model):
    """Speaking the phrase again before the delay cancels it (no double toggle).

    silence_delay_sec=2.0, above Vosk's ~1.3-1.5 s endpointing lag: at 1.0 s the
    pending re-fire would fire BEFORE the recogniser reports the repeat.
    """
    path = write_settings(tmp_path / "settings.json", cooldown_sec=0,
                          refire_on_silence=True, silence_delay_sec=2.0)
    command = loaded_command(path)
    fires, _ = run_listener(
        feed(wav_bytes("phrase.wav"), silence(0.3), wav_bytes("phrase.wav"),
             silence(3.0)), model, commands=[command])

    assert len(fires) == 2
    assert [event.get("auto_refire") for event in fires] == [None, None]


def test_end_of_audio_discards_the_pending_refire(tmp_path, model):
    """The source ends before the delay expires: no second fire."""
    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence=True, silence_delay_sec=1.0)
    command = loaded_command(path)
    fires, _ = run_listener(feed(wav_bytes("phrase.wav"), silence(0.5)), model,
                            commands=[command])

    assert len(fires) == 1


def test_stop_event_discards_the_pending_refire(tmp_path, model):
    """A stop arriving after the fire (here set by the action) never re-fires."""
    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence=True, silence_delay_sec=1.0)
    command = loaded_command(path)
    stop_event = threading.Event()
    fires, _ = run_listener(
        feed(wav_bytes("phrase.wav"), silence(3.0)), model,
        run_action=lambda fired: stop_event.set(), stop_event=stop_event,
        commands=[command])

    assert len(fires) == 1


def test_disabled_by_default_fires_once(tmp_path, model):
    """refire_on_silence absent: 3 s of trailing silence fires nothing more."""
    command = loaded_command(write_settings(tmp_path / "settings.json"))
    fires, _ = run_listener(feed(wav_bytes("phrase.wav"), silence(3.0)), model,
                            commands=[command])

    assert len(fires) == 1


# ---- settings: defaults, validation, legacy files -------------------------

def test_legacy_json_loads_the_defaults(tmp_path):
    """A file without the two keys loads as False / 2.0 (old files keep working)."""
    command = loaded_command(write_settings(tmp_path / "settings.json"))

    assert command.refire_on_silence is False
    assert command.silence_delay_sec == settings.DEFAULT_SILENCE_DELAY_SEC == 2.0


def test_validate_silence_refire_accepts_and_rejects():
    """The one rule load(), Save and the v3-21 editor share."""
    validate = settings.validate_silence_refire

    assert validate(True, 2.0) == []
    assert validate(False, getattr(settings, "MIN_SILENCE_DELAY_SEC", 0.5)) == []
    assert validate(False, getattr(settings, "MAX_SILENCE_DELAY_SEC", 10.0)) == []

    bad_flags = (1, 0, "true", None, 1.0)
    for flag in bad_flags:
        problems = validate(flag, 2.0)
        assert problems, flag
        assert problems[0].startswith("refire_on_silence: "), (flag, problems)

    bad_delays = (0.4, 10.1, float("nan"), float("inf"), float("-inf"),
                  True, False, "2", None)
    for delay in bad_delays:
        problems = validate(True, delay)
        assert problems, delay
        assert problems[0].startswith("silence_delay_sec: "), (delay, problems)
    # the delay is validated even when the feature is off (v3-21 by_field)
    assert validate(False, 99.0)


def test_load_reports_a_bad_silence_setting(tmp_path):
    """settings.load rejects the command and names the field."""
    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence="yes", silence_delay_sec=1.0)
    _, errors = settings.load(path)
    assert any(error.startswith("commands[0]: refire_on_silence ")
               for error in errors), errors

    path = write_settings(tmp_path / "settings.json",
                          refire_on_silence=True, silence_delay_sec=0.1)
    _, errors = settings.load(path)
    assert any(error.startswith("commands[0]: silence_delay_sec ")
               for error in errors), errors


def test_validate_command_carries_the_silence_fields():
    """The editor's Save path uses the same rule."""
    command = Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=1)
    problems = settings.validate_command(command)
    assert any(problem.startswith("refire_on_silence: ")
               for problem in problems), problems

    command = Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=True,
                      silence_delay_sec=20.0)
    problems = settings.validate_command(command)
    assert any(problem.startswith("silence_delay_sec: ")
               for problem in problems), problems


# ---- the controller's plain-data copies -----------------------------------

def test_command_rows_carry_the_silence_fields():
    """The window's plain-data copy of a command carries both new fields."""
    import controller

    rows = controller._command_rows(
        [Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=True,
                 silence_delay_sec=1.5)])
    assert rows[0]["refire_on_silence"] is True
    assert rows[0]["silence_delay_sec"] == 1.5


def test_triggered_history_marks_an_auto_refire(tmp_path, model):
    """Activity's history row keeps the auto_refire flag, off by default."""
    import app_helpers

    made = app_helpers.make_controller(tmp_path / "settings.json", model)
    try:
        made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
                      "confidence": 1.0, "auto_refire": True})
        made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
                      "confidence": 1.0})
        assert made.history[-2]["auto_refire"] is True
        assert made.history[-1]["auto_refire"] is False
    finally:
        app_helpers.close_controller(made)
