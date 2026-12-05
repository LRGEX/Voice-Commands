# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


## Item

ITEM: v1-01a commands editor — in the window: add, edit and delete voice commands (phrase, hotkey, confidence, cooldown) with live validation incl. the model vocabulary; Save writes settings.json atomically and restarts the listener
TIER: 2
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1a + Design intake I4 (general app: "add other phrases and hotkeys") + I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
Commands can be changed only by editing `%APPDATA%\VoiceCommands\settings.json` by hand and restarting the app. The
window (v0-05) shows them read-only. The user wants to manage commands in the window.

DESIGN (binding; lessons L16–L28 apply, especially L18, L19, L22–L24):
- Window layout: a `CTkTabview` with two tabs — "Status" (everything v0-05 shows, unchanged) and "Commands".
- Commands tab: one row per command (phrase → hotkey, confidence, cooldown) with Edit and Delete buttons, and an
  "Add command" button. Edit/Add opens an inline form (in the tab, not a new top-level window): phrase entry, hotkey
  entry, confidence slider 0.50–1.00 (step 0.01, value shown), cooldown entry (seconds). Buttons: Save, Cancel.
  Delete asks for a confirm inside the tab (no OS dialog). The list may not become empty: Delete on the last command
  is disabled with a short reason.
- Validation is LIVE (on every change) and reuses `settings.py`'s rules — expose ONE public function in settings.py,
  e.g. `validate_command(command, others) -> list[str]`, built from the existing `_phrase_problem`,
  `_hotkey_problem`, `_confidence_problem`, `_cooldown_problem` and the duplicate rule; `load()` keeps using the same
  rules (no behaviour change for load). Each problem shows under its field; Save is disabled while any problem exists.
- Vocabulary check in the editor: the SAME rule as `Listener._known_commands` — move the word check into one public
  function (e.g. `listener.unknown_words(model, phrase) -> list[str]`) used by both; Listener behaviour unchanged.
  The editor needs a loaded Vosk `Model`: the controller loads it ONCE (lazy, off the main thread or at startup before
  `mainloop`) and shares it with the listener factory and the editor. The main thread must never block > 100 ms on a
  model load (measure and write the number). Unknown words show as a warning under the phrase and disable Save.
- Save: build the new `Settings` (other fields unchanged), `settings.save()` (atomic, v0-02), then ask the controller to
  apply it: if listening → stop the listener (join, L18: a refused/unjoined stop keeps the old run registered and the
  apply reports "could not restart, try again" — never two listeners), start a new one with the saved settings; if
  paused → stay paused, the next start uses the new settings. A save error (disk) shows in the tab and changes nothing.
- Threads: unchanged rules — only the main thread touches Tk (L22); the restart runs in the controller (the dispatcher
  or a worker), never inside a Tk callback that blocks the main thread > 100 ms. Status tab, tray title and controller
  agree after every apply (L19).

SCOPE: `window.py`, `controller.py` (shared model, apply-settings), `settings.py` (public validate function, no rule
change), `listener.py` (public unknown-words function, no behaviour change), tests. `app.py`/`tray.py` only if wiring
needs it.

TESTS (real CustomTkinter on the pytest main thread, root withdrawn; real settings files under tmp_path; real Vosk
model; real Listener on WAV fixtures with an injected sender; L1–L28):
- add a valid second command through the form → Save → settings.json holds 2 commands → the listener restarted with
  both (a WAV of phrase B fires B's hotkey through the injected sender);
- edit: change A's hotkey → after Save a WAV of A fires the NEW hotkey;
- delete: delete B → file and listener have only A; Delete on the last command is disabled;
- validation: each bad field (phrase rules, bad hotkey, duplicate phrase, unknown word) shows its message and Save is
  disabled; fixing it enables Save;
- restart safety: Save while listening, 10 times in a row fast → never more than ONE live listener thread (count
  threads, L18 pattern: one run that refuses to stop → apply reports the failure, still one listener);
- paused: Save while paused → still paused, settings saved, next toggle-on uses them;
- thread rule: no Tk call off the main thread during apply (the v0-05 guard pattern + grep of `root.` call sites, L22);
- `load()` behaviour unchanged: the v0-02 settings tests pass unchanged;
- REGRESSION: the add-second-command test (pre-fix window has no editor).

MANUAL CHECK (builder): `py -3 app.py --paused --show` is NOT allowed while the user's tray app runs (it holds the
lock — a second start exits "already running"). Use the real `StatusWindow` in a test-like script with a tmp settings
path and listening OFF; take a screenshot of the Commands tab with the form open to the TEMP folder (not the repo).
Never show OS dialogs (L27).

OUT OF SCOPE: mic picker (v1-01b), hotkey recording by pressing keys, actions other than hotkeys, .exe, recognition
changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (CTkTabview, CTkSlider, CTkEntry trace/bind); test-only helpers live under `tests/` (L15); never open the
real mic, send real keys, show OS dialogs, touch the real APPDATA settings, or start app.py with listening ON.

## Builder diff (47eceec9c1c67dec5c2c82a7d5c955853df32676..34e568f6def94da8ad618e37a9c402cf6dcf5c08)

```
diff --git a/app.py b/app.py
index 2ad3aae..3c5a853 100644
--- a/app.py
+++ b/app.py
@@ -18,17 +18,24 @@ the main thread, reads `controller.snapshot()` and repaints. Exit is the same:
 the tray asks, and this thread stops the listener, destroys the root, stops the
 icon and releases the lock (a Ctrl+C handler asks too -- measured: an
 interrupted `mainloop()` prints the KeyboardInterrupt and keeps running).
+
+The first run loads the Vosk model (~0.5 s, 121 MB), so it is started on a
+worker thread, never on the Tk thread (the window's Listening switch does the
+same).
 """
 
 import argparse
 import signal
 import sys
+import threading
 
 import instance_lock
 from controller import AppController
 from tray import TrayIcon
 from window import StatusWindow
 
+START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s
+
 
 def main(start_listening=True, lock_name=None, show=False):
     """Run the tray app until Exit; returns the process exit code."""
@@ -59,7 +66,11 @@ def main(start_listening=True, lock_name=None, show=False):
                         on_open=lambda: window.request("open"))
         tray.run()
         if start_listening:
-            controller.start_listener()
+            # The first run loads the Vosk model, so it must not hold the Tk
+            # thread: a worker starts the listener and the tray follows through
+            # the dispatcher (the same shape as a click on the window's switch).
+            threading.Thread(target=controller.start_listener,
+                             name=START_THREAD, daemon=True).start()
         previous_sigint = signal.signal(
             signal.SIGINT, lambda number, frame: request_exit())
         window.start(show=show)
diff --git a/controller.py b/controller.py
index d974e62..4a3170f 100644
--- a/controller.py
+++ b/controller.py
@@ -10,9 +10,15 @@ detached and the listener lives here):
   vcv-listener  the current Listener.run()
   vcv-dispatch  the ONLY reader of the events queue: it updates the state and
                 notifies the subscribers, and it never dies from one of them.
+  vcv-model     the ONE Vosk model load (121 MB working set: load it once, share
+                it with every run and the commands editor, never on the Tk thread)
+  vcv-apply     the window's worker: a saved settings file is applied (stop/start)
 
 An events queue is shared by every run (the Listener is handed the same queue
 each start), so turning the listener off and on never re-points a reader.
+
+Lock order: _toggle_lock -> _run_lock (never the other way round). The model has
+its own _model_lock, which no code takes while holding another lock.
 """
 
 import collections
@@ -21,38 +27,56 @@ import threading
 import time
 
 import settings
-from listener import Listener
+from listener import Listener, Model
 
 POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
 JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
 LISTENER_THREAD = "vcv-listener"
 DISPATCH_THREAD = "vcv-dispatch"
+MODEL_THREAD = "vcv-model"
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
 STATE_PAUSED = "paused"
 STATE_ERROR = "error"
 ENDED_MESSAGE = "listener ended"
+RESTART_MESSAGE = "could not restart, try again"
+CLOSED_MESSAGE = "the app is closing"
+_ANY_MODEL = object()          # the key of a model the tests supplied ready-made
 
 
-def build_listener(config, events, stop_event):
-    """The production Listener for one settings object: no model, no mic yet."""
+def build_listener(config, events, stop_event, model=None):
+    """The production Listener for one settings object: no mic yet."""
     return Listener(commands=config.commands, mic_device=config.mic_device,
-                    model_path=config.model_path, events=events,
+                    model_path=config.model_path, model=model, events=events,
                     stop_event=stop_event)
 
 
+def _command_rows(commands):
+    """The window's plain-data copy of the commands, one dict per command."""
+    return tuple({"phrase": command.phrase, "hotkey": command.hotkey,
+                  "min_confidence": command.min_confidence,
+                  "cooldown_sec": command.cooldown_sec}
+                 for command in commands)
+
+
 class AppController:
     """Listening on/off, the last status and the events -- the UI's only door.
 
     settings_path: None means the real %APPDATA% file (settings.default_path).
     listener_factory: (config, events, stop_event) -> Listener, so the tests can
-    inject the model, a key sender and an audio source.
+    inject the model, a key sender and an audio source; None builds the real
+    Listener with the ONE shared model (build_listener).
+    model: an already loaded Vosk model, used instead of loading one (the tests
+    inject the session model; the app passes none and loads it lazily).
     errors: settings problems and runtime problems (a subscriber that raised),
     shown in the tooltip, never raised to the UI.
+    settings / settings_errors: the loaded settings, the commands editor's base.
+    Both stay None / [] until ensure_editor_ready() runs or a start loads the
+    file: building the controller must not touch settings.json.
     """
 
-    def __init__(self, settings_path=None, listener_factory=build_listener):
+    def __init__(self, settings_path=None, listener_factory=None, model=None):
         self.settings_path = settings_path
         self._factory = listener_factory
         self.events = queue.Queue()
@@ -66,14 +90,23 @@ class AppController:
         # The window's read-only view (v0-05): the last loaded commands and the
         # newest events, both written under _run_lock and copied by snapshot().
         self.commands = ()
+        self.settings = None         # the commands editor's base, loaded lazily
+        self.settings_errors = []
         self.history = collections.deque(maxlen=HISTORY_SIZE)
         self._subscribers = []
         self._toggle_lock = threading.Lock()   # one start/stop at a time
-        self._run_lock = threading.Lock()      # guards _listener / listening
+        self._run_lock = threading.Lock()      # guards _listener / listening / settings
         self._listener = None
         self._listener_thread = None
         self._closed = False
         self._done = threading.Event()
+        # The ONE Vosk model (0.5 s to load, 121 MB more working set: never two)
+        self._model = model
+        self._model_path = _ANY_MODEL if model is not None else None
+        self._model_error = None
+        self._model_loaded = model is not None
+        self._model_thread = None
+        self._model_lock = threading.Lock()
         self._dispatcher = threading.Thread(target=self._dispatch,
                                             name=DISPATCH_THREAD, daemon=True)
         self._dispatcher.start()
@@ -119,7 +152,8 @@ class AppController:
         False once exited, and while a run that missed its stop budget is still
         alive: a second listener would press the same hotkey twice.
         """
-        started = self._start_listener()
+        with self._toggle_lock:
+            started = self._start_locked()
         if not started and not self._closed:
             # A refusal changes the tooltip and no listener event will carry it
             # to the tray, so notify here (after the lock: a subscriber may
@@ -127,38 +161,56 @@ class AppController:
             self._notify()
         return started
 
-    def _start_listener(self):
-        with self._toggle_lock:
-            if self._closed:
-                return False
-            previous = self._listener_thread
-            if previous is not None and previous.is_alive():
-                # stop_listener could not join it in time: a second listener
-                # would press the same hotkey twice (two Discord clips).
-                self.errors.append("the previous listener has not stopped yet")
-                return False
+    def _start_locked(self, config=None):
+        """start_listener's body: the caller holds _toggle_lock.
+
+        config: start with these settings instead of re-reading the file (the
+        commands editor saved them). The run gets the ONE shared model, so a
+        start never loads a second copy.
+        """
+        if self._closed:
+            return False
+        previous = self._listener_thread
+        if previous is not None and previous.is_alive():
+            # stop_listener could not join it in time: a second listener
+            # would press the same hotkey twice (two Discord clips).
+            self.errors.append("the previous listener has not stopped yet")
+            return False
+        if config is None:
             config, errors = settings.load(self.settings_path)
-            self.errors = list(errors)
-            self.warnings = []
-            self.last_trigger = None
-            self.message = None
-            listener = self._factory(config, self.events, threading.Event())
-            thread = threading.Thread(target=self._run_listener, args=(listener,),
-                                      name=LISTENER_THREAD, daemon=True)
-            with self._run_lock:
-                self._listener = listener
-                self._listener_thread = thread
-                self.listening = True
-                self.command_count = len(config.commands)
-                self.state = STATE_LISTENING
-                # Kept after a stop too: the window still lists them when paused.
-                self.commands = tuple(
-                    {"phrase": command.phrase, "hotkey": command.hotkey,
-                     "min_confidence": command.min_confidence,
-                     "cooldown_sec": command.cooldown_sec}
-                    for command in config.commands)
-            thread.start()
-            return True
+        else:
+            errors = []
+        self.errors = list(errors)
+        self.warnings = []
+        self.last_trigger = None
+        self.message = None
+        try:
+            model = self._load_model(config.model_path)
+        except RuntimeError:
+            # The run must report it the way it always did: Listener.run()
+            # loads the model itself and puts the error on the events queue.
+            model = None
+        listener = self._make_listener(config, model)
+        thread = threading.Thread(target=self._run_listener, args=(listener,),
+                                  name=LISTENER_THREAD, daemon=True)
+        with self._run_lock:
+            self._listener = listener
+            self._listener_thread = thread
+            self.listening = True
+            self.command_count = len(config.commands)
+            self.state = STATE_LISTENING
+            # Kept after a stop too: the window still lists them when paused.
+            self.commands = _command_rows(config.commands)
+            self.settings = config
+            self.settings_errors = list(errors)
+        thread.start()
+        return True
+
+    def _make_listener(self, config, model):
+        """A Listener for one run: the injected factory, or the real one."""
+        if self._factory is not None:
+            return self._factory(config, self.events, threading.Event())
+        return build_listener(config, self.events, threading.Event(), model=model)
 
     def stop_listener(self):
         """Stop the listener and join its thread (<= 2 s); True when it is gone.
@@ -169,30 +221,34 @@ class AppController:
         most one listener thread exists at any time.
         """
         with self._toggle_lock:
-            with self._run_lock:
-                listener, thread = self._listener, self._listener_thread
-                self._listener = None
-                self._listener_thread = None
-                self.listening = False
-                self.command_count = 0
-                if self.state != STATE_ERROR:
-                    self.state = STATE_PAUSED
-                    self.message = None
-            if listener is None:
-                return True
-            listener.stop_event.set()
-            if thread is not None and thread is not threading.current_thread():
-                thread.join(timeout=JOIN_TIMEOUT)
-            if thread is None:
-                return True
-            with self._run_lock:
-                if thread.is_alive():
-                    # Out of budget: keep it as the current run, so the next
-                    # start refuses instead of adding a second listener.
-                    self._listener = listener
-                    self._listener_thread = thread
-                    return False
+            return self._stop_locked()
+
+    def _stop_locked(self):
+        """stop_listener's body: the caller holds _toggle_lock."""
+        with self._run_lock:
+            listener, thread = self._listener, self._listener_thread
+            self._listener = None
+            self._listener_thread = None
+            self.listening = False
+            self.command_count = 0
+            if self.state != STATE_ERROR:
+                self.state = STATE_PAUSED
+                self.message = None
+        if listener is None:
             return True
+        listener.stop_event.set()
+        if thread is not None and thread is not threading.current_thread():
+            thread.join(timeout=JOIN_TIMEOUT)
+        if thread is None:
+            return True
+        with self._run_lock:
+            if thread.is_alive():
+                # Out of budget: keep it as the current run, so the next
+                # start refuses instead of adding a second listener.
+                self._listener = listener
+                self._listener_thread = thread
+                return False
+        return True
 
     def toggle(self):
         """Pause or resume the listener; returns the new `listening` value."""
@@ -213,6 +269,141 @@ class AppController:
         if current is not self._dispatcher:
             self._dispatcher.join(timeout=JOIN_TIMEOUT)
 
+    # ---- the shared model and the commands editor -----------------------
+    @property
+    def model(self):
+        """The shared Vosk model, or None while it loads / after a failure."""
+        return self._model
+
+    @property
+    def model_error(self):
+        """Why the model could not be loaded, or None."""
+        return self._model_error
+
+    def use_model(self, model):
+        """Adopt an already loaded model instead of loading one (the tests)."""
+        with self._model_lock:
+            self._model = model
+            self._model_path = _ANY_MODEL
+            self._model_error = None
+            self._model_loaded = True
+
+    def ensure_editor_ready(self):
+        """Load settings.json ONCE and start the model load; returns at once.
+
+        The window calls this the first time the Commands tab is opened. The
+        file is read on the calling thread (a few ms, measured: 1 ms) and the
+        model load (0.51 s, 121 MB) starts on a `vcv-model` thread, so the Tk
+        thread never waits for it. A file that already failed to load keeps its
+        errors and starts no model: the editor must not save over it.
+        """
+        with self._run_lock:
+            if self.settings is None:
+                config, errors = settings.load(self.settings_path)
+                self.settings = config
+                self.settings_errors = list(errors)
+            model_path = self.settings.model_path
+            failed = bool(self.settings_errors)
+        if not failed:
+            self._start_model_load(model_path)
+
+    def editor_state(self):
+        """A COPY of the loaded settings for the editor; safe from any thread."""
+        with self._run_lock:
+            config = self.settings
+            errors = tuple(self.settings_errors)
+        if config is None:
+            return {"commands": (), "errors": errors, "version": None,
+                    "mic_device": None, "model_path": None}
+        return {"commands": tuple(config.commands), "errors": errors,
+                "version": config.version, "mic_device": config.mic_device,
+                "model_path": config.model_path}
+
+    def _start_model_load(self, model_path):
+        """Start the ONE `vcv-model` load for `model_path`; returns at once.
+
+        A caller must never WAIT for a load that is already running: the load
+        holds _model_lock for its whole 0.5 s, and the window calls this on the
+        Tk thread (measured: holding the lock there blocked it for 521 ms).
+        """
+        if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
+            return self._model_thread
+        thread = self._model_thread
+        if thread is not None and thread.is_alive():
+            return thread
+        with self._model_lock:
+            self._model_path = model_path
+            self._model = None
+            self._model_error = None
+            self._model_loaded = False
+            thread = threading.Thread(target=self._load_model_in_background,
+                                      args=(model_path,), name=MODEL_THREAD,
+                                      daemon=True)
+            self._model_thread = thread
+            thread.start()
+            return thread
+
+    def _load_model_in_background(self, model_path):
+        try:
+            self._load_model(model_path)
+        except RuntimeError:
+            pass                       # kept in _model_error; the editor shows it
+
+    def _load_model(self, model_path):
+        """The ONE Model for `model_path`, loaded on first use; raises on failure.
+
+        One lock, one load: a second caller (a start while the editor's load is
+        still running) waits for it and gets the same object, never a copy.
+        """
+        with self._model_lock:
+            if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
+                if self._model is None:
+                    raise RuntimeError(self._model_error)
+                return self._model
+            self._model_path = model_path
+            self._model = None
+            self._model_error = None
+            try:
+                self._model = Model(model_path)
+            except Exception as exc:            # noqa: BLE001 - shown, not raised
+                self._model_error = str(exc)
+                raise RuntimeError(f"{model_path}: {exc}") from None
+            finally:
+                self._model_loaded = True
+            return self._model
+
+    def apply_settings(self, new_settings):
+        """Save the editor's settings and restart the listener with them.
+
+        (ok, message). One _toggle_lock section: save, then _stop_locked, then
+        _start_locked, so no other start/stop can interleave. A refused stop
+        keeps the old run registered and reports RESTART_MESSAGE: a second
+        listener would press the same hotkey twice. While paused the file is
+        saved and the next start uses it. _notify() runs after the lock (L19).
+        """
+        with self._toggle_lock:
+            if self._closed:
+                return False, CLOSED_MESSAGE
+            try:
+                settings.save(new_settings, self.settings_path)
+            except OSError as exc:
+                return False, f"could not save the settings: {exc}"
+            with self._run_lock:
+                listening = self.listening
+                self.settings = new_settings
+                self.settings_errors = []
+                # The file changed, so the window's list follows it right away
+                # (gate: the Status tab agrees with the file after every apply).
+                self.commands = _command_rows(new_settings.commands)
+            failed = False
+            if listening:
+                if not self._stop_locked():
+                    failed = True
+                elif not self._start_locked(new_settings):
+                    failed = True
+        self._notify()
+        return (False, RESTART_MESSAGE) if failed else (True, None)
+
     # ---- the listener thread ---------------------------------------------
     def _run_listener(self, listener):
         try:
diff --git a/listener.py b/listener.py
index d099a0c..f81f758 100644
--- a/listener.py
+++ b/listener.py
@@ -64,6 +64,17 @@ class Command:
     cooldown_sec: float
 
 
+def unknown_words(model, phrase):
+    """The words of `phrase` this model's vocabulary lacks (find_word < 0).
+
+    Vosk drops a grammar word that is missing from its vocabulary without a
+    sound (SetLogLevel(-1) mutes its log), so a phrase with such a word could
+    never match. The listener and the commands editor use this one rule.
+    """
+    return [word for word in phrase.split(" ")
+            if model.vosk_model_find_word(word) < 0]
+
+
 def default_commands():
     """Today's single command, read from this module's constants."""
     return [Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=MIN_CONFIDENCE,
@@ -171,8 +182,7 @@ class Listener:
         """
         active = []
         for command in self.commands:
-            unknown = [word for word in command.phrase.split(" ")
-                       if model.vosk_model_find_word(word) < 0]
+            unknown = unknown_words(model, command.phrase)
             if unknown:
                 self.events.put({"type": "warning", "phrase": command.phrase,
                                  "message": "ignoring this command, the model does not "
diff --git a/settings.py b/settings.py
index 85148a5..4522e34 100644
--- a/settings.py
+++ b/settings.py
@@ -96,6 +96,14 @@ def _cooldown_problem(value):
     return None
 
 
+def _duplicate_problem(phrase, phrases):
+    """The one duplicate rule: a phrase belongs to exactly one command."""
+    for other in phrases:
+        if other == phrase:
+            return f"duplicate phrase {phrase!r}"
+    return None
+
+
 def _parse_command(index, entry):
     """(Command, None) or (None, 'commands[i]: <reason>') for one entry."""
     if not isinstance(entry, dict):
@@ -112,6 +120,29 @@ def _parse_command(index, entry):
                    cooldown_sec=entry["cooldown_sec"]), None
 
 
+def validate_command(command, others=()):
+    """Every problem with one command, field-prefixed; [] means it is usable.
+
+    `others` are the commands that stay (the editor's other rows): a phrase may
+    only be used once. Built from the same rules load() applies, so the editor
+    and the file can never disagree; load() itself is unchanged.
+    """
+    problems = []
+    checks = (("phrase", _phrase_problem, command.phrase),
+              ("hotkey", _hotkey_problem, command.hotkey),
+              ("min_confidence", _confidence_problem, command.min_confidence),
+              ("cooldown_sec", _cooldown_problem, command.cooldown_sec))
+    for name, problem, value in checks:
+        reason = problem(value)
+        if reason is not None:
+            problems.append(f"{name}: {reason}")
+    duplicate = _duplicate_problem(command.phrase,
+                                   [other.phrase for other in others])
+    if duplicate is not None:
+        problems.append(f"phrase: {duplicate}")
+    return problems
+
+
 def load(path=None):
     """Return (Settings, list[str] errors). Never raises for a bad file, never
     rewrites an existing one: a broken file is left exactly as it is."""
@@ -146,7 +177,8 @@ def load(path=None):
             errors.append(problem)
             continue
         if command.phrase in first_index:
-            errors.append(f"commands[{index}]: duplicate phrase {command.phrase!r} "
+            errors.append(f"commands[{index}]: "
+                          f"{_duplicate_problem(command.phrase, first_index)} "
                           f"(first at index {first_index[command.phrase]})")
             continue
         first_index[command.phrase] = index
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
index 18b08da..87cdd53 100644
--- a/tests/app_helpers.py
+++ b/tests/app_helpers.py
@@ -149,8 +149,13 @@ def make_controller(settings_path, model, chunks=never_ending_audio, sender=None
             events=events, stop_event=stop_event, send_key=sender,
             audio_source=chunks(), model=model, commands=config.commands)
 
-    return controller_module.AppController(settings_path=settings_path,
-                                           listener_factory=factory)
+    controller = controller_module.AppController(settings_path=settings_path,
+                                                 listener_factory=factory)
+    if hasattr(controller, "use_model"):
+        # v1-01a: the commands editor checks the vocabulary with the SAME model
+        # the listeners decode with. A pre-fix controller has no such seam.
+        controller.use_model(model)
+    return controller
 
 
 class StuckListener:
diff --git a/tests/editor_helpers.py b/tests/editor_helpers.py
new file mode 100644
index 0000000..993dd59
--- /dev/null
+++ b/tests/editor_helpers.py
@@ -0,0 +1,145 @@
+"""Test-only helpers for the Commands tab (v1-01a).
+
+A test file is copied onto the pre-fix tree as it is, so nothing here may import
+a module or a name this item adds at module level: a tree without the editor must
+fail as an assertion ("the commands editor is not built yet"), never as a load
+error (L18). `app_helpers` and `pytest` both pre-date the item.
+
+The helpers drive the REAL widgets: `StringVar.set` / `DoubleVar.set` are the
+same writes a keystroke and a slider drag make (CTkEntry traces its variable,
+ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340), so the
+live validation really runs.
+"""
+
+import ast
+import inspect
+
+import pytest
+
+import app_helpers
+
+# Every attribute a test of the editor may touch; a pre-fix window has none.
+EDITOR_API = (
+    "show_commands_tab", "check_model", "editor_rows", "form_open",
+    "apply_running", "apply_message", "editing_index", "pending_delete",
+    "add_command_clicked", "edit_command_clicked", "delete_command_clicked",
+    "confirm_delete_clicked", "cancel_delete_clicked",
+    "form_save_clicked", "form_cancel_clicked",
+    "phrase_var", "hotkey_var", "confidence_var", "cooldown_var",
+    "phrase_problem_label", "hotkey_problem_label",
+    "confidence_problem_label", "cooldown_problem_label",
+    "form_save_button", "add_button", "delete_reason_label",
+    "editor_notice_label", "editor_list", "confirm_label",
+)
+
+
+def require_editor(window):
+    """The window with a working Commands editor, or a plain assertion."""
+    for name in EDITOR_API:
+        if not hasattr(window, name):
+            pytest.fail("the commands editor is not built yet", pytrace=False)
+    return window
+
+
+def open_commands(window):
+    """Select the Commands tab, as the user's click does."""
+    require_editor(window)
+    window.show_commands_tab()
+    return window
+
+
+def fill_form(window, phrase, hotkey, confidence, cooldown):
+    """Put all four values into the open form, one live-validating write each."""
+    window.phrase_var.set(phrase)
+    window.hotkey_var.set(hotkey)
+    window.confidence_var.set(confidence)
+    window.cooldown_var.set(cooldown)
+    return window
+
+
+def add_command(window, phrase, hotkey, confidence=0.9, cooldown="3"):
+    """Click Add command and fill the form; returns the window."""
+    window.add_command_clicked()
+    assert window.form_open, "the Add command button opened no form"
+    return fill_form(window, phrase, hotkey, confidence, cooldown)
+
+
+def edit_command(window, index, phrase, hotkey, confidence, cooldown):
+    """Click a row's Edit and put new values into the form."""
+    window.edit_command_clicked(index)
+    assert window.form_open, "the Edit button opened no form"
+    return fill_form(window, phrase, hotkey, confidence, cooldown)
+
+
+def save_form(window, controller, timeout=30.0):
+    """Click Save, then drain the main thread until the apply reported back."""
+    assert window.form_save_button.cget("state") == "normal", (
+        "Save is disabled: " + " | ".join(
+            label.cget("text") for label in (
+                window.phrase_problem_label, window.hotkey_problem_label,
+                window.confidence_problem_label,
+                window.cooldown_problem_label)))
+    window.form_save_clicked()
+    assert window.apply_running is True, "Save started no apply"
+    wait_for_apply(window, controller, timeout=timeout)
+    return window.apply_message or ""
+
+
+def wait_for_apply(window, controller, timeout=30.0):
+    """Drain until APPLY_THREAD's result arrived and the main thread painted it."""
+    def finished():
+        window.drain()
+        return window.apply_running is False
+
+    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
+        f"the apply never finished; requests {list(window.requests.queue)}, "
+        f"controller errors {controller.errors}, listening {controller.listening}")
+    return window
+
+
+def wait_for_model(controller, timeout=20.0):
+    """Wait until the model load finished, then one main-thread re-check."""
+    return app_helpers.wait_until(
+        lambda: controller.model is not None or controller.model_error is not None,
+        timeout=timeout)
+
+
+def row_texts(window):
+    """The phrase/hotkey/confidence/cooldown line of every row."""
+    return [row["label"].cget("text") for row in window.editor_rows]
+
+
+def states(window):
+    """Every row's (edit, delete) button state."""
+    return [(row["edit"].cget("state"), row["delete"].cget("state"))
+            for row in window.editor_rows]
+
+
+def unguarded_root_calls():
+    """window.py's functions that touch self.root without the thread guard (L22).
+
+    A method that calls `self.root.anything` must first call
+    `_assert_main_thread()`; the runtime guard cannot cover a call that never
+    happens off the main thread, so the call sites are checked statically too.
+    """
+    window_module = app_helpers.tray_module("window")
+    source = inspect.getsource(window_module)
+    tree = ast.parse(source)
+    missing = []
+    for node in ast.walk(tree):
+        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
+            continue
+        touches_root = False
+        guarded = False
+        for child in ast.walk(node):
+            if (isinstance(child, ast.Attribute) and child.attr == "root"
+                    and isinstance(child.value, ast.Name)
+                    and child.value.id == "self"):
+                touches_root = True
+            if (isinstance(child, ast.Call)
+                    and isinstance(child.func, ast.Attribute)
+                    and child.func.attr == "_assert_main_thread"):
+                guarded = True
+        if touches_root and not guarded:
+            missing.append(node.name)
+    return missing
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
new file mode 100644
index 0000000..51281b3
--- /dev/null
+++ b/tests/test_commands_editor.py
@@ -0,0 +1,493 @@
+"""The Commands tab (v1-01a): add, edit and delete a voice command in the window.
+
+Real CustomTkinter on the pytest main thread (one withdrawn root per session),
+real settings files under tmp_path, the session's real Vosk model and a real
+Listener on the Windows-TTS WAV fixtures with an injected sender. tests/
+conftest.py forbids the real keyboard, microphone and APPDATA path.
+
+The editor is reached through tests/editor_helpers.py: the fail-before run copies
+this file (and the helper) onto the pre-fix tree, where `require_editor` fails the
+test as a plain assertion, never as a load error (L18).
+
+Everything below is driven the way the user drives it: a variable write is a
+keystroke or a slider drag, Save is the button, and the apply runs on
+window.APPLY_THREAD while `drain()` paints the result on the main thread (L22).
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
+                               "min_confidence": 0.9, "cooldown_sec": 3}]
+HISTORY_WAIT = 20.0   # a 5 s fixture decodes faster than real time, then a restart
+GAP_BLOCKS = 10       # 1 s of silence: the utterance boundary between two fixtures
+
+
+def write_settings(path, commands, **extra):
+    data = {"commands": commands}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def stream_forever(*names):
+    """The named WAV fixtures, then silence: one fresh iterator per listener run.
+
+    A one-second silent block goes between two fixtures: without a pause the two
+    utterances merge into one and neither phrase matches (measured).
+    """
+    def pieces():
+        for name in names:
+            yield from app_helpers.wav_chunks(name)
+            for _ in range(GAP_BLOCKS):
+                yield bytes(app_helpers.BLOCK)
+        yield from app_helpers.never_ending_audio()
+
+    return pieces()
+
+
+def wait_for_history(controller, count, timeout=HISTORY_WAIT):
+    return app_helpers.wait_until(
+        lambda: len(controller.snapshot()["history"]) >= count, timeout=timeout)
+
+
+def wait_for_status(controller, status, timeout=HISTORY_WAIT):
+    return app_helpers.wait_until(
+        lambda: controller.status_text.startswith(status), timeout=timeout)
+
+
+@pytest.fixture(scope="session")
+def editor_root():
+    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(editor_root):
+    """Build real windows on the shared root and tear their rows down afterwards."""
+    made = []
+
+    def build(made_controller, **kwargs):
+        window = app_helpers.make_window(made_controller, root=editor_root, **kwargs)
+        made.append(window)
+        return window
+
+    yield build
+    for window in made:
+        app_helpers.discard_window(window, editor_root)
+
+
+# ---- the regression: add a second command through the form ----------------
+
+def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windows):
+    """REGRESSION: EDITOR_REG - Save adds a row to settings.json and the run.
+
+    A running listener first fires command A only (other.wav is "[unk]" under the
+    one-phrase grammar). The form adds command B, Save writes the file and the
+    controller restarts the listener with BOTH commands, so the same audio now
+    fires B's hotkey and then A's.
+    """
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    sender = app_helpers.Sender()
+    controller = app_helpers.make_controller(
+        path, model, sender=sender, chunks=lambda: stream_forever("other.wav",
+                                                                 "phrase.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_history(controller, 1)
+        assert wait_for_status(controller, "listening")
+        assert sender.calls == ["alt+c"], sender.calls
+        sender.calls.clear()
+
+        editor_helpers.open_commands(window)          # the tab: loads file + model
+        assert len(window.editor_rows) == 1
+        assert "alt+c" in editor_helpers.row_texts(window)[0]
+
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        assert window.form_save_button.cget("state") == "normal"
+        assert editor_helpers.save_form(window, controller) == ""
+
+        on_disk = written(path)
+        assert [entry["phrase"] for entry in on_disk["commands"]] == [PHRASE,
+                                                                     EDITOR_PHRASE]
+        assert [entry["hotkey"] for entry in on_disk["commands"]] == ["alt+c",
+                                                                     "ctrl+f1"]
+        # the controller's own view (the Status tab's source) follows the file
+        assert [row["phrase"] for row in controller.commands] == [PHRASE,
+                                                                 EDITOR_PHRASE]
+        # the listener restarted with both: B fires, then A (both from the fixtures)
+        assert app_helpers.wait_until(
+            lambda: sender.calls[:2] == ["ctrl+f1", "alt+c"], timeout=HISTORY_WAIT
+        ), sender.calls
+        window.drain()
+        rows = [label.cget("text") for label in window.command_labels]
+        assert len(rows) == 2, rows
+        assert EDITOR_PHRASE in rows[1] and "ctrl+f1" in rows[1]
+        assert window.form_open is False
+    finally:
+        controller.exit()
+
+
+# ---- edit -----------------------------------------------------------------
+
+def test_edit_changes_the_hotkey_that_a_phrase_fires(tmp_path, model, windows):
+    """Editing A's hotkey and saving makes a WAV of A press the NEW hotkey."""
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    sender = app_helpers.Sender()
+    controller = app_helpers.make_controller(
+        path, model, sender=sender, chunks=lambda: stream_forever("phrase.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_history(controller, 1)
+        assert sender.calls == ["alt+c"], sender.calls
+
+        editor_helpers.open_commands(window)
+        window.edit_command_clicked(0)
+        assert window.form_open
+        assert window.phrase_var.get() == PHRASE      # the form shows the command
+        assert window.hotkey_var.get() == "alt+c"
+        editor_helpers.fill_form(window, PHRASE, "ctrl+f2", 0.9, "3")
+        sender.calls.clear()
+
+        assert editor_helpers.save_form(window, controller) == ""
+
+        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"
+        assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
+                                      timeout=HISTORY_WAIT), sender.calls
+    finally:
+        controller.exit()
+
+
+# ---- delete ---------------------------------------------------------------
+
+def test_delete_removes_a_command_and_the_last_row_cannot_be_deleted(tmp_path, model,
+                                                                     windows):
+    """Delete asks in the tab, saves the shorter file, and the last row is locked."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
+    controller = app_helpers.make_controller(path, model,
+                                             chunks=lambda: stream_forever("other.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening (2 commands)")
+        editor_helpers.open_commands(window)
+        assert len(window.editor_rows) == 2
+        assert [state for state in editor_helpers.states(window)] == [("normal", "normal"),
+                                                                      ("normal", "normal")]
+
+        editor_helpers.require_editor(window)
+        window.delete_command_clicked(1)
+        # the confirm lives in the tab: a label names the command, no OS dialog
+        assert window.pending_delete == 1
+        assert window.confirm_label.cget("text") == f"Delete {EDITOR_PHRASE!r}?"
+        window.confirm_delete_clicked()
+        assert window.apply_running is True
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
+        assert [row["phrase"] for row in controller.commands] == [PHRASE]
+        assert controller.command_count == 1
+        assert len(window.editor_rows) == 1
+        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
+        assert window.delete_reason_label.cget("text") == window_module.DELETE_LAST_REASON
+
+        # Cancel leaves everything as it was; the click cannot delete the last row
+        editor_helpers.edit_command(window, 0, PHRASE, "alt+c", 0.9, "3")
+        window.form_cancel_clicked()
+        window.delete_command_clicked(0)
+        assert window.pending_delete is None
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
+    finally:
+        controller.exit()
+
+
+# ---- live validation ------------------------------------------------------
+
+def test_each_bad_field_is_shown_under_it_and_disables_save(tmp_path, model, windows):
+    """Every rule shows its own message under its field; fixing it enables Save."""
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        assert window.form_save_button.cget("state") == "normal"
+
+        # phrase: a double space can never match Vosk's single-spaced text
+        window.phrase_var.set("discord  clip that")
+        assert "must use single spaces" in window.phrase_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.phrase_var.set(EDITOR_PHRASE)
+        assert window.form_save_button.cget("state") == "normal"
+
+        # hotkey: the REAL keyboard.parse_hotkey rejects it
+        window.hotkey_var.set("alt+nope")
+        assert "not a keyboard shortcut" in window.hotkey_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.hotkey_var.set("ctrl+f1")
+        assert window.form_save_button.cget("state") == "normal"
+
+        # duplicate: command A already uses that phrase
+        window.phrase_var.set(PHRASE)
+        assert "duplicate phrase" in window.phrase_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.phrase_var.set(EDITOR_PHRASE)
+        assert window.form_save_button.cget("state") == "normal"
+
+        # cooldown: not a number
+        window.cooldown_var.set("soon")
+        assert "must be a number" in window.cooldown_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.cooldown_var.set("2.5")
+        assert window.form_save_button.cget("state") == "normal"
+
+        # vocabulary: the SAME rule the listener's grammar uses ("zzqx" is -1 in
+        # this model, measured; "banana"/"kitchen" are in it)
+        window.phrase_var.set("zzqx clip that")
+        assert "zzqx" in window.phrase_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.phrase_var.set("clip the kitchen")
+        assert window.phrase_problem_label.cget("text") == ""
+        assert window.form_save_button.cget("state") == "normal"
+
+        # a valid form is not saved by looking at it
+        assert len(written(path)["commands"]) == 1
+    finally:
+        controller.exit()
+
+
+# ---- a broken settings file ----------------------------------------------
+
+def test_a_broken_settings_file_is_shown_and_never_saved_over(tmp_path, model, windows):
+    """load() errors: the tab says how to fix it and every edit control is off."""
+    window_module = app_helpers.tray_module("window")
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+    before = path.read_bytes()
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        notice = window.editor_notice_label.cget("text")
+        assert str(path) in notice
+        assert window_module.SETTINGS_BROKEN in notice
+        assert window.add_button.cget("state") == "disabled"
+        assert editor_helpers.states(window) and all(
+            state == ("disabled", "disabled")
+            for state in editor_helpers.states(window)), editor_helpers.states(window)
+
+        window.add_command_clicked()              # a disabled button does nothing
+        assert window.form_open is False
+        window.form_save_clicked()
+        assert window.apply_running is False
+
+        assert path.read_bytes() == before        # not one byte changed
+        assert controller.settings_errors
+    finally:
+        controller.exit()
+
+
+# ---- the model cannot be loaded ------------------------------------------
+
+def test_save_stays_disabled_while_the_model_cannot_be_loaded(tmp_path, windows):
+    """No vocabulary check, no save: the tab names the failure (never silently)."""
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND,
+                          model_path=str(tmp_path / "no-such-model"))
+    controller_module = app_helpers.tray_module("controller")
+    controller = controller_module.AppController(settings_path=path)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        assert editor_helpers.wait_for_model(controller), controller.model_error
+        window.check_model()                      # what the after timer would do
+        assert controller.model is None
+        assert controller.model_error
+
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        message = window.phrase_problem_label.cget("text")
+        assert "the model could not be loaded" in message
+        assert window.form_save_button.cget("state") == "disabled"
+        assert written(path)["commands"] == ONE_COMMAND
+    finally:
+        controller.exit()
+
+
+# ---- restart safety -------------------------------------------------------
+
+def test_ten_fast_saves_never_leave_two_listeners(tmp_path, model, windows):
+    """Ten appliest in a row while listening: exactly one listener thread all along."""
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening")
+        editor_helpers.open_commands(window)
+
+        for cycle in range(10):
+            confidence = 0.90 + cycle / 100.0
+            editor_helpers.edit_command(window, 0, PHRASE, "alt+c", confidence, "3")
+            assert window.form_save_button.cget("state") == "normal"
+            window.form_save_clicked()
+            # a second click while the first apply runs must not queue another
+            window.form_save_clicked()
+            assert len(app_helpers.listener_threads()) <= 1
+            editor_helpers.wait_for_apply(window, controller)
+            assert len(app_helpers.listener_threads()) == 1, cycle
+            assert controller.listening is True
+            assert written(path)["commands"][0]["min_confidence"] == pytest.approx(
+                confidence)
+        assert wait_for_status(controller, "listening (1 command)")
+        assert window.status_text == controller.status_text
+    finally:
+        controller.exit()
+
+
+def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, model,
+                                                                    windows):
+    """A run that misses the join budget: the apply says so and never doubles it."""
+    window_module = app_helpers.tray_module("window")
+    restart_message = app_helpers.tray_module("controller").RESTART_MESSAGE
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_stuck_controller(path)
+    controller.use_model(model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert len(app_helpers.listener_threads()) == 1
+        editor_helpers.open_commands(window)
+        editor_helpers.edit_command(window, 0, PHRASE, "ctrl+f2", 0.9, "3")
+
+        assert editor_helpers.save_form(window, controller, timeout=30.0) == \
+            restart_message
+        assert len(app_helpers.listener_threads()) == 1     # the old run, not a second
+        assert controller.listening is False
+        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"   # saved first
+        assert window.apply_message == restart_message
+        assert window.editor_notice_label.cget("text") == restart_message
+        assert window.form_open is True                    # nothing was lost
+    finally:
+        app_helpers.release_stuck(controller)
+        controller.exit()
+
+
+# ---- paused ---------------------------------------------------------------
+
+def test_a_save_while_paused_keeps_paused_and_the_status_tab_follows(tmp_path, model,
+                                                                     windows):
+    """Paused: the file is saved, nothing starts, the next toggle uses it (L19)."""
+    tray_module = app_helpers.tray_module("tray")
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    tray = app_helpers.make_tray(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        assert editor_helpers.save_form(window, controller) == ""
+
+        assert controller.listening is False
+        assert controller.state == "paused"
+        assert app_helpers.listener_threads() == []
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE,
+                                                                           EDITOR_PHRASE]
+        window.drain()
+        rows = [label.cget("text") for label in window.command_labels]
+        assert len(rows) == 2, rows
+        assert EDITOR_PHRASE in rows[1]
+        # L19 after an apply made outside the dispatcher: tray and window agree
+        assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
+        assert window.status_text == controller.status_text
+
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening (2 commands)")
+    finally:
+        tray.stop()
+        controller.exit()
+
+
+def test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab(tmp_path, model,
+                                                                  windows, monkeypatch):
+    """A refused write: the tab says so, the file keeps its bytes, nothing restarts."""
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    before = path.read_bytes()
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+
+        def boom(*args, **kwargs):
+            raise OSError("disk full")
+
+        monkeypatch.setattr("settings.json.dump", boom)   # the atomic save's write
+        message = editor_helpers.save_form(window, controller)
+
+        assert "disk full" in message
+        assert path.read_bytes() == before
+        assert list(tmp_path.glob("*.tmp")) == []
+        assert window.form_open is True                    # the form keeps its values
+        assert controller.listening is False
+        assert written(path)["commands"] == ONE_COMMAND
+    finally:
+        controller.exit()
+
+
+# ---- the thread rule (L22) ------------------------------------------------
+
+def test_the_apply_never_touches_tk_from_the_worker_thread(tmp_path, model, windows):
+    """The apply runs on vcv-apply and only queues its result (L22)."""
+    controller_module = app_helpers.tray_module("controller")
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.edit_command(window, 0, PHRASE, "ctrl+f2", 0.9, "3")
+        window.form_save_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert window.tk_violations == []
+        assert controller.errors == []            # L20: a raising subscriber lands here
+        assert written(path)["commands"][0]["hotkey"] == "ctrl+f2"
+        # and no call site can hide from the guard (a raw self.root.* call, L22)
+        assert editor_helpers.unguarded_root_calls() == []
+
+    finally:
+        controller.exit()
+
+
+# ---- lazy loading (gate 1) ------------------------------------------------
+
+def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path, model,
+                                                                     windows):
+    """Only the first Commands selection loads settings.json (and the model)."""
+    path = tmp_path / "VoiceCommands" / "settings.json"
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.drain()
+        assert not path.exists()
+        assert controller.settings is None
+
+        editor_helpers.open_commands(window)
+        assert path.exists()
+        assert controller.settings is not None
+        assert [command.phrase for command in controller.settings.commands] == [PHRASE]
+    finally:
+        controller.exit()
diff --git a/window.py b/window.py
index 7cb96f9..a84ac3d 100644
--- a/window.py
+++ b/window.py
@@ -29,25 +29,62 @@ Measured in the installed CustomTkinter 6.0.0
   * `root.protocol("WM_DELETE_WINDOW", handler)` makes the window manager run
     `handler` when the close button is pressed; the return value is the Tcl
     command name (`root.tk.call(name)` runs the same handler).
+
+Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
+  * `CTkTabview.add(name)` returns the tab's frame (ctk_tabview.py:384 ->
+    insert at :359); a tab's contents are ordinary widgets in that frame.
+  * A tab is only "clicked" through its segmented button: `CTkTabview.set(name)`
+    calls `CTkSegmentedButton.set` WITHOUT `from_button_callback`, and only that
+    flag runs the command (ctk_segmented_button.py:378-400). So `set()` selects
+    the tab silently and the window's own `show_commands_tab()` then runs the
+    same handler a click does.
+  * `CTkEntry(textvariable=...)` binds the variable and traces it
+    (ctk_entry.py:38, 75-76, 90); `StringVar.trace_add("write", cb)` (tkinter,
+    https://docs.python.org/3/library/tkinter.html#tkinter.Variable) then fires
+    on typed text AND on `insert`/`set`, which is what "live" validation means.
+  * `CTkSlider(variable=...)`: a drag writes the variable and then calls the
+    command (ctk_slider.py:328-347), while `set()` writes the variable but does
+    NOT call the command (:382-402). The form therefore validates on the
+    variable's trace, never on the command alone.
+  * `CTkSlider` quantizes to `number_of_steps` (:375-381); 0.50-1.00 in 50 steps
+    gives the 0.01 step the design asks for.
 """
 
+import math
 import queue
 import threading
 import time
+import tkinter
 
 import customtkinter as ctk
 
+import settings
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
+from listener import unknown_words
 
 TITLE = "Voice Commands"
-GEOMETRY = "440x560"
-MIN_SIZE = (380, 420)
+GEOMETRY = "460x700"       # the whole inline form fits (item cap ~720)
+MIN_SIZE = (400, 440)
 DRAIN_MS = 100           # the drain timer: idle drain does no work at all
 HISTORY_ROWS = 20        # newest first, out of the controller's 50
 TOGGLE_THREAD = "vcv-toggle"
+APPLY_THREAD = "vcv-apply"
+MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
+
+STATUS_TAB = "Status"
+COMMANDS_TAB = "Commands"
+CHECKING_MODEL = "checking the model\u2026"
+MODEL_FAILED = "the model could not be loaded: "
+VOCABULARY_WARNING = "the model does not know: "
+SETTINGS_BROKEN = ("settings.json could not be loaded (see the messages above): "
+                   "fix settings.json by hand, then restart")
+DELETE_LAST_REASON = "at least one command is needed, so this one cannot be deleted"
+FORM_ADD_TITLE = "Add command"
+FORM_EDIT_TITLE = "Edit command"
 
 ACCENT = "#3b8ed0"       # the one accent colour: a fired trigger, the status dot
 MUTED = "#8c8c8c"
+WARNING = "#d28b26"
 DOT_COLOURS = {STATE_LISTENING: "#2ea043", STATE_PAUSED: MUTED, STATE_ERROR: "#c82828"}
 NO_COMMANDS = "No commands loaded yet \u2014 turn Listening on"
 NOTHING_YET = "nothing yet"
@@ -55,19 +92,32 @@ NOTHING_YET = "nothing yet"
 REQUEST_REFRESH = "refresh"
 REQUEST_OPEN = "open"
 REQUEST_EXIT = "exit"
+REQUEST_APPLIED = "applied"      # (REQUEST_APPLIED, ok, message) from APPLY_THREAD
 
 
 class StatusWindow:
     """The one window of the app, for one AppController."""
 
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS):
+        self.tk_violations = []         # (thread name, method) for an off-main Tk call
+        self._assert_main_thread()
         self.controller = controller
         self.on_exit = on_exit
         self.drain_ms = drain_ms
         self.requests = queue.Queue()   # written from any thread, read by drain()
-        self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self.command_labels = []
         self.recent_labels = []
+        # The Commands tab (v1-01a): one dict per row, the inline form's state.
+        self.tabs = None
+        self.editor_rows = []
+        self.form_open = False
+        self.editing_index = None       # None while adding, else the edited row
+        self.pending_delete = None
+        self.apply_running = False
+        self.apply_message = ""
+        self.editor_notice = ""
+        self._poll_job = None
+        self._editor_key = None
         self._rendered = {}
         self._running = False
         self._closed = False
@@ -123,7 +173,11 @@ class StatusWindow:
             except queue.Empty:
                 break
             work = True
-            if kind == REQUEST_OPEN:
+            if isinstance(kind, tuple):
+                # APPLY_THREAD's result, or any other worker's tuple payload.
+                if kind[0] == REQUEST_APPLIED:
+                    self._finish_apply(kind[1], kind[2])
+            elif kind == REQUEST_OPEN:
                 self.show()
             elif kind == REQUEST_EXIT:
                 self._exit_requested = True
@@ -158,6 +212,7 @@ class StatusWindow:
                 self.root.after_cancel(job)
             except Exception:                  # noqa: BLE001 - a job that already ran
                 pass
+        self._poll_job = None
         self.root.quit()
         self.root.destroy()
 
@@ -165,10 +220,21 @@ class StatusWindow:
     def _build(self):
         self._assert_main_thread()
         self.root.grid_columnconfigure(0, weight=1)
-        self.root.grid_rowconfigure(5, weight=1)
+        self.root.grid_rowconfigure(0, weight=1)
+        # ctk_tabview.add(name) returns the tab's frame (ctk_tabview.py:384).
+        self.tabs = ctk.CTkTabview(self.root, command=self._on_tab_changed)
+        self.tabs.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
+        self._build_status(self.tabs.add(STATUS_TAB))
+        self._build_editor(self.tabs.add(COMMANDS_TAB))
+
+    def _build_status(self, tab):
+        """Everything v0-05 showed, unchanged, as the Status tab."""
+        self._assert_main_thread()
+        tab.grid_columnconfigure(0, weight=1)
+        tab.grid_rowconfigure(5, weight=1)
 
-        header = ctk.CTkFrame(self.root, fg_color="transparent")
-        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
+        header = ctk.CTkFrame(tab, fg_color="transparent")
+        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(6, 6))
         header.grid_columnconfigure(1, weight=1)
         self.dot_label = ctk.CTkLabel(header, text="\u25cf", width=18,
                                       font=ctk.CTkFont(size=18), text_color=MUTED)
@@ -179,7 +245,7 @@ class StatusWindow:
         self.status_label = ctk.CTkLabel(header, text="paused", anchor="e")
         self.status_label.grid(row=0, column=2, sticky="e")
 
-        switch_row = ctk.CTkFrame(self.root, fg_color="transparent")
+        switch_row = ctk.CTkFrame(tab, fg_color="transparent")
         switch_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
         switch_row.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(switch_row, text="Listening").grid(row=0, column=0, sticky="w")
@@ -187,27 +253,430 @@ class StatusWindow:
                                               command=self._on_switch)
         self.listening_switch.grid(row=0, column=1, sticky="e")
 
-        ctk.CTkLabel(self.root, text="Commands", anchor="w",
+        ctk.CTkLabel(tab, text="Commands", anchor="w",
                      font=ctk.CTkFont(size=12, weight="bold")).grid(
             row=2, column=0, sticky="ew", padx=16)
-        self.commands_frame = ctk.CTkFrame(self.root, fg_color="transparent")
+        self.commands_frame = ctk.CTkFrame(tab, fg_color="transparent")
         self.commands_frame.grid(row=3, column=0, sticky="new", padx=16, pady=(2, 10))
         self.commands_frame.grid_columnconfigure(0, weight=1)
 
-        ctk.CTkLabel(self.root, text="Recent", anchor="w",
+        ctk.CTkLabel(tab, text="Recent", anchor="w",
                      font=ctk.CTkFont(size=12, weight="bold")).grid(
             row=4, column=0, sticky="ew", padx=16)
-        self.recent_frame = ctk.CTkScrollableFrame(self.root, fg_color="transparent",
+        self.recent_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent",
                                                    height=200)
         self.recent_frame.grid(row=5, column=0, sticky="nsew", padx=16, pady=(2, 6))
         self.recent_frame.grid_columnconfigure(0, weight=1)
 
-        self.notice_label = ctk.CTkLabel(self.root, text="", anchor="w",
+        self.notice_label = ctk.CTkLabel(tab, text="", anchor="w",
                                          justify="left", wraplength=400,
                                          text_color=MUTED)
         self.notice_label.grid(row=6, column=0, sticky="ew", padx=16, pady=(0, 12))
         self.notice_label.grid_remove()
 
+    def _build_editor(self, tab):
+        """The Commands tab: the rows, the inline form and the delete confirm."""
+        self._assert_main_thread()
+        tab.grid_columnconfigure(0, weight=1)
+        tab.grid_rowconfigure(0, weight=1)
+        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
+        scroller.grid_columnconfigure(0, weight=1)
+
+        self.editor_list = ctk.CTkFrame(scroller, fg_color="transparent")
+        self.editor_list.grid(row=0, column=0, sticky="ew")
+        self.editor_list.grid_columnconfigure(0, weight=1)
+
+        self.add_button = ctk.CTkButton(scroller, text="Add command", width=120,
+                                        command=self.add_command_clicked)
+        self.add_button.grid(row=1, column=0, sticky="w", pady=(8, 2))
+        self.delete_reason_label = ctk.CTkLabel(scroller, text="", anchor="w",
+                                                justify="left", wraplength=380,
+                                                text_color=MUTED)
+        self.delete_reason_label.grid(row=2, column=0, sticky="ew")
+
+        self.confirm_frame = ctk.CTkFrame(scroller, fg_color="transparent")
+        self.confirm_frame.grid(row=3, column=0, sticky="ew", pady=(4, 2))
+        self.confirm_label = ctk.CTkLabel(self.confirm_frame, text="", anchor="w",
+                                          justify="left", wraplength=250)
+        self.confirm_label.grid(row=0, column=0, sticky="w")
+        self.confirm_button = ctk.CTkButton(self.confirm_frame, text="Delete",
+                                            width=70,
+                                            command=self.confirm_delete_clicked)
+        self.confirm_button.grid(row=0, column=1, padx=(6, 2))
+        self.confirm_cancel_button = ctk.CTkButton(
+            self.confirm_frame, text="Cancel", width=70, fg_color="transparent",
+            border_width=1, command=self.cancel_delete_clicked)
+        self.confirm_cancel_button.grid(row=0, column=2, padx=2)
+        self.confirm_frame.grid_remove()
+
+        self.editor_notice_label = ctk.CTkLabel(scroller, text="", anchor="w",
+                                                justify="left", wraplength=380,
+                                                text_color=MUTED)
+        self.editor_notice_label.grid(row=4, column=0, sticky="ew", pady=(4, 2))
+
+        self.form_frame = ctk.CTkFrame(scroller, fg_color="transparent")
+        self.form_frame.grid(row=5, column=0, sticky="ew", pady=(6, 2))
+        self.form_frame.grid_columnconfigure(1, weight=1)
+        self.form_title = ctk.CTkLabel(self.form_frame, text=FORM_ADD_TITLE,
+                                       font=ctk.CTkFont(size=12, weight="bold"),
+                                       anchor="w")
+        self.form_title.grid(row=0, column=0, columnspan=2, sticky="w")
+
+        self.phrase_var = tkinter.StringVar(master=self.root)
+        self.hotkey_var = tkinter.StringVar(master=self.root)
+        self.cooldown_var = tkinter.StringVar(master=self.root)
+        self.confidence_var = tkinter.DoubleVar(master=self.root)
+
+        ctk.CTkLabel(self.form_frame, text="Phrase", anchor="w").grid(
+            row=1, column=0, columnspan=2, sticky="w")
+        self.phrase_entry = ctk.CTkEntry(self.form_frame, width=300,
+                                         textvariable=self.phrase_var)
+        self.phrase_entry.grid(row=2, column=0, columnspan=2, sticky="ew")
+        self.phrase_problem_label = self._form_message_label(3)
+
+        ctk.CTkLabel(self.form_frame, text="Hotkey", anchor="w").grid(
+            row=4, column=0, columnspan=2, sticky="w")
+        self.hotkey_entry = ctk.CTkEntry(self.form_frame, width=300,
+                                         textvariable=self.hotkey_var)
+        self.hotkey_entry.grid(row=5, column=0, columnspan=2, sticky="ew")
+        self.hotkey_problem_label = self._form_message_label(6)
+
+        self.confidence_caption = ctk.CTkLabel(self.form_frame, text="Confidence",
+                                               anchor="w")
+        self.confidence_caption.grid(row=7, column=0, sticky="w")
+        # 0.50-1.00 in 50 steps = a 0.01 step (ctk_slider.py:375-381).
+        self.confidence_slider = ctk.CTkSlider(
+            self.form_frame, from_=0.5, to=1.0, number_of_steps=50, width=200,
+            variable=self.confidence_var)
+        self.confidence_slider.grid(row=7, column=1, sticky="e")
+        self.confidence_problem_label = self._form_message_label(8)
+
+        ctk.CTkLabel(self.form_frame, text="Cooldown (s)", anchor="w").grid(
+            row=9, column=0, sticky="w")
+        self.cooldown_entry = ctk.CTkEntry(self.form_frame, width=80,
+                                         textvariable=self.cooldown_var)
+        self.cooldown_entry.grid(row=9, column=1, sticky="e")
+        self.cooldown_problem_label = self._form_message_label(10)
+
+        buttons = ctk.CTkFrame(self.form_frame, fg_color="transparent")
+        buttons.grid(row=11, column=0, columnspan=2, sticky="ew", pady=(4, 0))
+        self.form_save_button = ctk.CTkButton(buttons, text="Save", width=80,
+                                              command=self.form_save_clicked)
+        self.form_save_button.grid(row=0, column=0, padx=(0, 4))
+        self.form_cancel_button = ctk.CTkButton(buttons, text="Cancel", width=80,
+                                                fg_color="transparent",
+                                                border_width=1,
+                                                command=self.form_cancel_clicked)
+        self.form_cancel_button.grid(row=0, column=1)
+        self.form_message_label = ctk.CTkLabel(self.form_frame, text="", anchor="w",
+                                               justify="left", wraplength=380,
+                                               text_color=WARNING)
+        self.form_message_label.grid(row=12, column=0, columnspan=2, sticky="ew")
+        self.form_frame.grid_remove()
+
+        # Live validation: every write to a field (typed, insert()ed, set() on
+        # the slider) runs _on_form_change (CTkEntry traces its variable,
+        # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
+        for variable in (self.phrase_var, self.hotkey_var, self.cooldown_var,
+                         self.confidence_var):
+            variable.trace_add("write", self._on_form_change)
+
+    def _form_message_label(self, row):
+        label = ctk.CTkLabel(self.form_frame, text="", anchor="w", justify="left",
+                             wraplength=380, text_color=WARNING)
+        label.grid(row=row, column=0, columnspan=2, sticky="ew")
+        return label
+
+    # ---- the Commands tab (main thread only) ------------------------------
+    def show_commands_tab(self):
+        """Select the Commands tab the way a click does; loads them on first use."""
+        self._assert_main_thread()
+        self.tabs.set(COMMANDS_TAB)
+        self._on_tab_changed()
+
+    def _on_tab_changed(self):
+        """The tabview's command: the first Commands selection loads the data."""
+        self._assert_main_thread()
+        if self.tabs.get() != COMMANDS_TAB:
+            return
+        self.controller.ensure_editor_ready()   # settings now, model on vcv-model
+        self._paint_editor()
+        self.check_model()
+
+    def _paint_editor(self):
+        """Repaint the rows and the form from the controller's loaded settings."""
+        self._assert_main_thread()
+        self._render_editor(self.controller.editor_state())
+        self._update_form()
+
+    def _render_editor(self, state):
+        """One row per command (phrase, hotkey, confidence, cooldown) + buttons."""
+        self._assert_main_thread()
+        key = (state["commands"], state["errors"], self.pending_delete)
+        if key == self._editor_key:
+            return
+        self._editor_key = key
+        self._clear(self.editor_list)
+        self.editor_rows = []
+        commands = state["commands"]
+        broken = bool(state["errors"])
+        last_one = len(commands) <= 1
+        for index, command in enumerate(commands):
+            text = (f'{command.phrase}  \u2192  {command.hotkey}   '
+                    f'confidence {command.min_confidence:.2f}   '
+                    f'cooldown {command.cooldown_sec:g}s')
+            row = {"index": index, "command": command,
+                   "label": self._label(self.editor_list, text)}
+            row["label"].grid(row=index, column=0, sticky="w", pady=1)
+            row["edit"] = ctk.CTkButton(self.editor_list, text="Edit", width=52,
+                                        command=lambda i=index: self.edit_command_clicked(i))
+            row["edit"].grid(row=index, column=1, padx=2)
+            row["delete"] = ctk.CTkButton(self.editor_list, text="Delete", width=60,
+                                          command=lambda i=index: self.delete_command_clicked(i))
+            row["delete"].grid(row=index, column=2, padx=2)
+            row["edit"].configure(state="disabled" if broken else "normal")
+            row["delete"].configure(
+                state="disabled" if broken or last_one else "normal")
+            self.editor_rows.append(row)
+        self.add_button.configure(state="disabled" if broken else "normal")
+        self.delete_reason_label.configure(
+            text=DELETE_LAST_REASON if last_one and not broken else "")
+        lines = list(state["errors"])
+        if broken:
+            lines.append(SETTINGS_BROKEN)
+        elif self.apply_message:
+            lines.append(self.apply_message)
+        notice = "\n".join(lines)
+        if notice != self.editor_notice:
+            self.editor_notice = notice
+            self.editor_notice_label.configure(text=notice)
+        if broken:
+            self._close_form()
+        pending = self.pending_delete
+        if pending is not None and pending < len(commands):
+            self.confirm_label.configure(text=f"Delete {commands[pending].phrase!r}?")
+            self.confirm_frame.grid()
+        else:
+            self.pending_delete = None
+            self.confirm_frame.grid_remove()
+
+    def _form_command(self):
+        """The command the form describes; any field may still be invalid."""
+        self._assert_main_thread()
+        text = self.cooldown_var.get().strip()
+        try:
+            cooldown = float(text)
+        except ValueError:
+            cooldown = text           # settings' own rule rejects a non-number
+        else:
+            if not math.isfinite(cooldown):
+                cooldown = text       # "nan"/"inf" is not a cooldown either
+        return settings.Command(phrase=self.phrase_var.get(),
+                                hotkey=self.hotkey_var.get(),
+                                min_confidence=self.confidence_var.get(),
+                                cooldown_sec=cooldown)
+
+    def _vocabulary_problem(self, phrase):
+        """The editor's model check: the SAME rule Listener._known_commands uses."""
+        self._assert_main_thread()
+        model_error = self.controller.model_error
+        if model_error is not None:
+            return MODEL_FAILED + model_error
+        model = self.controller.model
+        if model is None:
+            return CHECKING_MODEL
+        unknown = unknown_words(model, phrase)
+        return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""
+
+    def _update_form(self):
+        """Live validation: every problem under its field, Save disabled if any."""
+        self._assert_main_thread()
+        if not self.form_open:
+            return
+        state = self.controller.editor_state()
+        others = [command for index, command in enumerate(state["commands"])
+                  if index != self.editing_index]
+        command = self._form_command()
+        problems = settings.validate_command(command, others)
+        by_field = {"phrase": [], "hotkey": [], "min_confidence": [],
+                    "cooldown_sec": []}
+        for problem in problems:
+            for name in by_field:
+                prefix = name + ": "
+                if problem.startswith(prefix):
+                    by_field[name].append(problem[len(prefix):])
+                    break
+        vocabulary = "" if by_field["phrase"] else self._vocabulary_problem(
+            command.phrase)
+        self.phrase_problem_label.configure(
+            text=" ".join(by_field["phrase"] + ([vocabulary] if vocabulary else [])))
+        self.hotkey_problem_label.configure(text=" ".join(by_field["hotkey"]))
+        self.confidence_problem_label.configure(
+            text=" ".join(by_field["min_confidence"]))
+        self.cooldown_problem_label.configure(text=" ".join(by_field["cooldown_sec"]))
+        self.confidence_caption.configure(
+            text=f"Confidence {self.confidence_var.get():.2f}")
+        blocked = (bool(problems) or bool(vocabulary) or self.apply_running
+                   or bool(state["errors"]))
+        self.form_save_button.configure(state="disabled" if blocked else "normal")
+        self.form_message_label.configure(text=self.apply_message)
+
+    def _on_form_change(self, *args):
+        """A field changed (trace): re-validate now, not only on a click."""
+        self._assert_main_thread()
+        self._update_form()
+
+    def _open_form(self):
+        """Show the inline form; the caller filled the three variables first."""
+        self._assert_main_thread()
+        self.form_open = True
+        self.apply_message = ""
+        self.form_frame.grid()
+        self._paint_editor()
+        self.check_model()
+
+    def _close_form(self):
+        self._assert_main_thread()
+        self.form_open = False
+        self.editing_index = None
+        self.form_frame.grid_remove()
+
+    def add_command_clicked(self):
+        """The Add command button: an empty form that appends a new command."""
+        self._assert_main_thread()
+        if self.controller.editor_state()["errors"] or self.apply_running:
+            return
+        self.editing_index = None
+        self.form_title.configure(text=FORM_ADD_TITLE)
+        self.phrase_var.set("")
+        self.hotkey_var.set("")
+        self.confidence_var.set(0.9)
+        self.cooldown_var.set("3")
+        self._open_form()
+
+    def edit_command_clicked(self, index):
+        """A row's Edit button: the form filled with that command."""
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if state["errors"] or self.apply_running:
+            return
+        if not 0 <= index < len(state["commands"]):
+            return
+        command = state["commands"][index]
+        self.editing_index = index
+        self.form_title.configure(text=FORM_EDIT_TITLE)
+        self.phrase_var.set(command.phrase)
+        self.hotkey_var.set(command.hotkey)
+        self.confidence_var.set(command.min_confidence)
+        self.cooldown_var.set(f"{command.cooldown_sec:g}")
+        self._open_form()
+
+    def delete_command_clicked(self, index):
+        """A row's Delete button: ask in the tab first (never an OS dialog)."""
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if state["errors"] or self.apply_running or len(state["commands"]) <= 1:
+            return
+        if not 0 <= index < len(state["commands"]):
+            return
+        self.pending_delete = index
+        self.apply_message = ""
+        self._paint_editor()
+
+    def cancel_delete_clicked(self):
+        """The delete confirm's Cancel: nothing changes."""
+        self._assert_main_thread()
+        self.pending_delete = None
+        self._paint_editor()
+
+    def confirm_delete_clicked(self):
+        """The delete confirm's Delete: drop that row and apply the rest."""
+        self._assert_main_thread()
+        index = self.pending_delete
+        state = self.controller.editor_state()
+        if index is None or state["errors"] or self.apply_running:
+            return
+        commands = [command for position, command in enumerate(state["commands"])
+                    if position != index]
+        if not commands:
+            return                         # the list may never become empty
+        self.pending_delete = None
+        self._start_apply(commands, state)
+
+    def form_save_clicked(self):
+        """The form's Save: build the settings, then apply on APPLY_THREAD."""
+        self._assert_main_thread()
+        if not self.form_open or self.apply_running:
+            return
+        state = self.controller.editor_state()
+        if state["errors"]:
+            return                         # never save over a broken file
+        command = self._form_command()
+        others = [other for index, other in enumerate(state["commands"])
+                  if index != self.editing_index]
+        if settings.validate_command(command, others):
+            return
+        if self._vocabulary_problem(command.phrase):
+            return
+        commands = list(state["commands"])
+        if self.editing_index is None:
+            commands.append(command)
+        else:
+            commands[self.editing_index] = command
+        self._start_apply(commands, state)
+
+    def form_cancel_clicked(self):
+        """The form's Cancel: close it and change nothing."""
+        self._assert_main_thread()
+        self.apply_message = ""
+        self._close_form()
+        self._paint_editor()
+
+    def _start_apply(self, commands, state):
+        """Save + restart on a worker thread: stopping a run may take 2 s."""
+        self._assert_main_thread()
+        new_settings = settings.Settings(commands=commands,
+                                         version=state["version"],
+                                         mic_device=state["mic_device"],
+                                         model_path=state["model_path"])
+        self.apply_running = True
+        self.apply_message = ""
+        self._paint_editor()
+        threading.Thread(target=self._apply_worker, args=(new_settings,),
+                         name=APPLY_THREAD, daemon=True).start()
+
+    def _apply_worker(self, new_settings):
+        """On APPLY_THREAD: no Tk at all; the result goes through the queue."""
+        try:
+            ok, message = self.controller.apply_settings(new_settings)
+        except Exception as exc:               # noqa: BLE001 - shown in the tab
+            ok, message = False, f"could not save the settings: {exc}"
+        self.requests.put((REQUEST_APPLIED, ok, message))
+
+    def _finish_apply(self, ok, message):
+        """On the main thread: show the outcome and repaint the rows."""
+        self._assert_main_thread()
+        self.apply_running = False
+        self.apply_message = "" if ok else (message or "")
+        if ok:
+            self._close_form()
+        self._editor_key = None                # the commands may have changed
+        self._paint_editor()
+        self._dirty = True
+
+    def check_model(self):
+        """Re-check the model load on a timer; an idle drain stays free."""
+        self._assert_main_thread()
+        self._poll_job = None
+        if self._closed or self.tabs is None:
+            return
+        if self.form_open:
+            self._update_form()
+        if (self.tabs.get() == COMMANDS_TAB and self.controller.model is None
+                and self.controller.model_error is None):
+            self._poll_job = self.root.after(MODEL_POLL_MS, self.check_model)
+
     # ---- painting (only what changed) -------------------------------------
     def _render(self):
         self._assert_main_thread()
@@ -216,6 +685,8 @@ class StatusWindow:
         self._render_commands(snapshot["commands"])
         self._render_history(snapshot["history"])
         self._render_notice(snapshot)
+        self._render_editor(self.controller.editor_state())
+        self._update_form()
 
     def _render_status(self, snapshot):
         if self._rendered.get("status") != snapshot["status_text"]:
```

## Gate 1 decision (Architect)

APPROVE — corrections 1–3 change how the settings and the model load; the item scope stays the same.

1. Load the settings and the model lazily. Do not load or create `settings.json` while the controller is built.
   - Add `ensure_editor_ready()`. It runs `settings.load` and then gets the model on a `vcv-model` worker thread.
   - The window calls it the first time the user selects the Commands tab.
   - `_start_listener` gets its model from the same once-only loader, which a lock guards. The listener and the editor then share one `Model`.
   - `tests/test_app.py:71-79` stays unchanged and must pass.
   - Measure how long the main thread blocks, and write the number in the result.
2. When `load()` reports errors, show those errors in the Commands tab. Disable Add, Edit, Delete and Save, and show this reason: "fix settings.json by hand, then restart." Never save over a file that loaded with errors. Add a test that shows the broken file's bytes do not change.
3. Answer to the question: choose option (a). Keep Save disabled and show "the model could not be loaded: <reason>". The vocabulary check is a binding part of the design, and an unchecked phrase would be dropped without a message.
4. Run `apply_settings` exactly as planned:
   - Save, then stop with `_stop_locked`, then start with `_start_locked`, in ONE acquisition of `_toggle_lock`, on a `vcv-apply` thread.
   - If the save fails, return and change nothing.
   - If the stop is refused, report "could not restart, try again" and do not start a second listener.
   - Refuse the apply when `_closed` is set.
   - Disable Save while an apply runs.
5. After every apply (paused or listening), write the saved commands into `self.commands` under `_run_lock`. The Status tab then agrees with the file (L19).
   - The never-started `NO_COMMANDS` pin (`tests/test_window.py:128-136`) stays green.
   - Add a test: Save while paused, then the Status tab rows show the new commands.
6. The model is keyed by `model_path`. The editor never changes `model_path` or `mic_device`, and it keeps every other field of `Settings` as loaded.
7. Write the four lessons in the result as proposed. The Architect adds them to the ledger.

Recommendation: let the builder start, with corrections 1 and 2 as the most important. Without them, `test_app.py:79` fails and a broken `settings.json` can be lost.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L25 This PC's `_tkinter` intermittently reports an existing `init.tcl`/`tk.tcl` as unreadable ("Can't find a usable
  init.tcl"); plain `tkinter.Tk()` reproduces it. A one-off Tk start failure is environment, not the change. (v0-05)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L28 Start.bat launches `pyw app.py` with `start`; a caller that pipes Start.bat's output waits until the app exits
  (the app inherits the pipe). Start the real app via the Startup VBS or `Start-Process`, never through a pipe. (v0-06)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L30 Validate a dialog command without showing it: PowerShell `[Parser]::ParseFile` + reflection on the overload.
  Never call `MessageBox.Show` in a role run (L27). (v1-00)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).