"""Test-wide guard rails: the suite must never press a real key, open the mic or
resolve the real settings file.

Every test injects its own key sender and audio source (see tests/test_listener.py).
The real entry points are replaced here and the test FAILS if one is reached, so a
test that forgets to inject can never fire Alt+C on the desktop (a real listener
may be running on this PC) and never opens a microphone. The settings guard lives
here too, so it protects every test module, not just the one that defined it.
"""

import os
import uuid

import keyboard
import pytest
import sounddevice as sd
from model_locator import model_path
from vosk import Model

import settings
from listener import MODEL_PATH


@pytest.fixture(autouse=True)
def no_real_io(monkeypatch):
    touched = []

    def forbidden(*args, **kwargs):
        touched.append((args, kwargs))
        raise AssertionError("tests must inject a key sender and an audio source")

    monkeypatch.setattr(keyboard, "press_and_release", forbidden)
    monkeypatch.setattr(sd, "RawInputStream", forbidden)
    yield
    assert touched == [], f"real keyboard/microphone used: {touched}"


@pytest.fixture(autouse=True)
def no_real_appdata(monkeypatch):
    """Any path-less settings call must fail loudly, never touch the real file."""

    def forbidden(*args, **kwargs):
        raise AssertionError(
            "a test resolved the real APPDATA settings path; pass an explicit path")

    monkeypatch.setattr(settings, "default_path", forbidden)


@pytest.fixture
def unique_lock_name():
    """A per-test mutex name: never the app's real lock (a listener may be running)."""
    return f"Local\\VoiceCommands.Test.{os.getpid()}.{uuid.uuid4().hex}"


@pytest.fixture(scope="session")
def model():
    """The real Vosk model, loaded once (~0.5 s) for the whole session.

    model_locator finds it in a git worktree too (the model folder is
    gitignored, so a worktree has none of its own: the main checkout is used).
    """
    return Model(str(model_path(MODEL_PATH)))
