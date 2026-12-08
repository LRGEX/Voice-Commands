"""v3.3.CP polish (v3-24, I57): adaptive silence floor + the Settings Backup card.

Two user-reported issues from live testing:

1. "Fire again after silence" fired during soft speech because the silence
   cutoff was one hard-coded 0.02 RMS (-34 dBFS). The production default now
   follows the room's noise floor (listener.py) while an explicit numeric
   `silence_threshold` keeps the old exact behaviour.
2. Export/Import lived inside the ABOUT card; they now have their own BACKUP
   card between GENERAL and ABOUT (window.py).

The audio is plain bytes fed to the real Listener (a WAV fixture plus
generated tones): no microphone, no key press. The UI uses ONE module-scoped
StatusWindow on the session `shared_root` (L68), with both file-dialog seams
untouched because no dialog is opened here.
"""

import json
import math
import queue
import struct
import threading
import wave
from pathlib import Path

import pytest

import app_helpers
import listener

FIXTURES = Path(__file__).parent / "fixtures"
MIC_CHUNK = 16000       # bytes per fed chunk: 0.5 s of 16 kHz int16 mono
RATE = 16000
FULL_SCALE = 32768


# ---- audio helpers --------------------------------------------------------

def wav_bytes(name):
    """The body of one fixture, exactly as the mic stream would deliver it."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        assert handle.getnchannels() == 1
        assert handle.getframerate() == RATE
        assert handle.getsampwidth() == 2
        return handle.readframes(handle.getnframes())


def tone_rms(seconds, rms, frequency=220.0):
    """`seconds` of a sine whose measured RMS is `rms` (0..1 full scale)."""
    amplitude = rms * math.sqrt(2.0) * FULL_SCALE
    frames = int(RATE * seconds)
    return b"".join(struct.pack("<h", int(amplitude * math.sin(
        2.0 * math.pi * frequency * index / RATE))) for index in range(frames))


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


class Sender:
    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def run_listener(chunks, model, commands):
    events = queue.Queue()
    run = listener.Listener(events=events, stop_event=threading.Event(),
                            model=model, audio_source=chunks,
                            run_action=lambda command: None,
                            send_key=Sender(), commands=commands)
    run.run()
    return drain(events)


def triggered(events):
    return [event for event in events if event["type"] == "triggered"]


def levels_before_auto_refire(events):
    """How many 0.1 s level blocks the listener saw before the automatic fire."""
    levels = 0
    for event in events:
        if event["type"] == "level":
            levels += 1
        elif event["type"] == "triggered" and event.get("auto_refire"):
            return levels
    return None


def command(**overrides):
    fields = {"phrase": listener.PHRASE, "hotkey": listener.HOTKEY,
              "min_confidence": 0.9, "cooldown_sec": 3,
              "refire_on_silence": True, "silence_delay_sec": 1.0}
    fields.update(overrides)
    return listener.Command(**fields)


QUIET_RMS = 0.002       # a quiet room
SOFT_SPEECH_RMS = 0.012  # soft conversational speech, above the room floor
NOISY_RMS = 0.012       # a hissy microphone's ambient level
LOUD_SPEECH_RMS = 0.06  # clearly above the noisy ambient level


# ---- the listener: adaptive noise floor -----------------------------------

def test_silence_floor_follows_a_quiet_room_and_ignores_soft_speech(model):
    """Quiet room 0.002: soft speech 0.012 is NOT silence; real silence is."""
    quiet = tone_rms(0.2, QUIET_RMS, frequency=120.0)
    soft = tone_rms(3.0, SOFT_SPEECH_RMS)
    parts = [tone_rms(0.5, QUIET_RMS, frequency=120.0), wav_bytes("phrase.wav"),
             quiet, soft, tone_rms(2.0, QUIET_RMS, frequency=120.0)]
    events = run_listener(feed(*parts), model, [command()])

    fires = triggered(events)
    assert len(fires) == 2, [(event.get("auto_refire"), event["type"])
                             for event in events
                             if event["type"] == "triggered"]
    assert "auto_refire" not in fires[0]
    assert fires[1]["auto_refire"] is True

    # The auto-fire must wait for the REAL silence, not fire inside the soft
    # speech: the block counter proves when it happened.
    soft_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
    levels = levels_before_auto_refire(events)
    assert levels is not None
    assert levels >= soft_end_block, (levels, soft_end_block)


def test_silence_floor_still_counts_a_noisy_room_as_silence(model):
    """Noisy room 0.012: ambient counts as silence; 0.06 speech resets it."""
    quiet = tone_rms(0.2, NOISY_RMS, frequency=120.0)
    loud = tone_rms(0.5, LOUD_SPEECH_RMS)
    parts = [tone_rms(0.5, NOISY_RMS, frequency=120.0), wav_bytes("phrase.wav"),
             quiet, loud, tone_rms(2.0, NOISY_RMS, frequency=120.0)]
    events = run_listener(feed(*parts), model, [command()])

    fires = triggered(events)
    assert len(fires) == 2, [(event.get("auto_refire"), event["type"])
                             for event in events
                             if event["type"] == "triggered"]
    assert fires[1]["auto_refire"] is True

    # The louder speech reset the counter: the fire comes after it ends.
    loud_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
    levels = levels_before_auto_refire(events)
    assert levels is not None
    assert levels >= loud_end_block, (levels, loud_end_block)


def test_an_explicit_fixed_threshold_keeps_its_exact_behaviour(model):
    """Backward compatibility: a numeric silence_threshold is used as given."""
    # With the OLD 0.02 cutoff, this 0.012 stream counts as silence and fires.
    events = queue.Queue()
    run = listener.Listener(events=events, stop_event=threading.Event(),
                            model=model,
                            audio_source=feed(wav_bytes("phrase.wav"),
                                              tone_rms(1.5, QUIET_RMS,
                                                       frequency=120.0),
                                              tone_rms(2.0, SOFT_SPEECH_RMS)),
                            run_action=lambda command: None,
                            send_key=Sender(), commands=[command()],
                            silence_threshold=listener.SILENCE_RMS_THRESHOLD)
    run.run()
    fires = triggered(drain(events))
    assert len(fires) == 2
    assert fires[1]["auto_refire"] is True


# ---- the Settings tab: a dedicated BACKUP card ----------------------------

def card_titles(window):
    """The Settings card widgets by their title label (order preserved)."""
    return [(label.master, label.cget("text"))
            for label in window.settings_titles]


def card_containing(widget, cards):
    """The Settings card an ancestor of `widget` is (inner rows allowed)."""
    node = widget
    while node is not None:
        if node in cards:
            return node
        node = getattr(node, "master", None)
    return None


@pytest.fixture(scope="module")
def settings_window(tmp_path_factory, model, shared_root):
    """ONE module-scoped StatusWindow on the shared root (L68)."""
    folder = tmp_path_factory.mktemp("v33_polish")
    path = folder / "settings.json"
    path.write_text(json.dumps({"commands": [
        {"phrase": listener.PHRASE, "hotkey": listener.HOTKEY,
         "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = app_helpers.make_window(controller, root=shared_root)
    try:
        window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
        window.drain()
        yield window, controller
    finally:
        app_helpers.discard_window(window, shared_root)
        app_helpers.close_controller(controller)


def test_V324_REG_the_backup_card_holds_export_and_import(settings_window,
                                                          model):
    """REGRESSION: V324_REG -- soft speech is not silence; Export/Import live
    in the BACKUP card.

    Both arms fail on the pre-fix tree: the fixed 0.02 cutoff fires the
    auto-refire while soft speech is still playing, and both buttons are
    children of the ABOUT card.
    """
    window, _controller = settings_window

    # --- the Settings BACKUP card --------------------------------------
    cards = card_titles(window)
    assert [title for _card, title in cards] == [
        "MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]
    backup = cards[2][0]
    about = cards[4][0]

    for name in ("export_settings_button", "import_settings_button",
                 "settings_notice_label"):
        widget = getattr(window, name)
        assert card_containing(widget, {backup, about}) is backup, name
    assert card_containing(window.open_settings_button,
                           {backup, about}) is about

    # --- adaptive silence (quiet room) ---------------------------------
    quiet = tone_rms(0.2, QUIET_RMS, frequency=120.0)
    soft = tone_rms(3.0, SOFT_SPEECH_RMS)
    parts = [tone_rms(0.5, QUIET_RMS, frequency=120.0), wav_bytes("phrase.wav"),
             quiet, soft, tone_rms(2.0, QUIET_RMS, frequency=120.0)]
    events = run_listener(feed(*parts), model, [command()])
    fires = triggered(events)
    assert len(fires) == 2
    assert "auto_refire" not in fires[0]
    assert fires[1]["auto_refire"] is True
    soft_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
    levels = levels_before_auto_refire(events)
    assert levels is not None
    assert levels >= soft_end_block, (levels, soft_end_block)
