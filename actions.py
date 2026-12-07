"""
The action a voice command runs when its phrase is recognised (v3-15).

A command's `action_type` picks one of five actions:
  hotkey  a keyboard shortcut, pressed with `keyboard.press_and_release`
  media   one of the six Windows media keys, sent with Win32 `SendInput`
  type    text, typed with Win32 `SendInput` as UTF-16 code units
  launch  an executable (plus arguments), started with `subprocess.Popen`
  url     an http(s) address, opened in the default browser

Everything here is stdlib except the existing `keyboard` package. The real
input/browser calls sit behind module-level seams (`_win32_send_input`,
`_start_process`, `_open_default_browser`), and `execute()` takes every seam as
a keyword argument: tests replace them (tests/conftest.py makes a real call a
hard failure), and every default is resolved INSIDE the function body so a
monkeypatch always intercepts.

Win32 API used (all through ctypes, loaded with `use_last_error=True`):
  user32.SendInput         https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput
  user32.MapVirtualKeyW    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-mapvirtualkeyw
  INPUT / KEYBDINPUT /    https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-input
  MOUSEINPUT / HARDWAREINPUT
                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-keybdinput
                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-mouseinput
                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-hardwareinput
  virtual-key codes        https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
The INPUT union MUST carry MOUSEINPUT (the largest member): sizeof(INPUT) is 40
bytes on 64-bit Windows, and a smaller cbSize makes SendInput return 0 without
sending anything (measured: KEYBDINPUT alone = 24, key-only union = 32).
"""

import ctypes
import os
import shlex
import subprocess
import urllib.parse
import webbrowser

import keyboard

# ---- the five action types ----------------------------------------------
ACTION_HOTKEY = "hotkey"
ACTION_MEDIA = "media"
ACTION_TYPE = "type"
ACTION_LAUNCH = "launch"
ACTION_URL = "url"
ACTION_TYPES = (ACTION_HOTKEY, ACTION_MEDIA, ACTION_TYPE, ACTION_LAUNCH,
                ACTION_URL)

# Virtual-key codes, https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
MEDIA_KEYS = {
    "play_pause": 0xB3,       # VK_MEDIA_PLAY_PAUSE
    "next_track": 0xB0,       # VK_MEDIA_NEXT_TRACK
    "prev_track": 0xB1,       # VK_MEDIA_PREV_TRACK
    "mute": 0xAD,             # VK_VOLUME_MUTE
    "volume_up": 0xAF,        # VK_VOLUME_UP
    "volume_down": 0xAE,      # VK_VOLUME_DOWN
}
MEDIA_LABELS = {
    "play_pause": "Play / Pause",
    "next_track": "Next track",
    "prev_track": "Previous track",
    "mute": "Mute",
    "volume_up": "Volume up",
    "volume_down": "Volume down",
}
TYPE_MAX_CHARS = 500

# ---- Win32 SendInput ----------------------------------------------------
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MAPVK_VK_TO_VSC = 0
# ULONG_PTR: pointer-sized, https://learn.microsoft.com/en-us/windows/win32/winprog/windows-data-types
ULONG_PTR = (ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8
             else ctypes.c_ulong)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = (("dx", ctypes.c_long), ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ULONG_PTR))


class KEYBDINPUT(ctypes.Structure):
    _fields_ = (("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ULONG_PTR))


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = (("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_ushort),
                ("wParamH", ctypes.c_ushort))


class _INPUTUNION(ctypes.Union):
    # MOUSEINPUT must be present: it is the union's largest member and sets
    # sizeof(INPUT) == 40 on 64-bit Windows (SendInput rejects anything else).
    _fields_ = (("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT))


class INPUT(ctypes.Structure):
    _fields_ = (("type", ctypes.c_ulong), ("u", _INPUTUNION))


def _user32():
    """user32 with explicit argtypes/restype (never a default-sized call)."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.argtypes = (ctypes.c_uint, ctypes.POINTER(INPUT),
                                 ctypes.c_int)
    user32.SendInput.restype = ctypes.c_uint
    user32.MapVirtualKeyW.argtypes = (ctypes.c_uint, ctypes.c_uint)
    user32.MapVirtualKeyW.restype = ctypes.c_uint
    return user32


def _map_virtual_key(vk):
    """The scan code of `vk` (MAPVK_VK_TO_VSC), for the extended-key flag."""
    return _user32().MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)


def _win32_send_input(events):
    """Send INPUT events; a partial send is an error, never silent."""
    array = (INPUT * len(events))(*events)
    sent = _user32().SendInput(len(events), array, ctypes.sizeof(INPUT))
    if sent != len(events):
        raise OSError(ctypes.get_last_error(),
                      f"SendInput sent {sent} of {len(events)} events")


def _key_event(vk, scan, flags):
    event = INPUT()
    event.type = INPUT_KEYBOARD
    event.u.ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0,
                            dwExtraInfo=0)
    return event


def _send_media(vk):
    """One media key: extended-key down + extended-key up."""
    scan = _map_virtual_key(vk)
    _win32_send_input([
        _key_event(vk, scan, KEYEVENTF_EXTENDEDKEY),
        _key_event(vk, scan, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP)])


def _send_text(text):
    """Type `text` as UTF-16 code units (layout-independent, no keyboard hook)."""
    data = text.encode("utf-16-le")
    events = []
    for index in range(0, len(data), 2):
        unit = int.from_bytes(data[index:index + 2], "little")
        events.append(_key_event(0, unit, KEYEVENTF_UNICODE))
        events.append(_key_event(0, unit, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
    _win32_send_input(events)


# ---- process / browser defaults -----------------------------------------
def _start_process(argv):
    """Start `argv` without a shell (non-blocking, no quoting, no injection)."""
    return subprocess.Popen(argv, shell=False)


def _open_default_browser(url):
    """Open `url` with the default browser (non-blocking)."""
    return webbrowser.open(url)


# ---- action rules (shared with settings.py) ------------------------------
def parse_args(text):
    """The argument tokens of a launch action; [] for "".

    shlex.split(posix=False) keeps Windows backslashes intact but keeps the
    surrounding double quotes, so they are stripped per token. An unclosed
    quote is the caller's ValueError (settings.py reports it on Save).
    """
    tokens = shlex.split(text, posix=False)
    return [token[1:-1] if len(token) >= 2 and token[0] == token[-1] == '"'
            else token for token in tokens]


def media_problem(value):
    """None when `value` is one of MEDIA_KEYS, else the reason."""
    if isinstance(value, str) and value in MEDIA_KEYS:
        return None
    return "must be one of " + ", ".join(MEDIA_KEYS)


def type_problem(value):
    """None when `value` is usable typed text, else the reason."""
    if not isinstance(value, str):
        return "must be text"
    if not value:
        return "must not be empty"
    if "\x00" in value:
        return "must not contain a NUL character"
    if len(value) > TYPE_MAX_CHARS:
        return f"must be at most {TYPE_MAX_CHARS} characters"
    return None


def launch_problem(value, *, check_exists=False):
    """None when `value` is a usable executable path, else the reason.

    `check_exists` is the Save/UI rule: the path must name a file RIGHT NOW.
    load() leaves it off, so a moved exe does not delete the user's command
    (the listener warns at fire time instead).
    """
    if not isinstance(value, str):
        return "must be text"
    if not value:
        return "must not be empty"
    if check_exists and not os.path.isfile(value):
        return f"{value!r} is not an existing file"
    return None


def args_problem(value):
    """None when `value` parses as launch arguments, else the reason."""
    if not isinstance(value, str):
        return "must be text"
    try:
        parse_args(value)
    except ValueError as exc:
        return f"is not a valid argument list ({exc})"
    return None


def url_problem(value):
    """None when `value` is an http(s) URL with a host, else the reason.

    urllib.parse.urlparse alone accepts "https://" (no host), "file:///c:/x"
    and "javascript:alert(1)", so the scheme, the non-empty netloc and the
    bad-character check are all load-bearing.
    """
    if not isinstance(value, str):
        return "must be text"
    if not value:
        return "must not be empty"
    if any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
           for char in value):
        return "must not contain spaces or control characters"
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return "must be an http:// or https:// address with a host"
    return None


def action_summary(command):
    """A short human-readable label for the Activity tab and the command cards."""
    action_type = command.action_type
    if action_type == ACTION_MEDIA:
        return MEDIA_LABELS.get(command.action_value, command.action_value)
    if action_type == ACTION_TYPE:
        return f'Type "{command.action_value}"'
    if action_type == ACTION_LAUNCH:
        return f"Launch {os.path.basename(command.action_value)}"
    if action_type == ACTION_URL:
        return f"Open {urllib.parse.urlparse(command.action_value).netloc}"
    return command.hotkey


def execute(command, *, send_key=None, send_media=None, send_text=None,
            launch_proc=None, open_url=None):
    """Run one command's action; inject any seam (defaults resolved HERE).

    Raises ValueError / FileNotFoundError for an action that cannot run, so the
    listener can warn instead of dying; never passes bad input to Popen or the
    browser.
    """
    action_type = command.action_type
    if action_type == ACTION_HOTKEY:
        (send_key or keyboard.press_and_release)(command.hotkey)
        return
    if action_type == ACTION_MEDIA:
        reason = media_problem(command.action_value)
        if reason is not None:
            raise ValueError(f"media action_value {reason}")
        (send_media or _send_media)(MEDIA_KEYS[command.action_value])
        return
    if action_type == ACTION_TYPE:
        reason = type_problem(command.action_value)
        if reason is not None:
            raise ValueError(f"type action_value {reason}")
        (send_text or _send_text)(command.action_value)
        return
    if action_type == ACTION_LAUNCH:
        reason = launch_problem(command.action_value, check_exists=True)
        if reason is not None:
            raise FileNotFoundError(f"launch action_value {reason}")
        argv = [command.action_value, *parse_args(command.action_args)]
        (launch_proc or _start_process)(argv)
        return
    if action_type == ACTION_URL:
        reason = url_problem(command.action_value)
        if reason is not None:
            raise ValueError(f"url action_value {reason}")
        (open_url or _open_default_browser)(command.action_value)
        return
    raise ValueError(f"unknown action_type {action_type!r}")
