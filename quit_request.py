"""
Ask a running instance to quit: one named Windows event, one short poll.

The app has exactly one exit path (listener joined, Tk destroyed on the main
thread, tray stopped, the single-instance mutex released). A second process
cannot run that path, so it asks instead: `VoiceCommands.exe --quit` opens the
event this module names, signals it and waits for the event object to DISAPPEAR.
The running app keeps a manual-reset event and a watcher thread that only queues
the same exit request the tray's Exit item does (app.py), then closes the event
handle as its very last act -- after the lock is released. So "the event is
gone" also means "the lock is free": an installer may replace the files.

Windows API used, all measured here (Windows 11, CPython 3.12.10):
  CreateEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createeventw
    bManualReset=True: once SetEvent is called the event stays signalled, so a
    `--quit` that arrives while the app is still starting is not lost.
  OpenEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-openeventw
    Fails with ERROR_FILE_NOT_FOUND (2) when no such event exists: that is how
    "nothing is running" is told apart from "a running instance will see this".
  SetEvent -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-setevent
    The whole request: the target's watcher wakes (measured: 0.051 s).
  WaitForSingleObject -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject
    WAIT_OBJECT_0 (0) = signalled, WAIT_TIMEOUT (258) = not yet. A 100 ms
    timeout lets the watcher thread notice its stop flag and never blocks the
    interpreter's exit.
  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
    Both sides close. The event object lives only while a handle to it is open
    (measured: it disappeared 0.021 s after the owner closed, while the owner
    process still lived), which is exactly the "gone" signal used here.
  ERROR_FILE_NOT_FOUND 2 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
    (per logon session: the same user, not another session, shares the event).

A requester must close EVERY handle it opens: the object disappears only when no
handle is left, so one leaked probe handle would make every later `--quit` time
out (measured -- see `request_quit`).
"""

import ctypes
import time
from ctypes import wintypes

EVENT_NAME = r"Local\VoiceCommands.Quit"
QUIT_TIMEOUT = 10.0          # how long the requester waits for the app to be gone
POLL_SEC = 0.02              # OpenEventW probe interval while it waits
WAIT_MS = 100                # the watcher's wait: short enough to stop promptly

ERROR_FILE_NOT_FOUND = 2
SYNCHRONIZE = 0x00100000
EVENT_MODIFY_STATE = 0x0002
WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 258
WAIT_FAILED = 0xFFFFFFFF

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateEventW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL,
                                   wintypes.LPCWSTR)
_kernel32.CreateEventW.restype = wintypes.HANDLE
_kernel32.OpenEventW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.OpenEventW.restype = wintypes.HANDLE
_kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
_kernel32.SetEvent.restype = wintypes.BOOL
_kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
_kernel32.WaitForSingleObject.restype = wintypes.DWORD
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
_kernel32.CloseHandle.restype = wintypes.BOOL


def create(name=EVENT_NAME):
    """Create this instance's quit event (manual-reset, not signalled yet)."""
    handle = _kernel32.CreateEventW(None, True, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    return handle


def wait(handle, timeout_ms=WAIT_MS):
    """Wait for the event: True when it was signalled, False on a timeout.

    WAIT_FAILED reads as False: app.py closes this handle only in its `finally`,
    after joining the watcher, and a closed handle must not raise in a thread
    that is already on its way out.
    """
    result = _kernel32.WaitForSingleObject(handle, timeout_ms)
    if result == WAIT_OBJECT_0:
        return True
    if result in (WAIT_TIMEOUT, WAIT_FAILED):
        return False
    raise ctypes.WinError(ctypes.get_last_error())


def close(handle):
    """Close a handle from create(); idempotent."""
    if handle is not None:
        _kernel32.CloseHandle(handle)


def _open(access, name):
    """An open handle to the event, or None when no such event exists."""
    handle = _kernel32.OpenEventW(access, False, name)
    if handle:
        return handle
    error = ctypes.get_last_error()
    if error == ERROR_FILE_NOT_FOUND:
        return None
    raise ctypes.WinError(error)


def request_quit(name=EVENT_NAME, timeout=QUIT_TIMEOUT):
    """Ask the instance that owns `name` to exit; 0 when it is gone, 1 on timeout.

    0 at once when no such event exists (nothing is running). Otherwise SetEvent,
    close the requester's own handles, then poll: the event object survives while
    the app still holds its handle, so its disappearance is the proof that the
    app finished its exit -- lock released, files free.
    """
    handle = _open(EVENT_MODIFY_STATE, name)
    if handle is None:
        return 0
    try:
        if not _kernel32.SetEvent(handle):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        _kernel32.CloseHandle(handle)      # the poll below needs no handle of ours
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        probe = _open(SYNCHRONIZE, name)
        if probe is None:
            return 0
        _kernel32.CloseHandle(probe)
        time.sleep(POLL_SEC)
    return 1
