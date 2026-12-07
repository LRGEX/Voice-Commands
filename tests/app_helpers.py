"""Test-only helpers for the tray app (app.py, controller.py, tray.py, lock).

The tray modules are imported INSIDE a function, never at module level: the
runner's fail-before run copies the test files onto the pre-fix tree, where
app.py / controller.py / tray.py / instance_lock.py do not exist yet. A
module-level import would be a load error there, so a missing module becomes
`pytest.fail(..., pytrace=False)` -- a plain assertion failure whose output
carries no interpreter load-error text.

Everything here is real: the real AppController, the real Listener, the real
Vosk model (injected, so no per-toggle load) and a recording key sender. The
audio is a plain bytes iterator, so no microphone is opened.
"""

import gc
import importlib
import json
import threading
import time
import uuid
import wave
from contextlib import contextmanager
from pathlib import Path

import pytest

import listener as listener_module

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers


def tray_module(name):
    """Import a module this item adds, or fail the test as a plain assertion.

    `from None` keeps the interpreter's own message out of the output and the
    bare `except` keeps the exception class name out of the source excerpt: a
    fail-before run must read as an assertion failure, never as a load error.
    """
    try:
        return importlib.import_module(name)
    except Exception:                      # noqa: BLE001 - absent module = not built
        raise pytest.fail.Exception(f"{name}.py is not built yet") from None


def tk_root():
    """One CustomTkinter root for the whole test session.

    Fewer Tcl interpreter creations to begin with (tests/conftest.py retries the
    measured flake); the app itself lives with exactly one root.
    """
    import customtkinter
    return customtkinter.CTk()


def make_window(controller, root=None, **kwargs):
    """A real StatusWindow; `root=None` gives it its own (fresh) CTk root."""
    window_module = tray_module("window")
    return window_module.StatusWindow(controller, root=root, **kwargs)


ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]


def write_settings(path, commands=None, **extra):
    """Write a settings.json for a test: the shared ONE_COMMAND unless given."""
    data = {"commands": ONE_COMMAND if commands is None else commands}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@contextmanager
def windows_on(root):
    """A `windows` fixture body: build real windows on `root`, tear them down.

    `own_root=True` gives one window its own CTk root and exercises the
    production close() path; every other window shares `root` and is discarded.
    """
    made = []

    def build(made_controller, own_root=False, **kwargs):
        window = make_window(made_controller,
                             root=None if own_root else root, **kwargs)
        made.append((window, own_root))
        return window

    try:
        yield build
    finally:
        for window, own_root in made:
            if own_root:
                window.close()
            else:
                discard_window(window, root)


def make_tray(controller, **kwargs):
    """A real TrayIcon with a name no other test uses.

    Measured (pystray 0.19.5, _win32.py:384): the Win32 window class is
    `'%s%dSystemTrayIcon' % (name, id(self))`, and a class is only unregistered
    inside `run()` (_win32.py:173). A test never runs the icon, so it leaks that
    class; a later icon that reuses the object address AND the name then dies in
    RegisterClassEx with `OSError: [WinError 1410] Class already exists`. A unique
    name per icon keeps the suite free of that collision.
    """
    tray = tray_module("tray")
    return tray.TrayIcon(controller, name=f"vcv-test-{uuid.uuid4().hex}", **kwargs)


def discard_window(window, root):
    """Tear down a window built on the shared root WITHOUT destroying that root.

    StatusWindow.close() is the production path (it destroys its own root); the
    shared root must outlive the test, so its children and pending jobs go only.
    The Tk objects those children own (a CTkFont per label/button) are finalized
    HERE, on the main thread: `tkinter.font.Font.__del__` makes a Tcl call
    (font.py:121) on whichever thread collects the cycle, and a worker doing that
    blocked for seconds in the real suite (measured: vcv-apply -> settings.save).
    """
    window._closed = True
    window._running = False
    while True:
        children = root.winfo_children()
        if not children:
            break
        children.pop().destroy()           # no loop variable keeps the last one
    gc.collect()
    for job in root.tk.splitlist(root.tk.call("after", "info")):
        try:
            root.after_cancel(job)
        except Exception:                        # noqa: BLE001 - already ran
            pass


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def wav_chunks(name):
    """One fixture's WAV body in the mic's chunk size."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def never_ending_audio():
    """Silence forever: a run the test ends with stop_event, not with EOF.

    The listener's feeder thread checks its source_done flag after every chunk,
    so it ends within 50 ms of the stop even though this generator never
    returns.
    """
    silence = bytes(BLOCK)
    while True:
        time.sleep(0.05)
        yield silence


def wait_until(predicate, timeout=5.0, step=0.01):
    """True as soon as predicate() does; the last check result otherwise.

    The 5 s default is a FAILURE-path cost only: a satisfied wait returns on the
    first poll. The old 2 s default was the suite's one real flake on a loaded
    PC (v2-06 11-auditor: the same test's 0.2 s assert passed while the 2 s wait
    timed out). Every fast path is unchanged.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return predicate()


def returns_while_blocked(release, call, what="the call", timeout=10.0):
    """Assert `call()` returns while the worker still holds `release`.

    Machine-independent "does not wait": the worker is blocked on an Event the
    TEST owns, so a correct caller (which queues the work) returns with the
    event still unset, however slow or loaded the machine is. A caller that
    joins the worker inline cannot return until the event is set.

    `timeout` is a WATCHDOG for the failing case only: it sets the event after
    10 s so a joining caller returns and the assertion fails instead of hanging
    the suite. On the passing path the watchdog is cancelled and the event is
    left for the test to release (a positive control must still complete).
    """
    watchdog = threading.Timer(timeout, release.set)
    watchdog.daemon = True
    watchdog.start()
    try:
        call()
        returned = not release.is_set()
    finally:
        watchdog.cancel()
    assert returned, f"{what} blocked until the worker was released"


def listener_threads():
    """The app's live listener threads (named in controller.py so tests can count)."""
    return [thread for thread in threading.enumerate()
            if thread.name == "vcv-listener" and thread.is_alive()]


def dispatcher_threads():
    return [thread for thread in threading.enumerate()
            if thread.name == "vcv-dispatch" and thread.is_alive()]


def make_controller(settings_path, model, chunks=never_ending_audio, sender=None):
    """A real AppController whose every Listener gets the injected seams."""
    controller_module = tray_module("controller")
    sender = Sender() if sender is None else sender

    def factory(config, events, stop_event):
        return listener_module.Listener(
            events=events, stop_event=stop_event, send_key=sender,
            audio_source=chunks(), model=model, commands=config.commands)

    controller = controller_module.AppController(settings_path=settings_path,
                                                 listener_factory=factory)
    if hasattr(controller, "use_model"):
        # v1-01a: the commands editor checks the vocabulary with the SAME model
        # the listeners decode with. A pre-fix controller has no such seam.
        controller.use_model(model)
    return controller


class StuckListener:
    """A run that ignores its stop_event past the controller's join budget (L18)."""

    def __init__(self, events, stop_event):
        self.events = events
        self.stop_event = stop_event
        self.release = threading.Event()

    def run(self):
        self.release.wait()             # the TEST decides when this run ends
        self.events.put({"type": "stopped"})


def make_stuck_controller(settings_path):
    """A real AppController whose every Listener misses the 2 s stop budget.

    stop_listener then times out, keeps the run registered and the next start is
    refused: v0-04's L18 state, the one the window's switch must agree with.
    release_stuck() lets the run end, so no thread outlives the test.
    """
    controller_module = tray_module("controller")
    made = []

    def factory(config, events, stop_event):
        listener = StuckListener(events, stop_event)
        made.append(listener)
        return listener

    controller = controller_module.AppController(settings_path=settings_path,
                                                 listener_factory=factory)
    controller.stuck_listeners = made
    return controller


def release_stuck(controller):
    """End every stuck run and join it, so the test leaves no listener thread."""
    for listener in getattr(controller, "stuck_listeners", []):
        listener.release.set()
    controller.stop_listener()


def close_controller(controller):
    """Tear a test's AppController down without the 0.25 s dispatcher idle.

    `AppController.exit()` joins the dispatcher, which waits out POLL_TIMEOUT
    (controller.py:41) in `events.get(timeout=POLL_TIMEOUT)` unless an event
    wakes it: measured 0.250-0.263 s per idle exit. Stop the run FIRST (a level
    event consumed by a still-listening run would be followed by another idle),
    then queue one `{"type": "level"}` event (its branch neither notifies nor
    repaints, and `listening` is already False so `level` is not changed), then
    exit: 0.000 s is the BEST case. A dispatcher scheduled in the residual
    window -- exit() itself still runs `_stop_hotkey()` and `stop_listener()` --
    can idle the full 0.25 s, so the saving is not guaranteed.

    Teardown only. A test whose SUBJECT is exit() keeps calling it directly.
    """
    controller.stop_listener()
    controller.events.put({"type": "level", "rms": None})
    controller.exit()
