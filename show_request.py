"""Ask a running instance to SHOW its window: one named Windows event.

v3-30: a second start must not be a dead end. It fails to take the app's mutex
(app.py:66-69) and prints "already running", so the user who sees no window gets
nothing on screen. This module names the event that second start signals; the
running app's watcher only queues `window.request("open")` -- never Tk off the
main thread -- exactly like `quit_request.py` does for `--quit`.

Windows API used, all documented and measured in quit_request.py:
  CreateEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createeventw
    Auto-reset (bManualReset=False): "show" is a poke, not a state, so the
    watcher must not see it signalled forever; the wait re-arms in the kernel.
  OpenEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-openeventw
    ERROR_FILE_NOT_FOUND (2) = no instance holds the event, i.e. nothing to ask.
  SetEvent -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-setevent
    The whole request; the requester closes its handle at once (fire-and-forget).
  WaitForSingleObject -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject
    WAIT_OBJECT_0 (0) = signalled, WAIT_TIMEOUT (258) = not yet. The 100 ms
    timeout lets the watcher thread notice its stop flag and never blocks the
    interpreter's exit.
  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
    Every handle this module opens is closed (L46): a leaked probe would keep the
    event object alive and hide "the app is gone" from a requester.
  ERROR_FILE_NOT_FOUND 2 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
    Per logon session: the same user, not another session.
"""

import ctypes
from ctypes import wintypes

EVENT_NAME = r"Local\VoiceCommands.Show"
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


def name_for(quit_name):
    """The show event that belongs to `quit_name` (the app's own pairing).

    Every test passes its own unique `quit_event_name` to `app.main()`, so its
    show event is unique too; only the production app reaches `EVENT_NAME`.
    Resolved here, in the body (L67), so the module constant stays patchable.
    """
    return EVENT_NAME if quit_name is None else f"{quit_name}.Show"


def create(name=EVENT_NAME):
    """Create this instance's show event (auto-reset, not signalled yet)."""
    handle = _kernel32.CreateEventW(None, False, False, name)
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


def request_show(name=EVENT_NAME):
    """Ask the instance that owns `name` to show its window; True when asked.

    False when no such event exists (nothing is running under that name) or the
    Win32 call failed: asking is fire-and-forget and the caller still exits 0.
    The suite's production-name guard raises AssertionError, which is NOT
    swallowed: a test must never signal the user's real app.
    """
    try:
        handle = _open(EVENT_MODIFY_STATE, name)
    except OSError:
        return False
    if handle is None:
        return False
    try:
        return bool(_kernel32.SetEvent(handle))
    finally:
        _kernel32.CloseHandle(handle)
