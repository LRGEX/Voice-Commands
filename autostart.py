"""
"Start with Windows": one value in the user's Run key, no admin, no .bat.

Mechanism -- Microsoft, "Run and RunOnce Registry Keys"
(https://learn.microsoft.com/en-us/windows/win32/setupapi/run-and-runonce-registry-keys):
`HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run` holds one
command per value, each command runs at every login of THIS user, and HKCU needs
no elevation (an HKLM value would). A path with a space must be quoted, so the
data written here is the quoted absolute path of the running .exe.

Only the stdlib `winreg` module is used
(https://docs.python.org/3/library/winreg.html): it ships with the runtime, so
requirements.txt does not change. Measured on this PC: a create + SetValueEx is
0.02-0.31 ms and an OpenKey + QueryValueEx is 0.03 ms -- far inside the 100 ms
the Tk thread may ever spend (v1-01a L31).

`sys.executable` is the running .exe ONLY when PyInstaller froze the app; from
source it is python.exe. A Run key must never point at python.exe + app.py, so
`frozen()` gates the switch: from source it is shown disabled ("available in
VoiceCommands.exe") and `enable()` refuses.

Every function takes `key_path` / `value_name`, so the tests use their own key
under `HKCU\\Software\\VoiceCommandsTest\\...`: the real Run key and the real
Startup folder are never written by a test (tests/conftest.py fails such a write).
"""

import os
import sys
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "VoiceCommands"
VBS_NAME = "DiscordClipVoice.vbs"
STARTUP_PATH = r"Microsoft\Windows\Start Menu\Programs\Startup"

AVAILABLE_IN_EXE = "available in VoiceCommands.exe"
OTHER_COPY = "points at another copy: {path}"
VBS_NOT_OURS = ("{name} was left alone: it does not start Start.bat")
AUTOSTART_MOVED = "moved autostart to VoiceCommands.exe"


def frozen():
    """True when PyInstaller froze this app, i.e. sys.executable is the .exe.

    A seam on purpose: the tests patch THIS, never `sys.frozen`, which
    listener.app_dir() also reads.
    """
    return bool(getattr(sys, "frozen", False))


def available():
    """True when the switch can work at all: a frozen build, nothing else."""
    return frozen()


def running_exe():
    """The running .exe (quoted data for the Run key), or None from source."""
    return os.path.abspath(sys.executable) if frozen() else None


def parse_path(data):
    """The executable a Run value names: the value without its quotes."""
    return data.strip().strip('"').strip()


def same_path(first, second):
    """Do two paths name the same file on Windows (case, separators, dots)?"""
    return (os.path.normcase(os.path.abspath(first))
            == os.path.normcase(os.path.abspath(second)))


def read_value(key_path=RUN_KEY, value_name=RUN_VALUE):
    """The Run value's data, or None when the key or the value is absent (READ).

    Any OSError reads as absent: a UI must not die on a registry that another
    program has locked, and the switch then shows unchecked (a write reports
    its own error).
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_READ) as key:
            data, kind = winreg.QueryValueEx(key, value_name)
    except OSError:
        return None
    return data if isinstance(data, str) and data else None


def is_enabled(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
    """Is autostart on? With no explicit exe_path: this .exe, or (from source)
    only whether the value exists at all (v1-03 N1).
    """
    data = read_value(key_path, value_name)
    if data is None:
        return False
    target = running_exe() if exe_path is None else exe_path
    if target is None:
        return True
    return same_path(parse_path(data), target)


def reason(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
    """Why the switch is disabled or unchecked, or "" when it simply works."""
    target = running_exe() if exe_path is None else exe_path
    if target is None:
        return AVAILABLE_IN_EXE
    data = read_value(key_path, value_name)
    if data is None:
        return ""
    saved = parse_path(data)
    if not same_path(saved, target):
        return OTHER_COPY.format(path=saved)
    return ""


def enable(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
    """Point the Run key at `exe_path` (default: the running .exe); returns it.

    Raises RuntimeError from source: a Run key must never point at python.exe.
    """
    target = running_exe() if exe_path is None else exe_path
    if target is None:
        raise RuntimeError(AVAILABLE_IN_EXE)
    target = os.path.abspath(target)
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, '"' + target + '"')
    return target


def disable(key_path=RUN_KEY, value_name=RUN_VALUE):
    """Remove the Run value; True when it removed one, no-op when absent."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, value_name)
    except FileNotFoundError:
        return False
    return True


def startup_folder():
    """The user's Startup folder (the .vbs lived here before v1-03)."""
    return os.path.join(os.environ.get("APPDATA", ""), STARTUP_PATH)


def startup_vbs(folder=None):
    """The old login script's path; `folder` is injectable for the tests."""
    return os.path.join(startup_folder() if folder is None else folder, VBS_NAME)


def migrate(startup_folder=None, exe_path=None, key_path=RUN_KEY,
            value_name=RUN_VALUE):
    """Move the old Startup-folder .vbs onto the Run key. (changed, message).

    Frozen only: from source there is no .exe to start. The order is
    load-bearing (v1-03 N3): the Run value is ENABLED FIRST and the .vbs is
    deleted only after that succeeded, so a failed write never loses autostart.
    A .vbs that does not start Start.bat is somebody else's: kept, and the
    message says so.
    """
    target = running_exe() if exe_path is None else exe_path
    if target is None:
        return False, ""
    path = startup_vbs(startup_folder)
    if not os.path.isfile(path):
        return False, ""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        return False, f"could not read {VBS_NAME}: {exc}"
    if "start.bat" not in text.lower():
        return False, VBS_NOT_OURS.format(name=VBS_NAME)
    try:
        enable(exe_path=target, key_path=key_path, value_name=value_name)
    except (OSError, RuntimeError) as exc:
        return False, f"could not enable Start with Windows: {exc}"
    try:
        os.remove(path)
    except OSError as exc:
        return True, (f"autostart moved, but {VBS_NAME} could not be removed: "
                      f"{exc}")
    return True, AUTOSTART_MOVED
