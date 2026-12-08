"""The smooth live level meter (v2-06): 0.1 s levels, same 0.5 s recognizer chunks.

The microphone is opened with a 1600-frame block (0.1 s) and every full block
becomes one `level` event, while the bytes are rejoined into the SAME 16000-byte
chunks the recognizer received before this change: the equivalence test wraps the
REAL `KaldiRecognizer` and compares the byte sequence, the boundaries, every
`Result()` JSON and the fire/ignore events against the pre-change reading.

Real Vosk model, real WAV fixtures through the `audio_source` path, real
CustomTkinter on the pytest main thread with the root WITHDRAWN. No microphone,
no key, no window is ever opened (tests/conftest.py turns the real ones into a
hard failure); the ONE fake is the allow-list `sd.RawInputStream` recorder.

Module-level imports are pre-existing names only (L18): the runner copies this
file onto the pre-fix tree, where anything this item adds does not exist yet.
"""

import hashlib
import json
import queue
import threading
import time
import wave

import pytest

import app_helpers
import listener as listener_module
from listener import Listener, PHRASE, input_level

FIXTURES = ("phrase.wav", "other.wav", "phrase_b.wav", "phrase_then_b.wav",
            "phrase_twice.wav")

BLOCK_FRAMES = 1600             # 0.1 s of 16 kHz mono int16 = the level's block
BLOCK_BYTES = BLOCK_FRAMES * 2  # 3200
CHUNK_BYTES = 16000             # 0.5 s = the recognizer's chunk (NOT changed)
TWO_SECONDS_FRAMES = 32000      # a 2 s source has exactly 20 level blocks


# ---- helpers ---------------------------------------------------------------

def wav_bytes(name):
    with wave.open(str(app_helpers.FIXTURES / name), "rb") as handle:
        return handle.readframes(handle.getnframes())


def blocks(data, size):
    for start in range(0, len(data), size):
        yield data[start:start + size]


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def run_listener(model, chunks):
    """(all events, the key sender's calls) of one real Listener run."""
    events = queue.Queue()
    sender = app_helpers.Sender()
    Listener(events=events, send_key=sender, audio_source=chunks,
             model=model).run()
    return drain(events), sender.calls


def levels_of(events):
    return [event["rms"] for event in events if event["type"] == "level"]


def without_levels(events):
    return [event for event in events if event["type"] != "level"]


class RecordingRecognizer:
    """Forwards every call to the REAL KaldiRecognizer and records the payload.

    Vosk's results are endpoint-driven, so identical (bytes, boundaries, call
    order) imply identical behaviour: this records `(len, sha256, accepted)` per
    `AcceptWaveform` and the JSON of every `Result()`.
    """

    calls = None
    results = None

    def __init__(self, real, *args, **kwargs):
        self._real = real(*args, **kwargs)

    def SetWords(self, flag):
        return self._real.SetWords(flag)

    def AcceptWaveform(self, data):
        accepted = self._real.AcceptWaveform(data)
        RecordingRecognizer.calls.append(
            (len(data), hashlib.sha256(data).hexdigest(), accepted))
        return accepted

    def Result(self):
        payload = self._real.Result()
        RecordingRecognizer.results.append(payload)
        return payload

    def __getattr__(self, name):
        return getattr(self._real, name)


def record_run(model, chunks, monkeypatch):
    """Run the Listener with a recording wrapper around the real recognizer."""
    real = listener_module.KaldiRecognizer
    RecordingRecognizer.calls = []
    RecordingRecognizer.results = []

    monkeypatch.setattr(
        listener_module, "KaldiRecognizer",
        lambda *args, **kwargs: RecordingRecognizer(real, *args, **kwargs))
    events, calls_sent = run_listener(model, chunks)
    return (RecordingRecognizer.calls, RecordingRecognizer.results,
            events, calls_sent)


def reference_run(model, data):
    """The PRE-change reading: the WAV in 16000-byte chunks, one AcceptWaveform each."""
    rec = listener_module.KaldiRecognizer(
        model, 16000, json.dumps([PHRASE, "[unk]"]))
    rec.SetWords(True)
    calls, results = [], []
    for chunk in blocks(data, CHUNK_BYTES):
        accepted = rec.AcceptWaveform(chunk)
        calls.append((len(chunk), hashlib.sha256(chunk).hexdigest(), accepted))
        if accepted:
            results.append(rec.Result())
    return calls, results


# ---- the regression: one level per 0.1 s block -----------------------------

def test_V2_06_LEVEL_REG_one_level_event_per_100ms_block(model):
    """REGRESSION: V2_06_LEVEL_REG -- a 2.76 s WAV reports ~27 levels, not ~6.

    The meter's data resolution used to be the mic/recognizer block (0.5 s), so
    `phrase.wav` gave 6 levels and the bar jumped twice a second. One level per
    full 1600-frame block gives 27 (2.76 s / 0.1 s); the trailing 960-frame
    partial block emits none, because `tests/test_activity.py` pins the rate at
    `<= 10 * seconds`. Pre-fix this is an assertion failure (6 != 27), never a
    load error.
    """
    data = wav_bytes("phrase.wav")
    full_blocks = len(data) // BLOCK_BYTES
    assert full_blocks == 27, f"the fixture changed: {len(data)} bytes"

    events, _ = run_listener(model, app_helpers.wav_chunks("phrase.wav"))
    assert len(levels_of(events)) == full_blocks

    # The count follows the AUDIO, not the size of the source's chunks.
    for size in (BLOCK_BYTES, 5000):
        events, _ = run_listener(model, blocks(data, size))
        assert len(levels_of(events)) == full_blocks

    # 2 s of the same speech = exactly 20 blocks of 0.1 s.
    two_seconds = data[:TWO_SECONDS_FRAMES * 2]
    events, _ = run_listener(model, blocks(two_seconds, BLOCK_BYTES))
    assert len(levels_of(events)) == 20


def test_each_level_is_the_rms_of_its_own_1600_frame_block(model):
    """Every level value is `input_level` of its own block; a partial tail emits none."""
    data = wav_bytes("phrase.wav")[:BLOCK_BYTES * 20 + 1600]   # 20 blocks + 800 frames
    expected = [input_level(block) for block in blocks(data, BLOCK_BYTES)
                if len(block) == BLOCK_BYTES]
    assert len(expected) == 20

    events, _ = run_listener(model, blocks(data, 5000))

    assert levels_of(events) == expected


# ---- the key proof: the recognizer's input is unchanged --------------------

@pytest.mark.parametrize("fixture", FIXTURES)
@pytest.mark.parametrize("source_size", (BLOCK_BYTES, 5000))
def test_the_recognizer_gets_identical_bytes_and_boundaries(model, monkeypatch,
                                                            fixture, source_size):
    """1600-frame reading rejoined == the pre-change 16000-byte reading, byte for byte."""
    data = wav_bytes(fixture)
    reference_calls, reference_results = reference_run(model, data)

    calls, results, events, sent = record_run(
        model, blocks(data, source_size), monkeypatch)

    assert calls == reference_calls
    assert results == reference_results
    assert any(call[0] == CHUNK_BYTES for call in calls)
    # The fire/ignore events follow the recognizer's results, so they are equal
    # too: compare against the same run fed at the pre-change chunk size.
    old_events, old_sent = run_listener(model, blocks(data, CHUNK_BYTES))
    assert without_levels(events) == without_levels(old_events)
    assert sent == old_sent


def test_the_short_final_block_reaches_the_recognizer(model, monkeypatch):
    """The 8320-byte tail is still passed through (today's END_OF_AUDIO behaviour)."""
    data = wav_bytes("phrase.wav")
    calls, results, events, sent = record_run(
        model, app_helpers.wav_chunks("phrase.wav"), monkeypatch)

    assert len(data) % CHUNK_BYTES == 8320
    assert calls[-1][0] == 8320
    assert results, "the short final block produced no result"
    assert "triggered" in [event["type"] for event in events]
    assert sent == ["alt+c"]


# ---- the stream's block size (the only fake: an allow-list recorder) --------

STREAM_API = ("samplerate", "blocksize", "dtype", "channels", "device",
              "callback", "finished_callback")


class RecordingStream:
    """Records RawInputStream's arguments and rejects anything the real one lacks."""

    opened = []

    def __init__(self, **kwargs):
        unexpected = sorted(set(kwargs) - set(STREAM_API))
        assert not unexpected, f"RawInputStream got unknown arguments: {unexpected}"
        self.kwargs = kwargs
        RecordingStream.opened.append(self)


def test_the_mic_stream_opens_with_a_1600_frame_block(monkeypatch):
    """blocksize 1600 (0.1 s) for the callback; the recognizer still gets 16000 bytes."""
    RecordingStream.opened = []
    monkeypatch.setattr(listener_module.sd, "RawInputStream", RecordingStream)
    run = Listener(events=queue.Queue(), send_key=app_helpers.Sender(),
                   audio_source=None, mic_device=None)
    audio = queue.Queue()

    source = run._open_source(audio, threading.Event())

    assert len(RecordingStream.opened) == 1
    kwargs = source.kwargs
    assert kwargs["blocksize"] == BLOCK_FRAMES
    assert kwargs["samplerate"] == 16000
    assert kwargs["dtype"] == "int16"
    assert kwargs["channels"] == 1
    assert kwargs["device"] is None
    # v3-23: PortAudio reports a device loss through this callback.
    assert callable(kwargs["finished_callback"])
    # The callback stays tiny: it only queues the block's bytes.
    kwargs["callback"](bytes(BLOCK_BYTES), BLOCK_FRAMES, None, None)
    assert audio.get_nowait() == bytes(BLOCK_BYTES)


# ---- the window: fast rise, slow fall --------------------------------------

class _QuietRun:
    """A listener thread that emits nothing until the controller stops it."""

    def __init__(self, stop_event):
        self.stop_event = stop_event

    def run(self):
        self.stop_event.wait(5.0)


def make_quiet_controller(settings_path, model):
    controller_module = app_helpers.tray_module("controller")

    def factory(config, events, stop_event):
        return _QuietRun(stop_event)

    controller = controller_module.AppController(
        settings_path=settings_path, listener_factory=factory)
    controller.use_model(model)
    return controller


@pytest.fixture(scope="session")
def meter_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def meter(tmp_path, model, meter_root):
    controller = make_quiet_controller(tmp_path / "settings.json", model)
    window = app_helpers.make_window(controller, root=meter_root)
    try:
        yield window, controller
    finally:
        app_helpers.discard_window(window, meter_root)
        app_helpers.close_controller(controller)


@pytest.mark.parametrize("render_name,bar_name", (
    ("_render_level", "level_bar"),
    ("_render_settings_level", "settings_level_bar"),
))
def test_the_meter_rises_at_once_and_falls_within_400_ms(meter, monkeypatch,
                                                         render_name, bar_name):
    """Both meters jump to a higher level and decay to a lower one in 4 drain ticks."""
    window_module = app_helpers.tray_module("window")
    window, controller = meter
    bar = getattr(window, bar_name)
    render = getattr(window, render_name)
    now = [100.0]
    monkeypatch.setattr(window_module, "_meter_clock", lambda: now[0],
                        raising=False)

    window._listening = True
    controller.level = 0.8
    render()
    assert bar.get() == pytest.approx(0.8, abs=1e-9), "the rise was not immediate"

    controller.level = 0.1
    drawn = []
    for _ in range(4):                    # 4 x 100 ms = the existing drain
        now[0] += 0.1
        render()
        drawn.append(bar.get())

    assert all(value >= 0.1 for value in drawn), drawn
    assert drawn == sorted(drawn, reverse=True), drawn
    assert drawn[0] > 0.25, "the fall happened in one jump"
    assert bar.get() == pytest.approx(0.1, abs=1e-9), drawn

    # And it stays settled: a fifth tick changes nothing.
    now[0] += 0.1
    render()
    assert bar.get() == pytest.approx(0.1, abs=1e-9)


def test_the_meter_is_off_at_once_when_listening_stops(meter):
    """Paused draws 0 / "off" on the very next tick, and a rise starts from zero."""
    window_module = app_helpers.tray_module("window")
    window, controller = meter

    window._listening = True
    controller.level = 0.6
    window._render_level()
    assert window.level_bar.get() == pytest.approx(0.6, abs=1e-9)

    window._listening = False
    window._render_level()
    assert window.level_bar.get() == 0
    assert window.level_db_label.cget("text") == window_module.LEVEL_OFF

    controller.level = 0.4
    window._listening = True
    window._render_level()
    assert window.level_bar.get() == pytest.approx(0.4, abs=1e-9)


def test_no_meter_timer_chain_while_hidden_or_on_another_tab(meter, monkeypatch):
    """No meter polling and no faster-than-drain job while the meter is off screen."""
    window_module = app_helpers.tray_module("window")
    window, controller = meter
    polls = []
    monkeypatch.setattr(window, "_render_meter",
                        lambda *args, **kwargs: polls.append(args))
    scheduled = []
    real_after = window.root.after

    def recording_after(ms, func=None, *args):
        scheduled.append(ms)
        if func is None:
            return real_after(ms)
        return real_after(ms, func, *args)

    monkeypatch.setattr(window.root, "after", recording_after)
    window._running = True

    window._listening = True
    controller.level = 0.5
    window.drain()                        # hidden: never mapped (L27)
    assert polls == []
    assert scheduled == [window_module.DRAIN_MS], scheduled

    scheduled.clear()
    window._visible = True
    window.current_tab = window_module.COMMANDS_TAB
    controller.level = 0.9
    window.drain()
    assert polls == []
    # Only the idle drain's own 100 ms job: a meter chain would be a faster one.
    assert all(ms >= window_module.DRAIN_MS for ms in scheduled), scheduled


def test_the_meter_tick_costs_under_the_budget(meter, monkeypatch):
    """One meter tick that REPAINTS: measured median < 10 ms, worst < 50 ms.

    Kept wall-clock budgets: a Tk paint has no event barrier that means the same
    thing. Measured idle median 3.829 / worst 6.910 ms, under 31 CPU hogs
    (cores-1) median 1.952 / worst 2.890 ms. The worst case stays asserted: 20
    hog runs were green (no flake), so Gate 1 note 3 keeps the worst bound
    instead of p90.
    """
    window_module = app_helpers.tray_module("window")
    window, controller = meter
    # A clock that advances one drain tick per render, so every call repaints
    # (alternating levels: a rise, then a fall of 0.1 s, then a rise again).
    now = [0.0]

    def clock():
        now[0] += 0.1
        return now[0]

    monkeypatch.setattr(window_module, "_meter_clock", clock, raising=False)
    window._listening = True
    controller.level = 0.2
    window._render_level()

    timings = []
    for index in range(60):
        controller.level = 0.9 if index % 2 else 0.2
        start = time.perf_counter()
        window._render_level()
        timings.append((time.perf_counter() - start) * 1000)

    timings.sort()
    median = timings[len(timings) // 2]
    worst = timings[-1]
    print(f"\nV2-06 meter tick: median {median:.3f} ms, "
          f"worst {worst:.3f} ms over {len(timings)} ticks")
    assert median < 10.0, f"median meter tick {median:.3f} ms"
    assert worst < 50.0, f"worst meter tick {worst:.3f} ms"
