"""
One global pause/resume hotkey (v3-12, user spec I46): Win32 RegisterHotKey.

`parse_pause_hotkey("ctrl+alt+p")` turns the settings string into the
(modifiers, vk) pair `RegisterHotKey` needs. `GlobalHotkey` registers it on a
dedicated daemon thread (`vcv-hotkey`), runs a GetMessageW loop that calls the
trigger callback on every WM_HOTKEY, and unregisters in `finally`. RegisterHotKey
is the OFFICIAL OS hotkey API: NO WH_KEYBOARD_LL keyboard hook is installed, so
the app stays anti-cheat safe (the locked I46 spec). The `keyboard` package is
never used here -- it installs an LL hook internally.

Every Win32 call below is configured explicitly (argtypes + restype), the way
foreground_app.py does it (ctypes otherwise defaults restype to c_int and
truncates 64-bit values). MSDN for each API used here:
  RegisterHotKey        https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registershotkey
  UnregisterHotKey      https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-unregistershotkey
  GetMessageW           https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmessagew
  PostThreadMessageW    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-postthreadmessagew
  PeekMessageW          https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew
  GetCurrentThreadId    https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getcurrentthreadid
The WM_HOTKEY message and the MOD_* values (including MOD_NOREPEAT) are
documented with RegisterHotKey:
  https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-hotkey

`backend` is the ONE seam the tests use: an allow-list object with the same
five methods, so a test NEVER reaches the real RegisterHotKey on the user's
desktop (lessons F117/L42; tests/conftest.py guards it). Stdlib only:
`ctypes` + `threading`.
"""

import ctypes
import threading
from ctypes import wintypes

# RegisterHotKey modifiers (MSDN, link above) and the message loop's ids.
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000       # never re-fire while the key is held (Win7+)
WM_HOTKEY = 0x0312          # https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-hotkey
WM_QUIT = 0x0012            # ends GetMessageW (returns 0)
PM_NOREMOVE = 0x0000        # PeekMessageW flag: only create the queue
# Our RegisterHotKey id: the docs allow 0x0000-0xBFFF for an application.
HOTKEY_ID = 0x5601
HOTKEY_THREAD = "vcv-hotkey"    # the dedicated registration/message thread
START_TIMEOUT = 2.0         # start()'s bounded wait for the registration result
JOIN_TIMEOUT = 2.0          # stop()'s join budget for that thread

_USER32 = ctypes.windll.user32
_KERNEL32 = ctypes.windll.kernel32


def _configure():
    """Set argtypes/restype on every Win32 function this module calls.

    Runs once at import, before any call: ctypes would otherwise pass our
    arguments as c_int defaults and read every return as a 32-bit int
    (https://docs.python.org/3/library/ctypes.html#loading-dynamic-link-libraries).
    """
    _USER32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int,
                                       wintypes.UINT, wintypes.UINT]
    _USER32.RegisterHotKey.restype = wintypes.BOOL
    _USER32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    _USER32.UnregisterHotKey.restype = wintypes.BOOL
    _USER32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
                                    wintypes.HWND, wintypes.UINT,
                                    wintypes.UINT]
    _USER32.GetMessageW.restype = ctypes.c_int    # 0 = WM_QUIT, -1 = error
    _USER32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT,
                                           wintypes.WPARAM, wintypes.LPARAM]
    _USER32.PostThreadMessageW.restype = wintypes.BOOL
    _USER32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
                                     wintypes.HWND, wintypes.UINT,
                                     wintypes.UINT, wintypes.UINT]
    _USER32.PeekMessageW.restype = wintypes.BOOL
    _KERNEL32.GetCurrentThreadId.argtypes = []
    _KERNEL32.GetCurrentThreadId.restype = wintypes.DWORD


_configure()


# ---- the one parser: settings string -> (modifiers, vk) ---------------------

# The four modifiers the settings accept, by their settings spelling.
MODIFIER_NAMES = {"ctrl": MOD_CONTROL, "alt": MOD_ALT,
                  "shift": MOD_SHIFT, "win": MOD_WIN}
# Named main keys (the settings spelling -> the Win32 virtual-key code).
NAMED_KEYS = {
    "space": 0x20, "tab": 0x09, "enter": 0x0D, "esc": 0x1B,
    "backspace": 0x08, "delete": 0x2E, "insert": 0x2D, "home": 0x24,
    "end": 0x23, "page up": 0x21, "page down": 0x22, "up": 0x26,
    "down": 0x28, "left": 0x25, "right": 0x27, "pause": 0x13,
    "scroll lock": 0x91,
}
# Keys allowed WITHOUT a modifier: F1-F24 (they never type anything) plus
# pause/scroll lock (the spec's list); every other key needs one.
BARE_KEYS = frozenset(NAMED_KEYS) & {"pause", "scroll lock"} | {
    f"f{number}" for number in range(1, 25)}


def _key_vk(token):
    """The virtual-key code for one main-key token, or None if it is not one."""
    if len(token) == 1 and "a" <= token <= "z":
        return ord(token.upper())            # 'a'-'z' -> 0x41-0x5A
    if len(token) == 1 and "0" <= token <= "9":
        return ord(token)                    # '0'-'9' -> 0x30-0x39
    if token.startswith("f") and token[1:].isdigit():
        number = int(token[1:])
        if 1 <= number <= 24:
            return 0x70 + number - 1         # F1-F24 -> 0x70-0x87
    return NAMED_KEYS.get(token)


def parse_pause_hotkey(text):
    """(modifiers, vk) for RegisterHotKey; ValueError with a clear reason.

    Modifiers: ctrl/alt/shift/win (MOD_CONTROL/MOD_ALT/MOD_SHIFT/MOD_WIN);
    MOD_NOREPEAT is OR'd in at registration, not returned here. Keys: a-z,
    0-9, f1-f24 and the named keys in NAMED_KEYS ("page up", "scroll lock",
    ...). Rejects, each with its own message: empty/whitespace-only, a
    non-string, an unknown token, a duplicate modifier, more than one main
    key, modifiers with no main key, and a non-function key with no modifier
    (a bare "p" or "space" would break normal typing; F1-F24, pause and
    scroll lock are allowed bare).
    """
    if not isinstance(text, str):
        raise ValueError("must be text")
    raw = text.strip()
    if not raw:
        raise ValueError("must not be empty")
    modifiers = 0
    seen = set()
    mains = []
    for part in raw.split("+"):
        token = " ".join(part.lower().split())
        if token in MODIFIER_NAMES:
            if token in seen:
                raise ValueError(f"duplicate modifier {token!r} in {text!r}")
            seen.add(token)
            modifiers |= MODIFIER_NAMES[token]
            continue
        vk = _key_vk(token)
        if vk is None:
            raise ValueError(
                f"unknown token {part.strip()!r} in {text!r} (use ctrl, alt, "
                "shift, win or a key name)")
        mains.append((token, vk))
    if not mains:
        raise ValueError(f"{text!r} has modifiers but no main key")
    if len(mains) > 1:
        raise ValueError(f"only one main key is allowed, not {text!r}")
    token, vk = mains[0]
    if not modifiers and token not in BARE_KEYS:
        raise ValueError(
            f"key {token!r} needs a modifier (ctrl, alt, shift or win)")
    return modifiers, vk


# ---- the backend seam: the real Win32 calls, or a test's allow-list ---------

class Win32Backend:
    """The real OS backend: the five calls the hotkey thread makes.

    `prepare()` runs ON the hotkey thread: PeekMessageW(PM_NOREMOVE) forces
    the thread's message queue into existence (PostThreadMessageW needs it)
    and GetCurrentThreadId gives stop() the id to post WM_QUIT to.
    """

    def prepare(self):
        message = wintypes.MSG()
        _USER32.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_NOREMOVE)
        return _KERNEL32.GetCurrentThreadId()

    def register(self, hotkey_id, modifiers, vk):
        """RegisterHotKey(NULL, id, mods, vk): False means refused/in use."""
        return bool(_USER32.RegisterHotKey(None, hotkey_id, modifiers, vk))

    def unregister(self, hotkey_id):
        """UnregisterHotKey(NULL, id): False when it was not registered."""
        return bool(_USER32.UnregisterHotKey(None, hotkey_id))

    def post_quit(self, thread_id):
        """PostThreadMessageW(id, WM_QUIT, 0, 0): wakes GetMessageW."""
        return bool(_USER32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0))

    def next_message(self):
        """Block until a message: (msg_id, wparam), or None on WM_QUIT/error.

        This thread has no window, so the only messages it ever sees are our
        WM_HOTKEY and WM_QUIT; anything else is ignored (the loop checks).
        """
        message = wintypes.MSG()
        ok = _USER32.GetMessageW(ctypes.byref(message), None, 0, 0)
        if ok <= 0:                     # 0 = WM_QUIT, -1 = error: leave
            return None
        return message.message, message.wParam


# ---- the public hotkey object ----------------------------------------------

class GlobalHotkey:
    """One pause hotkey, registered on its own thread, toggling on trigger.

    hotkey: the settings string (parsed here, so a bad one raises at once).
    on_trigger: called on the `vcv-hotkey` thread for every WM_HOTKEY; an
    exception inside it is stored in `trigger_error` and swallowed, so one
    bad callback can never kill the loop.
    backend: the Win32Backend default, or a test's allow-list fake.
    start() -> (ok, error): bounded wait for the registration result; a
    refusal (hotkey in use by another program) is (False, message), never a
    crash. stop() posts WM_QUIT and joins; it is idempotent, safe when never
    started, and never joins the calling thread itself.
    """

    def __init__(self, hotkey, on_trigger, backend=None):
        self.hotkey = hotkey
        self.on_trigger = on_trigger
        self._modifiers, self._vk = parse_pause_hotkey(hotkey)
        self._backend = Win32Backend() if backend is None else backend
        self._lock = threading.Lock()   # the thread/result handover only
        self._thread = None
        self._thread_id = None
        self._ready = threading.Event() # set once the registration reported
        self._result = None
        self.trigger_error = None       # the last exception on_trigger raised

    def start(self, timeout=START_TIMEOUT):
        """Register on the `vcv-hotkey` thread; (ok, error), bounded wait."""
        with self._lock:
            if self._thread is None:
                self._ready = threading.Event()
                self._result = None
                thread = threading.Thread(target=self._run,
                                          args=(self._ready,),
                                          name=HOTKEY_THREAD, daemon=True)
                self._thread = thread
                thread.start()
            ready = self._ready
        ready.wait(timeout)
        with self._lock:
            result = self._result
        if result is None:
            return (False, f"could not register pause hotkey {self.hotkey!r} "
                           "(timed out)")
        return result

    def stop(self, timeout=JOIN_TIMEOUT):
        """Post WM_QUIT to the hotkey thread and join it; never raises.

        Idempotent: a second stop, or a stop of an instance that never
        started, does nothing. A stop called BY the hotkey thread itself (a
        registration swap requested from inside the trigger) posts the quit
        and skips the self-join, so the thread can never deadlock itself.
        """
        with self._lock:
            thread = self._thread
            self._thread = None
        if thread is None:
            return
        if thread is threading.current_thread():
            self._post_quit()
            return
        if thread.is_alive():
            # start() set _ready after prepare(): the queue and the thread id
            # exist by then, so the WM_QUIT post below cannot be lost.
            self._ready.wait(START_TIMEOUT)
            self._post_quit()
            thread.join(timeout)

    def _post_quit(self):
        thread_id = self._thread_id
        if not thread_id:
            return
        try:
            self._backend.post_quit(thread_id)
        except Exception:               # noqa: BLE001 - only costs the join
            pass

    def _run(self, ready):
        """On `vcv-hotkey`: register, pump WM_HOTKEY until WM_QUIT, unregister."""
        registered = False
        try:
            # The queue MUST exist before ready is set: start() returns right
            # after it, and stop() may post WM_QUIT the moment it does.
            self._thread_id = self._backend.prepare()
            registered = bool(self._backend.register(
                HOTKEY_ID, self._modifiers | MOD_NOREPEAT, self._vk))
            self._result = ((True, None) if registered else
                            (False, f"could not register pause hotkey "
                                    f"{self.hotkey!r} (it may be in use by "
                                    "another program)"))
            ready.set()
            if not registered:
                return
            while True:
                message = self._backend.next_message()
                if message is None:     # WM_QUIT (or a queue error): leave
                    break
                msg_id, wparam = message
                if msg_id == WM_HOTKEY and wparam == HOTKEY_ID:
                    try:
                        self.on_trigger()
                    except Exception as exc:     # noqa: BLE001 - never die
                        self.trigger_error = str(exc)
        except Exception as exc:                 # noqa: BLE001 - report it
            self._result = (False, f"could not register pause hotkey "
                                   f"{self.hotkey!r} ({exc})")
            ready.set()
        finally:
            ready.set()
            if registered:
                try:
                    self._backend.unregister(HOTKEY_ID)
                except Exception:               # noqa: BLE001 - best effort
                    pass
