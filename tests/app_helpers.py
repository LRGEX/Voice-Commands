"""Test-only helpers for the tray app (app.py, controller.py, tray.py, lock).

The tray modules are imported INSIDE a function, never at module level: the
runner's fail-before run copies the test files onto the pre-fix tree, where
app.py / controller.py / tray.py / instance_lock.py do not exist yet. A
module-level import would be a load error there, so a missing module becomes
`pytest.fail(..., pytrace=False)` -- a plain assertion failure whose output
carries no interpreter load-error text.

Everything here is real: the real AppController, the real Listener, the real
Vosk model (injected, so no per-toggle load) and a recording key sender. The
audio is a plain bytes iterator, so no microphone is opened.
"""

import importlib
import threading
import time
import wave
from pathlib import Path

import pytest

import listener as listener_module

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers


def tray_module(name):
    """Import a module this item adds, or fail the test as a plain assertion.

    `from None` keeps the interpreter's own message out of the output and the
    bare `except` keeps the exception class name out of the source excerpt: a
    fail-before run must read as an assertion failure, never as a load error.
    """
    try:
        return importlib.import_module(name)
    except Exception:                      # noqa: BLE001 - absent module = not built
        raise pytest.fail.Exception(f"{name}.py is not built yet") from None


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def wav_chunks(name):
    """One fixture's WAV body in the mic's chunk size."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def never_ending_audio():
    """Silence forever: a run the test ends with stop_event, not with EOF.

    The listener's feeder thread checks its source_done flag after every chunk,
    so it ends within 50 ms of the stop even though this generator never
    returns.
    """
    silence = bytes(BLOCK)
    while True:
        time.sleep(0.05)
        yield silence


def wait_until(predicate, timeout=2.0, step=0.01):
    """True as soon as predicate() does; the last check result otherwise."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return predicate()


def listener_threads():
    """The app's live listener threads (named in controller.py so tests can count)."""
    return [thread for thread in threading.enumerate()
            if thread.name == "vcv-listener" and thread.is_alive()]


def dispatcher_threads():
    return [thread for thread in threading.enumerate()
            if thread.name == "vcv-dispatch" and thread.is_alive()]


def make_controller(settings_path, model, chunks=never_ending_audio, sender=None):
    """A real AppController whose every Listener gets the injected seams."""
    controller_module = tray_module("controller")
    sender = Sender() if sender is None else sender

    def factory(config, events, stop_event):
        return listener_module.Listener(
            events=events, stop_event=stop_event, send_key=sender,
            audio_source=chunks(), model=model, commands=config.commands)

    return controller_module.AppController(settings_path=settings_path,
                                           listener_factory=factory)
