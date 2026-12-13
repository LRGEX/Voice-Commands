"""Microphone auto-reconnect (v3-23, user I56).

A USB/wireless headset that is unplugged, switched off or out of range stops the
stream with a PortAudio failure. The listener classifies that as RECOVERABLE, and
the controller polls `reinitialize_audio` / `input_device_names` (both INJECTED
here: the real functions are never reached) until the configured microphone is
back, then resumes listening by itself.

No test opens a microphone: every Listener subclass below overrides
`_open_source` with a plain fake stream, and the controller seams replace
`reinitialize_audio` and `input_device_names`. Barriers are `threading.Event`s,
never fixed sleeps (tests/app_helpers.py:live listener/thread helpers). The
pre-fix tree has no `reconnecting` key at all, so the regression's first
assertion is a plain boolean (L18/RL10).
"""

import dataclasses
import queue
import threading

import pytest

import app_helpers
import listener as listener_module
from listener import Listener

WAITING = "Waiting for microphone\u2026"
RECONNECT_THREAD = "vcv-reconnect"


class FakeStream:
    """A minimal input stream: `active` is the ONE death signal run() reads.

    Mirrors the installed sounddevice RawInputStream API
    (%APPDATA%\\Python\\Python312\\site-packages\\sounddevice.py:1022-1035):
    `active` is False once the stream stops on its own (a removed device).
    `__enter__`/`__exit__` keep the `with self._open_source(...)` contract.
    """

    def __init__(self):
        self.active = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.active = False
        return False

    def kill(self):
        """Simulate the device disappearing (PortAudio ends the stream)."""
        self.active = False


class DropListener(Listener):
    """A real Listener whose microphone is `FakeStream` instead of PortAudio."""

    def __init__(self, stream, **kwargs):
        super().__init__(**kwargs)
        self._fake_stream = stream

    def _open_source(self, audio, source_done):
        return self._fake_stream


class PermanentListener:
    """A run that fails for a reason a retry cannot fix (missing model etc.)."""

    def __init__(self, events, stop_event):
        self.events = events
        self.stop_event = stop_event

    def run(self):
        self.events.put({"type": "error",
                         "message": "no enabled command: enable at least one"})
        self.events.put({"type": "stopped"})


class MicSeams:
    """The injected microphone seams of the reconnect loop, recording calls."""

    def __init__(self):
        self.present = threading.Event()
        self.reinitialize_calls = 0
        self.listener_alive_at_reinit = []

    def reinitialize(self):
        self.reinitialize_calls += 1
        # The previous run's `vcv-listener` thread must be gone: PortAudio may
        # never be re-initialized under an open stream.
        self.listener_alive_at_reinit.append(bool(app_helpers.listener_threads()))

    def list_devices(self):
        return ["Headset Mic (USB)"] if self.present.is_set() else []


def drop_factory(model, sender, streams, used):
    """A listener_factory handing out FakeStream backing, recording each one."""
    def factory(config, events, stop_event):
        stream = streams.pop(0)
        used.append(stream)
        return DropListener(stream, events=events, stop_event=stop_event,
                            send_key=sender, model=model,
                            commands=config.commands)
    return factory


class OpenFailListener(Listener):
    """A real Listener whose microphone is gone BEFORE the stream opens.

    `sd.RawInputStream(...)` raises `sd.PortAudioError` for an unplugged device
    (listener.py:539-543 in the pre-fix tree); this subclass raises the same
    class so the classification is exercised without any PortAudio call.
    """

    def __init__(self, events, stop_event, model, config):
        super().__init__(events=events, stop_event=stop_event,
                         send_key=app_helpers.Sender(), model=model,
                         commands=config.commands)

    def _open_source(self, audio, source_done):
        raise listener_module.sd.PortAudioError("Device unavailable [-9985]")


class FinishedStream:
    """The allow-list fake `sd.RawInputStream` for the finished_callback path.

    `finished_callback` is the real API's device-loss signal
    (sounddevice.py:936-948); `active` mirrors sounddevice.py:1022-1035.
    """

    opened = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.active = True
        FinishedStream.opened.append(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.active = False
        return False


class WindDownListener:
    """Emits a recoverable error, then blocks BEFORE its thread returns.

    Models the measured window the audit reproduced: the dispatcher has already
    recorded the recoverable error (controller._handle) while the run's end
    (controller._note_end) is still ahead, so no poll is armed yet.
    """

    def __init__(self, events, release):
        self.events = events
        self.release = release
        # A stop budget that expires calls `listener.stop_event.set()`; the real
        # drop listener has one (never used here: the run ends via `release`).
        self.stop_event = threading.Event()

    def run(self):
        self.events.put({"type": "error",
                         "message": "Input device unavailable [-9985]",
                         "recoverable": True})
        self.events.put({"type": "stopped"})
        self.release.wait(timeout=10.0)


def make_reconnect_controller(settings_path, model, factory, **seams):
    """A real AppController with the v3-23 seams, or the pre-fix constructor.

    The `try/except TypeError` keeps the fail-before run an ASSERTION: the old
    constructor rejects the new keywords instead of the test failing to build
    its subject (L18).
    """
    controller_module = app_helpers.tray_module("controller")
    try:
        controller = controller_module.AppController(
            settings_path=settings_path, listener_factory=factory, **seams)
    except TypeError:
        controller = controller_module.AppController(
            settings_path=settings_path, listener_factory=factory)
    if hasattr(controller, "use_model"):
        controller.use_model(model)          # never load a second Vosk model
    return controller


def reconnect_threads():
    return [thread for thread in threading.enumerate()
            if thread.name == RECONNECT_THREAD and thread.is_alive()]


def make_wind_down_controller(tmp_path, model):
    """A controller whose FIRST run errors recoverably and blocks before ending."""
    path = app_helpers.write_settings(tmp_path / "settings.json")
    seams = MicSeams()
    release = threading.Event()
    calls = []
    streams = []
    handled = threading.Event()

    def factory(config, events, stop_event):
        calls.append(config)
        if len(calls) == 1:
            return WindDownListener(events, release)
        stream = FakeStream()
        streams.append(stream)
        return DropListener(stream, events=events, stop_event=stop_event,
                            send_key=app_helpers.Sender(), model=model,
                            commands=config.commands)

    controller = make_reconnect_controller(
        path, model, factory, reinitialize_audio=seams.reinitialize,
        list_input_devices=seams.list_devices, reconnect_interval=0.02)

    def watch():
        # The dispatcher notifies AFTER _handle, so this is set once the
        # recoverable error is recorded and the run's end is still ahead.
        if controller.state == "error":
            handled.set()

    controller.subscribe(watch)
    return controller, seams, release, calls, handled


def drained(window, predicate, timeout=10.0):
    """Drain on the main thread until `predicate()` holds."""
    def check():
        window.drain()
        return predicate()

    return app_helpers.wait_until(check, timeout=timeout, step=0.02)


def snapshot_flag(controller):
    """`snapshot()["reconnecting"]`, False when the key does not exist yet."""
    return controller.snapshot().get("reconnecting") is True


@pytest.fixture
def reconnect(tmp_path, model):
    """A controller whose streams and microphone seams the test drives."""
    path = app_helpers.write_settings(tmp_path / "settings.json")
    seams = MicSeams()
    streams = [FakeStream(), FakeStream(), FakeStream()]
    used = []
    started = []

    sender = app_helpers.Sender()
    base = drop_factory(model, sender, streams, used)

    def factory(config, events, stop_event):
        started.append(config)
        return base(config, events, stop_event)

    controller = make_reconnect_controller(
        path, model, factory, reinitialize_audio=seams.reinitialize,
        list_input_devices=seams.list_devices, reconnect_interval=0.02)
    try:
        yield controller, seams, used, started, path
    finally:
        app_helpers.close_controller(controller)


def test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels(reconnect):
    """REGRESSION: V323_REG -- a gone mic reconnects by itself; Pause cancels it.

    Pre-fix nothing polls: `snapshot()["reconnecting"]` does not exist and the
    controller stays in STATE_ERROR forever after the stream dies, so the first
    wait fails as an assertion -- never a load error.
    """
    controller, seams, used, started, _ = reconnect

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")

    # (a) the microphone disappears while listening.
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "a recoverable PortAudio failure never entered the reconnecting state"
    assert app_helpers.wait_until(lambda: seams.reinitialize_calls >= 1), \
        "the poll never re-read PortAudio"
    assert seams.listener_alive_at_reinit and not any(seams.listener_alive_at_reinit), \
        "reinitialize_audio ran while the previous listener was still alive"

    # The device is still missing: no restart yet (one poll at a time).
    assert controller.listening is False
    assert len(app_helpers.listener_threads()) == 0

    # The microphone comes back: the controller resumes listening with no click.
    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True), \
        "the listener did not restart after the microphone returned"
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), \
        "the restarted listener thread never appeared"
    assert len(started) == 2, "the reconnect start count is not exactly one"

    # A SECOND disconnect, then the user pauses: reconnect is cancelled for good.
    used[1].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
    assert controller.stop_listener() is True
    assert snapshot_flag(controller) is False
    assert reconnect_threads() == []
    assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
    assert len(started) == 2, "a pause must never be turned into a new start"
    assert len(app_helpers.listener_threads()) == 0


def test_a_permanent_error_never_starts_the_reconnect_loop(tmp_path, model):
    """(b) missing model / no enabled command is not a recoverable mic failure."""
    controller_module = app_helpers.tray_module("controller")
    seams = MicSeams()

    def factory(config, events, stop_event):
        return PermanentListener(events, stop_event)

    path = app_helpers.write_settings(tmp_path / "settings.json")
    controller = make_reconnect_controller(
        path, model, factory,
        reinitialize_audio=seams.reinitialize,
        list_input_devices=seams.list_devices, reconnect_interval=0.02)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert app_helpers.wait_until(
            lambda: app_helpers.listener_threads() == [])
        assert snapshot_flag(controller) is False
        assert reconnect_threads() == []
        assert seams.reinitialize_calls == 0, \
            "a permanent error must not poll the microphone"
        assert controller_module.STATE_ERROR == controller.state
    finally:
        app_helpers.close_controller(controller)


def test_a_portaudio_open_failure_reconnects_when_the_mic_returns(tmp_path,
                                                                 model):
    """sd.PortAudioError while OPENING the stream is recoverable too (gate 1 note 6)."""
    path = app_helpers.write_settings(tmp_path / "settings.json")
    seams = MicSeams()
    streams = [FakeStream()]
    used = []
    started = []
    state = {"fail": True}
    base = drop_factory(model, app_helpers.Sender(), streams, used)

    def factory(config, events, stop_event):
        started.append(config)
        if state["fail"]:
            state["fail"] = False
            return OpenFailListener(events, stop_event, model, config)
        return base(config, events, stop_event)

    controller = make_reconnect_controller(
        path, model, factory, reinitialize_audio=seams.reinitialize,
        list_input_devices=seams.list_devices, reconnect_interval=0.02)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a PortAudioError on OPEN was not classified as recoverable"
        assert app_helpers.wait_until(lambda: seams.reinitialize_calls >= 1)
        assert seams.listener_alive_at_reinit and not any(
            seams.listener_alive_at_reinit)
        assert "Device unavailable [-9985]" in (controller.message or "")

        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after an OPEN failure cleared"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert len(started) == 2
    finally:
        app_helpers.close_controller(controller)


def test_finished_callback_marks_the_stream_dead_and_recoverable(
        monkeypatch, model):
    """The real device-loss signal: finished_callback -> _stream_finished -> dead.

    `tests/test_smooth_meter.py` only pins that the callback stays callable;
    this drives it, so removing the wiring would fail here (gate 1 note 6).
    """
    FinishedStream.opened = []
    monkeypatch.setattr(listener_module.sd, "RawInputStream", FinishedStream)
    events = queue.Queue()
    run = Listener(events=events, send_key=app_helpers.Sender(),
                   audio_source=None, mic_device=None, model=model)
    thread = threading.Thread(target=run.run, daemon=True)
    thread.start()
    try:
        assert app_helpers.wait_until(lambda: FinishedStream.opened)
        stream = FinishedStream.opened[0]
        finished = stream.kwargs["finished_callback"]
        assert run._stream_dead(stream) is False
        finished()                    # PortAudio ends the stream itself
        assert run._stream_finished is not None and run._stream_finished.is_set()
        assert run._stream_dead(stream) is True
        thread.join(timeout=5)
        assert not thread.is_alive(), "run() never noticed the dead stream"
    finally:
        run.stop_event.set()
        thread.join(timeout=5)
    drained = []
    while True:
        try:
            drained.append(events.get_nowait())
        except queue.Empty:
            break
    errors = [event for event in drained if event["type"] == "error"]
    assert len(errors) == 1, errors
    assert errors[0].get("recoverable") is True
    assert "stopped unexpectedly" in errors[0]["message"]


def test_a_ui_only_apply_keeps_auto_reconnect_armed(reconnect):
    """A benign settings save while listening must not disable the retry.

    apply_settings cancels a pending poll first; before the v3-23 audit fix it
    also left `_allow_reconnect` False for a run that needed no restart, so the
    NEXT disconnect stayed in STATE_ERROR forever.
    """
    controller, seams, used, started, _ = reconnect

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    applied = dataclasses.replace(controller.settings,
                                  sound_on_trigger=not controller.settings.sound_on_trigger)
    assert controller.apply_settings(applied) == (True, None)
    assert controller.listening is True

    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "a UI-only apply disabled auto-reconnect for the surviving run"
    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True)
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert len(started) == 2


def test_a_disconnect_during_a_settings_apply_keeps_auto_reconnect(reconnect,
                                                                  monkeypatch):
    """A run that dies DURING apply_settings must still reconnect (audit major).

    apply_settings cancels the pending poll and disarms on entry. When the
    stream dies inside `settings.save`, the final block used to see
    `listening is False` and clear the flags, leaving state=error forever --
    the pre-fix symptom this item exists to remove.
    """
    controller, seams, used, started, _ = reconnect
    controller_module = app_helpers.tray_module("controller")

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    real_save = controller_module.settings.save

    def save_during_disconnect(new_settings, settings_path):
        used[0].kill()
        assert app_helpers.wait_until(
            lambda: app_helpers.listener_threads() == []), \
            "the listener did not notice the disconnect during the apply"
        return real_save(new_settings, settings_path)

    monkeypatch.setattr(controller_module.settings, "save",
                        save_during_disconnect)
    applied = dataclasses.replace(
        controller.settings,
        sound_on_trigger=not controller.settings.sound_on_trigger)
    assert controller.apply_settings(applied) == (True, None)
    assert controller.listening is False
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "a disconnect during apply left the controller in STATE_ERROR for good"

    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True), \
        "the listener did not restart after the microphone returned"
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert len(started) == 2


def test_toggle_while_reconnecting_cancels_and_never_restarts(reconnect):
    """(c) the global pause hotkey / Listening switch cancels the pending poll."""
    controller, seams, used, started, _ = reconnect

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller))

    assert controller.toggle() is False
    assert snapshot_flag(controller) is False
    assert reconnect_threads() == []
    assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])

    # The device returns AFTER the pause: nothing may start again.
    seams.present.set()
    assert reconnect_threads() == []
    assert controller.listening is False
    assert app_helpers.listener_threads() == []
    assert len(started) == 1


def test_exit_cancels_and_joins_the_reconnect_thread(reconnect):
    """(d) exit() leaves no `vcv-reconnect` (or listener) thread behind."""
    controller, seams, used, started, _ = reconnect

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller))

    controller.exit()

    assert snapshot_flag(controller) is False
    assert reconnect_threads() == [], "exit leaked a vcv-reconnect thread"
    assert app_helpers.listener_threads() == []
    assert len(started) == 1


@pytest.fixture(scope="module")
def reconnect_ui(shared_root, model, tmp_path_factory):
    """ONE real StatusWindow + one tray icon on the shared root (L68)."""
    folder = tmp_path_factory.mktemp("v323-ui")
    path = app_helpers.write_settings(folder / "settings.json")
    seams = MicSeams()
    streams = [FakeStream()]
    used = []
    sender = app_helpers.Sender()
    controller = make_reconnect_controller(
        path, model, drop_factory(model, sender, streams, used),
        reinitialize_audio=seams.reinitialize,
        list_input_devices=seams.list_devices, reconnect_interval=0.02)
    window = app_helpers.make_window(controller, root=shared_root)
    tray = app_helpers.make_tray(controller)
    try:
        yield controller, window, tray, seams, used
    finally:
        tray.stop()
        app_helpers.close_controller(controller)
        app_helpers.discard_window(window, shared_root)


def test_the_ui_and_the_tray_say_they_wait_for_the_microphone(reconnect_ui):
    """(e) banner, header subtitle and tray tooltip show the waiting line."""
    controller, window, tray, seams, used = reconnect_ui

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller))

    assert drained(window, lambda: any(WAITING in text
                                       for text in window.banner_texts))
    error = [banner for banner in window.banners if banner["kind"] == "bad"]
    assert error and error[0]["retry"] is not None, "Try again must stay usable"
    assert drained(window, lambda: window.header_subtitle.cget("text") == WAITING)

    tray.refresh()
    assert WAITING in tray.icon.title, tray.icon.title

    # Leave the module fixtures paused, not reconnecting.
    assert controller.stop_listener() is True
    assert snapshot_flag(controller) is False


@pytest.mark.parametrize("action", ["apply-ui", "apply-full", "refresh"])
def test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed(
        reconnect, action):
    """REGRESSION: V323_REG -- a settings apply / device refresh keeps the poll.

    apply_settings and refresh_input_devices cancel the waiting `vcv-reconnect`
    poll on entry. Before this fix they never re-armed it while the controller
    was ALREADY waiting (listening is False in that state), so a theme save, a
    mic change or opening the picker left state=error, reconnecting=False and no
    poll forever -- only "Try again" recovered. The user never paused, so the
    reconnect must survive the call and still restart listening when the
    microphone returns.
    """
    controller, seams, used, started, _ = reconnect

    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "the disconnect never entered the reconnecting state"

    if action == "refresh":
        names, message = controller.refresh_input_devices()
        assert names == []
        assert message is None
    else:
        if action == "apply-ui":
            applied = dataclasses.replace(
                controller.settings,
                sound_on_trigger=not controller.settings.sound_on_trigger)
        else:
            applied = dataclasses.replace(controller.settings,
                                          mic_device="Headset Mic (USB)")
        assert controller.apply_settings(applied) == (True, None)

    assert controller.listening is False
    assert snapshot_flag(controller) is True, \
        f"{action} disarmed auto-reconnect while the user had not paused"

    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True), \
        f"the listener did not restart after {action} while reconnecting"
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert app_helpers.wait_until(lambda: reconnect_threads() == [])
    assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), \
        f"{action} never restarted the listener thread"
    assert len(started) == 2, f"{action} started more than the one reconnect run"

    # A user pause (stop_listener) stays final: a later apply or refresh must
    # NOT bring the poll back (the user asked for paused).
    used[1].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
    assert controller.stop_listener() is True
    applied = dataclasses.replace(
        controller.settings,
        sound_on_trigger=not controller.settings.sound_on_trigger)
    assert controller.apply_settings(applied) == (True, None)
    assert snapshot_flag(controller) is False, \
        "apply_settings armed a poll the user had paused"
    controller.refresh_input_devices()
    assert snapshot_flag(controller) is False, \
        "refresh_input_devices armed a poll the user had paused"
    assert reconnect_threads() == []
    assert len(started) == 2


def test_V323_REG_apply_save_failure_while_reconnecting_keeps_the_poll_armed(
        reconnect, monkeypatch):
    """REGRESSION: V323_REG -- a failed settings save must not disarm the poll.

    apply_settings cancels the waiting `vcv-reconnect` on entry. Its
    `settings.save` OSError early return used to skip the re-arm completely, so
    a save failure while the user was only waiting for the microphone left
    state=error, reconnecting=False and no poll (v3-23 audit major). The user
    never paused, so the poll must survive the failed call and still restart
    listening when the microphone returns.
    """
    import settings as settings_module

    controller, seams, used, started, _ = reconnect
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "the disconnect never entered the reconnecting state"

    def failing_save(new_settings, settings_path):
        raise OSError("the disk is gone")

    monkeypatch.setattr(settings_module, "save", failing_save)
    applied = dataclasses.replace(
        controller.settings,
        sound_on_trigger=not controller.settings.sound_on_trigger)
    ok, message = controller.apply_settings(applied)
    assert ok is False
    assert "could not save the settings" in message

    assert controller.listening is False
    assert snapshot_flag(controller) is True, \
        "a failed settings save disarmed auto-reconnect for a waiting microphone"

    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True), \
        "the listener did not restart after a failed apply while reconnecting"
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert app_helpers.wait_until(lambda: reconnect_threads() == [])
    assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), \
        "the listener thread never restarted after a failed apply"
    assert len(started) == 2


def test_V323_REG_refresh_failure_while_reconnecting_keeps_the_poll_armed(
        reconnect):
    """REGRESSION: V323_REG -- a raising refresh seam must not disarm the poll.

    refresh_input_devices cancels the waiting `vcv-reconnect` on entry and calls
    the re-init seam BEFORE its re-arm block. A raising seam therefore used to
    leave the poll cancelled and disarmed forever (v3-23 audit major). The
    exception still reaches the caller, but the poll must stay armed for a user
    who never paused.
    """
    controller, seams, used, started, _ = reconnect
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    used[0].kill()
    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
        "the disconnect never entered the reconnecting state"

    def failing_reinitialize():
        raise RuntimeError("PortAudio is unavailable")

    controller._reinitialize_audio = failing_reinitialize
    with pytest.raises(RuntimeError):
        controller.refresh_input_devices()

    assert snapshot_flag(controller) is True, \
        "a failed device refresh disarmed auto-reconnect for a waiting microphone"

    controller._reinitialize_audio = seams.reinitialize
    seams.present.set()
    assert app_helpers.wait_until(lambda: controller.listening is True), \
        "the listener did not restart after a failed refresh while reconnecting"
    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
    assert app_helpers.wait_until(lambda: reconnect_threads() == [])
    assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), \
        "the listener thread never restarted after a failed refresh"
    assert len(started) == 2


def test_V323_REG_apply_during_the_wind_down_window_keeps_the_poll_armed(
        tmp_path, model):
    """REGRESSION: V323_REG -- an apply between the error event and the run's end.

    The dispatcher records a recoverable error while the listener thread is
    still alive (_note_end has not run yet), so nothing has armed the poll.
    apply_settings used to cancel the poll and then CLEAR `_recoverable_error`
    in its `listening` branch; the run's end then saw a disarmed controller, so
    state=error stuck forever and only "Try again" recovered (v3-23 audit
    major). The user never paused: the run's own end must arm the poll.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the apply window could be entered"
        assert snapshot_flag(controller) is False

        applied = dataclasses.replace(
            controller.settings,
            sound_on_trigger=not controller.settings.sound_on_trigger)
        assert controller.apply_settings(applied) == (True, None)
        assert controller.listening is True, \
            "a UI-only apply must not stop the winding-down run"

        release.set()
        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "an apply during the wind-down window disarmed auto-reconnect for good"
        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert len(calls) == 2
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_try_again_during_the_wind_down_window_keeps_the_poll_armed(
        tmp_path, model):
    """REGRESSION: V323_REG -- "Try again" between the error event and the run's end.

    start_listener cancels the poll; while the previous run is still winding
    down the start is REFUSED (a second listener would press the hotkeys
    twice), and that refusal used to leave the poll disarmed for good
    (v3-23 audit minor). The user asked to listen, so the poll must be armed
    again and restart once that run is gone and the microphone is back.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the apply window could be entered"
        assert snapshot_flag(controller) is False

        assert controller.start_listener() is False, \
            "a run still winding down must refuse a second listener"

        release.set()
        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a refused Try again disarmed auto-reconnect for good"
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert len(calls) == 2
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_try_again_when_the_refused_run_ends_keeps_the_poll_armed(
        tmp_path, model):
    """REGRESSION: V323_REG -- "Try again" with the run ending in the refusal gap.

    The existing wind-down test releases the run only after start_listener has
    returned. Here the run exits INSIDE the refusal, after `_start_locked` has
    decided and while start_listener still has to restore the policy flags: its
    `_note_end` runs first, sees the cleared flags and does not arm, and the
    later restore armed nothing. state=error stayed with reconnecting=False and
    no poll forever (v3-23 audit major). The user asked to listen, so the poll
    must be armed by the restore itself.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    real_start_locked = controller._start_locked
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the refusal gap could be entered"
        assert snapshot_flag(controller) is False

        def start_locked_ending_the_run(config=None):
            started = real_start_locked(config)
            if not started:
                # End the winding-down run BEFORE start_listener restores the
                # flags: `_note_end` must run on the disarmed controller.
                release.set()
                assert app_helpers.wait_until(
                    lambda: app_helpers.listener_threads() == []), \
                    "the refused run never exited inside the start attempt"
            return started

        controller._start_locked = start_locked_ending_the_run
        assert controller.start_listener() is False, \
            "a run still winding down must refuse a second listener"

        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a run ending in the refusal gap disarmed auto-reconnect for good"
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert app_helpers.wait_until(lambda: reconnect_threads() == [])
        assert len(calls) == 2
    finally:
        controller._start_locked = real_start_locked
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed(
        tmp_path, model):
    """REGRESSION: V323_REG -- a refused stop inside refresh_input_devices.

    refresh_input_devices cancels the poll on entry, then returns early when
    `_stop_locked` cannot stop a still-winding-down recoverable run. That early
    return restored the policy flags only for `was_reconnecting`; with the
    recoverable error recorded but `reconnecting=False` the flags stayed
    cleared and the run's end (`_note_end`) therefore never armed the poll
    (v3-23 audit minor). The user never paused.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    real_stop_locked = controller._stop_locked
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the refresh window could be entered"
        assert snapshot_flag(controller) is False

        # The stop budget is refused, exactly as a run that ignores its stop
        # event for longer than JOIN_TIMEOUT: the real _stop_locked clears
        # `listening` before the join and keeps the run registered when the
        # budget is exceeded, so the early return is taken.
        def refusing_stop_locked():
            with controller._run_lock:
                controller.listening = False
            return False

        controller._stop_locked = refusing_stop_locked
        names, message = controller.refresh_input_devices()
        assert message == "could not restart, try again"

        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a refused refresh stop disarmed auto-reconnect for good"
        release.set()
        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert len(calls) == 2
    finally:
        controller._stop_locked = real_stop_locked
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed(
        tmp_path, model, monkeypatch):
    """REGRESSION: V323_REG -- the run ends INSIDE the settings save.

    The other wind-down test keeps the run alive until apply_settings returns.
    Here `settings.save` releases the run and waits for its thread to exit, so
    `_note_end` runs inside the apply: after the entry cancel cleared both
    policy flags, the final block restored `_allow_reconnect` but not the
    recoverable error it had just cancelled, so state=error stayed with
    reconnecting=False forever (v3-23 audit major). The user never paused.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    controller_module = app_helpers.tray_module("controller")
    real_save = controller_module.settings.save
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the apply window could be entered"
        assert snapshot_flag(controller) is False

        def save_ending_the_run(new_settings, settings_path):
            release.set()
            assert app_helpers.wait_until(
                lambda: app_helpers.listener_threads() == []), \
                "the winding-down run never exited inside the apply"
            return real_save(new_settings, settings_path)

        monkeypatch.setattr(controller_module.settings, "save",
                            save_ending_the_run)
        applied = dataclasses.replace(
            controller.settings,
            sound_on_trigger=not controller.settings.sound_on_trigger)
        assert controller.apply_settings(applied) == (True, None)
        assert controller.listening is False, \
            "the run ended inside the apply and must not be listening"

        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a run ending inside the apply disarmed auto-reconnect for good"
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert len(calls) == 2
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_reinit_waits_for_the_listener_thread_to_exit(reconnect):
    """REGRESSION: V323_REG -- no PortAudio re-init under a live listener thread.

    The run's end (`_note_end`) used to null `_listener_thread` while its own
    thread still had to call `_notify`, so a poll armed by the earlier error
    event saw "no listener" and re-initialized PortAudio under the still-live
    thread (v3-23 audit major, the flaky regression). A subscriber blocks the
    listener's last `_notify` with an Event: the re-init must not happen until
    that thread has exited.
    """
    controller, seams, used, started, _ = reconnect
    blocked = threading.Event()
    release = threading.Event()

    def slow_subscriber():
        if threading.current_thread().name == "vcv-listener":
            blocked.set()
            release.wait(timeout=10.0)

    controller.subscribe(slow_subscriber)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        used[0].kill()
        assert blocked.wait(timeout=10.0), \
            "the listener never reached its final notify"

        # The run's handle must still name this LIVE thread (`_note_end` used to
        # null it before calling _notify, which made the poll believe no
        # listener was left). The device is still absent, so the poll keeps
        # coming round; it must see the live listener thread and NOT
        # re-initialize under it.
        thread = controller._listener_thread
        assert thread is not None and thread.is_alive(), \
            "_note_end dropped the listener thread handle while it was still alive"
        assert seams.reinitialize_calls == 0 or \
            not any(seams.listener_alive_at_reinit)

        release.set()
        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the previous thread exited"
        assert not any(seams.listener_alive_at_reinit), \
            "reinitialize_audio ran while the previous listener was still alive"
        assert len(started) == 2
    finally:
        release.set()


def test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed(
        tmp_path, model, monkeypatch):
    """REGRESSION: V323_REG -- a save failure with the run ending inside it.

    The save-failure test above runs while the controller is already
    reconnecting. Here the recoverable error has been recorded but the run is
    still winding down (`reconnecting=False`), and `settings.save` releases it
    and waits for its thread to exit before raising OSError. The save-OSError
    early return restored the policy flags only for `was_reconnecting`, so the
    wind-down flag captured on entry was dropped and state=error stuck forever
    (v3-23 audit major). The user never paused.
    """
    controller, seams, release, calls, handled = make_wind_down_controller(
        tmp_path, model)
    controller_module = app_helpers.tray_module("controller")
    try:
        assert controller.start_listener() is True
        assert handled.wait(timeout=10.0), \
            "the recoverable error event was never dispatched"
        assert app_helpers.listener_threads() != [], \
            "the run ended before the apply window could be entered"
        assert snapshot_flag(controller) is False

        def save_failing_after_the_run_ends(new_settings, settings_path):
            release.set()
            assert app_helpers.wait_until(
                lambda: app_helpers.listener_threads() == []), \
                "the winding-down run never exited inside the apply"
            raise OSError("the disk is gone")

        monkeypatch.setattr(controller_module.settings, "save",
                            save_failing_after_the_run_ends)
        applied = dataclasses.replace(
            controller.settings,
            sound_on_trigger=not controller.settings.sound_on_trigger)
        ok, message = controller.apply_settings(applied)
        assert ok is False
        assert "could not save the settings" in message
        assert controller.listening is False, \
            "the run ended inside the failed save and must not be listening"

        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a failed save with the run winding down disarmed auto-reconnect"
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
        assert app_helpers.wait_until(lambda: reconnect_threads() == [])
        assert len(calls) == 2
    finally:
        release.set()
        app_helpers.close_controller(controller)


def test_V323_REG_real_listener_permanent_errors_are_not_recoverable(
        tmp_path, model):
    """REGRESSION: V323_REG -- a permanent Listener error carries no recoverable flag.

    The reconnect loop keys off `event.get("recoverable")`, so a permanent
    failure (no enabled command, an unloadable model, no known phrase) must
    stay a plain error event. The `PermanentListener` fake hard-codes that
    shape; this drives the REAL Listener, so marking any of its three permanent
    paths recoverable in listener.py fails here. All three return before a
    stream is opened: no microphone is touched.
    """
    cases = {
        # v3-38 (I67): 0 commands is a normal state; the v3-19 error is a list
        # with at least one command that is switched off.
        "no enabled command": dict(
            commands=[listener_module.Command(
                phrase="clip it now", hotkey="", min_confidence=0.9,
                cooldown_sec=1.0, enabled=False)],
            model=model),
        "bad model_path": dict(commands=None, model=None,
                               model_path=str(tmp_path / "missing_model")),
        "unknown phrase": dict(
            commands=[listener_module.Command(
                phrase="zzzz qqqq", hotkey="", min_confidence=0.5,
                cooldown_sec=1.0)],
            model=model),
    }
    for label, kwargs in cases.items():
        events = queue.Queue()
        Listener(events=events, stop_event=threading.Event(),
                 send_key=app_helpers.Sender(), **kwargs).run()
        drained = []
        while True:
            try:
                drained.append(events.get_nowait())
            except queue.Empty:
                break
        errors = [event for event in drained if event["type"] == "error"]
        assert errors, f"{label}: the real Listener reported no error event"
        for event in errors:
            assert "recoverable" not in event, \
                f"{label}: a permanent error was marked recoverable"
        assert drained[-1]["type"] == "stopped", \
            f"{label}: the error was not followed by stopped"
