"""The pause/resume audio cue of the global hotkey (v3-14).

The real AppController, the real settings rule and an INJECTED `hotkey_factory`
plus an INJECTED sound player: the suite never calls the real RegisterHotKey and
never plays real audio (L27/L42). The cue must fire ONLY on the global hotkey
(the tray item and the header switch share toggle()), so the first test drives
the callback the controller hands to the hotkey factory.

`sounds` is reached through `getattr` and the controller through its existing
`use_sound_player` seam, so a tree without the feature fails as a plain
assertion (L18), never as a load error.
"""

import threading

import pytest

import app_helpers
import listener

try:
    import global_hotkey
except Exception:                      # noqa: BLE001 - a tree without the module
    global_hotkey = None


ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]


def require_hotkey_module():
    assert global_hotkey is not None, "global_hotkey.py is not built yet"
    return global_hotkey


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger):
        self.hotkey = hotkey
        self.on_trigger = on_trigger
        self.start_calls = 0
        self.stop_calls = 0
        self.registered = False

    def start(self):
        self.start_calls += 1
        self.registered = True
        return True, None

    def stop(self):
        self.stop_calls += 1
        self.registered = False

    def fire(self):
        """Deliver the trigger exactly as GlobalHotkey's loop would."""
        self.on_trigger()


class RecordingCuePlayer:
    """The injected player: records the cue names and the thread, never plays."""

    def __init__(self):
        self.calls = []
        self.threads = []

    def _record(self, name):
        self.calls.append(name)
        self.threads.append(threading.current_thread().name)

    def play_click(self):
        self._record("click")

    def play_pause(self):
        self._record("pause")

    def play_resume(self):
        self._record("resume")


def build_controller(path, model):
    """A real AppController with BOTH seams injected, no OS hotkey, no mic."""
    controller_module = app_helpers.tray_module("controller")
    made = []
    starts = []

    def listener_factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands, mic_device=config.mic_device)

    def hotkey_factory(hotkey, on_trigger):
        # The real contract first: only a string the real parser accepts.
        require_hotkey_module().parse_pause_hotkey(hotkey)
        item = FakeHotkey(hotkey, on_trigger)
        made.append(item)
        return item

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=hotkey_factory)
    controller.use_model(model)
    return controller, made, starts


def record(controller):
    """Install the recording player, or fail as a plain assertion (L18)."""
    seam = getattr(controller, "use_sound_player", None)
    if seam is None:
        pytest.fail("the sound player seam is not built yet", pytrace=False)
    player = RecordingCuePlayer()
    seam(player)
    return player


def test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue(
        tmp_path, model):
    """REGRESSION: V3_14_PAUSE_CUE_REG - in-game state feedback.

    sound_on_trigger=True: firing the global pause hotkey from listening ->
    paused calls play_pause(), and paused -> listening calls play_resume(), each
    on `vcv-sound` (never on the trigger thread). Pre-fix the callback is plain
    toggle(), so no player method is ever called and the first `calls` assertion
    fails.
    """
    path = app_helpers.write_settings(
        tmp_path / "settings.json", commands=ONE_COMMAND,
        pause_hotkey="ctrl+alt+p", sound_on_trigger=True)
    controller, made, starts = build_controller(path, model)
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(made) == 1, "the pause hotkey was not registered"
        assert made[0].registered is True

        made[0].fire()
        assert app_helpers.wait_until(lambda: not controller.listening)
        assert app_helpers.wait_until(lambda: player.calls == ["pause"]), (
            f"pause played {player.calls!r}")

        made[0].fire()
        assert app_helpers.wait_until(lambda: controller.listening)
        assert app_helpers.wait_until(
            lambda: player.calls == ["pause", "resume"]), (
                f"resume played {player.calls!r}")
        assert player.threads == ["vcv-sound", "vcv-sound"]
    finally:
        app_helpers.close_controller(controller)


def test_the_switch_off_plays_no_pause_or_resume_cue(tmp_path, model):
    """sound_on_trigger=False (the default): the same toggles, no player call."""
    path = app_helpers.write_settings(
        tmp_path / "settings.json", commands=ONE_COMMAND,
        pause_hotkey="ctrl+alt+p", sound_on_trigger=False)
    controller, made, starts = build_controller(path, model)
    player = record(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        made[0].fire()
        assert app_helpers.wait_until(lambda: not controller.listening)
        made[0].fire()
        assert app_helpers.wait_until(lambda: controller.listening)
        assert player.calls == []
    finally:
        app_helpers.close_controller(controller)


def test_the_rising_and_falling_wavs_are_distinct_150_ms_cues():
    """Two valid 150 ms WAVs, different bytes, and the pitch moves the right way.

    The zero crossings of the second half against the first half measure the
    direction: the rising cue's second note is the higher one (more crossings),
    the falling cue's second note the lower one.
    """
    sound_module = app_helpers.tray_module("sounds")
    builders = {}
    for name in ("click_wav", "resume_wav", "pause_wav"):
        builder = getattr(sound_module, name, None)
        if builder is None:
            pytest.fail(f"{name} is not built yet", pytrace=False)
        builders[name] = builder
    import io
    import array
    import wave

    def read(data):
        with wave.open(io.BytesIO(data), "rb") as handle:
            assert handle.getnchannels() == 1
            assert handle.getsampwidth() == 2
            assert handle.getframerate() == sound_module.SAMPLE_RATE
            frames = handle.getnframes()
            samples = array.array("h", handle.readframes(frames))
        return frames, samples

    def crossings(part):
        return sum(1 for left, right in zip(part, part[1:])
                   if (left < 0) != (right < 0))

    wavs = {name: builder() for name, builder in builders.items()}
    assert len(set(wavs.values())) == 3, "the three cues are not distinct bytes"
    frames, resume = read(wavs["resume_wav"])
    assert frames == int(sound_module.SAMPLE_RATE * 0.150)
    half = len(resume) // 2
    resume_halves = (crossings(resume[:half]), crossings(resume[half:]))
    assert resume_halves[1] > resume_halves[0], resume_halves

    _, pause = read(wavs["pause_wav"])
    half = len(pause) // 2
    pause_halves = (crossings(pause[:half]), crossings(pause[half:]))
    assert pause_halves[1] < pause_halves[0], pause_halves
