"""
One instance at a time: a Windows named mutex shared by every entry point.

Two listeners at once press Alt+C twice (double clips), so app.py (the tray) and
discord_clip_voice.py (the console wrapper) both take this lock before doing
anything else; a second start prints "already running" and exits 0.

Windows API used, all measured here (Windows 11, CPython 3.12.10):
  CreateMutexW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexw
    A second call for the same name still returns a VALID handle; only
    GetLastError() == ERROR_ALREADY_EXISTS (183) tells the two apart.
  GetLastError via ctypes.get_last_error -- https://docs.python.org/3/library/ctypes.html#ctypes.get_last_error
    (only works with a WinDLL loaded with use_last_error=True; mixing it with
    plain windll read 0 instead of 183 in the measurement).
  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
    The release. With bInitialOwner=False ReleaseMutex always fails with
    ERROR_NOT_OWNER (288, measured), and the object lives until its last handle
    closes -- which the OS also does if the process crashes.
  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
    (per logon session: the same user, not another session, shares the lock).
  ERROR_ALREADY_EXISTS 183 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-

CreateMutexW(None, False, "") succeeds as an UNNAMED mutex (measured), which
would never report "already running", so an empty name is rejected in Python.
"""

import ctypes
from ctypes import wintypes

LOCK_NAME = r"Local\VoiceCommands.Listener"
ERROR_ALREADY_EXISTS = 183

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
_kernel32.CloseHandle.restype = wintypes.BOOL


class InstanceLock:
    """The single-instance mutex; acquire() decides whether this process may run."""

    def __init__(self, name=None):
        self.name = LOCK_NAME if name is None else name
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("the lock needs a non-empty mutex name")
        self.handle = None

    @property
    def held(self):
        return self.handle is not None

    def acquire(self):
        """True when this process took the lock, False when another one holds it."""
        if self.handle is not None:
            return True
        ctypes.set_last_error(0)
        handle = _kernel32.CreateMutexW(None, False, self.name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
            # Not ours: drop this extra handle, the owner keeps the object alive.
            _kernel32.CloseHandle(handle)
            return False
        self.handle = handle
        return True

    def release(self):
        """Close our handle (idempotent); the OS closes it on a crash too."""
        if self.handle is None:
            return
        _kernel32.CloseHandle(self.handle)
        self.handle = None
