"""Test-wide guard rails: the suite must never press a real key or open the mic.

Every test injects its own key sender and audio source (see tests/test_listener.py).
The two real entry points are replaced here and the test FAILS if one is reached,
so a test that forgets to inject can never fire Alt+C on the desktop (a real
listener may be running on this PC) and never opens a microphone.
"""

import keyboard
import pytest
import sounddevice as sd
from vosk import Model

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


@pytest.fixture(scope="session")
def model():
    """The real Vosk model, loaded once (~0.5 s) for the whole session."""
    return Model(MODEL_PATH)
