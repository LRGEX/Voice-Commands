"""The app's one error log: what went wrong when nobody was watching.

`build_exe.py` builds a `--windowed` PyInstaller exe, where `sys.stdout` and
`sys.stderr` are `None` and `print()` writes nowhere (measured). So both default
reporters of an exception that nothing catches are silent there:

  * Tk hands an exception raised by an `after`/widget callback to
    `tkinter.Misc.report_callback_exception`, whose default prints the traceback
    to `sys.stderr`
    (https://docs.python.org/3/library/tkinter.html#tkinter.Misc.report_callback_exception).
  * `threading.excepthook` does the same for an uncaught exception in a worker
    thread
    (https://docs.python.org/3/library/threading.html#threading.excepthook).

Everything this module needs is in the stdlib: `traceback.format_exception`
(https://docs.python.org/3/library/traceback.html#traceback.format_exception)
turns the exception into the text that goes to the file -- formatting works in
a `--windowed` build, only printing it was lost.

The v3-30 incident: one raising pass in the window's drain loop ended the only
timer that reads the window's request queue, and the window never opened again;
the exception itself was unrecoverable. `install()` replaces both reporters and
`log_exception()` appends what the app's own code caught, so the next incident's
cause is in the file:

    %APPDATA%\\VoiceCommands\\error.log

The same traceback can repeat 10 times a second (the drain timer), so an
unchanged traceback is only counted; a different one flushes the count. The file
is bounded: above ~256 KB it keeps the last ~64 KB. Every write is best effort --
a log must never raise into the app or stop a thread.
"""

import os
import sys
import threading
import time
import traceback

LOG_NAME = "error.log"
MAX_BYTES = 256 * 1024       # above this the file is cut back to KEEP_BYTES
KEEP_BYTES = 64 * 1024       # what survives a truncation (whole lines)

_lock = threading.Lock()     # one writer: both hooks may fire on any thread
_path = None                 # None = logging disabled (unresolved/unwritable)
_installed = False
_original_hook = None        # the threading.excepthook install() replaced
_root = None                 # the Tk root whose reporter install() replaced
_root_reporter = None        # its original reporter (when it had one)
_root_had_reporter = False
_last_block = None           # the last traceback text written (de-duplication)
_repeats = 0                 # how often that text repeated since


def default_path():
    """%APPDATA%\\VoiceCommands\\error.log -- the settings folder itself.

    `settings` is imported and resolved HERE (L67), so a test that patches
    `settings.default_path` (tests/conftest.py's `no_real_appdata`) is heard.
    """
    import settings

    return os.path.join(os.path.dirname(settings.default_path()), LOG_NAME)


def _resolve(path):
    """The log file this install writes to; None when it cannot be resolved."""
    if path is not None:
        return os.fspath(path)
    try:
        return default_path()
    except Exception:                  # noqa: BLE001 - no path: logging is off
        return None


def install(path=None, root=None):
    """Replace the exception reporters; `path`/`root` are test-only seams.

    A failing path resolution (a test forbids the real APPDATA path) disables
    file writing without raising; a second install never re-saves an original
    that is already saved, so `reset()` restores the REAL default.
    """
    global _path, _installed, _original_hook, _last_block, _repeats
    global _root, _root_reporter, _root_had_reporter

    with _lock:
        _path = _resolve(path)
        _last_block, _repeats = None, 0
        if not _installed:
            _installed = True
            _original_hook = threading.excepthook
        threading.excepthook = _thread_hook
        if root is not None:
            if root is not _root:
                _root = root
                _root_had_reporter = "report_callback_exception" in vars(root)
                try:
                    _root_reporter = root.report_callback_exception
                except Exception:          # noqa: BLE001 - no reporter to keep
                    _root_reporter = None
            try:
                root.report_callback_exception = _tk_report
            except Exception:              # noqa: BLE001 - a dead root: no hook
                pass


def reset(root=None):
    """Put both reporters back and forget the path (tests and app shutdown)."""
    global _path, _installed, _original_hook, _last_block, _repeats
    global _root, _root_reporter, _root_had_reporter

    with _lock:
        if _original_hook is not None:
            threading.excepthook = _original_hook
        target = _root if root is None else root
        if target is not None and target is _root:
            try:
                if _root_had_reporter:
                    target.report_callback_exception = _root_reporter
                else:
                    del target.report_callback_exception
            except Exception:              # noqa: BLE001 - a destroyed root
                pass
        _path = None
        _installed = False
        _original_hook = None
        _root = None
        _root_reporter = None
        _root_had_reporter = False
        _last_block = None
        _repeats = 0


def log_exception(where="uncaught"):
    """Append the exception being handled right now (a caught one)."""
    exc_type, exc_value, exc_traceback = sys.exc_info()
    _write(where, exc_type, exc_value, exc_traceback)


def _write(where, exc_type, exc_value, exc_traceback):
    """One timestamped block; identical tracebacks are counted, never repeated."""
    global _last_block, _repeats

    try:
        body = "".join(
            traceback.format_exception(exc_type, exc_value, exc_traceback))
    except Exception:                  # noqa: BLE001 - a log must never raise
        return
    with _lock:
        if _path is None:
            return
        try:
            if body == _last_block:
                _repeats += 1
                return
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            folder = os.path.dirname(os.path.abspath(_path))
            os.makedirs(folder, exist_ok=True)
            with open(_path, "a", encoding="utf-8") as handle:
                if _repeats:
                    handle.write(f"repeated {_repeats} more times\n")
                handle.write(f"{stamp} {where}\n{body}")
            _last_block, _repeats = body, 0
            if os.path.getsize(_path) > MAX_BYTES:
                _truncate(_path)
        except Exception:                  # noqa: BLE001 - a log must never raise
            pass


def _truncate(path):
    """Keep the last KEEP_BYTES of the file, starting at a whole line."""
    with open(path, "rb") as handle:
        data = handle.read()
    text = data[-KEEP_BYTES:].decode("utf-8", "ignore")
    if "\n" in text:
        text = text[text.find("\n") + 1:]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _tk_report(exc_type, exc_value, exc_traceback):
    """What Tk calls for a raising callback (installed on the root)."""
    _write("tk callback", exc_type, exc_value, exc_traceback)


def _thread_hook(args):
    """What Python calls for an uncaught exception in a worker thread."""
    _write(f"thread {getattr(args.thread, 'name', '?')}", args.exc_type,
           args.exc_value, args.exc_traceback)
