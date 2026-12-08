"""Test-wide guard rails: the suite must never press a real key, open the mic or
resolve the real settings file.

Every test injects its own key sender and audio source (see tests/test_listener.py).
The real entry points are replaced here and the test FAILS if one is reached, so a
test that forgets to inject can never fire Alt+C on the desktop (a real listener
may be running on this PC) and never opens a microphone. The settings guard lives
here too, so it protects every test module, not just the one that defined it.
"""

import os
import time
import uuid

import keyboard
import pytest
import sounddevice as sd
from model_locator import model_path
from vosk import Model

import settings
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


@pytest.fixture(autouse=True)
def no_real_appdata(monkeypatch):
    """Any path-less settings call must fail loudly, never touch the real file."""

    def forbidden(*args, **kwargs):
        raise AssertionError(
            "a test resolved the real APPDATA settings path; pass an explicit path")

    monkeypatch.setattr(settings, "default_path", forbidden)


@pytest.fixture(autouse=True)
def no_real_hotkey(monkeypatch):
    """A test may never reach the real RegisterHotKey (v3-12, F117/L42).

    Every hotkey test injects a fake backend or a hotkey_factory; this is the
    safety net for the one that forgets: the default Win32 backend refuses to
    register and the teardown fails the test loudly. The import is guarded so
    a tree without global_hotkey.py (the fail-before run) still loads.
    """
    touched = []
    try:
        import global_hotkey
    except Exception:                      # noqa: BLE001 - nothing to guard yet
        yield
        return

    def forbidden(*args, **kwargs):
        touched.append((args, kwargs))
        raise AssertionError(
            "tests must inject a hotkey backend or hotkey_factory")

    monkeypatch.setattr(global_hotkey.Win32Backend, "register", forbidden)
    yield
    assert touched == [], f"real RegisterHotKey used: {touched}"


@pytest.fixture(autouse=True)
def no_real_action(monkeypatch):
    """A test may never fire a real media key, typed text, process or browser.

    Every action test injects its own seams (or patches one of the module
    seams itself); this is the safety net for the one that forgets: the real
    `actions._win32_send_input`, `_start_process` and `_open_default_browser`
    refuse and the teardown fails the test loudly. The import is guarded so a
    tree without actions.py (the fail-before run, where this conftest is copied
    but the new module is not) still loads. `touched` and the original callables
    are yielded for the guard's own canary test; a normal test never uses them.
    """
    guard = {"touched": [], "originals": {}}
    try:
        import actions
    except ImportError:                    # nothing to guard yet
        yield guard
        return

    def forbidden(*args, **kwargs):
        guard["touched"].append((args, kwargs))
        raise AssertionError(
            "tests must inject an action seam (no real key/media/launch/browser)")

    for name in ("_win32_send_input", "_start_process", "_open_default_browser"):
        guard["originals"][name] = getattr(actions, name)
        monkeypatch.setattr(actions, name, forbidden)
    yield guard
    assert guard["touched"] == [], f"real action used: {guard['touched']}"


@pytest.fixture(autouse=True)
def no_real_filedialog(monkeypatch):
    """A test may never open a real OS file dialog (v3-16, F117/L42).

    The launch-action Browse button resolves `tkinter.filedialog.askopenfilename`
    in its handler, and every test injects the `browse_executable` seam; this is
    the safety net for the one that forgets (stdlib tkinter/filedialog.py,
    https://docs.python.org/3/library/dialog.html#tkinter.filedialog.askopenfilename).
    """
    import tkinter.filedialog

    def forbidden(*args, **kwargs):
        raise AssertionError("tests must inject the browse_executable seam")

    monkeypatch.setattr(tkinter.filedialog, "askopenfilename", forbidden)
    # v3-22: the About card's Export dialog uses the SAVE dialog; without this
    # the one test that forgets to inject `browse_export_path` would open a
    # real OS Save dialog (stdlib tkinter/filedialog.py, asksaveasfilename).
    def forbidden_save(*args, **kwargs):
        raise AssertionError("tests must inject the browse_export_path seam")

    monkeypatch.setattr(tkinter.filedialog, "asksaveasfilename",
                        forbidden_save)


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    """A test may never reach the network (v3-25).

    The updater resolves `urllib.request.urlopen` at CALL time (L67), and every
    updater test passes an explicit `opener=` seam. RAISE ONLY: the four tests
    that drive the real `app.main()` start the silent startup check, and a
    teardown touched-list assertion would fail them (the check swallows the
    error by design).
    """
    import urllib.request

    def forbidden(*args, **kwargs):
        raise AssertionError("tests must inject the opener seam (no network)")

    monkeypatch.setattr(urllib.request, "urlopen", forbidden)


@pytest.fixture(autouse=True)
def no_real_update_launch(monkeypatch):
    """A test may never start the REAL setup (v3-25, F117/L42).

    A forgotten `process_factory` would silently run the user's real installer,
    which uninstalls/reinstalls the app. The import is guarded so the
    fail-before tree (no updater.py yet) still loads.
    """
    try:
        import updater
    except Exception:                      # noqa: BLE001 - nothing to guard yet
        yield
        return

    def forbidden(*args, **kwargs):
        raise AssertionError(
            "tests must inject process_factory (never start the real setup)")

    monkeypatch.setattr(updater.SuspendedProcess, "create",
                        classmethod(forbidden))
    yield


TCL_INIT_ATTEMPTS = 5
TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init

# The one autostart location a test must never write (v1-03 N4). The tests use
# `HKCU\Software\VoiceCommandsTest\...` (autostart.py takes key_path /
# value_name), and a tmp folder for the old Startup .vbs.
REAL_RUN_KEYS = ("currentversion\\run", "currentversion\\runonce")
CHILD_KEY_WRITES = ("DeleteKey", "DeleteKeyEx")   # these NAME the key they write


def real_startup_folder():
    """The user's Startup folder, taken from APPDATA at fixture setup time."""
    appdata = os.environ.get("APPDATA", "")
    return os.path.normcase(os.path.abspath(os.path.join(
        appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")))


def _is_real_run_key(key_path):
    """Is this key path (or a key below it) the real Run/RunOnce key?"""
    path = os.path.normcase(str(key_path)).replace("/", "\\").strip("\\")
    return any(path == tail or path.endswith("\\" + tail)
               or ("\\" + tail + "\\") in path for tail in REAL_RUN_KEYS)


def _is_real_startup_path(target, folder):
    """Is this path inside the real Startup folder (and not a tmp copy)?"""
    if not folder or not isinstance(target, (str, bytes, os.PathLike)):
        return False
    try:
        path = os.path.normcase(os.path.abspath(os.fspath(target)))
    except (TypeError, ValueError):
        return False
    return path == folder or path.startswith(folder + os.sep)


@pytest.fixture(autouse=True)
def no_real_autostart(monkeypatch):
    """Fail any write to the real HKCU Run key or the real Startup folder.

    Every autostart test passes its own key path; this guard is the safety net
    for the one that forgets (v1-03 N4, L35). Registry handles opened through
    OpenKey/CreateKeyEx are remembered (and kept alive, so their identity cannot
    be reused), so a write is allowed only through a handle the guard itself
    opened for a non-Run key; a write straight on HKEY_CURRENT_USER is refused.
    A DeleteKey/DeleteKeyEx NAMES the child key, so the name is checked too
    (an ancestor handle such as the Software key plus the real Run key would
    otherwise slip through), and every write into the real Startup folder is
    refused: os.remove/unlink, os.rename/replace, os.open with write flags,
    os.mkdir, open(), shutil.rmtree() and shutil.move() (audit v1-03, minor 2).
    """
    import winreg

    folder = real_startup_folder()
    opened = {}          # id(PyHKEY) -> the sub_key it was opened with
    keep = []            # keeps each PyHKEY alive: no id can be reused

    def tracked(original):
        def wrapper(key, sub_key=None, *args, **kwargs):
            handle = original(key, sub_key, *args, **kwargs)
            opened[id(handle)] = "" if sub_key is None else str(sub_key)
            keep.append(handle)
            return handle
        return wrapper

    def guarded_write(original, name):
        def wrapper(key, *args, **kwargs):
            sub_key = opened.get(id(key))
            if sub_key is None:
                raise AssertionError(
                    "a test wrote the registry through a handle the guard did "
                    "not open (an autostart test must pass its own key_path)")
            if name in CHILD_KEY_WRITES:
                # DeleteKey/DeleteKeyEx name the CHILD key, so a handle on a
                # harmless ancestor (HKCU\Software) plus the real Run key as the
                # name would delete the real key unguarded.
                child = args[0] if args else kwargs.get("sub_key")
                if _is_real_run_key(child):
                    raise AssertionError(
                        f"a test deleted the real autostart key: {child}")
            if _is_real_run_key(sub_key):
                raise AssertionError(
                    f"a test wrote the real autostart key: {sub_key}")
            return original(key, *args, **kwargs)
        return wrapper

    def guarded_remove(original):
        def wrapper(path, *args, **kwargs):
            if _is_real_startup_path(path, folder):
                raise AssertionError(
                    f"a test wrote the real Startup folder: {path}")
            return original(path, *args, **kwargs)
        return wrapper

    def guarded_relocate(original):
        def wrapper(src, dst, *args, **kwargs):
            for path in (src, dst):
                if _is_real_startup_path(path, folder):
                    raise AssertionError(
                        f"a test wrote the real Startup folder: {path}")
            return original(src, dst, *args, **kwargs)
        return wrapper

    def guarded_open(original):
        def wrapper(file, mode="r", *args, **kwargs):
            writing = any(flag in str(mode) for flag in "wax+")
            if writing and _is_real_startup_path(file, folder):
                raise AssertionError(
                    f"a test wrote the real Startup folder: {file}")
            return original(file, mode, *args, **kwargs)
        return wrapper

    def guarded_tree(original):
        def wrapper(path, *args, **kwargs):
            if _is_real_startup_path(path, folder):
                raise AssertionError(
                    f"a test wrote the real Startup folder: {path}")
            return original(path, *args, **kwargs)
        return wrapper

    def guarded_os_open(original):
        def wrapper(path, flags, *args, **kwargs):
            writing = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT
                                    | os.O_APPEND | os.O_TRUNC))
            if writing and _is_real_startup_path(path, folder):
                raise AssertionError(
                    f"a test wrote the real Startup folder: {path}")
            return original(path, flags, *args, **kwargs)
        return wrapper

    def guarded_mkdir(original):
        """os.mkdir and, through it, os.makedirs and pathlib.Path.mkdir."""
        def wrapper(path, *args, **kwargs):
            if _is_real_startup_path(path, folder):
                raise AssertionError(
                    f"a test wrote the real Startup folder: {path}")
            return original(path, *args, **kwargs)
        return wrapper

    for name in ("OpenKey", "CreateKey", "CreateKeyEx"):
        monkeypatch.setattr(winreg, name, tracked(getattr(winreg, name)))
    for name in ("SetValue", "SetValueEx", "DeleteValue", "DeleteKey",
                 "DeleteKeyEx"):
        monkeypatch.setattr(winreg, name,
                            guarded_write(getattr(winreg, name), name))
    for name in ("remove", "unlink"):
        monkeypatch.setattr(os, name, guarded_remove(getattr(os, name)))
    monkeypatch.setattr(os, "mkdir", guarded_mkdir(os.mkdir))
    monkeypatch.setattr(os, "open", guarded_os_open(os.open))
    for name in ("rename", "replace"):
        monkeypatch.setattr(os, name, guarded_relocate(getattr(os, name)))
    import builtins
    import io
    import shutil
    for module in (builtins, io):
        monkeypatch.setattr(module, "open", guarded_open(module.open))
    monkeypatch.setattr(shutil, "rmtree", guarded_tree(shutil.rmtree))
    monkeypatch.setattr(shutil, "move", guarded_relocate(shutil.move))
    yield


def _drop_key_tree(key_path):
    """Delete one test key's values, the key, and its now-empty parent."""
    import winreg

    parent, name = key_path.rsplit("\\", 1)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_ALL_ACCESS) as key:
            names = [winreg.EnumValue(key, index)[0]
                     for index in range(winreg.QueryInfoKey(key)[1])]
            for value_name in names:
                winreg.DeleteValue(key, value_name)
    except FileNotFoundError:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, parent, 0,
                            winreg.KEY_ALL_ACCESS) as key:
            winreg.DeleteKey(key, name)
    except OSError:
        pass
    grand, parent_name = parent.rsplit("\\", 1)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, grand, 0,
                            winreg.KEY_ALL_ACCESS) as key:
            winreg.DeleteKey(key, parent_name)
    except OSError:
        pass                      # not empty: another test's key lives there


@pytest.fixture
def autostart_test_key():
    """A throwaway key below HKCU Software\\VoiceCommandsTest (one uuid).

    Never the real Run key: autostart.py takes key_path/value_name for exactly
    this. The key and its parent are removed even when the test fails.
    """
    key_path = "Software\\VoiceCommandsTest\\" + uuid.uuid4().hex
    yield key_path
    _drop_key_tree(key_path)


@pytest.fixture(autouse=True, scope="session")
def retry_tcl_init():
    """Retry the root creation that this PC's Tcl intermittently refuses.

    Measured here (Python 3.12, Windows 11): creating and destroying several Tk
    interpreters in ONE process sometimes fails inside `_tkinter.create` with
    `TclError: Can't find a usable init.tcl / tk.tcl in the following
    directories ... couldn't read file ...` for a file that exists. Plain
    `tkinter.Tk()` in a pytest file reproducing it 3 times out of 10 runs with
    13 roots -- CustomTkinter and this app are not involved. The next attempt in
    the same process succeeds, and the app creates exactly ONE root, so this is a
    test-process guard (v0-05 runs the real window here): only that exact Tcl
    error is retried, and a real Tk breakage still fails after the attempts.
    """
    import customtkinter
    import tkinter

    original = customtkinter.CTk

    def retrying(*args, **kwargs):
        last = None
        for attempt in range(TCL_INIT_ATTEMPTS):
            try:
                return original(*args, **kwargs)
            except tkinter.TclError as exc:
                if TCL_INIT_MARKER not in str(exc):
                    raise
                last = exc
                print(f"tk init retry {attempt + 1}/{TCL_INIT_ATTEMPTS}: {exc!r}")
                time.sleep(0.1)
        raise last

    customtkinter.CTk = retrying
    yield
    customtkinter.CTk = original


@pytest.fixture
def unique_lock_name():
    """A per-test mutex name: never the app's real lock (a listener may be running)."""
    return f"Local\\VoiceCommands.Test.{os.getpid()}.{uuid.uuid4().hex}"


@pytest.fixture(scope="session")
def model():
    """The real Vosk model, loaded once (~0.5 s) for the whole session.

    model_locator finds it in a git worktree too (the model folder is
    gitignored, so a worktree has none of its own: the main checkout is used).
    """
    return Model(str(model_path(MODEL_PATH)))


@pytest.fixture(autouse=True, scope="session")
def discard_the_temp_window_icon():
    """Remove the one `.ico` temp folder a window writes per process (m3).

    StatusWindow.close() discards it (Gate 1 note 4), but a test window built on
    the shared root is torn down with app_helpers.discard_window(), so without
    this each pytest process would leave one `vcv-icon-*` folder in %TEMP%.
    Imported inside the fixture: a tree without icons.py must not fail to load.
    """
    yield
    try:
        import icons

        icons.discard_window_icon()
    except Exception:                       # noqa: BLE001 - cleanup is best effort
        pass


@pytest.fixture(scope="session")
def shared_root():
    """The ONE CTk root the whole session shares (v3-18).

    Each test module used to build its own session root (18 Tcl interpreters
    for the run); they now alias this one. The three recorder modules keep
    their own MODULE-scoped mapped 1x1 root (L27/L56): a mapped root breaks the
    withdrawn-root assumption the window tests rely on. Imported inside the
    fixture so a tree without customtkinter still loads.
    """
    import customtkinter

    return customtkinter.CTk()
