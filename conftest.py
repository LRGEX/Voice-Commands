"""Suite-wide rail that must cover EVERY test file, so it lives at the root.

`tests/conftest.py` holds the model, thread, AppData and Run-key rails. This one
guards the user's RUNNING app: the named Windows event a `--quit` signals
(`quit_request.EVENT_NAME`). A test process that creates or opens that name keeps
the event object alive, so the requester's `OpenEventW` probe never sees it gone --
the "the event is gone, so the lock is free, so the installer may replace the
files" proof breaks (L46). The production name is therefore refused BEFORE the
Win32 call, for `create()` and `_open()` alike (`request_quit()` goes through
`_open()`); the same shape as the real-Run-key guard (L8/L42). Every test passes
its own name: the `unique_quit_event_name` fixture below, or its own unique one.
"""

import os
import uuid

import pytest

import quit_request

try:
    import show_request
    # v3-30: the event a second start signals. Both the module's own name and
    # the name the app derives from the production quit event belong to the
    # user's running app and must never be touched by a test.
    PRODUCTION_SHOW_EVENTS = (
        show_request.EVENT_NAME,
        show_request.name_for(quit_request.EVENT_NAME))
except ImportError:                    # the fail-before tree: nothing to guard yet
    show_request = None
    PRODUCTION_SHOW_EVENTS = ()

PRODUCTION_QUIT_EVENT = quit_request.EVENT_NAME


def _normalised(name):
    return os.path.normcase(name).replace("/", "\\")


def _is_production_show_event(name):
    """Is this kernel event name one of the real show events (any casing)?"""
    if not isinstance(name, str):
        return False
    return _normalised(name) in {_normalised(event)
                                for event in PRODUCTION_SHOW_EVENTS}


def _is_production_quit_event(name):
    """Is this kernel event name the user's real one (case/separator variants)?"""
    if not isinstance(name, str):
        return False
    normal = os.path.normcase(name).replace("/", "\\")
    return normal == os.path.normcase(PRODUCTION_QUIT_EVENT).replace("/", "\\")


class _GuardedKernel32:
    """`quit_request._kernel32` with the two name-taking calls checked first."""

    def __init__(self, real):
        self._real = real

    def _refuse(self, name):
        if _is_production_quit_event(name):
            raise AssertionError(
                f"a test touched the production quit event: {name} "
                f"(pass a test-unique quit_event_name)")

    def CreateEventW(self, attributes, manual_reset, initial_state, name):
        self._refuse(name)
        return self._real.CreateEventW(attributes, manual_reset, initial_state,
                                       name)

    def OpenEventW(self, access, inherit, name):
        self._refuse(name)
        return self._real.OpenEventW(access, inherit, name)

    def __getattr__(self, name):        # SetEvent, WaitForSingleObject, CloseHandle
        return getattr(self._real, name)


@pytest.fixture(autouse=True)
def no_real_quit_event(monkeypatch):
    """Fail any test that creates or opens the user's real quit event (L42/L46)."""
    monkeypatch.setattr(quit_request, "_kernel32",
                        _GuardedKernel32(quit_request._kernel32))
    yield


class _GuardedShowKernel32:
    """`show_request._kernel32` with the two name-taking calls checked first."""

    def __init__(self, real):
        self._real = real

    def _refuse(self, name):
        if _is_production_show_event(name):
            raise AssertionError(
                f"a test touched the production show event: {name} "
                f"(pass a test-unique quit_event_name)")

    def CreateEventW(self, attributes, manual_reset, initial_state, name):
        self._refuse(name)
        return self._real.CreateEventW(attributes, manual_reset, initial_state,
                                       name)

    def OpenEventW(self, access, inherit, name):
        self._refuse(name)
        return self._real.OpenEventW(access, inherit, name)

    def __getattr__(self, name):        # SetEvent, WaitForSingleObject, CloseHandle
        return getattr(self._real, name)


@pytest.fixture(autouse=True)
def no_real_show_event(monkeypatch):
    """Fail any test that creates or opens the user's real show event (L42/L46)."""
    if show_request is None:
        yield
        return
    monkeypatch.setattr(show_request, "_kernel32",
                        _GuardedShowKernel32(show_request._kernel32))
    yield


@pytest.fixture
def unique_quit_event_name():
    """A per-test event name: the real one belongs to the user's running app."""
    return f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}"
