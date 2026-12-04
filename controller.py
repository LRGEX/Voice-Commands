"""
The app's state owner: one listener thread, one event dispatcher, no UI.

`AppController` is the only thing that starts or stops the recognition loop. The
tray (tray.py) and the window (window.py) call its methods and read `state` /
`tooltip` / `snapshot()`; they never touch `listener.Listener` or its thread.

Threads (the MAIN thread is reserved for Tk in v0-05, which is why pystray runs
detached and the listener lives here):
  vcv-listener  the current Listener.run()
  vcv-dispatch  the ONLY reader of the events queue: it updates the state and
                notifies the subscribers, and it never dies from one of them.

An events queue is shared by every run (the Listener is handed the same queue
each start), so turning the listener off and on never re-points a reader.
"""

import collections
import queue
import threading
import time

import settings
from listener import Listener

POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
LISTENER_THREAD = "vcv-listener"
DISPATCH_THREAD = "vcv-dispatch"
HISTORY_SIZE = 50     # the window shows the newest 20 of these

STATE_LISTENING = "listening"
STATE_PAUSED = "paused"
STATE_ERROR = "error"
ENDED_MESSAGE = "listener ended"


def build_listener(config, events, stop_event):
    """The production Listener for one settings object: no model, no mic yet."""
    return Listener(commands=config.commands, mic_device=config.mic_device,
                    model_path=config.model_path, events=events,
                    stop_event=stop_event)


class AppController:
    """Listening on/off, the last status and the events -- the UI's only door.

    settings_path: None means the real %APPDATA% file (settings.default_path).
    listener_factory: (config, events, stop_event) -> Listener, so the tests can
    inject the model, a key sender and an audio source.
    errors: settings problems and runtime problems (a subscriber that raised),
    shown in the tooltip, never raised to the UI.
    """

    def __init__(self, settings_path=None, listener_factory=build_listener):
        self.settings_path = settings_path
        self._factory = listener_factory
        self.events = queue.Queue()
        self.state = STATE_PAUSED
        self.listening = False
        self.command_count = 0
        self.last_trigger = None
        self.message = None          # the error text, or "listener ended"
        self.errors = []
        self.warnings = []
        # The window's read-only view (v0-05): the last loaded commands and the
        # newest events, both written under _run_lock and copied by snapshot().
        self.commands = ()
        self.history = collections.deque(maxlen=HISTORY_SIZE)
        self._subscribers = []
        self._toggle_lock = threading.Lock()   # one start/stop at a time
        self._run_lock = threading.Lock()      # guards _listener / listening
        self._listener = None
        self._listener_thread = None
        self._closed = False
        self._done = threading.Event()
        self._dispatcher = threading.Thread(target=self._dispatch,
                                            name=DISPATCH_THREAD, daemon=True)
        self._dispatcher.start()

    # ---- what the UI reads ------------------------------------------------
    @property
    def status_text(self):
        """The disabled menu line and the first part of the tooltip."""
        if self.state == STATE_ERROR:
            return "error: " + (self.message or "listener stopped")
        if self.state == STATE_LISTENING:
            suffix = "" if self.command_count == 1 else "s"
            return f"listening ({self.command_count} command{suffix})"
        return f"paused ({self.message})" if self.message else "paused"

    @property
    def tooltip(self):
        """One short tray line: status, then the last trigger, then a problem."""
        parts = ["Voice Commands \u2014 " + self.status_text]
        if self.last_trigger is not None:
            parts.append(f'last: {self.last_trigger["phrase"]} '
                         f'{self.last_trigger["confidence"]:.2f}')
        if self.errors:
            parts.append(self.errors[0])
        elif self.warnings:
            parts.append(self.warnings[-1])
        return " \u2014 ".join(parts)

    def subscribe(self, callback):
        """Call `callback()` after every state change.

        Usually on the dispatcher thread, but also on the caller of a refused
        start_listener and on the listener thread when a run ends on its own:
        a subscriber must be safe from those (tray.refresh is; v0-05's window
        must hand the call to Tk's thread).
        """
        self._subscribers.append(callback)

    # ---- listening on/off -------------------------------------------------
    def start_listener(self):
        """Load the settings and run ONE new Listener.

        False once exited, and while a run that missed its stop budget is still
        alive: a second listener would press the same hotkey twice.
        """
        started = self._start_listener()
        if not started and not self._closed:
            # A refusal changes the tooltip and no listener event will carry it
            # to the tray, so notify here (after the lock: a subscriber may
            # call back into the controller).
            self._notify()
        return started

    def _start_listener(self):
        with self._toggle_lock:
            if self._closed:
                return False
            previous = self._listener_thread
            if previous is not None and previous.is_alive():
                # stop_listener could not join it in time: a second listener
                # would press the same hotkey twice (two Discord clips).
                self.errors.append("the previous listener has not stopped yet")
                return False
            config, errors = settings.load(self.settings_path)
            self.errors = list(errors)
            self.warnings = []
            self.last_trigger = None
            self.message = None
            listener = self._factory(config, self.events, threading.Event())
            thread = threading.Thread(target=self._run_listener, args=(listener,),
                                      name=LISTENER_THREAD, daemon=True)
            with self._run_lock:
                self._listener = listener
                self._listener_thread = thread
                self.listening = True
                self.command_count = len(config.commands)
                self.state = STATE_LISTENING
                # Kept after a stop too: the window still lists them when paused.
                self.commands = tuple(
                    {"phrase": command.phrase, "hotkey": command.hotkey,
                     "min_confidence": command.min_confidence,
                     "cooldown_sec": command.cooldown_sec}
                    for command in config.commands)
            thread.start()
            return True

    def stop_listener(self):
        """Stop the listener and join its thread (<= 2 s); True when it is gone.

        False means the run outlived JOIN_TIMEOUT and is still the controller's
        current run, so the next start refuses instead of adding a second one.
        Runs under the toggle lock, so a start can never interleave with it: at
        most one listener thread exists at any time.
        """
        with self._toggle_lock:
            with self._run_lock:
                listener, thread = self._listener, self._listener_thread
                self._listener = None
                self._listener_thread = None
                self.listening = False
                self.command_count = 0
                if self.state != STATE_ERROR:
                    self.state = STATE_PAUSED
                    self.message = None
            if listener is None:
                return True
            listener.stop_event.set()
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=JOIN_TIMEOUT)
            if thread is None:
                return True
            with self._run_lock:
                if thread.is_alive():
                    # Out of budget: keep it as the current run, so the next
                    # start refuses instead of adding a second listener.
                    self._listener = listener
                    self._listener_thread = thread
                    return False
            return True

    def toggle(self):
        """Pause or resume the listener; returns the new `listening` value."""
        with self._run_lock:              # every write of `listening` holds this
            listening = self.listening
        if listening:
            self.stop_listener()
        else:
            self.start_listener()
        return self.listening

    def exit(self):
        """Stop the listener and the dispatcher; safe from any thread but their own."""
        current = threading.current_thread()
        self._closed = True
        self.stop_listener()
        self._done.set()
        if current is not self._dispatcher:
            self._dispatcher.join(timeout=JOIN_TIMEOUT)

    # ---- the listener thread ---------------------------------------------
    def _run_listener(self, listener):
        try:
            listener.run()
        finally:
            self._note_end(listener)

    def _note_end(self, listener):
        """An unexpected end (WAV EOF, or run() returning): show paused, not error."""
        with self._run_lock:
            if listener is not self._listener:
                return                     # a run stop_listener already took over
            self._listener = None
            self._listener_thread = None
            self.listening = False
            self.command_count = 0
            if self.state == STATE_LISTENING:
                self.state = STATE_PAUSED
                self.message = ENDED_MESSAGE
        # The run's last event ("stopped") was dispatched while the state was
        # still "listening", so nothing else carries this change to the UI:
        # without it the tray shows listening forever. Outside _run_lock, so a
        # subscriber may call back into the controller.
        self._notify()

    # ---- the one event reader --------------------------------------------
    def _dispatch(self):
        while not self._done.is_set():
            try:
                event = self.events.get(timeout=POLL_TIMEOUT)
            except queue.Empty:
                continue
            try:
                self._handle(event)
            except Exception as exc:           # noqa: BLE001 - a bad event is data
                self.errors.append(f'{event.get("type")}: {exc}')
            self._notify()

    def _handle(self, event):
        kind = event["type"]
        if kind == "listening":
            if not self.listening:
                return                          # from a run that is already paused
            self.command_count = len(event["commands"])
            self.state = STATE_LISTENING
            self.message = None
        elif kind == "triggered":
            self.last_trigger = {"phrase": event["phrase"],
                                 "confidence": event["confidence"]}
            self._remember(event["phrase"], event.get("hotkey"),
                           event["confidence"], "fired")
        elif kind == "ignored":
            # The reason and the confidence come from the listener's event; the
            # window shows "-" when a run does not carry a confidence (v0-05).
            self._remember(event["phrase"], event.get("hotkey"),
                           event.get("confidence"),
                           f'ignored: {event.get("reason")}')
        elif kind == "error":
            self.state = STATE_ERROR
            self.message = event["message"]
        elif kind == "warning":
            self.warnings.append(f'{event["phrase"]}: {event["message"]}')
        # "stopped" changes nothing here: a paused run is already recorded by
        # stop_listener / _note_end, which notify the subscribers themselves
        # (this event arrives before that change is made). "ignored" only adds a
        # history row (v0-05); the run keeps listening.

    def _remember(self, phrase, hotkey, confidence, outcome):
        """One bounded history row, under the lock snapshot() reads with."""
        entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
                 "confidence": confidence, "outcome": outcome}
        with self._run_lock:
            self.history.append(entry)

    def snapshot(self):
        """A consistent COPY of everything the window shows; safe from any thread.

        Read under _run_lock (the same lock the writes use). _run_lock is released
        before stop_listener joins the listener, which is why the UI thread may
        read while a stop is in flight.
        """
        with self._run_lock:
            return {"state": self.state,
                    "status_text": self.status_text,
                    "listening": self.listening,
                    "command_count": self.command_count,
                    "commands": self.commands,
                    "history": tuple(self.history),
                    "warnings": tuple(self.warnings),
                    "errors": tuple(self.errors),
                    "message": self.message}

    def _notify(self):
        for callback in list(self._subscribers):
            try:
                callback()
            except Exception as exc:           # noqa: BLE001 - e.g. tray.refresh
                self.errors.append(f"subscriber: {exc}")
