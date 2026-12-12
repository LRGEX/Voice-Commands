"""The controller: listening on/off, the event dispatcher and a clean exit.

Real AppController, real Listener, real Windows mutex thread bookkeeping -- only
the seams the Listener already has are injected (the session's Vosk model, a
recording key sender, a plain bytes audio source), so no microphone is opened
and no key is pressed. The tray modules are imported through tests/app_helpers.py
so a tree without them fails these tests as assertions, not load errors.
"""

import itertools
import json
import threading

import pytest

import app_helpers
import settings

NEVER = app_helpers.never_ending_audio


def settings_with_one_command(tmp_path, name="settings.json"):
    """v3-38 (I67): a settings file starts empty, so create the command here."""
    return app_helpers.write_settings(tmp_path / name,
                                      app_helpers.ONE_COMMAND)


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(settings_with_one_command(tmp_path),
                                       model)
    yield made
    app_helpers.close_controller(made)


def test_toggle_on_listens_and_toggle_off_pauses(controller):
    """On -> a listening event and "listening"; off -> the thread is gone, "paused"."""
    seen = []
    controller.subscribe(lambda: seen.append((controller.state, controller.listening)))

    assert controller.toggle() is True
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    assert controller.command_count == 1
    assert controller.status_text == "listening (1 command)"
    assert controller.tooltip.startswith("Voice Commands \u2014 listening (1 command)")

    assert controller.toggle() is False
    assert app_helpers.listener_threads() == []
    assert controller.state == "paused"
    assert controller.listening is False
    assert controller.status_text == "paused"
    assert seen, "the dispatcher notified no subscriber"


def test_trigger_event_reaches_the_tooltip(tmp_path, model):
    """A WAV trigger becomes the state's "last trigger", with its confidence."""
    controller = app_helpers.make_controller(
        settings_with_one_command(tmp_path), model,
        chunks=lambda: itertools.chain(app_helpers.wav_chunks("phrase.wav"),
                                       NEVER()))
    try:
        controller.start_listener()
        assert app_helpers.wait_until(lambda: controller.last_trigger is not None, timeout=5)
        trigger = controller.last_trigger
        assert trigger["phrase"] == "discord clip that"
        assert trigger["confidence"] == 1.0
        assert controller.state == "listening"
        assert "last: discord clip that 1.00" in controller.tooltip
    finally:
        app_helpers.close_controller(controller)


def test_error_event_sets_the_error_state(tmp_path, model):
    """Every phrase needs a word this model does not know: state "error", red."""
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({
        "version": 1, "mic_device": None, "model_path": settings.MODEL_PATH,
        "commands": [{"phrase": "zorbulon clip that", "hotkey": "alt+c",
                      "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    try:
        controller.start_listener()
        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert controller.status_text.startswith("error: no command left")
        assert controller.tooltip.startswith("Voice Commands \u2014 error: ")
        assert controller.listening is False
    finally:
        app_helpers.close_controller(controller)


def test_listener_ending_alone_pauses_but_keeps_an_error(tmp_path, model):
    """WAV EOF is not a stop request: paused + "listener ended", never a crash."""
    controller = app_helpers.make_controller(
        settings_with_one_command(tmp_path), model,
        chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
    notified = threading.Event()
    try:
        # The run's own "stopped" event is dispatched BEFORE _note_end pauses the
        # controller, so only _note_end's own notify can carry the pause to the UI.
        controller.subscribe(
            lambda: notified.set() if controller.state == "paused" else None)
        controller.start_listener()
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        assert app_helpers.wait_until(lambda: controller.state == "paused", timeout=5)
        assert notified.wait(2.0), "the pause was never shown to a subscriber"
        assert controller.listening is False
        assert controller.message == "listener ended"
        assert "paused (listener ended)" in controller.tooltip
    finally:
        app_helpers.close_controller(controller)


def test_unknown_word_warning_reaches_the_tooltip(tmp_path, model):
    """A command the model cannot decode is a warning in the tooltip, not a crash."""
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({
        "version": 1, "mic_device": None, "model_path": settings.MODEL_PATH,
        "commands": [
            {"phrase": "discord clip that", "hotkey": "alt+c",
             "min_confidence": 0.9, "cooldown_sec": 3},
            {"phrase": "zorbulon clip that", "hotkey": "ctrl+f1",
             "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    try:
        controller.start_listener()
        # The `warning` event is queued BEFORE the `listening` event that narrows
        # command_count to the filtered list (controller.py:577), and the start
        # already set the RAW count (controller.py:286), so waiting on the warning
        # alone can observe count 2 (L19). Wait for the values asserted below.
        assert app_helpers.wait_until(
            lambda: controller.warnings != []
            and controller.state == "listening"
            and controller.command_count == 1)
        assert "zorbulon" in controller.tooltip
    finally:
        app_helpers.close_controller(controller)


def test_settings_error_is_shown_not_raised(tmp_path, model):
    """A broken settings file: the message lands in the tooltip, the app runs on."""
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    try:
        controller.start_listener()
        assert controller.errors and "settings.json" in controller.errors[0]
        assert "settings.json" in controller.tooltip
        assert controller.errors[0] in controller.tooltip
    finally:
        app_helpers.close_controller(controller)


def test_subscriber_that_raises_is_recorded_and_the_dispatcher_lives(controller):
    """Gate note: one bad subscriber must not kill the only event reader."""
    def boom():
        raise RuntimeError("boom")

    controller.subscribe(boom)
    controller.start_listener()
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    assert app_helpers.wait_until(
        lambda: any("subscriber: boom" in error for error in controller.errors))
    assert app_helpers.dispatcher_threads() != []

    controller.subscribe(lambda: None)   # a later subscriber still runs
    controller.stop_listener()
    assert app_helpers.wait_until(lambda: controller.status_text == "paused")


def test_exit_stops_every_thread_the_app_started(tmp_path, model):
    """Exit from another thread joins the listener and the dispatcher (<= 3 s)."""
    controller = app_helpers.make_controller(
        settings_with_one_command(tmp_path), model, chunks=NEVER)
    controller.start_listener()
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    assert app_helpers.listener_threads() != []

    controller.exit()

    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
    assert controller.listening is False
    assert controller.toggle() is False      # a closed controller starts nothing


def test_exit_from_the_dispatcher_never_joins_itself(controller):
    """Gate note: a subscriber that calls exit() runs ON the dispatcher thread."""
    controller.subscribe(controller.exit)

    controller.start_listener()

    assert app_helpers.wait_until(lambda: controller.listening is False)
    assert app_helpers.wait_until(lambda: app_helpers.dispatcher_threads() == [], timeout=3)
    assert app_helpers.listener_threads() == []
    # The guard is load-bearing: without it the join of the current thread raises
    # and _notify records it as a subscriber error instead of letting it pass.
    assert controller.errors == []
    assert controller.toggle() is False


class _FakeRun:
    """A listener whose run() is a plain function: the controller's edge ordering."""

    def __init__(self, stop_event, body):
        self.stop_event = stop_event
        self.body = body

    def run(self):
        self.body()


def test_a_run_that_ends_after_an_error_keeps_the_error(tmp_path):
    """Gate note 1: the run ending must not turn a shown error into "paused"."""
    shown = threading.Event()
    controller_module = app_helpers.tray_module("controller")

    def factory(config, events, stop_event):
        def body():
            events.put({"type": "error", "message": "audio device lost"})
            shown.wait(2.0)          # the dispatcher shows it before the run ends
        return _FakeRun(stop_event, body)

    controller = controller_module.AppController(
        settings_with_one_command(tmp_path), listener_factory=factory)
    try:
        controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert shown.wait(2.0)
        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [], timeout=3)
        assert controller.state == "error"
        assert controller.status_text == "error: audio device lost"
        assert controller.listening is False
    finally:
        app_helpers.close_controller(controller)


def test_stopping_a_run_that_reported_an_error_keeps_the_error(tmp_path):
    """Gate note 1: toggle OFF while the state is "error" must keep the error."""
    shown = threading.Event()
    controller_module = app_helpers.tray_module("controller")

    def factory(config, events, stop_event):
        def body():
            events.put({"type": "error", "message": "audio device lost"})
            stop_event.wait(5.0)     # stays up until the test pauses it
        return _FakeRun(stop_event, body)

    controller = controller_module.AppController(
        settings_with_one_command(tmp_path), listener_factory=factory)
    try:
        controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert shown.wait(2.0)

        assert controller.stop_listener() is True
        assert app_helpers.listener_threads() == []
        assert controller.state == "error"
        assert controller.status_text == "error: audio device lost"
        assert controller.listening is False
    finally:
        app_helpers.close_controller(controller)


class _StuckListener:
    """A run that ignores stop_event: only `release` ends it."""

    def __init__(self, stop_event, release):
        self.stop_event = stop_event
        self.release = release

    def run(self):
        self.release.wait()


def test_a_run_that_misses_the_join_budget_is_never_doubled(tmp_path, monkeypatch):
    """Two live listeners press Alt+C twice: a late stop must block the next start."""
    release = threading.Event()
    controller_module = app_helpers.tray_module("controller")
    real_join_timeout = controller_module.JOIN_TIMEOUT
    monkeypatch.setattr(controller_module, "JOIN_TIMEOUT", 0.25)

    def factory(config, events, stop_event):
        return _StuckListener(stop_event, release)

    controller = controller_module.AppController(
        settings_with_one_command(tmp_path), listener_factory=factory)
    try:
        assert controller.start_listener() is True
        assert len(app_helpers.listener_threads()) == 1

        assert controller.stop_listener() is False      # JOIN_TIMEOUT ran out
        assert len(app_helpers.listener_threads()) == 1  # the SAME run is still alive
        assert controller.listening is False

        seen = []
        controller.subscribe(lambda: seen.append(controller.tooltip))
        assert controller.start_listener() is False     # refuses instead of doubling
        assert len(app_helpers.listener_threads()) == 1
        assert "has not stopped" in controller.tooltip
        assert any("has not stopped" in text for text in seen), \
            "a refusal must repaint the tray: no listener event will carry it"
    finally:
        controller_module.JOIN_TIMEOUT = real_join_timeout
        release.set()
        app_helpers.close_controller(controller)

    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
