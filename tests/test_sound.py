"""Sound on trigger (v2-04): a FIRED command plays one click on `vcv-sound`.

Everything is real except the sound itself: the real AppController, the real
Listener on the session's real Vosk model and the WAV fixtures, and an INJECTED
player that records its calls instead of playing (L27: a test never plays real
sound). The player is installed through `use_sound_player`, reached through a
guarded `getattr`, so a tree without the feature fails as a plain assertion and
never as a load error (L18).

The click itself: CPython's winsound "does not support playing from a memory
image asynchronously, so a combination of this flag [SND_MEMORY] and SND_ASYNC
will raise RuntimeError" (Python 3.12 docs, library/winsound.html, SND_MEMORY
note), so `SoundPlayer.play_click()` is a BLOCKING call and the controller must
run it on its own thread. The sleeping-player test measures that.
"""

import array
import threading
import time
import wave
import io

import pytest

import app_helpers

ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]


write_settings = app_helpers.write_settings


def make_controller(path, model, fixture):
    """A real AppController whose Listener decodes one WAV fixture."""
    controller_module = app_helpers.tray_module("controller")
    listener_module = app_helpers.tray_module("listener")

    def factory(config, events, stop_event):
        return listener_module.Listener(
            events=events, stop_event=stop_event, send_key=app_helpers.Sender(),
            audio_source=app_helpers.wav_chunks(fixture), model=model,
            commands=config.commands)

    return controller_module.AppController(settings_path=path,
                                           listener_factory=factory)


class RecordingPlayer:
    """The injected player: records the thread it ran on, never plays a sound."""

    def __init__(self, sleep=0.0, block=None):
        self.calls = []
        self.sleep = sleep
        self.block = block

    def play_click(self):
        self.calls.append(threading.current_thread().name)
        if self.block is not None:
            self.block.wait()
        if self.sleep:
            time.sleep(self.sleep)


class ExplodingPlayer:
    """A sound device that refuses: the controller logs it, once."""

    def __init__(self):
        self.calls = 0

    def play_click(self):
        self.calls += 1
        raise RuntimeError("no sound device")


def record(controller, sleep=0.0, block=None):
    """Install the recording player, or fail as a plain assertion (L18)."""
    seam = getattr(controller, "use_sound_player", None)
    if seam is None:
        pytest.fail("sound on trigger is not built yet", pytrace=False)
    player = RecordingPlayer(sleep, block=block)
    seam(player)
    return player


# ---- the regression ------------------------------------------------------

def test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once(tmp_path, model):
    """REGRESSION: V2_04_SOUND_REG - one fired phrase, one click, off the listener.

    The settings file asks for the click; the real Listener fires the real
    phrase fixture exactly once, and the player is called once, from the
    controller's own `vcv-sound` thread -- never from the recognition thread.
    """
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = make_controller(path, model, "phrase.wav")
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.last_trigger is not None,
                                      timeout=10)
        assert app_helpers.wait_until(lambda: bool(player.calls), timeout=5), (
            "the fired command played no click")
        # The fixture WAV ends in EOF, so the run is over once it stops: a
        # second, wrong, click would already have been queued by then.
        assert app_helpers.wait_until(lambda: not controller.listening,
                                      timeout=10)
    finally:
        app_helpers.close_controller(controller)

    assert player.calls == ["vcv-sound"]
    assert controller.sound_on_trigger is True


def test_the_switch_off_plays_nothing(tmp_path, model):
    """sound_on_trigger false (the default): the same fire, no player call."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=False)
    controller = make_controller(path, model, "phrase.wav")
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.last_trigger is not None,
                                      timeout=10)
        assert app_helpers.wait_until(lambda: not controller.listening,
                                      timeout=10)
        assert player.calls == []
    finally:
        app_helpers.close_controller(controller)


def test_a_cooldown_repeat_plays_nothing_extra(tmp_path, model):
    """The phrase twice inside the cooldown: one fire, one click."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = make_controller(path, model, "phrase_twice.wav")
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: len(controller.history) >= 2,
                                      timeout=10)
        outcomes = [entry["outcome"] for entry in controller.history]
        assert outcomes[0] == "fired"
        assert outcomes[1].startswith("ignored")
        assert app_helpers.wait_until(lambda: not controller.listening,
                                      timeout=10)
        assert player.calls == ["vcv-sound"]
    finally:
        app_helpers.close_controller(controller)


def test_an_ignored_event_plays_nothing(tmp_path, model):
    """An "ignored" event is not a fired command: no click."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = make_controller(path, model, "other.wav")
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        controller.events.put({"type": "ignored", "phrase": "discord clip that",
                               "hotkey": "alt+c", "confidence": 0.4,
                               "reason": "low-confidence"})
        assert app_helpers.wait_until(lambda: len(controller.history) == 1)
        assert app_helpers.wait_until(lambda: not controller.listening,
                                      timeout=10)
        assert controller.history[0]["outcome"].startswith("ignored")
        assert player.calls == []
    finally:
        app_helpers.close_controller(controller)


def test_a_blocked_player_does_not_delay_the_next_recognition(tmp_path, model):
    """A player held on an Event runs on `vcv-sound`; the listener moves on.

    Machine-independent: the first fire's player is blocked on an Event the
    TEST owns. If the click ran on the recognition path the second result of
    `phrase_twice.wav` (the cooldown repeat) could not be recorded until the
    test released the player; a correct controller records it while the player
    is still blocked. The old version compared the two history timestamps with
    a 0.5 s bound against a 2 s sleeping player.
    """
    release = threading.Event()
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = make_controller(path, model, "phrase_twice.wav")
    player = record(controller, block=release)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: bool(player.calls), timeout=10), (
            "the fired command never reached the player")
        assert not release.is_set()
        # The player is still blocked here: the second result must land anyway.
        assert app_helpers.wait_until(lambda: len(controller.history) >= 2,
                                      timeout=10), (
            "the next result waited for the blocked sound")
        assert not release.is_set(), "the player was released before the assert"
        entries = list(controller.history)
        assert entries[0]["outcome"] == "fired"
        assert entries[1]["outcome"].startswith("ignored")
        assert player.calls == ["vcv-sound"]
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_a_player_error_is_logged_once_and_never_breaks_the_dispatch(
        tmp_path, model):
    """A raising player: one error line, and the next event is still dispatched."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = make_controller(path, model, "other.wav")
    seam = getattr(controller, "use_sound_player", None)
    if seam is None:
        pytest.fail("sound on trigger is not built yet", pytrace=False)
    player = ExplodingPlayer()
    seam(player)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        for _ in range(2):
            controller.events.put({"type": "triggered", "phrase": "discord clip that",
                                   "hotkey": "alt+c", "confidence": 1.0})
        assert app_helpers.wait_until(lambda: player.calls == 2, timeout=5)
        controller.events.put({"type": "warning", "message": "after the sound"})
        assert app_helpers.wait_until(
            lambda: "after the sound" in controller.snapshot()["warnings"])
        sound_errors = [line for line in controller.errors
                        if line.startswith("sound: ")]
        assert len(sound_errors) == 1, controller.errors
    finally:
        app_helpers.close_controller(controller)


# ---- the WAV itself ------------------------------------------------------

def test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms():
    """REGRESSION: V2_07_SOUND_REG - a fired cue the user can actually hear.

    Measured on the user's PC (2026-12-05): the v2-04 cue (30 ms, 1 kHz,
    exp(-40t)) returned from PlaySound with no error and was NOT heard, while a
    400 ms 1 kHz tone at peak 0.5 played on the same endpoint WAS. Silence is
    not an error path here, so the cue is pinned by LENGTH: >= 120 ms, still a
    valid mono 16-bit WAV at the listener's rate, parseable by `wave`.
    """
    sounds = app_helpers.tray_module("sounds")
    data = sounds.click_wav()

    with wave.open(io.BytesIO(data), "rb") as handle:
        assert handle.getnchannels() == 1
        assert handle.getsampwidth() == 2
        assert handle.getframerate() == sounds.SAMPLE_RATE
        frames = handle.getnframes()
    duration_ms = frames / sounds.SAMPLE_RATE * 1000
    assert duration_ms >= 120.0, f"the cue is only {duration_ms:.1f} ms"
    assert len(data) == 44 + frames * 2        # the canonical WAV header is 44 B


def test_the_cue_has_no_click_at_its_edges_and_a_mid_peak():
    """Edges below 5% of full scale, peak 0.4-0.8: a blip, not a pop.

    The EDGES are asserted first on purpose: the old 30 ms cue already peaked at
    0.495 (measured by the investigator), so the peak range alone passes on the
    defect. A 5 ms LINEAR fade fails the edge bound at 6.4% FS; the raised-cosine
    fade this cue uses measures below it.
    """
    sounds = app_helpers.tray_module("sounds")
    data = sounds.click_wav()

    with wave.open(io.BytesIO(data), "rb") as handle:
        frames = handle.getnframes()
        samples = array.array("h", handle.readframes(frames))
    assert len(samples) == frames
    full_scale = 32767
    one_ms = max(1, round(sounds.SAMPLE_RATE * 0.001))

    head = max(abs(value) for value in samples[:one_ms]) / full_scale
    tail = max(abs(value) for value in samples[-one_ms:]) / full_scale
    assert head < 0.05, f"the cue starts at {head:.1%} of full scale"
    assert tail < 0.05, f"the cue ends at {tail:.1%} of full scale"

    peak = max(abs(value) for value in samples) / full_scale
    assert 0.4 <= peak <= 0.8, f"the cue peaks at {peak:.2f} of full scale"


def test_click_wav_is_byte_identical_after_the_tone_refactor():
    """The v2-07 fired-command cue keeps its exact bytes (measured 2026-12-07).

    `tone_wav()` must be a pure extraction: the same 4844 bytes / 2400 frames
    and the same sha256 as before the refactor. This test passes pre-fix too;
    it guards the refactor, not the feature.
    """
    import hashlib

    sounds = app_helpers.tray_module("sounds")
    assert hashlib.sha256(sounds.click_wav()).hexdigest() == (
        "361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0")
