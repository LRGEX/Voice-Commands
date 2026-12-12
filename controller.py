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
  vcv-model     the ONE Vosk model load (121 MB working set: load it once, share
                it with every run and the commands editor, never on the Tk thread)
  vcv-apply     the window's worker: a saved settings file is applied (stop/start)
  vcv-hotkey    the global pause hotkey (global_hotkey.py): RegisterHotKey,
                a GetMessageW loop, unregister on stop

An events queue is shared by every run (the Listener is handed the same queue
each start), so turning the listener off and on never re-points a reader.

Lock order: _toggle_lock -> _run_lock (never the other way round). The model has
its own _model_lock, which no code takes while holding another lock; a start may
hold _toggle_lock while it WAITS for a `vcv-model` load to finish (a join, not a
lock), and the model thread itself takes nothing else.
"""

import collections
import dataclasses
import os
import queue
import threading
import time

import actions
import autostart
import error_log
import global_hotkey
import settings
import sounds
import updater
import version
from listener import (Listener, Model, input_device_names, reinitialize_audio,
                      resolve_model_path)

POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
LISTENER_THREAD = "vcv-listener"
DISPATCH_THREAD = "vcv-dispatch"
MODEL_THREAD = "vcv-model"
SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
# v3-35 (F26): a Test failure is explained in a PLAIN sentence under the card
# that owns it; the raw exception goes to error_log (v3-30) and nowhere else.
ACTION_TEST_FILE_NOT_FOUND = "Could not start {name}: file not found"
ACTION_TEST_REFUSED = "Could not start {name}: Windows refused to run it"
ACTION_TEST_REFUSED_ACTION = "Could not run the action: Windows refused it"
ACTION_TEST_INVALID = "Could not run the action: the saved value is not valid"
ACTION_TEST_FAILED = "Could not run the action (details are in the log)"
RECONNECT_THREAD = "vcv-reconnect"       # the ONE microphone auto-reconnect poll
UPDATE_THREAD = "vcv-update"             # the ONE update check/download/install
UPDATE_POLL_THREAD = "vcv-update-poll"   # the periodic release check (v3-27)
UPDATE_CHECK_INTERVAL = 6 * 3600         # seconds between background checks
HISTORY_SIZE = 50     # the window shows the newest 20 of these

STATE_LISTENING = "listening"
STATE_PAUSED = "paused"
STATE_ERROR = "error"
AUTOSTART_FAILED = "could not change Start with Windows: {error}"
ENDED_MESSAGE = "listener ended"
RESTART_MESSAGE = "could not restart, try again"
CLOSED_MESSAGE = "the app is closing"
RECONNECT_MESSAGE = "Waiting for microphone\u2026"
RECONNECT_INTERVAL = 3.0  # seconds between microphone presence polls
# v3-38 (I67): 0 commands is a normal paused-like state, never an error.
NO_COMMANDS_STATUS = "No commands yet"
_ANY_MODEL = object()          # the key of a model the tests supplied ready-made


def build_listener(config, events, stop_event, model=None):
    """The production Listener for one settings object: no mic yet."""
    return Listener(commands=config.commands, mic_device=config.mic_device,
                    model_path=config.model_path, model=model, events=events,
                    stop_event=stop_event)


def action_test_message(command, exc):
    """The plain sentence a Test failure shows under its card (v3-35, F26).

    The exception's own text never reaches the window: it names internals and
    it is not a sentence a user can act on. A launch action names the file it
    could not start; everything else stays general. The raw cause goes to
    error_log.log_exception by the caller.
    """
    if command.action_type == actions.ACTION_LAUNCH:
        name = (os.path.basename(str(command.action_value or ""))
                or str(command.action_value or ""))
        if isinstance(exc, FileNotFoundError):
            return ACTION_TEST_FILE_NOT_FOUND.format(name=name)
        if isinstance(exc, OSError):
            return ACTION_TEST_REFUSED.format(name=name)
    if isinstance(exc, ValueError):
        return ACTION_TEST_INVALID
    if isinstance(exc, OSError):
        return ACTION_TEST_REFUSED_ACTION
    return ACTION_TEST_FAILED


def _command_rows(commands):
    """The window's plain-data copy of the commands, one dict per command."""
    return tuple({"phrase": command.phrase, "hotkey": command.hotkey,
                  "min_confidence": command.min_confidence,
                  "cooldown_sec": command.cooldown_sec,
                  "apps": tuple(command.apps),
                  "action_type": command.action_type,
                  "action_value": command.action_value,
                  "action_args": command.action_args,
                  "enabled": command.enabled,
                  "aliases": tuple(command.aliases),
                  "refire_on_silence": command.refire_on_silence,
                  "silence_delay_sec": command.silence_delay_sec,
                  "action_label": actions.action_summary(command)}
                 for command in commands)


class AppController:
    """Listening on/off, the last status and the events -- the UI's only door.

    settings_path: None means the real %APPDATA% file (settings.default_path).
    listener_factory: (config, events, stop_event) -> Listener, so the tests can
    inject the model, a key sender and an audio source; None builds the real
    Listener with the ONE shared model (build_listener).
    model: an already loaded Vosk model, used instead of loading one (the tests
    inject the session model; the app passes none and loads it lazily).
    errors: settings problems and runtime problems (a subscriber that raised),
    shown in the tooltip, never raised to the UI.
    settings / settings_errors: the loaded settings, the commands editor's base.
    Both stay None / [] until ensure_editor_ready() runs or a start loads the
    file: building the controller must not touch settings.json.
    hotkey_factory: (hotkey, on_trigger) -> GlobalHotkey, so the tests inject
    a fake and NEVER register a real OS hotkey; None builds the real one.
    autostart_key_path / autostart_value_name: the Run key to read and write.
    The real one by default; the tests pass their own key, so a test never
    touches the real HKCU Run key.
    action_runner: (command) -> None for the commands' Test button (v3-15);
    None runs actions.execute(command) with the real seams, so the tests inject
    a recorder and never fire a real action (tests/conftest.py guards the rest).
    reinitialize_audio / list_input_devices: the microphone seams of the
    reconnect loop (v3-23); None resolves listener.reinitialize_audio /
    listener.input_device_names at CALL time (L67), so existing monkeypatches
    keep working.
    reconnect_interval: seconds between polls while waiting for the mic.
    """

    def __init__(self, settings_path=None, listener_factory=None, model=None,
                 autostart_key_path=None, autostart_value_name=None,
                 hotkey_factory=None, action_runner=None,
                 reinitialize_audio=None, list_input_devices=None,
                 reconnect_interval=RECONNECT_INTERVAL,
                 update_checker=None, update_downloader=None,
                 update_launcher=None, is_installed=None,
                 update_check_interval=UPDATE_CHECK_INTERVAL):
        self.settings_path = settings_path
        self._factory = listener_factory
        self._reinitialize_audio = reinitialize_audio
        self._list_input_devices = list_input_devices
        self.reconnect_interval = reconnect_interval
        self.events = queue.Queue()
        self.state = STATE_PAUSED
        self.listening = False
        self.command_count = 0
        self.last_trigger = None
        self.message = None          # the error text, or "listener ended"
        self.errors = []
        self.warnings = []
        # The Activity tab's microphone level (v2-02): the LATEST chunk's RMS
        # only, written by the dispatcher and read by the window's poll. It is
        # never in `history` and a level event never notifies (no repaint).
        self.level = None
        # The phrase-less warning (the v1-01b mic fallback) and the banner's
        # dismiss, both reset by every listener start.
        self.mic_warning = None
        self.mic_warning_dismissed = False
        # The window's read-only view (v0-05): the last loaded commands and the
        # newest events, both written under _run_lock and copied by snapshot().
        self.commands = ()
        self.settings = None         # the commands editor's base, loaded lazily
        self.settings_errors = []
        # v3-01: the config the RUNNING run started with (never `self.settings`,
        # which an apply overwrites even when its restart failed), and whether a
        # failed restart is still waiting for a run to become free.
        self._started_settings = None
        self._restart_pending = False
        # v3-38 (I67): the user's INTENT to listen. start_listener() sets it,
        # stop_listener() clears it; a transition from 0 commands to the first
        # one auto-starts only when it is still True (a fresh install), never
        # after the user paused.
        self._want_listening = False
        self.history = collections.deque(maxlen=HISTORY_SIZE)
        # "Start with Windows" (v1-03). Nothing is read here: refresh_autostart()
        # reads the Run key once the app starts, so building a controller never
        # touches the registry (a test builds one on every case).
        self.autostart_key_path = (autostart.RUN_KEY if autostart_key_path is None
                                   else autostart_key_path)
        self.autostart_value_name = (autostart.RUN_VALUE
                                     if autostart_value_name is None
                                     else autostart_value_name)
        self.autostart_available = autostart.available()
        self.autostart_enabled = False
        self.autostart_reason = "" if self.autostart_available else autostart.AVAILABLE_IN_EXE
        # The migration's one status line ("moved autostart to ..."): a field,
        # never `warnings`, because _start_locked() clears those on every start.
        self.autostart_message = None
        # The last failed/refused Run-key write ("could not change ..."): the UI
        # shows it next to the switch, otherwise a refused write looked like a
        # click that simply did nothing (audit v1-03, minor 3).
        self.autostart_problem = None
        self._subscribers = []
        self._toggle_lock = threading.Lock()   # one start/stop at a time
        self._run_lock = threading.Lock()      # guards _listener / listening / settings
        self._listener = None
        self._listener_thread = None
        self._closed = False
        # v3-23: the microphone auto-reconnect. `reconnecting` is the UI flag
        # (snapshot()["reconnecting"]); the policy flags say whether a run may
        # be retried at all, and are all written under _run_lock.
        self.reconnecting = False
        self._reconnect_thread = None
        self._reconnect_cancel = None
        self._allow_reconnect = False
        self._recoverable_error = False
        self._done = threading.Event()
        # The ONE Vosk model (0.5 s to load, 121 MB more working set: never two)
        self._model = model
        self._model_path = _ANY_MODEL if model is not None else None
        self._model_error = None
        self._model_loaded = model is not None
        self._model_thread = None
        self._model_lock = threading.Lock()
        # "Sound on trigger" (v2-04): the real player unless a test injects one
        # (use_sound_player), and the loaded setting, both set by a start.
        self._sound = sounds.SoundPlayer()
        self._sound_error_logged = False
        self.sound_on_trigger = False
        # The Settings tab's Test button (v2-07): set by the `vcv-sound` thread
        # that play failed on, read and cleared by the window's render. A plain
        # attribute under no lock: the window shows the latest one and moves on.
        self.sound_test_error = None
        # The commands' Test button (v3-15): its runner, and the last failure
        # text its vcv-action-test thread wrote (read and cleared by the cards).
        self._action_runner = action_runner
        self.action_test_error = None
        self.action_test_phrase = None   # the card the sentence belongs to
        # v3-35: the phrase of the action the last Test SENT (success), read and
        # cleared by the card that shows "Sent ..." for a moment (v3-37).
        self.action_test_sent = None
        # v3-37 (F8): the ONE card's voice test, or None. Plain data (a dict),
        # written under _run_lock like every other state field and copied by
        # snapshot(): the listener's hold only REPORTS a confidence, so the Tk
        # thread never waits on the run.
        self._voice_test = None
        self._voice_test_token = 0
        # The global pause/resume hotkey (v3-12): its OWN lock, never taken
        # while holding _toggle_lock or _run_lock -- stopping the registration
        # joins the `vcv-hotkey` thread, which reaches this controller through
        # toggle() and may be waiting for _toggle_lock (gate 1 note 2).
        self._hotkey_lock = threading.Lock()
        self._hotkey = None            # the running GlobalHotkey, or None
        self._hotkey_key = None        # the pause_hotkey it was applied for
        self._hotkey_error = None      # the active registration error line
        self._hotkey_factory = (global_hotkey.GlobalHotkey
                                if hotkey_factory is None else hotkey_factory)
        # The in-app updater (v3-25): every seam is resolved at CALL time (L67),
        # so conftest's network/process guards stay effective. `_update` is a
        # plain dict copied by snapshot() under its own LEAF lock: it is never
        # held while calling a seam, the launcher, teardown or exit().
        self._update_checker = update_checker
        self._update_downloader = update_downloader
        self._update_launcher = update_launcher
        self._is_installed = is_installed
        self._update_lock = threading.Lock()
        self._update_thread = None
        self._update_cancel = None
        # v3-27: the periodic check -- ONE daemon thread, its own cancel event.
        self.update_check_interval = update_check_interval
        self._update_poll_thread = None
        self._update_poll_cancel = None
        self._update = {"status": "idle",
                        "current_version": version.VERSION,
                        "latest_version": None,
                        "progress": None,
                        "message": "",
                        "can_install": self._installed_now(),
                        "release_url": None,
                        "download_url": None,
                        "sha256": None}
        self._dispatcher = threading.Thread(target=self._dispatch,
                                            name=DISPATCH_THREAD, daemon=True)
        self._dispatcher.start()

    # ---- what the UI reads ------------------------------------------------
    @property
    def no_commands(self):
        """True for the NORMAL 0-commands state (v3-38, I67).

        Only a healthy file with an EMPTY list: a broken settings.json keeps
        its errors and its "fix settings.json by hand" path, so the UI never
        tells that user to add a command.
        """
        config = self.settings
        return (config is not None and not config.commands
                and not self.settings_errors)

    @property
    def status_text(self):
        """The disabled menu line and the first part of the tooltip."""
        if self.no_commands:
            return NO_COMMANDS_STATUS
        if self.reconnecting:
            return RECONNECT_MESSAGE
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

    # ---- Start with Windows (the HKCU Run key) ----------------------------
    def refresh_autostart(self):
        """Read the Run key and tell the UI; after app start and every change.

        Measured: an OpenKey + QueryValueEx is 0.03 ms, so this may run on the
        caller's thread. The write (enable/disable) is the caller's business:
        the window gives it a worker (L31), the tray already runs off Tk.
        """
        enabled = autostart.is_enabled(key_path=self.autostart_key_path,
                                       value_name=self.autostart_value_name)
        available = autostart.available()
        reason = autostart.reason(key_path=self.autostart_key_path,
                                  value_name=self.autostart_value_name)
        with self._run_lock:
            self.autostart_enabled = enabled
            self.autostart_available = available
            self.autostart_reason = reason
        self._notify()

    def set_autostart(self, enabled):
        """Turn Start with Windows on/off; (ok, message). Never from a Tk click.

        The state shown afterwards is always the REAL registry state, so a
        refused write (from source) or a failed one reverts the switch.
        """
        try:
            if enabled:
                autostart.enable(key_path=self.autostart_key_path,
                                 value_name=self.autostart_value_name)
            else:
                autostart.disable(key_path=self.autostart_key_path,
                                  value_name=self.autostart_value_name)
        except (OSError, RuntimeError) as exc:
            message = AUTOSTART_FAILED.format(error=exc)
        else:
            message = None
        # Stored BEFORE refresh_autostart() notifies, so the paint that reverts
        # the switch also explains why (a later success clears it).
        with self._run_lock:
            self.autostart_problem = message
        self.refresh_autostart()
        return message is None, message

    def migrate_autostart(self, startup_folder=None):
        """Move the old Startup-folder .vbs to the Run key (frozen only).

        Called once by app.py at start, before the tray and the window exist.
        (changed, message); the message is kept in `autostart_message` so it
        survives a listener restart and shows in the Status tab.
        """
        changed, message = autostart.migrate(
            startup_folder=startup_folder,
            key_path=self.autostart_key_path,
            value_name=self.autostart_value_name)
        if message:
            with self._run_lock:
                self.autostart_message = message
        self.refresh_autostart()
        return changed, message

    # ---- listening on/off -------------------------------------------------
    def start_listener(self):
        """Load the settings and run ONE new Listener.

        False once exited, and while a run that missed its stop budget is still
        alive: a second listener would press the same hotkey twice.
        """
        with self._run_lock:
            # v3-38 (I67): the user asked to listen; a later first command may
            # auto-start on this intent (a fresh install, never --paused).
            self._want_listening = True
            # "Try again" cancels a pending poll: a manual start always wins.
            # A run that is still winding down cannot be replaced yet (the
            # start is refused below): keep the recoverable error it already
            # reported so the poll is re-armed instead of staying disarmed
            # forever (v3-23 audit minor, the same window as the apply fix).
            was_recoverable = self._recoverable_error
            pending = self._cancel_reconnect_locked()
        with self._toggle_lock:
            started = self._start_locked()
        self._join_reconnect(pending)
        if not started and was_recoverable:
            with self._run_lock:
                if (not self._closed and not self.reconnecting
                        and not self.no_commands):
                    # Restore the error the winding-down run already reported.
                    # Arming here is required: the run's end (_note_end) may
                    # already have run in the refusal gap, seen the cleared
                    # flags and NOT armed -- then no later event would ever
                    # arm it (v3-23 audit major). The poll waits for/as `prior`
                    # the still-live run, so it never re-inits under a stream.
                    self._allow_reconnect = True
                    self._recoverable_error = True
                    self._arm_reconnect_locked(self._listener_thread)
        # Outside _toggle_lock: applying the pause hotkey may join the
        # `vcv-hotkey` thread, and that thread reaches this very method
        # through toggle() (gate 1 note 2). Before _notify(), so a refused
        # registration is part of what the subscribers see.
        with self._run_lock:
            config = self.settings
        self._apply_hotkey(config)
        if not started and not self._closed:
            # A refusal changes the tooltip and no listener event will carry it
            # to the tray, so notify here (after the lock: a subscriber may
            # call back into the controller).
            self._notify()
        return started

    def _start_locked(self, config=None):
        """start_listener's body: the caller holds _toggle_lock.

        config: start with these settings instead of re-reading the file (the
        commands editor saved them). The run gets the ONE shared model, so a
        start never loads a second copy.
        """
        if self._closed:
            return False
        previous = self._listener_thread
        if previous is not None and previous.is_alive():
            # stop_listener could not join it in time: a second listener
            # would press the same hotkey twice (two Discord clips).
            self.errors.append("the previous listener has not stopped yet")
            return False
        if config is None:
            config, errors = settings.load(self.settings_path)
        else:
            errors = []
        self.errors = list(errors)
        if not config.commands:
            # v3-38 (I67): 0 commands is a normal state, not an error. No model
            # is loaded and no listener is built (the microphone never opens),
            # and a prior STATE_ERROR cannot stick.
            with self._run_lock:
                self.state = STATE_PAUSED
                self.message = None
                self.command_count = 0
                self.listening = False
                self.commands = ()
                self.settings = config
                self.settings_errors = list(errors)
                self.sound_on_trigger = bool(config.sound_on_trigger)
                self._started_settings = None
                self._restart_pending = False
            return False
        if self._hotkey_error:
            # A registration problem recorded earlier survives this reset
            # (gate 1 note 2): _apply_hotkey re-syncs it on every apply.
            self.errors.append(self._hotkey_error)
        self.warnings = []
        self.last_trigger = None
        self.message = None
        self.level = None
        self.mic_warning = None
        self.mic_warning_dismissed = False
        try:
            model = self._load_model(config.model_path)
        except RuntimeError:
            # The run must report it the way it always did: Listener.run()
            # loads the model itself and puts the error on the events queue.
            model = None
        listener = self._make_listener(config, model)
        thread = threading.Thread(target=self._run_listener, args=(listener,),
                                  name=LISTENER_THREAD, daemon=True)
        with self._run_lock:
            self._listener = listener
            self._listener_thread = thread
            self.listening = True
            self.command_count = len(config.commands)
            self.state = STATE_LISTENING
            # Kept after a stop too: the window still lists them when paused.
            self.commands = _command_rows(config.commands)
            self.settings = config
            self.settings_errors = list(errors)
            self.sound_on_trigger = bool(config.sound_on_trigger)
            self._started_settings = config
            self._restart_pending = False
            # A fresh run owns the reconnect state; the handle of an unwinding
            # vcv-reconnect thread must not collide with it (v3-23).
            self._reconnect_thread = None
            self._reconnect_cancel = None
            self.reconnecting = False
            self._recoverable_error = False
            self._allow_reconnect = True
            # v3-37 (F8): a test asked for while Listening was off waits in
            # `no-listening`; the USER's own click started this run, so only
            # now is the hold armed on the live listener -- the app never opens
            # the microphone by itself.
            self._arm_pending_voice_test_locked(config)
        thread.start()
        return True

    def _arm_pending_voice_test_locked(self, config):
        """Arm a `no-listening` voice test on THIS run (holds _run_lock).

        A command that is gone or switched off in the settings the run starts
        with cannot be tested (its phrase is not in the grammar), so the session
        goes instead of reporting a misleading "Nothing heard".
        """
        session = self._voice_test
        if session is None or session["phase"] != "no-listening":
            return
        command = next((candidate for candidate in config.commands
                        if candidate.phrase == session["phrase"]), None)
        if command is None or not command.enabled:
            self._voice_test = None
            return
        self._voice_test_token += 1
        session["token"] = self._voice_test_token
        session["threshold"] = command.min_confidence
        session["aliases"] = tuple(command.aliases)
        session["phase"] = "listening"
        self._arm_voice_test_locked(session)

    def _make_listener(self, config, model):
        """A Listener for one run: the injected factory, or the real one."""
        if self._factory is not None:
            return self._factory(config, self.events, threading.Event())
        return build_listener(config, self.events, threading.Event(), model=model)

    def stop_listener(self):
        """Stop the listener and join its thread (<= 2 s); True when it is gone.

        False means the run outlived JOIN_TIMEOUT and is still the controller's
        current run, so the next start refuses instead of adding a second one.
        Runs under the toggle lock, so a start can never interleave with it: at
        most one listener thread exists at any time.
        """
        with self._run_lock:
            # v3-38 (I67): the user paused; a later first command stays off.
            self._want_listening = False
            # A user pause always wins over the automatic retry (v3-23).
            was_reconnecting = self.reconnecting
            pending = self._cancel_reconnect_locked()
        with self._toggle_lock:
            stopped = self._stop_locked()
            self._restart_pending = False    # the user asked for paused
        self._join_reconnect(pending)
        if was_reconnecting:
            # There is no listener left to report the change: the banner, the
            # header subtitle and the tray must leave "Waiting ..." now.
            self._notify()
        return stopped

    def _stop_locked(self):
        """stop_listener's body: the caller holds _toggle_lock."""
        with self._run_lock:
            listener, thread = self._listener, self._listener_thread
            self._listener = None
            self._listener_thread = None
            self.listening = False
            self.command_count = 0
            self.level = None
            # v3-37 (F8): the run this test reported through is going away.
            self._clear_voice_test_locked()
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
            reconnecting = self.reconnecting
        # v3-38 (I67): with no command there is nothing to start; a stray
        # toggle (the pause hotkey included) is a safe no-op that changes no
        # intent and plays no sound.
        if not listening and not reconnecting and self.no_commands:
            return False
        # While reconnecting `listening` is False; pause must CANCEL the poll
        # instead of starting a second listener (v3-23).
        if listening or reconnecting:
            self.stop_listener()
        else:
            self.start_listener()
        return self.listening

    def _on_global_hotkey(self):
        """The global pause/resume hotkey: toggle, then the state cue (v3-14).

        The cue belongs HERE, not in toggle(): the header switch (window.py) and
        the tray's Pause item also call toggle() and must stay silent. It runs
        on its own `vcv-sound` daemon thread, so a blocking SND_MEMORY call
        never delays `vcv-hotkey` or the listener; a broken sound device is
        swallowed (the state change already happened).
        """
        with self._run_lock:
            was = self.listening
            closed = self._closed
        if closed:
            return
        now = self.toggle()
        if not self.sound_on_trigger or self._closed or now == was:
            return
        target = self._play_resume if now else self._play_pause
        threading.Thread(target=target, name=SOUND_THREAD, daemon=True).start()

    # ---- the in-app updater (v3-25) ---------------------------------------
    def _installed_now(self):
        """Resolve the install check at CALL time (L67)."""
        installed = self._is_installed
        if installed is None:
            installed = updater.is_installed
        try:
            return bool(installed())
        except Exception:                      # noqa: BLE001 - never on Tk's thread
            return False

    def _update_copy(self):
        """The public 'update' dict snapshot() hands the window."""
        with self._update_lock:
            return {"status": self._update["status"],
                    "current_version": self._update["current_version"],
                    "latest_version": self._update["latest_version"],
                    "progress": self._update["progress"],
                    "message": self._update["message"],
                    "can_install": self._update["can_install"],
                    "release_url": self._update["release_url"]}

    def _set_update(self, **changes):
        """Write the update state under its own (leaf) lock."""
        with self._update_lock:
            self._update.update(changes)

    def _update_busy_locked(self):
        """True when a check/download/install is in flight (holds _update_lock)."""
        thread = self._update_thread
        return ((thread is not None and thread.is_alive())
                or self._update["status"] in
                ("checking", "downloading", "installing"))

    def start_update_polling(self, interval=None):
        """Start the ONE periodic release check; False when one already runs.

        The thread waits `interval` seconds on a cancel event (never a fixed
        sleep, so exit() wakes it), then asks in the background. It skips
        cleanly while a check/download/install is in flight or an update is
        already there; a close stops it without a full interval.
        """
        with self._update_lock:
            if self._closed:
                return False
            thread = self._update_poll_thread
            if thread is not None and thread.is_alive():
                return False
            cancel = threading.Event()
            self._update_poll_cancel = cancel
            wait = self.update_check_interval if interval is None else interval
            thread = threading.Thread(target=self._update_poll_worker,
                                      args=(wait, cancel),
                                      name=UPDATE_POLL_THREAD, daemon=True)
            self._update_poll_thread = thread
        thread.start()
        return True

    def _update_poll_worker(self, interval, cancel):
        """On vcv-update-poll: wait, then one silent check when it is useful."""
        while not cancel.wait(interval):
            with self._update_lock:
                if (self._closed or self._update_busy_locked()
                        or self._update["status"] == "available"):
                    continue
            self.check_for_update(silent=True)

    def check_for_update(self, silent=False):
        """Start ONE background release check; False when one is in flight."""
        with self._update_lock:
            if self._closed or self._update_busy_locked():
                return False
            self._update.update(status="checking", message="", progress=None)
            thread = threading.Thread(target=self._check_update_worker,
                                      args=(silent,), name=UPDATE_THREAD,
                                      daemon=True)
            self._update_thread = thread
        thread.start()
        return True

    def _check_update_worker(self, silent):
        checker = self._update_checker
        if checker is None:
            checker = updater.check_latest
        try:
            with self._update_lock:
                current = self._update["current_version"]
            info = checker(current)
        except Exception as exc:               # noqa: BLE001 - never on Tk's thread
            if silent:
                # A startup check must never alarm an offline user.
                self._set_update(status="idle", message="", progress=None)
            else:
                self._set_update(status="error",
                                 message=str(exc) or "update check failed",
                                 progress=None)
            self._notify()
            return
        installed = self._installed_now()
        self._set_update(
            status="available" if info.update_available else "up_to_date",
            current_version=info.current_version,
            latest_version=info.latest_version,
            download_url=info.download_url,
            sha256=info.sha256,
            release_url=info.release_url,
            can_install=bool(info.update_available and installed),
            message="",
            progress=None)
        self._notify()

    def install_update(self, on_teardown=None):
        """Download, verify and hand the setup to the updater in the background."""
        with self._update_lock:
            if self._closed or self._update_busy_locked():
                return False
            url = self._update.get("download_url")
            sha256 = self._update.get("sha256")
        if not self._installed_now():
            self._set_update(status="error", progress=None,
                             message="updates need the installed app")
            self._notify()
            return False
        if not url:
            self._set_update(status="error", progress=None,
                             message="no update is available")
            self._notify()
            return False
        with self._update_lock:
            if self._closed or self._update_busy_locked():
                return False
            cancel = threading.Event()
            self._update_cancel = cancel
            self._update.update(status="downloading", progress=0.0,
                                message="")
            thread = threading.Thread(target=self._install_update_worker,
                                      args=(url, sha256, on_teardown, cancel),
                                      name=UPDATE_THREAD, daemon=True)
            self._update_thread = thread
        thread.start()
        return True

    def _install_update_worker(self, url, sha256, on_teardown, cancel):
        downloader = self._update_downloader
        if downloader is None:
            downloader = updater.download_installer
        launcher = self._update_launcher
        if launcher is None:
            launcher = updater.launch_update

        def on_progress(downloaded, total):
            ratio = None
            if total:
                ratio = min(1.0, max(0.0, downloaded / float(total)))
            self._set_update(progress=ratio)

        try:
            setup_path = downloader(url, expected_sha256=sha256,
                                    on_progress=on_progress,
                                    cancel_event=cancel)
        except Exception as exc:               # noqa: BLE001 - never on Tk's thread
            self._set_update(status="error", progress=None,
                             message=str(exc) or "update download failed")
            self._notify()
            return
        with self._update_lock:
            if self._closed or cancel.is_set():
                return
            self._update.update(status="installing", progress=1.0, message="")
        self._notify()

        def teardown():
            try:
                if on_teardown is not None:
                    on_teardown()
            finally:
                self.exit()

        try:
            launcher(setup_path, teardown=teardown, exit_fn=os._exit)
        except Exception as exc:               # noqa: BLE001 - the app stays alive
            self._set_update(status="error", progress=None,
                             message=str(exc) or "could not start the installer")
            self._notify()

    def exit(self):
        """Stop the listener and the dispatcher; safe from any thread but their own."""
        current = threading.current_thread()
        with self._run_lock:
            # Under the lock, BEFORE disarming, so no new vcv-reconnect can
            # spawn after this point (v3-23).
            self._closed = True
            pending = self._cancel_reconnect_locked()
        # The pause hotkey goes FIRST (gate 1 note 2): its thread may be
        # inside toggle() -> start_listener(), and a trigger arriving while
        # the controller is half-closed must find _closed already set.
        self._stop_hotkey()
        self.stop_listener()
        self._join_reconnect(pending)
        self._done.set()
        # The updater (v3-25): cancel a running download and give its thread a
        # bounded join. Skip it when THIS thread is the update thread, and while
        # a successful launch is installing: launch_update's teardown thread is
        # what calls exit(), and joining the install thread from there would
        # wait on itself (bounded 2 s stall on every real upgrade).
        with self._update_lock:
            cancel = self._update_cancel
            if cancel is not None:
                cancel.set()
            update_thread = self._update_thread
            update_status = self._update["status"]
            # v3-27: the poll wakes with the same lock; joined last, so the
            # dispatcher join above never waits on it.
            poll_cancel = self._update_poll_cancel
            if poll_cancel is not None:
                poll_cancel.set()
            poll_thread = self._update_poll_thread
        if current is not self._dispatcher:
            self._dispatcher.join(timeout=JOIN_TIMEOUT)
        if (update_thread is not None and current is not update_thread
                and update_status != "installing"):
            update_thread.join(timeout=JOIN_TIMEOUT)
        if poll_thread is not None and current is not poll_thread:
            poll_thread.join(timeout=JOIN_TIMEOUT)

    # ---- the global pause/resume hotkey (v3-12) ---------------------------
    def _apply_hotkey(self, config):
        """Register, replace or remove the global pause hotkey for `config`.

        Called ONLY outside _toggle_lock and _run_lock: it stops the old
        registration and joins its `vcv-hotkey` thread, which may be blocked
        in toggle() -> start_listener() waiting for _toggle_lock (gate 1
        note 2). The requested hotkey already registered is a NO-OP, so a
        trigger that resumes listening never tears down its own thread. A
        refused registration is recorded in self.errors and never raised:
        listening continues without the hotkey.
        """
        if config is None or self._closed:
            return
        wanted = config.pause_hotkey or ""
        with self._hotkey_lock:
            if self._closed:
                return
            previous = self._hotkey_error
            current = self._hotkey_key or ""
            if current == wanted and (wanted == "" or self._hotkey is not None):
                # Already in the requested state (or already off): nothing to
                # touch -- the trigger thread may be the caller here.
                self._sync_hotkey_error(previous)
                return
            old = self._hotkey
            self._hotkey = None
            self._hotkey_key = wanted
            self._hotkey_error = None
            if old is not None:
                try:
                    old.stop()          # the join: never under the two locks
                except Exception:       # noqa: BLE001 - a broken stop is data
                    pass
            if wanted:
                try:
                    hotkey = self._hotkey_factory(wanted, self._on_global_hotkey)
                    ok, detail = hotkey.start()
                except Exception as exc:        # noqa: BLE001 - never raise
                    ok, detail = False, str(exc)
                if ok:
                    self._hotkey = hotkey
                else:
                    self._hotkey_error = (
                        str(detail) if detail else
                        f"could not register pause hotkey {wanted!r}")
            self._sync_hotkey_error(previous)

    def _sync_hotkey_error(self, previous):
        """Keep EXACTLY the current registration problem in self.errors.

        Called under _hotkey_lock: drop the line recorded last time (a
        successful retry or a changed hotkey makes it stale), then re-add
        the active one -- _start_locked() resets self.errors on every start,
        so this is what brings the line back instead of losing it.
        """
        if previous is not None:
            self.errors = [line for line in self.errors if line != previous]
        if (self._hotkey_error is not None
                and self._hotkey_error not in self.errors):
            self.errors.append(self._hotkey_error)

    def _stop_hotkey(self):
        """Stop and unregister the pause hotkey; idempotent, never raises."""
        with self._hotkey_lock:
            old = self._hotkey
            self._hotkey = None
            self._hotkey_key = None
            self._hotkey_error = None
        # The join happens OUTSIDE the lock: exit() may run while the hotkey
        # thread waits for it inside toggle(); _closed stops any re-apply.
        if old is not None:
            old.stop()

    # ---- the shared model and the commands editor -----------------------
    @property
    def model(self):
        """The shared Vosk model, or None while it loads / after a failure."""
        return self._model

    @property
    def model_error(self):
        """Why the model could not be loaded, or None."""
        return self._model_error

    def use_sound_player(self, player):
        """Play the trigger click through `player` (the tests record the calls)."""
        self._sound = player

    def use_model(self, model):
        """Adopt an already loaded model instead of loading one (the tests)."""
        with self._model_lock:
            self._model = model
            self._model_path = _ANY_MODEL
            self._model_error = None
            self._model_loaded = True

    def ensure_settings_ready(self):
        """Load settings.json ONCE for the Settings tab; NEVER load the model.

        The Settings tab only shows the saved values (the sound switch, the
        About card, the picker): it needs the file, not the 121 MB model, so
        this is `ensure_editor_ready` without its `vcv-model` request. The file
        is read on the calling thread (measured 1 ms), and a file that already
        failed keeps its errors and is never written over.
        """
        with self._run_lock:
            if self.settings is not None:
                return
        config, errors = settings.load(self.settings_path)
        loaded = None
        with self._run_lock:
            if self.settings is None:          # another caller may have won
                self.settings = config
                self.settings_errors = list(errors)
                loaded = config
        # Outside _run_lock (the hotkey swap takes its own lock; gate 1 site).
        self._apply_hotkey(loaded)

    def export_settings(self, path):
        """Back up the loaded settings to `path`; (ok, message).

        Refuses while the loaded file has errors: exporting the DEFAULTS a
        broken file fell back to would silently replace the user's backup with
        something the app never displayed. The current settings are loaded
        first (without the model) when nothing has been read yet.
        """
        if self.settings is None:
            self.ensure_settings_ready()
        with self._run_lock:
            config = self.settings
            errors = list(self.settings_errors)
        if errors:
            return False, "the settings file has errors: " + "; ".join(errors)
        if config is None:
            return False, "the settings are not loaded"
        try:
            settings.export_settings(config, path)
        except (OSError, ValueError) as exc:
            return False, str(exc)
        return True, ""

    def import_settings(self, path):
        """Import validated settings from `path`; (ok, message).

        Validation runs FIRST: a missing/corrupt/invalid file leaves the active
        settings, settings.json and the running listener completely untouched.
        Only a fully valid file reaches apply_settings (atomic save + restart
        when listening, stay paused while paused).
        """
        imported, errors = settings.import_settings(path)
        if imported is None:
            return False, "; ".join(errors)
        ok, message = self.apply_settings(imported)
        return ok, message or ""

    @property
    def settings_file(self):
        """The settings path this app reads and writes (the About card).

        An explicit path wins; only the production app (built with no path) asks
        `settings.default_path()` -- the tests pass their own, so the real
        %APPDATA% file is never resolved (tests/conftest.py forbids it).
        """
        if self.settings_path is not None:
            return str(self.settings_path)
        return settings.default_path()

    def ensure_editor_ready(self):
        """Load settings.json ONCE and start the model load; returns at once.

        The window calls this the first time the Commands tab is opened. The
        file is read on the calling thread (a few ms, measured: 1 ms) and the
        model load (0.51 s, 121 MB) starts on a `vcv-model` thread, so the Tk
        thread never waits for it. A file that already failed to load keeps its
        errors and starts no model: the editor must not save over it.
        """
        with self._run_lock:
            loaded = None
            if self.settings is None:
                config, errors = settings.load(self.settings_path)
                self.settings = config
                self.settings_errors = list(errors)
                loaded = config
            model_path = self.settings.model_path
            failed = bool(self.settings_errors)
        # Outside _run_lock, only for THIS load's first read (gate 1 site).
        self._apply_hotkey(loaded)
        if not failed:
            self._start_model_load(model_path)

    @property
    def theme(self):
        """The loaded settings' theme, or None before any settings were read.

        The window must not resolve the settings path itself (the tests forbid
        the real %APPDATA% path, and reading it on the Tk thread is the wrong
        place anyway): the theme arrives with the settings the controller loads.
        """
        with self._run_lock:
            config = self.settings
        return None if config is None else config.theme

    def editor_state(self):
        """A COPY of the loaded settings for the editor; safe from any thread."""
        with self._run_lock:
            config = self.settings
            errors = tuple(self.settings_errors)
        if config is None:
            return {"commands": (), "errors": errors, "version": None,
                    "mic_device": None, "model_path": None,
                    "theme": settings.DEFAULT_THEME,
                    "sound_on_trigger": settings.DEFAULT_SOUND_ON_TRIGGER,
                    "pause_hotkey": settings.DEFAULT_PAUSE_HOTKEY}
        return {"commands": tuple(config.commands), "errors": errors,
                "version": config.version, "mic_device": config.mic_device,
                "model_path": config.model_path, "theme": config.theme,
                "sound_on_trigger": config.sound_on_trigger,
                "pause_hotkey": config.pause_hotkey}

    def _start_model_load(self, model_path):
        """Start the ONE `vcv-model` load for `model_path`; returns at once.

        The window calls this on the Tk thread, so it must never wait for a load
        that is already running (measured before the fix: 421-517 ms blocked on
        the caller's thread behind a start's load, then a second Model built).
        """
        return self._request_model(model_path)

    def _request_model(self, model_path):
        """The ONE load registration: the `vcv-model` thread, or None if loaded.

        Every path that needs the model asks here, so a load a listener start
        began is visible to the editor and the Model is never built twice.
        """
        with self._model_lock:
            if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
                return None
            thread = self._model_thread
            if thread is not None and thread.is_alive():
                if self._model_path != model_path:
                    # A load for another path is running: retarget IT instead of
                    # handing its result to this request (never a second load).
                    self._model_path = model_path
                    self._model = None
                    self._model_error = None
                    self._model_loaded = False
                return thread
            self._model_path = model_path
            self._model = None
            self._model_error = None
            self._model_loaded = False
            thread = threading.Thread(target=self._load_model_in_background,
                                      args=(model_path,), name=MODEL_THREAD,
                                      daemon=True)
            self._model_thread = thread
            thread.start()
            return thread

    def _load_model_in_background(self, model_path):
        """On `vcv-model`: the real load; the outcome is state, never an exception.

        A request for another path retargets this SAME thread (`_request_model`),
        so after every load the path is checked again under the lock: a superseded
        result is discarded and the new path is loaded. The thread registration is
        cleared only when this loop exits, never between loads.
        """
        while True:
            try:
                model = Model(resolve_model_path(model_path))
            except Exception as exc:        # noqa: BLE001 - shown, not raised
                with self._model_lock:
                    if self._model_path != model_path:
                        # `use_model` adopted one ready-made: drop this outcome.
                        if self._model_path is _ANY_MODEL:
                            if self._model_thread is threading.current_thread():
                                self._model_thread = None
                            return
                        model_path = self._model_path
                        continue
                    self._model = None
                    self._model_error = str(exc)
                    self._model_loaded = False   # a later request retries it
                    if self._model_thread is threading.current_thread():
                        self._model_thread = None
                    return
            with self._model_lock:
                if self._model_path != model_path:
                    if self._model_path is _ANY_MODEL:
                        if self._model_thread is threading.current_thread():
                            self._model_thread = None
                        return
                    model_path = self._model_path
                    continue
                self._model = model
                self._model_error = None
                self._model_loaded = True
                if self._model_thread is threading.current_thread():
                    self._model_thread = None
                return

    def _load_model(self, model_path):
        """The shared Model for `model_path`, waited for; raises when it failed.

        Only a caller that may block uses this (a listener start on `vcv-start` /
        `vcv-apply`, never the Tk thread): it joins the ONE `vcv-model` thread, so
        the object a start hands the listener is the one the editor checks. A
        request that another caller superseded mid-join is asked for again, so
        the caller always gets the model (or the error) of ITS path.
        """
        while True:
            thread = self._request_model(model_path)
            if thread is not None and thread is not threading.current_thread():
                thread.join()
            with self._model_lock:
                if self._model_path in (model_path, _ANY_MODEL):
                    if self._model is not None:
                        return self._model
                    thread = self._model_thread
                    if thread is None or not thread.is_alive():
                        raise RuntimeError(f"{model_path}: {self._model_error}")
                # Superseded while it waited: ask for THIS path again.

    @staticmethod
    def _restart_fields(config):
        """What build_listener hands the run: commands, mic_device, model_path.

        build_listener (controller.py:55-60) passes exactly those three to
        Listener.__init__ (listener.py:248-258). A change to anything else
        (theme, sound_on_trigger) is UI-only and must not stop/start the run.
        """
        if config is None:
            return None
        return (tuple(config.commands), config.mic_device, config.model_path)

    def apply_settings(self, new_settings):
        """Save the editor's settings and restart the listener with them.

        (ok, message). One _toggle_lock section: save, then (only when a field
        the listener reads changed) _stop_locked + _start_locked, so no other
        start/stop can interleave. A refused stop keeps the old run registered
        and reports RESTART_MESSAGE: a second listener would press the same
        hotkey twice. While paused the file is saved and the next start uses it;
        a retry after a failed restart still starts once the old run is gone.
        _notify() runs after the lock (L19).
        """
        with self._run_lock:
            # Whether a run was live when the user asked for the apply: a run
            # that dies DURING it (settings.save, or the stop/start below) must
            # keep its auto-reconnect, unlike one that was already paused.
            was_listening = self.listening
            # v3-37: a saved change ends a running voice test (its command may
            # be gone or re-thresholded), exactly like a tab change or a stop.
            self._clear_voice_test_locked()
            # A poll already waiting for the microphone was cancelled above too;
            # the user did NOT pause, so the apply must re-arm it (v3-23 audit).
            was_reconnecting = self.reconnecting
            # A recoverable error already recorded by a run whose thread is
            # still winding down (its _note_end is ahead): the cancel clears
            # the flag, so remember it to hand it back to that same run.
            was_recoverable = self._recoverable_error
            current = self._listener
            pending = self._cancel_reconnect_locked()
        rearm = False
        try:
            with self._toggle_lock:
                if self._closed:
                    return False, CLOSED_MESSAGE
                try:
                    settings.save(new_settings, self.settings_path)
                except OSError as exc:
                    # The settings did not change, but the poll cancelled on
                    # entry must still be handed its waiting microphone back:
                    # the user did not pause, so restore BOTH policy flags here
                    # (an early return skips the block below) or state=error
                    # would stick forever (v3-23 audit major).
                    if was_reconnecting or was_recoverable:
                        with self._run_lock:
                            if not self._closed:
                                self._allow_reconnect = True
                                self._recoverable_error = True
                                rearm = True
                    return False, f"could not save the settings: {exc}"
                with self._run_lock:
                    listening = self.listening
                    # A stop that missed its budget (v0-04) left the run registered
                    # while `listening` went False: a retry must stop it too, or it
                    # keeps pressing the OLD hotkeys while the apply says success.
                    stale = (not listening and self._listener_thread is not None
                             and self._listener_thread.is_alive())
                    # Compare against what the RUNNING run started with: `settings`
                    # is overwritten below even when the restart then fails.
                    restart = (self._restart_fields(new_settings)
                               != self._restart_fields(self._started_settings))
                    # v3-38 (I67): the apply that adds the FIRST command to an
                    # empty file may auto-start, but only on the user's intent.
                    had_commands = (self.settings is not None
                                    and bool(self.settings.commands))
                    self.settings = new_settings
                    self.settings_errors = []
                    self.sound_on_trigger = bool(new_settings.sound_on_trigger)
                    # The file changed, so the window's list follows it right away
                    # (gate: the Status tab agrees with the file after every apply).
                    self.commands = _command_rows(new_settings.commands)
                failed = False
                if not new_settings.commands:
                    # v3-38 (I67): 0 commands after a save (the last command was
                    # deleted) is a NORMAL state: stop the run, never try to
                    # start one. The intent to listen is preserved, so Undo
                    # restarts only if the user had it on before the delete.
                    if (listening or stale) and not self._stop_locked():
                        failed = True
                    else:
                        with self._run_lock:
                            self._started_settings = None
                            self._restart_pending = False
                            if not self.listening:
                                self.state = STATE_PAUSED
                                self.message = None
                elif (not had_commands and not failed and not self.listening
                      and self._want_listening
                      and any(command.enabled
                              for command in new_settings.commands)):
                    # v3-38 (I67): the first command of a fresh install starts
                    # listening automatically; after a user pause it stays off.
                    if not self._start_locked(new_settings):
                        failed = True
                elif listening and restart:
                    if not self._stop_locked():
                        self._restart_pending = True
                        failed = True
                    elif not self._start_locked(new_settings):
                        self._restart_pending = True
                        failed = True
                elif stale:
                    # Always stop a stale run, whatever the diff (gate 1 note 1).
                    if not self._stop_locked():
                        failed = True
                    elif restart and self._restart_pending:
                        if not self._start_locked(new_settings):
                            failed = True
                elif restart and self._restart_pending:
                    # The failed restart's run ended on its own: retrying the same
                    # settings must start a run, not claim what does not listen.
                    if not self._start_locked(new_settings):
                        failed = True
                with self._run_lock:
                    if self.listening:
                        # A UI-only apply (theme, sound) needs no restart but
                        # still cancelled the poll above; the run that survives
                        # it must keep its auto-reconnect armed, or a later
                        # disconnect would never recover (v3-23 audit major).
                        # A recoverable error ALREADY recorded by this still
                        # running run is kept on purpose: its thread has not
                        # reached _note_end yet, and clearing the flag here
                        # would disarm the poll it arms on the way out
                        # (v3-23 audit major, the wind-down window).
                        self._allow_reconnect = True
                        if was_recoverable and self._listener is current:
                            # The SAME run, still on its way out, reported the
                            # recoverable error: give the flag back so its own
                            # _note_end arms the poll (a restarted run cleared
                            # it in _start_locked and must not inherit it).
                            self._recoverable_error = True
                    elif ((was_listening or was_reconnecting)
                          and new_settings.commands
                          and not self._closed):
                        # The run died DURING this apply, or the user was already
                        # waiting for the microphone, so the poll cancelled on
                        # entry has no successor. Re-enable arming -- and let a
                        # recoverable error that is still queued arm it in
                        # _handle -- or state=error would stick forever and
                        # only "Try again" would recover (v3-23 audit major).
                        # `was_recoverable`: the cancelled run reported the
                        # error and then ended INSIDE the save (before
                        # `_note_end` could arm it), so restore that flag too,
                        # whatever its identity is by now (v3-23 audit major).
                        self._allow_reconnect = True
                        if was_reconnecting or was_recoverable:
                            self._recoverable_error = True
                        rearm = True
        finally:
            # After _toggle_lock is released: the poll thread may be waiting for
            # that same lock (v3-23, the deadlock trap). Join it BEFORE a
            # replacement is spawned, so there is never a second poll.
            self._join_reconnect(pending)
            if rearm:
                with self._run_lock:
                    # Re-check under the lock: a concurrent Pause, "Try again"
                    # or exit() during the join must never be overridden.
                    if (self._allow_reconnect and self._recoverable_error
                            and not self._closed and not self.listening):
                        self._arm_reconnect_locked()
                self._notify()
        # Outside _toggle_lock (it may join the hotkey thread), before
        # _notify() so subscribers see the registration result (gate 1 site).
        self._apply_hotkey(new_settings)
        self._notify()
        return (False, RESTART_MESSAGE) if failed else (True, None)

    def set_command_enabled(self, index, enabled):
        """Switch ONE command on/off and save+restart through apply_settings.

        (ok, message). The last enabled command may be turned off; the run then
        restarts into the listener's "no enabled command" error state.
        """
        if not isinstance(index, int) or isinstance(index, bool):
            return False, "invalid command index"
        if not isinstance(enabled, bool):
            return False, "enabled must be true or false"
        with self._run_lock:
            config = self.settings
        if config is None:
            self.ensure_editor_ready()
            with self._run_lock:
                config = self.settings
        if config is None:
            return False, "the settings are not loaded"
        if not 0 <= index < len(config.commands):
            return False, f"there is no command {index}"
        commands = list(config.commands)
        commands[index] = dataclasses.replace(commands[index], enabled=enabled)
        return self.apply_settings(dataclasses.replace(config, commands=commands))

    def refresh_input_devices(self):
        """Re-read PortAudio's device list; (names, message) for the picker.

        PortAudio reads the list inside Pa_Initialize and keeps it, so a mic
        plugged in after start is invisible until Pa_Terminate + Pa_Initialize
        (listener.reinitialize_audio), which must never run under an open stream:
        this is the one apply path's own order -- stop, re-initialize, read,
        restart only if the app was listening. One _toggle_lock section, so no
        other start/stop interleaves and there is never a second listener. The
        window calls it on a worker thread (a cold re-init is measured 57 ms to
        262 ms).
        """
        with self._run_lock:
            # Refreshing the picker while the poll waits for the microphone must
            # not leave the controller disarmed (the user did not pause).
            was_reconnecting = self.reconnecting
            was_recoverable = self._recoverable_error
            pending = self._cancel_reconnect_locked()
        rearm = False
        try:
            with self._toggle_lock:
                if self._closed:
                    return None, CLOSED_MESSAGE
                with self._run_lock:
                    listening = self.listening
                    # A stop that missed its budget (v0-04) leaves a run registered
                    # and its stream possibly open: never re-initialize under it.
                    stale = (not listening and self._listener_thread is not None
                             and self._listener_thread.is_alive())
                if (listening or stale) and not self._stop_locked():
                    # The stop was refused (the run outlived its budget): the
                    # entry cancel above cleared the policy flags while the user
                    # only waited for the microphone. Restore them and let the
                    # finally arm the poll; the poll's own busy check waits for
                    # the still-live thread, so it never re-inits under it
                    # (v3-23 audit minor).
                    if was_reconnecting or was_recoverable:
                        with self._run_lock:
                            if not self._closed and not self.listening:
                                self._allow_reconnect = True
                                self._recoverable_error = True
                                rearm = True
                    return None, RESTART_MESSAGE
                try:
                    self._reinitialize_audio_seam()
                    names = self._input_device_names_seam()
                except Exception:              # noqa: BLE001 - the window shows it
                    # A failed re-init must not leave the cancelled poll
                    # disarmed while the user is only waiting for the mic
                    # (v3-23 audit major): restore the policy flags, then let
                    # the caller see the failure as before.
                    if was_reconnecting or was_recoverable:
                        with self._run_lock:
                            if not self._closed and not self.listening:
                                self._allow_reconnect = True
                                self._recoverable_error = True
                                rearm = True
                    raise
                failed = listening and not self._start_locked()
                with self._run_lock:
                    if ((was_reconnecting or was_recoverable)
                            and not self._closed and not self.listening):
                        self._allow_reconnect = True
                        self._recoverable_error = True
                        rearm = True
        finally:
            self._join_reconnect(pending)
            if rearm:
                with self._run_lock:
                    if (self._allow_reconnect and self._recoverable_error
                            and not self._closed and not self.listening):
                        self._arm_reconnect_locked()
                self._notify()
        self._notify()
        return names, (RESTART_MESSAGE if failed else None)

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
            # `_listener_thread` stays set until the run's thread has actually
            # exited: nulling it here let a poll armed by the error event see
            # "no listener" and re-initialize PortAudio under this still-live
            # thread (v3-23 audit major). The busy check in _reconnect_loop
            # reads it; _start_locked() and stop_listener() clear it once the
            # thread is dead, and a re-arm inside this thread still passes it
            # as `prior`.
            self.listening = False
            self.command_count = 0
            self.level = None
            # v3-37 (F8): a run that ended on its own can never report the
            # confidence of a test armed on it.
            self._clear_voice_test_locked()
            if self.state == STATE_LISTENING:
                self.state = STATE_PAUSED
                self.message = ENDED_MESSAGE
            # A recoverable error THIS run reported, but no reconnect is armed
            # yet (the error event may still be queued): arm it now that no
            # stream is open -- or the dispatcher arm it when it arrives
            # (v3-23; the run-end/error order is measured to be racy).
            if (self._recoverable_error and self._allow_reconnect
                    and not self._closed and not self.reconnecting):
                self._arm_reconnect_locked(threading.current_thread())
        # The run's last event ("stopped") was dispatched while the state was
        # still "listening", so nothing else carries this change to the UI:
        # without it the tray shows listening forever. Outside _run_lock, so a
        # subscriber may call back into the controller.
        self._notify()

    # ---- the microphone auto-reconnect (v3-23) ----------------------------
    def _reinitialize_audio_seam(self):
        """Re-read PortAudio's devices: the injected seam, or the real one."""
        seam = self._reinitialize_audio
        (seam if seam is not None else reinitialize_audio)()

    def _input_device_names_seam(self):
        """The current input device names: the injected seam, or the real one."""
        seam = self._list_input_devices
        return (seam if seam is not None else input_device_names)()

    @staticmethod
    def _device_present(mic_device, names):
        """Is the CONFIGURED microphone in `names` (the reconnect gate)?"""
        if isinstance(mic_device, str):
            return mic_device in names
        # None (Windows default) or a legacy index: any input device will do.
        return bool(names)

    def _cancel_reconnect_locked(self):
        """Disarm the retry poll; returns the thread to join (holds _run_lock)."""
        thread = self._reconnect_thread
        self._reconnect_thread = None
        cancel = self._reconnect_cancel
        self._reconnect_cancel = None
        if cancel is not None:
            cancel.set()
        self.reconnecting = False
        self._allow_reconnect = False
        self._recoverable_error = False
        return thread

    def _join_reconnect(self, thread):
        """Join a cancelled poll, bounded; NEVER the caller's own thread."""
        if thread is None or thread is threading.current_thread():
            return
        thread.join(timeout=JOIN_TIMEOUT)

    def _arm_reconnect_locked(self, prior=None):
        """Spawn the ONE `vcv-reconnect` poll (caller holds _run_lock)."""
        if (self._closed or not self._allow_reconnect
                or not self._recoverable_error):
            return
        thread = self._reconnect_thread
        if thread is not None and thread.is_alive():
            return
        cancel = threading.Event()
        self.reconnecting = True
        self._reconnect_cancel = cancel
        thread = threading.Thread(target=self._reconnect_loop,
                                  args=(prior, cancel),
                                  name=RECONNECT_THREAD, daemon=True)
        self._reconnect_thread = thread
        thread.start()

    def _reconnect_loop(self, prior, cancel):
        """On `vcv-reconnect`: poll for the microphone, then resume listening.

        One poll at a time; the cancel event wakes the wait immediately. PortAudio
        is re-initialized ONLY with no listener (or stream) alive, and the cancel
        event is re-checked INSIDE _toggle_lock before the restart, so a manual
        Pause or "Try again" always wins. Seam failures are swallowed: the poll
        simply comes round again.
        """
        try:
            while True:
                if cancel.wait(self.reconnect_interval):
                    return
                if self._closed:
                    return
                if prior is not None and prior.is_alive():
                    prior.join(timeout=JOIN_TIMEOUT)
                    if prior.is_alive():
                        continue           # never re-init under an open stream
                with self._toggle_lock:
                    with self._run_lock:
                        if cancel.is_set() or self._closed:
                            return
                        busy = (self._listener is not None
                                or (self._listener_thread is not None
                                    and self._listener_thread.is_alive()))
                        config = self.settings
                    if busy:
                        continue           # a run is live: poll again later
                    try:
                        self._reinitialize_audio_seam()
                        names = self._input_device_names_seam()
                    except Exception:      # noqa: BLE001 - keep polling
                        continue
                    mic = None if config is None else config.mic_device
                    if not self._device_present(mic, names):
                        continue
                    with self._run_lock:
                        if cancel.is_set() or self._closed:
                            return
                    if self._start_locked():
                        return
                # A refused start (a stale run, a settings error): poll again.
        finally:
            with self._run_lock:
                if self._reconnect_thread is threading.current_thread():
                    self._reconnect_thread = None
                if self._reconnect_cancel is cancel:
                    self._reconnect_cancel = None
                    self.reconnecting = False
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
            # A level event is the meter's data only: it must not repaint the
            # window (up to 10/s), so it is the one kind without a notify.
            if event.get("type") != "level":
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
            action_type = event.get("action_type", actions.ACTION_HOTKEY)
            action_label = event.get("action_label", "")
            # The Activity tab's Last-trigger card needs when and which hotkey;
            # the tooltip keeps reading phrase + confidence only (L38).
            self.last_trigger = {"phrase": event["phrase"],
                                 "hotkey": event.get("hotkey"),
                                 "confidence": event["confidence"],
                                 "time": time.time(),
                                 "action_type": action_type,
                                 "action_label": action_label}
            self._remember(event["phrase"], event.get("hotkey"),
                           event["confidence"], "fired",
                           action_type=action_type,
                           action_label=action_label,
                           auto_refire=bool(event.get("auto_refire", False)))
            if self.sound_on_trigger:
                # A FIRED command only (an ignored one never reaches here) and
                # its own daemon thread: `play_click()` is a blocking
                # SND_MEMORY call, so the dispatcher must not wait for it and
                # the listener's recognition path never sees it at all.
                threading.Thread(target=self._play_click, name=SOUND_THREAD,
                                 daemon=True).start()
        elif kind == "level":
            # The LATEST level only (the window polls this plain attribute): a
            # level arriving after a stop must not light the meter.
            if self.listening:
                self.level = event.get("rms")
        elif kind == "ignored":
            # The reason and the confidence come from the listener's event; the
            # window shows "-" when a run does not carry a confidence (v0-05).
            # A wrong-app phrase (v3-10) stays silent in Activity Recent: it
            # never fired and never will until the foreground app matches, so
            # it is not a history row (cooldown/low-confidence rows are).
            if event.get("reason") != "wrong-app":
                self._remember(event["phrase"], event.get("hotkey"),
                               event.get("confidence"),
                               f'ignored: {event.get("reason")}',
                               action_type=event.get("action_type",
                                                     actions.ACTION_HOTKEY),
                               action_label=event.get("action_label", ""))
        elif kind == "error":
            self.state = STATE_ERROR
            self.message = event["message"]
            self.level = None                  # the meter reads "off"
            # v3-23: a recoverable microphone error may arm the ONE retry
            # poll. The run-end may be recorded already (_note_end) or still
            # ahead of us, so BOTH sites arm -- _arm is idempotent.
            with self._run_lock:
                # v3-37 (F8): a test can no longer hear anything on this run, so
                # the panel goes back to "Turn on Listening ..." instead of
                # hanging on "Say ... now" forever.
                if (self._voice_test is not None
                        and self._voice_test["phase"] == "listening"):
                    self._voice_test["phase"] = "no-listening"
                    # The run may still be attached (a synthetic or in-flight
                    # error, before its "stopped"): drop the hold too, so no
                    # stale 5 s hold can report on a run that went to error.
                    end = getattr(self._listener, "end_voice_test", None)
                    if end is not None:
                        end()
                self._recoverable_error = bool(event.get("recoverable"))
                if (self._recoverable_error and self._allow_reconnect
                        and not self._closed and not self.listening
                        and not self.reconnecting):
                    self._arm_reconnect_locked()
        elif kind == "warning":
            # Not every warning names a command: the microphone warning has no
            # "phrase" key, so the prefix is added only when there is one.
            phrase = event.get("phrase")
            if phrase is None:
                self.mic_warning = event["message"]
                self.warnings.append(event["message"])
            else:
                self.warnings.append(f'{phrase}: {event["message"]}')
        elif kind in ("voice-test", "voice-test-timeout"):
            # v3-37 (F8): the ONE card's own result. The token keeps a queued
            # result of a cancelled or older test out of a newer session.
            with self._run_lock:
                session = self._voice_test
                # The phase too, not only the token: a late timeout/result for
                # a session that already FINISHED (heard/timeout) or that never
                # listens (no-listening/disabled) must not rewrite the verdict
                # the user is reading.
                if (session is None
                        or event.get("token") != session["token"]
                        or session.get("phase") != "listening"):
                    return
                if kind == "voice-test":
                    session["phase"] = "heard"
                    session["spoken"] = event.get("spoken")
                    session["confidence"] = event.get("confidence")
                else:
                    session["phase"] = "timeout"
        # "stopped" changes nothing here: a paused run is already recorded by
        # stop_listener / _note_end, which notify the subscribers themselves
        # (this event arrives before that change is made). "ignored" only adds a
        # history row (v0-05); the run keeps listening.

    def _play_click(self, report=False):
        """On `vcv-sound`: the cue; a broken sound device is logged once.

        `report=True` is the Settings tab's Test button (v2-07): its failure
        goes to `sound_test_error` so the row can explain it, instead of the
        fire path's once-logged error line.
        """
        try:
            self._sound.play_click()
        except Exception as exc:              # noqa: BLE001 - never on the UI path
            if report:
                self.sound_test_error = f"sound: {exc}"
                self._notify()
            elif not self._sound_error_logged:
                self._sound_error_logged = True
                self.errors.append(f"sound: {exc}")

    def _play_resume(self):
        """On `vcv-sound`: the rising cue for listening just turned ON."""
        try:
            self._sound.play_resume()
        except Exception:                     # noqa: BLE001 - never on a state change
            pass

    def _play_pause(self):
        """On `vcv-sound`: the falling cue for listening just turned OFF."""
        try:
            self._sound.play_pause()
        except Exception:                     # noqa: BLE001 - never on a state change
            pass

    def test_sound(self):
        """Play the cue once for the Settings tab (v2-07); safe from the Tk click.

        The SAME player on its own `vcv-sound` daemon thread, so neither the
        switch nor the saved setting is read (a Test works while it is off) and
        `play_click()`'s blocking SND_MEMORY call never runs on Tk's thread.
        """
        self.sound_test_error = None
        threading.Thread(target=self._play_click, name=SOUND_THREAD,
                         kwargs={"report": True}, daemon=True).start()

    def test_command(self, command):
        """Run one command's action once (the cards' Test button, v3-15).

        On its own `vcv-action-test` daemon thread, so a slow launch or browser
        never blocks Tk and no run is restarted; a failure goes to
        `action_test_error` (the card explains it) and notifies the window. It
        never touches `history` or `last_trigger`: a Test is not a trigger.
        """
        if self._closed:
            return
        self.action_test_error = None
        self.action_test_phrase = None
        runner = self._action_runner
        if runner is None:
            runner = lambda command: actions.execute(command)
        threading.Thread(target=self._run_test_action, args=(runner, command),
                         name=ACTION_TEST_THREAD, daemon=True).start()

    def _run_test_action(self, runner, command):
        """On `vcv-action-test`: the action, its failure kept off the UI path."""
        try:
            runner(command)
        except Exception as exc:              # noqa: BLE001 - never on Tk's thread
            error_log.log_exception("action test")   # the raw cause (v3-30)
            self.action_test_error = action_test_message(command, exc)
            self.action_test_phrase = command.phrase
            self._notify()
            return
        # v3-37 (F8): a SUCCESSFUL Test is confirmed on its card ("Sent Alt+C");
        # a failure keeps the v3-35 message and never shows a Sent line.
        self.action_test_sent = command.phrase
        self._notify()

    # ---- a card's voice test (v3-37, F8) ----------------------------------
    def begin_voice_test(self, command):
        """Hold ONE command's phrase for 5 s of the RUNNING listener (F8).

        The listener REPORTS that command's own confidence instead of acting on
        it (no key, no trigger sound, no cooldown, no history row); every other
        command behaves exactly as always. Nothing here opens the microphone: a
        test asked for while Listening is off (or in error) waits in
        `no-listening` and the user's own Start listening click arms it in
        `_start_locked`. A switched-OFF command is reported as `disabled` -- its
        phrase is not in the running grammar, so "Nothing heard" would accuse
        the microphone.
        """
        with self._run_lock:
            self._clear_voice_test_locked()
            self._voice_test_token += 1
            session = {"token": self._voice_test_token,
                       "phrase": command.phrase,
                       "aliases": tuple(command.aliases),
                       "threshold": command.min_confidence,
                       "phase": "listening", "spoken": None,
                       "confidence": None}
            self._voice_test = session
            if not command.enabled:
                session["phase"] = "disabled"
            elif not self.listening or self.state != STATE_LISTENING:
                session["phase"] = "no-listening"
            else:
                self._arm_voice_test_locked(session)
            copy = dict(session)
        self._notify()
        return copy

    def end_voice_test(self):
        """The panel closed (a new test, a tab change, Esc, an editor, close)."""
        with self._run_lock:
            self._clear_voice_test_locked()
        self._notify()

    def _arm_voice_test_locked(self, session):
        """Arm the LIVE run's own hold (caller holds _run_lock).

        The seam is resolved with getattr: an injected test listener (or a run
        already gone) has no hold, which is the `no-listening` panel, never an
        exception on the Tk thread.
        """
        listener = self._listener
        arm = getattr(listener, "begin_voice_test", None)
        if arm is None:
            session["phase"] = "no-listening"
            return
        arm((session["phrase"],) + tuple(session["aliases"]),
            token=session["token"])

    def _clear_voice_test_locked(self):
        """Drop the session and any hold on the live run (holds _run_lock)."""
        self._voice_test = None
        listener = self._listener
        end = getattr(listener, "end_voice_test", None)
        if end is not None:
            end()

    def _remember(self, phrase, hotkey, confidence, outcome, action_type="hotkey",
                  action_label="", auto_refire=False):
        """One bounded history row, under the lock snapshot() reads with."""
        entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
                 "confidence": confidence, "outcome": outcome,
                 "action_type": action_type, "action_label": action_label,
                 "auto_refire": auto_refire}
        with self._run_lock:
            self.history.append(entry)

    def clear_history(self):
        """Empty the Activity tab's Recent list (the design's Clear link)."""
        with self._run_lock:
            self.history.clear()
        self._notify()

    def dismiss_mic_warning(self):
        """Hide the microphone banner; the next listener start shows it again."""
        with self._run_lock:
            self.mic_warning_dismissed = True
        self._notify()

    def snapshot(self):
        """A consistent COPY of everything the window shows; safe from any thread.

        Read under _run_lock (the same lock the writes use). _run_lock is released
        before stop_listener joins the listener, which is why the UI thread may
        read while a stop is in flight.
        """
        with self._run_lock:
            return {"state": self.state,
                    "status_text": self.status_text,
                    "no_commands": self.no_commands,
                    "listening": self.listening,
                    "reconnecting": self.reconnecting,
                    "command_count": self.command_count,
                    "commands": self.commands,
                    "history": tuple(self.history),
                    "last_trigger": self.last_trigger,
                    "level": self.level,
                    "mic_warning": self.mic_warning,
                    "mic_warning_dismissed": self.mic_warning_dismissed,
                    "warnings": tuple(self.warnings),
                    "errors": tuple(self.errors),
                    "message": self.message,
                    "autostart_enabled": self.autostart_enabled,
                    "autostart_available": self.autostart_available,
                    "autostart_reason": self.autostart_reason,
                    "autostart_problem": self.autostart_problem,
                    "autostart_message": self.autostart_message,
                    # The REGISTERED hotkey (runtime state), not the saved
                    # one: "" while it is off or a registration was refused
                    # (the error line says so). editor_state() carries the
                    # saved value for the v3-13 settings UI.
                    "pause_hotkey": (self._hotkey.hotkey
                                     if self._hotkey is not None else ""),
                    # v3-37 (F8): the ONE card's voice test (a COPY: the window
                    # reads plain data and never the live session dict).
                    "voice_test": (dict(self._voice_test)
                                   if self._voice_test is not None else None),
                    "update": self._update_copy()}

    def _notify(self):
        for callback in list(self._subscribers):
            try:
                callback()
            except Exception as exc:           # noqa: BLE001 - e.g. tray.refresh
                self.errors.append(f"subscriber: {exc}")
