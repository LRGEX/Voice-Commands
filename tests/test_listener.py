"""Equivalence tests for listener.py against the REAL Vosk model.

The recognition loop was moved out of discord_clip_voice.py without changing a
single decision; these tests pin that behaviour using WAV fixtures made by
tests/fixtures/make_fixtures.ps1 (Windows TTS, 16 kHz mono int16).

No test touches the microphone or presses a key: every Listener gets an injected
audio source (a plain bytes iterator) and key sender, and tests/conftest.py turns
the real ones into a hard failure.
"""

import dataclasses
import importlib
import json
import queue
import threading
import time
import wave
from pathlib import Path

import settings
from listener import COOLDOWN_SEC, HOTKEY, PHRASE, Command, Listener

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers (8000 frames, int16 mono)


def wav_chunks(name):
    """Yield the WAV body in the same chunk size the real mic stream delivers."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        assert handle.getnchannels() == 1
        assert handle.getframerate() == 16000
        assert handle.getsampwidth() == 2
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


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


def run_listener(chunks, model, **kwargs):
    events = queue.Queue()
    sender = Sender()
    listener = Listener(events=events, send_key=sender, audio_source=chunks,
                        model=model, **kwargs)
    listener.run()
    return sender, drain(events)


def kinds(events):
    return [event["type"] for event in events]


def test_ITEM01_REG_trigger_on_tts_phrase(model):
    """REGRESSION: ITEM01_REG - the TTS phrase fires exactly one clip via the injected sender."""
    sender, events = run_listener(wav_chunks("phrase.wav"), model)

    assert kinds(events)[0] == "listening"
    assert kinds(events)[-1] == "stopped"
    triggered = [event for event in events if event["type"] == "triggered"]
    assert len(triggered) == 1
    assert triggered[0]["phrase"] == "discord clip that"
    assert triggered[0]["confidence"] >= 0.90
    assert sender.calls == ["alt+c"]


def test_unrelated_sentence_no_trigger(model):
    """Unrelated English speech is matched to "[unk]" and never fires."""
    sender, events = run_listener(wav_chunks("other.wav"), model)

    assert [event for event in events if event["type"] in ("triggered", "ignored")] == []
    assert sender.calls == []


def test_second_phrase_within_cooldown_ignored(model):
    """Two phrases back to back: one clip, the second one ignored for cooldown."""
    sender, events = run_listener(wav_chunks("phrase_twice.wav"), model)

    triggered = [event for event in events if event["type"] == "triggered"]
    ignored = [event for event in events if event["type"] == "ignored"]
    assert len(triggered) == 1
    assert len(ignored) == 1
    assert ignored[0]["reason"] == "cooldown"
    assert ignored[0]["phrase"] == "discord clip that"
    assert sender.calls == ["alt+c"]


def test_low_confidence_ignored(model):
    """A threshold above the measured confidence ignores the phrase, no key press.

    The model gives the TTS phrase confidence 1.0, so the raised threshold must be
    above 1.0 -- a value like 0.95 would pass and prove nothing.
    """
    sender, events = run_listener(
        wav_chunks("phrase.wav"), model,
        commands=[Command(PHRASE, HOTKEY, 1.01, COOLDOWN_SEC)])

    assert [event for event in events if event["type"] == "triggered"] == []
    ignored = [event for event in events if event["type"] == "ignored"]
    assert len(ignored) == 1
    assert ignored[0]["reason"] == "low-confidence"
    assert ignored[0]["confidence"] == 1.0
    assert sender.calls == []


def test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown(model, tmp_path):
    """REGRESSION: ITEM10_REG - outside command.apps: no key, no cooldown spent.

    The command is built by the REAL settings.load from a settings.json that
    carries "apps": ["Wow.exe"] (the pre-fix loader drops that unknown key), so
    a pre-fix run fails on the asdict assert below -- an assertion, never a
    TypeError from the new foreground_app= seam.
    """
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"commands": [
        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
         "cooldown_sec": 3, "apps": ["Wow.exe"]}]}), encoding="utf-8")
    config, errors = settings.load(path)

    assert errors == []
    command = config.commands[0]
    assert dataclasses.asdict(command).get("apps") == ("Wow.exe",)

    seen = []
    probe = iter(["chrome.exe", "wow.exe"])   # browsing, then the game (any case)

    def foreground():
        name = next(probe)
        seen.append(name)
        return name

    sender, events = run_listener(wav_chunks("phrase_twice.wav"), model,
                                  commands=[command], foreground_app=foreground)

    ignored = [event for event in events if event["type"] == "ignored"]
    triggered = [event for event in events if event["type"] == "triggered"]
    assert seen == ["chrome.exe", "wow.exe"]
    assert [event["reason"] for event in ignored] == ["wrong-app"]
    assert ignored[0]["phrase"] == PHRASE
    assert ignored[0]["hotkey"] == HOTKEY
    assert ignored[0]["confidence"] >= 0.9
    assert len(triggered) == 1
    assert triggered[0]["phrase"] == PHRASE
    # The second utterance fired immediately: the blocked first one spent no
    # cooldown, and "wow.exe" matched "Wow.exe" case-insensitively.
    assert sender.calls == ["alt+c"]


def test_stop_ends_loop_and_emits_stopped(model):
    """A source that never delivers a chunk: only the timed read plus the stop event can end it.

    Kept wall-clock budget (2 s): the read's own timeout is 10 s. Measured 0.210 s
    idle and 0.238 s under 31 CPU hogs (cores-1), so the bound is ~8x the worst
    measured value -- it only catches a stop that waits for the full read.
    """
    release = threading.Event()

    def silent_source():
        release.wait(10)
        return
        yield b""  # pragma: no cover - never reached, keeps this a generator

    events = queue.Queue()
    stop = threading.Event()
    listener = Listener(events=events, stop_event=stop, send_key=Sender(),
                        audio_source=silent_source(), model=model)
    worker = threading.Thread(target=listener.run)
    worker.start()
    time.sleep(0.3)  # let it get into the read
    stopped_at = time.time()
    stop.set()
    worker.join(timeout=2)
    still_running = worker.is_alive()
    elapsed = time.time() - stopped_at
    release.set()

    print(f"\nstop wait: {elapsed:.3f} s from a source blocked in a 10 s read")
    assert still_running is False
    assert elapsed < 2
    seen = kinds(drain(events))
    assert seen[0] == "listening"
    assert seen[-1] == "stopped"
    assert seen.count("stopped") == 1


def test_wrapper_module_import_starts_nothing():
    """The console entry point stays importable: no thread, no mic, no key handler."""
    before = threading.active_count()

    module = importlib.import_module("discord_clip_voice")

    assert callable(module.main)
    assert threading.active_count() == before
