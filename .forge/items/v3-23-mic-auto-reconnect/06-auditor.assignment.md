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
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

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

TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: When a USB or wireless headset microphone disconnects (unplugged, turned off, or out of range) while Voice Commands is listening, the listener stops in an error state and never recovers automatically when the microphone comes back online — the user must manually click "Try again" or toggle Listening off and on.
REPRO: Start `AppController` listening with a configured microphone (or default input). Simulate a recoverable microphone/PortAudio disconnect (`sd.PortAudioError` on stream open/read, or stream unexpectedly stopping while `stop_event` is not set). Observe that `controller.snapshot()` stays in `STATE_ERROR` forever even after `reinitialize_audio()` sees the microphone return.
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Recoverable microphone disconnect detection in `listener.py`:
   - Distinguish recoverable audio/microphone stream failures from permanent errors (missing Vosk model, no enabled commands, no known commands):
     - If opening or running the audio stream raises `sd.PortAudioError` (or the stream terminates unexpectedly while `self.stop_event` is not set, e.g. `finished_callback` / `stream.active` becoming False on real `RawInputStream`), `Listener.run()` emits `{"type": "error", "message": ..., "recoverable": True}` (always followed by `{"type": "stopped"}`).
     - Permanent errors (missing model, no enabled commands, no known phrases) emit `{"type": "error", "message": ...}` WITHOUT `"recoverable": True`.
   - Preserve all existing `Listener` behavior, chunking, level meter, silence re-fire, and `_IterableSource` tests.
2. Auto-reconnect loop in `controller.py`:
   - Add optional injectable constructor seams on `AppController.__init__` (defaulting to the real functions):
     - `reinitialize_audio=None` (defaults to `listener.reinitialize_audio`),
     - `list_input_devices=None` (defaults to `listener.input_device_names`),
     - `reconnect_interval=3.0` (seconds between reconnect polls; tests pass a small value like `0.02` + `threading.Event` barriers — never fixed sleeps).
   - When a listener run ends after a `"recoverable": True` audio error while the user has NOT explicitly paused (`stop_listener()` / `toggle()` / global pause hotkey) and the controller is NOT closing (`_closed`):
     - Enter a reconnecting state (`reconnecting=True`, `state=STATE_ERROR` or dedicated status with `message="Waiting for microphone\u2026"` — keep existing `STATE_ERROR` / `STATE_PAUSED` / `STATE_LISTENING` invariants intact, and expose `"reconnecting": bool` in `controller.snapshot()`).
     - Spawn at most ONE daemon thread (`vcv-reconnect`) that waits `reconnect_interval` on a cancel `threading.Event` (so cancellation wakes it immediately!), calls `reinitialize_audio()` (ONLY after confirming the previous listener thread has exited — NEVER while a stream is open!), checks if the configured `mic_device` is present (if `mic_device` is a string name: present in `list_input_devices()`; if `mic_device` is `None` or int: `bool(list_input_devices())`), and when available calls `start_listener()` to resume automatically.
     - If `reinitialize_audio()` or `list_input_devices()` raises, swallow the exception and keep polling until cancelled or device returns.
     - On successful restart, `reconnecting` becomes `False` and listening resumes normally (never spawning two listeners at once).
   - Cancellation & teardown (CRITICAL):
     - Calling `stop_listener()`, `toggle()` (to pause), `apply_settings(...)` when paused, or `exit()` MUST set the cancel event, set `reconnecting=False`, and join `vcv-reconnect` (bounded by `JOIN_TIMEOUT`) so a manual Pause never fights auto-reconnect and `exit()` never leaks threads.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers (never `time.sleep` timing assumptions) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes a `V323_REG` test that simulates a recoverable mic disconnect while listening, verifies `snapshot()["reconnecting"] is True`, then makes the mic reappear in the injected `list_input_devices` seam and asserts `controller` automatically restarts listening (`listening is True`, `reconnecting is False`) without manual intervention, AND asserts that a subsequent disconnect followed by `stop_listener()` cancels reconnect permanently.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

## Builder diff (83de5dfdcb4902a3b078642e4a77421c432c78df..5cfcaa4d2d1950cf9b6c5e875c19627d9fdcb2c8)

```
diff --git a/controller.py b/controller.py
index 3e0da81..cb7a31c 100644
--- a/controller.py
+++ b/controller.py
@@ -46,6 +46,7 @@ DISPATCH_THREAD = "vcv-dispatch"
 MODEL_THREAD = "vcv-model"
 SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
 ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
+RECONNECT_THREAD = "vcv-reconnect"       # the ONE microphone auto-reconnect poll
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
@@ -55,6 +56,8 @@ AUTOSTART_FAILED = "could not change Start with Windows: {error}"
 ENDED_MESSAGE = "listener ended"
 RESTART_MESSAGE = "could not restart, try again"
 CLOSED_MESSAGE = "the app is closing"
+RECONNECT_MESSAGE = "Waiting for microphone\u2026"
+RECONNECT_INTERVAL = 3.0  # seconds between microphone presence polls
 _ANY_MODEL = object()          # the key of a model the tests supplied ready-made
 
 
@@ -104,13 +107,23 @@ class AppController:
     action_runner: (command) -> None for the commands' Test button (v3-15);
     None runs actions.execute(command) with the real seams, so the tests inject
     a recorder and never fire a real action (tests/conftest.py guards the rest).
+    reinitialize_audio / list_input_devices: the microphone seams of the
+    reconnect loop (v3-23); None resolves listener.reinitialize_audio /
+    listener.input_device_names at CALL time (L67), so existing monkeypatches
+    keep working.
+    reconnect_interval: seconds between polls while waiting for the mic.
     """
 
     def __init__(self, settings_path=None, listener_factory=None, model=None,
                  autostart_key_path=None, autostart_value_name=None,
-                 hotkey_factory=None, action_runner=None):
+                 hotkey_factory=None, action_runner=None,
+                 reinitialize_audio=None, list_input_devices=None,
+                 reconnect_interval=RECONNECT_INTERVAL):
         self.settings_path = settings_path
         self._factory = listener_factory
+        self._reinitialize_audio = reinitialize_audio
+        self._list_input_devices = list_input_devices
+        self.reconnect_interval = reconnect_interval
         self.events = queue.Queue()
         self.state = STATE_PAUSED
         self.listening = False
@@ -162,6 +175,14 @@ class AppController:
         self._listener = None
         self._listener_thread = None
         self._closed = False
+        # v3-23: the microphone auto-reconnect. `reconnecting` is the UI flag
+        # (snapshot()["reconnecting"]); the policy flags say whether a run may
+        # be retried at all, and are all written under _run_lock.
+        self.reconnecting = False
+        self._reconnect_thread = None
+        self._reconnect_cancel = None
+        self._allow_reconnect = False
+        self._recoverable_error = False
         self._done = threading.Event()
         # The ONE Vosk model (0.5 s to load, 121 MB more working set: never two)
         self._model = model
@@ -201,6 +222,8 @@ class AppController:
     @property
     def status_text(self):
         """The disabled menu line and the first part of the tooltip."""
+        if self.reconnecting:
+            return RECONNECT_MESSAGE
         if self.state == STATE_ERROR:
             return "error: " + (self.message or "listener stopped")
         if self.state == STATE_LISTENING:
@@ -298,8 +321,12 @@ class AppController:
         False once exited, and while a run that missed its stop budget is still
         alive: a second listener would press the same hotkey twice.
         """
+        with self._run_lock:
+            # "Try again" cancels a pending poll: a manual start always wins.
+            pending = self._cancel_reconnect_locked()
         with self._toggle_lock:
             started = self._start_locked()
+        self._join_reconnect(pending)
         # Outside _toggle_lock: applying the pause hotkey may join the
         # `vcv-hotkey` thread, and that thread reaches this very method
         # through toggle() (gate 1 note 2). Before _notify(), so a refused
@@ -366,6 +393,13 @@ class AppController:
             self.sound_on_trigger = bool(config.sound_on_trigger)
             self._started_settings = config
             self._restart_pending = False
+            # A fresh run owns the reconnect state; the handle of an unwinding
+            # vcv-reconnect thread must not collide with it (v3-23).
+            self._reconnect_thread = None
+            self._reconnect_cancel = None
+            self.reconnecting = False
+            self._recoverable_error = False
+            self._allow_reconnect = True
         thread.start()
         return True
 
@@ -383,9 +417,18 @@ class AppController:
         Runs under the toggle lock, so a start can never interleave with it: at
         most one listener thread exists at any time.
         """
+        with self._run_lock:
+            # A user pause always wins over the automatic retry (v3-23).
+            was_reconnecting = self.reconnecting
+            pending = self._cancel_reconnect_locked()
         with self._toggle_lock:
             stopped = self._stop_locked()
             self._restart_pending = False    # the user asked for paused
+        self._join_reconnect(pending)
+        if was_reconnecting:
+            # There is no listener left to report the change: the banner, the
+            # header subtitle and the tray must leave "Waiting ..." now.
+            self._notify()
         return stopped
 
     def _stop_locked(self):
@@ -420,7 +463,10 @@ class AppController:
         """Pause or resume the listener; returns the new `listening` value."""
         with self._run_lock:              # every write of `listening` holds this
             listening = self.listening
-        if listening:
+            reconnecting = self.reconnecting
+        # While reconnecting `listening` is False; pause must CANCEL the poll
+        # instead of starting a second listener (v3-23).
+        if listening or reconnecting:
             self.stop_listener()
         else:
             self.start_listener()
@@ -449,12 +495,17 @@ class AppController:
     def exit(self):
         """Stop the listener and the dispatcher; safe from any thread but their own."""
         current = threading.current_thread()
-        self._closed = True
+        with self._run_lock:
+            # Under the lock, BEFORE disarming, so no new vcv-reconnect can
+            # spawn after this point (v3-23).
+            self._closed = True
+            pending = self._cancel_reconnect_locked()
         # The pause hotkey goes FIRST (gate 1 note 2): its thread may be
         # inside toggle() -> start_listener(), and a trigger arriving while
         # the controller is half-closed must find _closed already set.
         self._stop_hotkey()
         self.stop_listener()
+        self._join_reconnect(pending)
         self._done.set()
         if current is not self._dispatcher:
             self._dispatcher.join(timeout=JOIN_TIMEOUT)
@@ -764,50 +815,57 @@ class AppController:
         a retry after a failed restart still starts once the old run is gone.
         _notify() runs after the lock (L19).
         """
-        with self._toggle_lock:
-            if self._closed:
-                return False, CLOSED_MESSAGE
-            try:
-                settings.save(new_settings, self.settings_path)
-            except OSError as exc:
-                return False, f"could not save the settings: {exc}"
-            with self._run_lock:
-                listening = self.listening
-                # A stop that missed its budget (v0-04) left the run registered
-                # while `listening` went False: a retry must stop it too, or it
-                # keeps pressing the OLD hotkeys while the apply says success.
-                stale = (not listening and self._listener_thread is not None
-                         and self._listener_thread.is_alive())
-                # Compare against what the RUNNING run started with: `settings`
-                # is overwritten below even when the restart then fails.
-                restart = (self._restart_fields(new_settings)
-                           != self._restart_fields(self._started_settings))
-                self.settings = new_settings
-                self.settings_errors = []
-                self.sound_on_trigger = bool(new_settings.sound_on_trigger)
-                # The file changed, so the window's list follows it right away
-                # (gate: the Status tab agrees with the file after every apply).
-                self.commands = _command_rows(new_settings.commands)
-            failed = False
-            if listening and restart:
-                if not self._stop_locked():
-                    self._restart_pending = True
-                    failed = True
-                elif not self._start_locked(new_settings):
-                    self._restart_pending = True
-                    failed = True
-            elif stale:
-                # Always stop a stale run, whatever the diff (gate 1 note 1).
-                if not self._stop_locked():
-                    failed = True
+        with self._run_lock:
+            pending = self._cancel_reconnect_locked()
+        try:
+            with self._toggle_lock:
+                if self._closed:
+                    return False, CLOSED_MESSAGE
+                try:
+                    settings.save(new_settings, self.settings_path)
+                except OSError as exc:
+                    return False, f"could not save the settings: {exc}"
+                with self._run_lock:
+                    listening = self.listening
+                    # A stop that missed its budget (v0-04) left the run registered
+                    # while `listening` went False: a retry must stop it too, or it
+                    # keeps pressing the OLD hotkeys while the apply says success.
+                    stale = (not listening and self._listener_thread is not None
+                             and self._listener_thread.is_alive())
+                    # Compare against what the RUNNING run started with: `settings`
+                    # is overwritten below even when the restart then fails.
+                    restart = (self._restart_fields(new_settings)
+                               != self._restart_fields(self._started_settings))
+                    self.settings = new_settings
+                    self.settings_errors = []
+                    self.sound_on_trigger = bool(new_settings.sound_on_trigger)
+                    # The file changed, so the window's list follows it right away
+                    # (gate: the Status tab agrees with the file after every apply).
+                    self.commands = _command_rows(new_settings.commands)
+                failed = False
+                if listening and restart:
+                    if not self._stop_locked():
+                        self._restart_pending = True
+                        failed = True
+                    elif not self._start_locked(new_settings):
+                        self._restart_pending = True
+                        failed = True
+                elif stale:
+                    # Always stop a stale run, whatever the diff (gate 1 note 1).
+                    if not self._stop_locked():
+                        failed = True
+                    elif restart and self._restart_pending:
+                        if not self._start_locked(new_settings):
+                            failed = True
                 elif restart and self._restart_pending:
+                    # The failed restart's run ended on its own: retrying the same
+                    # settings must start a run, not claim what does not listen.
                     if not self._start_locked(new_settings):
                         failed = True
-            elif restart and self._restart_pending:
-                # The failed restart's run ended on its own: retrying the same
-                # settings must start a run, not claim what does not listen.
-                if not self._start_locked(new_settings):
-                    failed = True
+        finally:
+            # After _toggle_lock is released: the poll thread may be waiting for
+            # that same lock (v3-23, the deadlock trap).
+            self._join_reconnect(pending)
         # Outside _toggle_lock (it may join the hotkey thread), before
         # _notify() so subscribers see the registration result (gate 1 site).
         self._apply_hotkey(new_settings)
@@ -850,20 +908,25 @@ class AppController:
         window calls it on a worker thread (a cold re-init is measured 57 ms to
         262 ms).
         """
-        with self._toggle_lock:
-            if self._closed:
-                return None, CLOSED_MESSAGE
-            with self._run_lock:
-                listening = self.listening
-                # A stop that missed its budget (v0-04) leaves a run registered
-                # and its stream possibly open: never re-initialize under it.
-                stale = (not listening and self._listener_thread is not None
-                         and self._listener_thread.is_alive())
-            if (listening or stale) and not self._stop_locked():
-                return None, RESTART_MESSAGE
-            reinitialize_audio()
-            names = input_device_names()
-            failed = listening and not self._start_locked()
+        with self._run_lock:
+            pending = self._cancel_reconnect_locked()
+        try:
+            with self._toggle_lock:
+                if self._closed:
+                    return None, CLOSED_MESSAGE
+                with self._run_lock:
+                    listening = self.listening
+                    # A stop that missed its budget (v0-04) leaves a run registered
+                    # and its stream possibly open: never re-initialize under it.
+                    stale = (not listening and self._listener_thread is not None
+                             and self._listener_thread.is_alive())
+                if (listening or stale) and not self._stop_locked():
+                    return None, RESTART_MESSAGE
+                self._reinitialize_audio_seam()
+                names = self._input_device_names_seam()
+                failed = listening and not self._start_locked()
+        finally:
+            self._join_reconnect(pending)
         self._notify()
         return names, (RESTART_MESSAGE if failed else None)
 
@@ -887,12 +950,126 @@ class AppController:
             if self.state == STATE_LISTENING:
                 self.state = STATE_PAUSED
                 self.message = ENDED_MESSAGE
+            # A recoverable error THIS run reported, but no reconnect is armed
+            # yet (the error event may still be queued): arm it now that no
+            # stream is open -- or the dispatcher arm it when it arrives
+            # (v3-23; the run-end/error order is measured to be racy).
+            if (self._recoverable_error and self._allow_reconnect
+                    and not self._closed and not self.reconnecting):
+                self._arm_reconnect_locked(threading.current_thread())
         # The run's last event ("stopped") was dispatched while the state was
         # still "listening", so nothing else carries this change to the UI:
         # without it the tray shows listening forever. Outside _run_lock, so a
         # subscriber may call back into the controller.
         self._notify()
 
+    # ---- the microphone auto-reconnect (v3-23) ----------------------------
+    def _reinitialize_audio_seam(self):
+        """Re-read PortAudio's devices: the injected seam, or the real one."""
+        seam = self._reinitialize_audio
+        (seam if seam is not None else reinitialize_audio)()
+
+    def _input_device_names_seam(self):
+        """The current input device names: the injected seam, or the real one."""
+        seam = self._list_input_devices
+        return (seam if seam is not None else input_device_names)()
+
+    @staticmethod
+    def _device_present(mic_device, names):
+        """Is the CONFIGURED microphone in `names` (the reconnect gate)?"""
+        if isinstance(mic_device, str):
+            return mic_device in names
+        # None (Windows default) or a legacy index: any input device will do.
+        return bool(names)
+
+    def _cancel_reconnect_locked(self):
+        """Disarm the retry poll; returns the thread to join (holds _run_lock)."""
+        thread = self._reconnect_thread
+        self._reconnect_thread = None
+        cancel = self._reconnect_cancel
+        self._reconnect_cancel = None
+        if cancel is not None:
+            cancel.set()
+        self.reconnecting = False
+        self._allow_reconnect = False
+        self._recoverable_error = False
+        return thread
+
+    def _join_reconnect(self, thread):
+        """Join a cancelled poll, bounded; NEVER the caller's own thread."""
+        if thread is None or thread is threading.current_thread():
+            return
+        thread.join(timeout=JOIN_TIMEOUT)
+
+    def _arm_reconnect_locked(self, prior=None):
+        """Spawn the ONE `vcv-reconnect` poll (caller holds _run_lock)."""
+        if (self._closed or not self._allow_reconnect
+                or not self._recoverable_error):
+            return
+        thread = self._reconnect_thread
+        if thread is not None and thread.is_alive():
+            return
+        cancel = threading.Event()
+        self.reconnecting = True
+        self._reconnect_cancel = cancel
+        thread = threading.Thread(target=self._reconnect_loop,
+                                  args=(prior, cancel),
+                                  name=RECONNECT_THREAD, daemon=True)
+        self._reconnect_thread = thread
+        thread.start()
+
+    def _reconnect_loop(self, prior, cancel):
+        """On `vcv-reconnect`: poll for the microphone, then resume listening.
+
+        One poll at a time; the cancel event wakes the wait immediately. PortAudio
+        is re-initialized ONLY with no listener (or stream) alive, and the cancel
+        event is re-checked INSIDE _toggle_lock before the restart, so a manual
+        Pause or "Try again" always wins. Seam failures are swallowed: the poll
+        simply comes round again.
+        """
+        try:
+            while True:
+                if cancel.wait(self.reconnect_interval):
+                    return
+                if self._closed:
+                    return
+                if prior is not None and prior.is_alive():
+                    prior.join(timeout=JOIN_TIMEOUT)
+                    if prior.is_alive():
+                        continue           # never re-init under an open stream
+                with self._toggle_lock:
+                    with self._run_lock:
+                        if cancel.is_set() or self._closed:
+                            return
+                        busy = (self._listener is not None
+                                or (self._listener_thread is not None
+                                    and self._listener_thread.is_alive()))
+                        config = self.settings
+                    if busy:
+                        return
+                    try:
+                        self._reinitialize_audio_seam()
+                        names = self._input_device_names_seam()
+                    except Exception:      # noqa: BLE001 - keep polling
+                        continue
+                    mic = None if config is None else config.mic_device
+                    if not self._device_present(mic, names):
+                        continue
+                    with self._run_lock:
+                        if cancel.is_set() or self._closed:
+                            return
+                    if self._start_locked():
+                        return
+                # A refused start (a stale run, a settings error): poll again.
+        finally:
+            with self._run_lock:
+                if self._reconnect_thread is threading.current_thread():
+                    self._reconnect_thread = None
+                if self._reconnect_cancel is cancel:
+                    self._reconnect_cancel = None
+                    self.reconnecting = False
+            self._notify()
+
     # ---- the one event reader --------------------------------------------
     def _dispatch(self):
         while not self._done.is_set():
@@ -962,6 +1139,15 @@ class AppController:
             self.state = STATE_ERROR
             self.message = event["message"]
             self.level = None                  # the meter reads "off"
+            # v3-23: a recoverable microphone error may arm the ONE retry
+            # poll. The run-end may be recorded already (_note_end) or still
+            # ahead of us, so BOTH sites arm -- _arm is idempotent.
+            with self._run_lock:
+                self._recoverable_error = bool(event.get("recoverable"))
+                if (self._recoverable_error and self._allow_reconnect
+                        and not self._closed and not self.listening
+                        and not self.reconnecting):
+                    self._arm_reconnect_locked()
         elif kind == "warning":
             # Not every warning names a command: the microphone warning has no
             # "phrase" key, so the prefix is added only when there is one.
@@ -1076,6 +1262,7 @@ class AppController:
             return {"state": self.state,
                     "status_text": self.status_text,
                     "listening": self.listening,
+                    "reconnecting": self.reconnecting,
                     "command_count": self.command_count,
                     "commands": self.commands,
                     "history": tuple(self.history),
diff --git a/listener.py b/listener.py
index 385b67c..a6d99cb 100644
--- a/listener.py
+++ b/listener.py
@@ -276,7 +276,10 @@ class Listener:
       {"type": "level", "rms": float}   (the input level of the 0.1 s block
        just read, 0..1, at most 10 times per second; the meter only, it changes
        no decision and every other consumer ignores it)
-      {"type": "error", "message": str}
+      {"type": "error", "message": str[, "recoverable": True]}
+       ("recoverable" marks a microphone/stream failure the controller may
+       retry; a missing model, no enabled command and no known phrase stay
+       plain)
       {"type": "stopped"}                (always the last event of a run)
 
     commands: the voice commands (settings.Command is this class). None means
@@ -318,11 +321,15 @@ class Listener:
         self.mic_device = mic_device
         self.model_path = resolve_model_path(model_path)
         self._silence_threshold = silence_threshold
+        # The real stream's finished_callback event (set by _open_source); None
+        # for an injected iterable source or a test that overrides _open_source.
+        self._stream_finished = None
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
         audio = queue.Queue()
         source_done = threading.Event()
+        self._stream_finished = None
         try:
             model = self.model if self.model is not None else Model(self.model_path)
             if not any(command.enabled for command in self.commands):
@@ -349,7 +356,7 @@ class Listener:
             # One cooldown per command: an alias and the primary phrase share it.
             last_fire = {command.phrase: 0.0 for command, _ in active}
 
-            with self._open_source(audio, source_done):
+            with self._open_source(audio, source_done) as source:
                 self.events.put({"type": "listening",
                                  "commands": [{"phrase": command.phrase,
                                                "hotkey": command.hotkey}
@@ -366,6 +373,13 @@ class Listener:
                     try:
                         chunk = audio.get(timeout=READ_TIMEOUT)
                     except queue.Empty:
+                        # A real stream PortAudio has shut down (an unplugged
+                        # or out-of-range microphone) never delivers again:
+                        # raise the ONE error this run reports, recoverable
+                        # while the user did not ask to stop (v3-23).
+                        if not self.stop_event.is_set() and self._stream_dead(source):
+                            raise sd.PortAudioError(
+                                "audio input stream stopped unexpectedly")
                         continue
                     if chunk is END_OF_AUDIO:
                         # A short tail (< 0.5 s) is passed to the recognizer
@@ -411,11 +425,36 @@ class Listener:
                         piece = chunk_tail[:RECOGNIZER_BYTES]
                         chunk_tail = chunk_tail[RECOGNIZER_BYTES:]
                         self._accept(rec, piece, by_phrase, last_fire, refire)
+        except sd.PortAudioError as exc:
+            # The microphone failed (open or mid-run). It is RECOVERABLE only
+            # when the user did not ask to stop: the controller may retry it.
+            # A missing model / no command / no known phrase never reaches here.
+            event = {"type": "error", "message": str(exc)}
+            if not self.stop_event.is_set():
+                event["recoverable"] = True
+            self.events.put(event)
         except Exception as exc:                      # noqa: BLE001 - reported as an event
             self.events.put({"type": "error", "message": str(exc)})
         finally:
             self.events.put({"type": "stopped"})
 
+    def _stream_dead(self, source):
+        """Has the real input stream ended while we did not ask it to?
+
+        sounddevice's RawInputStream sets `.active` False once the stream
+        stops on its own (sounddevice.py:1022-1035) and calls
+        `finished_callback` when PortAudio finishes it (:936-948); a device
+        removal is exactly one of those. `_IterableSource` (and a test
+        subclass) has neither attribute, so it is never reported as dead.
+        """
+        finished = getattr(self, "_stream_finished", None)
+        if finished is not None and finished.is_set():
+            return True
+        try:
+            return getattr(source, "active", None) is False
+        except Exception:                      # noqa: BLE001 - a closed stream
+            return True
+
     def _accept(self, rec, chunk, by_phrase, last_fire, refire):
         """Feed ONE recognizer chunk and run today's fire path on its result."""
         if not rec.AcceptWaveform(chunk):
@@ -536,8 +575,14 @@ class Listener:
             device, warning = resolve_input_device(self.mic_device)
             if warning is not None:
                 self.events.put({"type": "warning", "message": warning})
+            # finished_callback (sounddevice.py:936-948, installed 0.5.6) fires
+            # when PortAudio ends the stream itself (e.g. the mic was removed),
+            # so run() can tell a device loss from the user's own stop.
+            finished = threading.Event()
+            self._stream_finished = finished
             return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCK_FRAMES,
                                      dtype="int16", channels=1, device=device,
+                                     finished_callback=finished.set,
                                      callback=lambda indata, frames, time_info, status:
                                      audio.put(bytes(indata)))
         return _IterableSource(self.audio_source, audio, source_done)
diff --git a/tests/test_mic_auto_reconnect.py b/tests/test_mic_auto_reconnect.py
new file mode 100644
index 0000000..ae10f65
--- /dev/null
+++ b/tests/test_mic_auto_reconnect.py
@@ -0,0 +1,321 @@
+"""Microphone auto-reconnect (v3-23, user I56).
+
+A USB/wireless headset that is unplugged, switched off or out of range stops the
+stream with a PortAudio failure. The listener classifies that as RECOVERABLE, and
+the controller polls `reinitialize_audio` / `input_device_names` (both INJECTED
+here: the real functions are never reached) until the configured microphone is
+back, then resumes listening by itself.
+
+No test opens a microphone: every Listener subclass below overrides
+`_open_source` with a plain fake stream, and the controller seams replace
+`reinitialize_audio` and `input_device_names`. Barriers are `threading.Event`s,
+never fixed sleeps (tests/app_helpers.py:live listener/thread helpers). The
+pre-fix tree has no `reconnecting` key at all, so the regression's first
+assertion is a plain boolean (L18/RL10).
+"""
+
+import threading
+
+import pytest
+
+import app_helpers
+from listener import Listener
+
+WAITING = "Waiting for microphone\u2026"
+RECONNECT_THREAD = "vcv-reconnect"
+
+
+class FakeStream:
+    """A minimal input stream: `active` is the ONE death signal run() reads.
+
+    Mirrors the installed sounddevice RawInputStream API
+    (%APPDATA%\\Python\\Python312\\site-packages\\sounddevice.py:1022-1035):
+    `active` is False once the stream stops on its own (a removed device).
+    `__enter__`/`__exit__` keep the `with self._open_source(...)` contract.
+    """
+
+    def __init__(self):
+        self.active = True
+
+    def __enter__(self):
+        return self
+
+    def __exit__(self, exc_type, exc, tb):
+        self.active = False
+        return False
+
+    def kill(self):
+        """Simulate the device disappearing (PortAudio ends the stream)."""
+        self.active = False
+
+
+class DropListener(Listener):
+    """A real Listener whose microphone is `FakeStream` instead of PortAudio."""
+
+    def __init__(self, stream, **kwargs):
+        super().__init__(**kwargs)
+        self._fake_stream = stream
+
+    def _open_source(self, audio, source_done):
+        return self._fake_stream
+
+
+class PermanentListener:
+    """A run that fails for a reason a retry cannot fix (missing model etc.)."""
+
+    def __init__(self, events, stop_event):
+        self.events = events
+        self.stop_event = stop_event
+
+    def run(self):
+        self.events.put({"type": "error",
+                         "message": "no enabled command: enable at least one"})
+        self.events.put({"type": "stopped"})
+
+
+class MicSeams:
+    """The injected microphone seams of the reconnect loop, recording calls."""
+
+    def __init__(self):
+        self.present = threading.Event()
+        self.reinitialize_calls = 0
+        self.listener_alive_at_reinit = []
+
+    def reinitialize(self):
+        self.reinitialize_calls += 1
+        # The previous run's `vcv-listener` thread must be gone: PortAudio may
+        # never be re-initialized under an open stream.
+        self.listener_alive_at_reinit.append(bool(app_helpers.listener_threads()))
+
+    def list_devices(self):
+        return ["Headset Mic (USB)"] if self.present.is_set() else []
+
+
+def drop_factory(model, sender, streams, used):
+    """A listener_factory handing out FakeStream backing, recording each one."""
+    def factory(config, events, stop_event):
+        stream = streams.pop(0)
+        used.append(stream)
+        return DropListener(stream, events=events, stop_event=stop_event,
+                            send_key=sender, model=model,
+                            commands=config.commands)
+    return factory
+
+
+def make_reconnect_controller(settings_path, model, factory, **seams):
+    """A real AppController with the v3-23 seams, or the pre-fix constructor.
+
+    The `try/except TypeError` keeps the fail-before run an ASSERTION: the old
+    constructor rejects the new keywords instead of the test failing to build
+    its subject (L18).
+    """
+    controller_module = app_helpers.tray_module("controller")
+    try:
+        controller = controller_module.AppController(
+            settings_path=settings_path, listener_factory=factory, **seams)
+    except TypeError:
+        controller = controller_module.AppController(
+            settings_path=settings_path, listener_factory=factory)
+    if hasattr(controller, "use_model"):
+        controller.use_model(model)          # never load a second Vosk model
+    return controller
+
+
+def reconnect_threads():
+    return [thread for thread in threading.enumerate()
+            if thread.name == RECONNECT_THREAD and thread.is_alive()]
+
+
+def drained(window, predicate, timeout=10.0):
+    """Drain on the main thread until `predicate()` holds."""
+    def check():
+        window.drain()
+        return predicate()
+
+    return app_helpers.wait_until(check, timeout=timeout, step=0.02)
+
+
+def snapshot_flag(controller):
+    """`snapshot()["reconnecting"]`, False when the key does not exist yet."""
+    return controller.snapshot().get("reconnecting") is True
+
+
+@pytest.fixture
+def reconnect(tmp_path, model):
+    """A controller whose streams and microphone seams the test drives."""
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    seams = MicSeams()
+    streams = [FakeStream(), FakeStream(), FakeStream()]
+    used = []
+    started = []
+
+    sender = app_helpers.Sender()
+    base = drop_factory(model, sender, streams, used)
+
+    def factory(config, events, stop_event):
+        started.append(config)
+        return base(config, events, stop_event)
+
+    controller = make_reconnect_controller(
+        path, model, factory, reinitialize_audio=seams.reinitialize,
+        list_input_devices=seams.list_devices, reconnect_interval=0.02)
+    try:
+        yield controller, seams, used, started, path
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels(reconnect):
+    """REGRESSION: V323_REG -- a gone mic reconnects by itself; Pause cancels it.
+
+    Pre-fix nothing polls: `snapshot()["reconnecting"]` does not exist and the
+    controller stays in STATE_ERROR forever after the stream dies, so the first
+    wait fails as an assertion -- never a load error.
+    """
+    controller, seams, used, started, _ = reconnect
+
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+
+    # (a) the microphone disappears while listening.
+    used[0].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+        "a recoverable PortAudio failure never entered the reconnecting state"
+    assert app_helpers.wait_until(lambda: seams.reinitialize_calls >= 1), \
+        "the poll never re-read PortAudio"
+    assert seams.listener_alive_at_reinit and not any(seams.listener_alive_at_reinit), \
+        "reinitialize_audio ran while the previous listener was still alive"
+
+    # The device is still missing: no restart yet (one poll at a time).
+    assert controller.listening is False
+    assert len(app_helpers.listener_threads()) == 0
+
+    # The microphone comes back: the controller resumes listening with no click.
+    seams.present.set()
+    assert app_helpers.wait_until(lambda: controller.listening is True), \
+        "the listener did not restart after the microphone returned"
+    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+    assert len(app_helpers.listener_threads()) == 1
+    assert len(started) == 2, "the reconnect start count is not exactly one"
+
+    # A SECOND disconnect, then the user pauses: reconnect is cancelled for good.
+    used[1].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
+    assert controller.stop_listener() is True
+    assert snapshot_flag(controller) is False
+    assert reconnect_threads() == []
+    assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
+    assert len(started) == 2, "a pause must never be turned into a new start"
+    assert len(app_helpers.listener_threads()) == 0
+
+
+def test_a_permanent_error_never_starts_the_reconnect_loop(tmp_path, model):
+    """(b) missing model / no enabled command is not a recoverable mic failure."""
+    controller_module = app_helpers.tray_module("controller")
+    seams = MicSeams()
+
+    def factory(config, events, stop_event):
+        return PermanentListener(events, stop_event)
+
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    controller = make_reconnect_controller(
+        path, model, factory,
+        reinitialize_audio=seams.reinitialize,
+        list_input_devices=seams.list_devices, reconnect_interval=0.02)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert app_helpers.wait_until(
+            lambda: app_helpers.listener_threads() == [])
+        assert snapshot_flag(controller) is False
+        assert reconnect_threads() == []
+        assert seams.reinitialize_calls == 0, \
+            "a permanent error must not poll the microphone"
+        assert controller_module.STATE_ERROR == controller.state
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_toggle_while_reconnecting_cancels_and_never_restarts(reconnect):
+    """(c) the global pause hotkey / Listening switch cancels the pending poll."""
+    controller, seams, used, started, _ = reconnect
+
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    used[0].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
+
+    assert controller.toggle() is False
+    assert snapshot_flag(controller) is False
+    assert reconnect_threads() == []
+    assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
+
+    # The device returns AFTER the pause: nothing may start again.
+    seams.present.set()
+    assert reconnect_threads() == []
+    assert controller.listening is False
+    assert app_helpers.listener_threads() == []
+    assert len(started) == 1
+
+
+def test_exit_cancels_and_joins_the_reconnect_thread(reconnect):
+    """(d) exit() leaves no `vcv-reconnect` (or listener) thread behind."""
+    controller, seams, used, started, _ = reconnect
+
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    used[0].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
+
+    controller.exit()
+
+    assert snapshot_flag(controller) is False
+    assert reconnect_threads() == [], "exit leaked a vcv-reconnect thread"
+    assert app_helpers.listener_threads() == []
+    assert len(started) == 1
+
+
+@pytest.fixture(scope="module")
+def reconnect_ui(shared_root, model, tmp_path_factory):
+    """ONE real StatusWindow + one tray icon on the shared root (L68)."""
+    folder = tmp_path_factory.mktemp("v323-ui")
+    path = app_helpers.write_settings(folder / "settings.json")
+    seams = MicSeams()
+    streams = [FakeStream()]
+    used = []
+    sender = app_helpers.Sender()
+    controller = make_reconnect_controller(
+        path, model, drop_factory(model, sender, streams, used),
+        reinitialize_audio=seams.reinitialize,
+        list_input_devices=seams.list_devices, reconnect_interval=0.02)
+    window = app_helpers.make_window(controller, root=shared_root)
+    tray = app_helpers.make_tray(controller)
+    try:
+        yield controller, window, tray, seams, used
+    finally:
+        tray.stop()
+        app_helpers.close_controller(controller)
+        app_helpers.discard_window(window, shared_root)
+
+
+def test_the_ui_and_the_tray_say_they_wait_for_the_microphone(reconnect_ui):
+    """(e) banner, header subtitle and tray tooltip show the waiting line."""
+    controller, window, tray, seams, used = reconnect_ui
+
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    used[0].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller))
+
+    assert drained(window, lambda: any(WAITING in text
+                                       for text in window.banner_texts))
+    error = [banner for banner in window.banners if banner["kind"] == "bad"]
+    assert error and error[0]["retry"] is not None, "Try again must stay usable"
+    assert drained(window, lambda: window.header_subtitle.cget("text") == WAITING)
+
+    tray.refresh()
+    assert WAITING in tray.icon.title, tray.icon.title
+
+    # Leave the module fixtures paused, not reconnecting.
+    assert controller.stop_listener() is True
+    assert snapshot_flag(controller) is False
diff --git a/tests/test_smooth_meter.py b/tests/test_smooth_meter.py
index 9420a42..91bf64e 100644
--- a/tests/test_smooth_meter.py
+++ b/tests/test_smooth_meter.py
@@ -215,7 +215,8 @@ def test_the_short_final_block_reaches_the_recognizer(model, monkeypatch):
 
 # ---- the stream's block size (the only fake: an allow-list recorder) --------
 
-STREAM_API = ("samplerate", "blocksize", "dtype", "channels", "device", "callback")
+STREAM_API = ("samplerate", "blocksize", "dtype", "channels", "device",
+              "callback", "finished_callback")
 
 
 class RecordingStream:
@@ -247,6 +248,8 @@ def test_the_mic_stream_opens_with_a_1600_frame_block(monkeypatch):
     assert kwargs["dtype"] == "int16"
     assert kwargs["channels"] == 1
     assert kwargs["device"] is None
+    # v3-23: PortAudio reports a device loss through this callback.
+    assert callable(kwargs["finished_callback"])
     # The callback stays tiny: it only queues the block's bytes.
     kwargs["callback"](bytes(BLOCK_BYTES), BLOCK_FRAMES, None, None)
     assert audio.get_nowait() == bytes(BLOCK_BYTES)
diff --git a/window.py b/window.py
index 2a833cb..7a77d67 100644
--- a/window.py
+++ b/window.py
@@ -397,6 +397,8 @@ PAUSE_NOT_ACTIVE = "the pause hotkey could not be registered"
 # ---- the Activity tab (v2-02, design #p-activity) --------------------------
 LISTENING_STOPPED = "Listening stopped."
 TRY_AGAIN = "Try again"
+# v3-23: the controller is polling for a disconnected microphone itself.
+RECONNECT_WAITING = "Waiting for microphone\u2026"
 LAST_EMPTY = "Say one of your commands. It shows here."
 RECENT_EMPTY = "No activity yet"
 LEVEL_OFF = "off"            # the meter's dB cell while not listening
@@ -3699,6 +3701,9 @@ class StatusWindow:
     def _header_subtitle(self, snapshot):
         """"2 commands \u00b7 <mic>" / the paused hint / the error text."""
         state = snapshot["state"]
+        if snapshot.get("reconnecting"):
+            # v3-23: the controller is polling for the microphone itself.
+            return RECONNECT_WAITING
         if state == STATE_ERROR:
             return snapshot["message"] or snapshot["status_text"]
         if state != STATE_LISTENING:
@@ -4019,7 +4024,12 @@ class StatusWindow:
         """What the Activity tab must warn about, from the controller's state."""
         specs = []
         if snapshot["state"] == STATE_ERROR:
-            message = snapshot["message"] or snapshot["status_text"]
+            # While the automatic retry poll runs, the banner says so instead
+            # of implying the user must act; "Try again" stays (v3-23).
+            if snapshot.get("reconnecting"):
+                message = RECONNECT_WAITING
+            else:
+                message = snapshot["message"] or snapshot["status_text"]
             specs.append({"kind": "bad",
                           "text": f"{LISTENING_STOPPED} {message}",
                           "retry": True, "dismiss": False})
```

## Gate 1 decision (Architect)

APPROVE — solid root-cause analysis and race reproduction; build with the concurrency and toggle notes below.

Notes for the builder:
1. **Pause during reconnect (answer to question)**: Keep `STATE_ERROR` with the original PortAudio `message` and clear `reconnecting = False` (preserves `controller.py:400` and `test_controller.py:229-255`, and keeps the error banner with "Try again"). Because `self._listener` is already `None` while reconnecting, `stop_listener()` must call `self._notify()` (outside locks) whenever it cancelled an active reconnect (`was_reconnecting=True`), so the banner, header subtitle, and tray tooltip leave `"Waiting for microphone\u2026"` immediately.
2. **`toggle()` while reconnecting**: Check `if listening or reconnecting:` under `_run_lock` in `toggle()` (`controller.py:419-427`) and route to `self.stop_listener()`. While reconnecting, `self.listening` is `False`; without this, the global pause hotkey or tray "Listening" click would call `start_listener()` instead of cancelling reconnect (AC 2 / AC 4c).
3. **Mutual exclusion with `reinitialize_audio()` & race-free cancellation**:
   - In `vcv-reconnect`: after `cancel.wait(reconnect_interval)` returns `False`, join the captured `prior_thread` outside all locks (and never call `reinitialize_audio()` if `prior_thread.is_alive()`). Then acquire `self._toggle_lock` around `reinitialize_audio()`, `list_input_devices()`, and `_start_locked()` (same pattern as `refresh_input_devices()`), re-checking `cancel.is_set() or self._closed` and confirming no listener is running/alive before `reinitialize_audio()` AND re-checking `cancel.is_set() or self._closed` again before `_start_locked()`. Release `_toggle_lock` before `_apply_hotkey()`. This prevents `reinitialize_audio()` from ever overlapping a stream opened by a concurrent `start_listener()` ("Try again") or `apply_settings()`.
   - Track `_allow_reconnect` under `_run_lock` (`True` on `_start_locked()`, `False` on `_stop_locked()` / cancel / disarm) and check `self._allow_reconnect and not self._closed` under `_run_lock` in both `_handle`'s `"error"` branch and `_note_end`, so a stale queued `recoverable: True` error arriving after `stop_listener()` or `exit()` can never arm a reconnect.
   - In `stop_listener`, `start_listener`, `apply_settings`, `refresh_input_devices`, and `exit`: set `cancel.set()`, `reconnecting = False`, `_allow_reconnect = False`, `_recoverable_error = False` and capture/clear `_reconnect_thread` under `_run_lock` first; perform the `_toggle_lock` work; join the captured `vcv-reconnect` thread only after releasing `_toggle_lock` (and never join self). In `exit()`, set `self._closed = True` under `_run_lock` before disarming so no new `vcv-reconnect` can spawn after disarm.
   - Inside `_start_locked()` (under `_run_lock`, before `thread.start()`), clear `_reconnect_thread = None`, `_reconnect_cancel = None`, `reconnecting = False`, `_recoverable_error = False`, and set `_allow_reconnect = True` so a newly started listener that immediately fails cannot collide with the unwinding `vcv-reconnect` handle.
4. **Seam resolution (L67)**: Store `self._reinitialize_audio = reinitialize_audio` and `self._list_input_devices = list_input_devices` without shadowing module globals inside `__init__`, resolving to the module globals at call time when `None` (and use the same helpers in `refresh_input_devices()`) so both injected seams and existing monkeypatches work.
5. **`listener.py` unexpected stream stop**: On `queue.Empty` ticks, check stream `finished` / `active is False` (using safe `getattr` checks so `_IterableSource` and test subclasses overriding `_open_source` are untouched) while `not self.stop_event.is_set()`, and raise `sd.PortAudioError("audio input stream stopped unexpectedly")` so `except sd.PortAudioError` emits at most ONE error event per run (even if `__exit__` raises on an unplugged mic), with `"recoverable": True` set only when `not self.stop_event.is_set()`.
6. **Tests**: Cover both `sd.PortAudioError` on open and unexpected stream stop (`finished_callback` / `active=False` via an allow-list fake `RawInputStream`, keeping `conftest.py`'s `no_real_io` clean), plus both `stop_listener()` and `toggle()` cancellation, using `threading.Event` barriers, `close_controller()`, and one module-scoped `StatusWindow` on `shared_root` (L68). Cite installed `sounddevice.py` paths/lines for `finished_callback` and `active`.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)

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