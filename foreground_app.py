"""
Which Windows application owns the screen right now (v3-10 app filter).

`foreground_exe()` is the listener's per-command gate: the foreground window's
executable basename ("Wow.exe"), or None when there is no foreground window, the
window has no process, or the process cannot be opened. `running_app_names()`
enumerates the visible top-level windows' executables for the commands editor
(v3-11) to offer as choices. Both are stdlib only (`ctypes`, `os`) and NEVER
raise: a filter that breaks must let the run continue, not kill recognition.

Every Win32 call below is configured explicitly (argtypes + restype). ctypes
defaults a function's restype to c_int (32-bit), which TRUNCATES the 64-bit
HANDLE that `OpenProcess` returns on this 64-bit Python -- so the handle would
never compare truthfully and CloseHandle would get a cut-down value.

Win32 APIs used here (MSDN):
  GetForegroundWindow          https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow
  GetWindowThreadProcessId     https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowthreadprocessid
  OpenProcess                  https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess
  QueryFullProcessImageNameW   https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-queryfullprocessimagenamew
  CloseHandle                  https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
  EnumWindows                  https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumwindows
  IsWindowVisible              https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-iswindowvisible
  GetWindowTextLengthW         https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextlengthw
  GetWindowTextW               https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextw
PROCESS_QUERY_LIMITED_INFORMATION (the OpenProcess access right) is documented
with OpenProcess itself: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess
The process id of THIS process comes from the stdlib: os.getpid()
(https://docs.python.org/3/library/os.html#os.getpid), so no extra API call.
"""

import ctypes
import os
from ctypes import wintypes

# Enough for any path QueryFullProcessImageNameW can return (32,768 chars).
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_MAX_CHARS = 32768

_USER32 = ctypes.windll.user32
_KERNEL32 = ctypes.windll.kernel32
_ENUM_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _configure():
    """Set argtypes/restype on every Win32 function this module calls.

    Runs once at import, before any call: ctypes would otherwise pass our
    arguments as c_int defaults and read every return as a 32-bit int
    (https://docs.python.org/3/library/ctypes.html#loading-dynamic-link-libraries:
    "It is possible, but ... restype ... defaults to c_int"), truncating a
    64-bit HANDLE on this machine.
    """
    _USER32.GetForegroundWindow.argtypes = []
    _USER32.GetForegroundWindow.restype = wintypes.HWND
    _USER32.GetWindowThreadProcessId.argtypes = [wintypes.HWND,
                                                 ctypes.POINTER(wintypes.DWORD)]
    _USER32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _USER32.EnumWindows.argtypes = [_ENUM_PROC, wintypes.LPARAM]
    _USER32.EnumWindows.restype = wintypes.BOOL
    _USER32.IsWindowVisible.argtypes = [wintypes.HWND]
    _USER32.IsWindowVisible.restype = wintypes.BOOL
    _USER32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _USER32.GetWindowTextLengthW.restype = ctypes.c_int
    _USER32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR,
                                       ctypes.c_int]
    _USER32.GetWindowTextW.restype = ctypes.c_int
    _KERNEL32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL,
                                      wintypes.DWORD]
    _KERNEL32.OpenProcess.restype = wintypes.HANDLE
    _KERNEL32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD)]
    _KERNEL32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    _KERNEL32.CloseHandle.restype = wintypes.BOOL


_configure()


# ---- the raw calls: one thin seam each, so a test can fail one of them ------

def _get_foreground_window():
    """The foreground window's HWND (0 when there is none); never fails."""
    return _USER32.GetForegroundWindow()


def _window_pid(hwnd):
    """The process id behind `hwnd`; 0 when Windows cannot say (never raises here)."""
    pid = wintypes.DWORD(0)
    _USER32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def _open_process(pid):
    """An OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION) handle, or 0 (denied/gone)."""
    return _KERNEL32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)


def _query_image_path(handle):
    """The full image path behind `handle`, or None when the query fails."""
    size = wintypes.DWORD(_MAX_CHARS)
    buffer = ctypes.create_unicode_buffer(_MAX_CHARS)
    ok = _KERNEL32.QueryFullProcessImageNameW(handle, 0, buffer,
                                              ctypes.byref(size))
    return buffer.value if ok else None


def _close_handle(handle):
    """CloseHandle: paired with EVERY handle _open_process returned."""
    _KERNEL32.CloseHandle(handle)


def _is_window_visible(hwnd):
    return bool(_USER32.IsWindowVisible(hwnd))


def _window_text(hwnd):
    """The window's title text ("" when it has none)."""
    length = _USER32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buffer = ctypes.create_unicode_buffer(length + 1)
    _USER32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


def _enum_windows(procedure):
    """Call `procedure(hwnd)` for every top-level window until it returns False."""
    @_ENUM_PROC
    def visit(hwnd, _lparam):
        try:
            return bool(procedure(hwnd))
        except Exception:                 # noqa: BLE001 - one window never aborts
            return True
    _USER32.EnumWindows(visit, 0)


# ---- the two public probes -------------------------------------------------

def _exe_of_pid(pid):
    """The executable basename of `pid`, or None; the handle is ALWAYS closed."""
    handle = _open_process(pid)
    if not handle:
        return None
    try:
        path = _query_image_path(handle)
        if not path:
            return None
        # ntpath on Windows: "C:\\Games\\Wow.exe" -> "Wow.exe"
        # (https://docs.python.org/3/library/os.path.html#os.path.basename).
        return os.path.basename(path) or None
    finally:
        _close_handle(handle)


def foreground_exe():
    """The foreground window's executable basename ("Wow.exe"), or None.

    None when there is no foreground window, the window's pid is 0, or the
    process cannot be opened/queried. Never raises: the listener calls this on
    the recognition path, where an exception would end the run.
    """
    try:
        hwnd = _get_foreground_window()
        if not hwnd:
            return None
        pid = _window_pid(hwnd)
        if not pid:
            return None
        return _exe_of_pid(pid)
    except Exception:                     # noqa: BLE001 - a filter never crashes
        return None


def running_app_names():
    """The visible top-level windows' executables: sorted, case-insensitively
    deduplicated, e.g. ["Discord.exe", "Wow.exe"].

    Windows with no title and this process's own windows are skipped; a window
    whose process cannot be opened contributes nothing. Never raises (returns []
    instead) -- v3-11 builds its app picker from this on the UI thread.
    """
    try:
        own_pid = os.getpid()
        found = {}                        # lower -> as the image name spelled it

        def collect(hwnd):
            if not _is_window_visible(hwnd):
                return True
            if not _window_text(hwnd):
                return True
            pid = _window_pid(hwnd)
            if not pid or pid == own_pid:
                return True
            exe = _exe_of_pid(pid)
            if exe:
                found.setdefault(exe.lower(), exe)
            return True

        _enum_windows(collect)
        return sorted(found.values(), key=str.lower)
    except Exception:                     # noqa: BLE001 - a helper never crashes
        return []
