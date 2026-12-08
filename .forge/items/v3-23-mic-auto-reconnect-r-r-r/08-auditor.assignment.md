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
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: When a USB or wireless headset microphone disconnects (unplugged, turned off, or out of range) while Voice Commands is listening, the listener stops in an error state and never recovers automatically when the microphone comes back online — the user must manually click "Try again" or toggle Listening off and on.
REPRO: Start `AppController` listening with a configured microphone (or default input). Simulate a recoverable microphone/PortAudio disconnect (`sd.PortAudioError` on stream open/read, or stream unexpectedly stopping while `stop_event` is not set). Observe that `controller.snapshot()` stays in `STATE_ERROR` forever even after `reinitialize_audio()` sees the microphone return.
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new), tests/test_smooth_meter.py (allow-list kwarg only). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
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
     - Calling `apply_settings(...)` (including save-`OSError` failure path, both while `was_reconnecting=True` AND while a recoverable run is winding down with `was_recoverable=True`) or `refresh_input_devices()` (including raising seam path) while user did NOT pause MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers and `wait_until(...)` (never bare `assert len(app_helpers.listener_threads()) == 1` immediately after `controller.listening is True`, because `_start_locked()` sets `self.listening = True` just before `thread.start()`!) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error on the REAL `Listener` (no enabled commands, and bad `model_path`) emits `{"type": "error", ...}` WITHOUT `"recoverable"` (assert `"recoverable" not in event`), and permanent error does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only, full, save-`OSError` while reconnecting, AND save-`OSError` while a recoverable run is winding down) and `refresh_input_devices()` (success and raising seam) keep auto-reconnect armed; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes `V323_REG` tests covering recoverable disconnect → auto-restart → Pause cancellation, `apply_settings`/`refresh_input_devices` (incl. failures) while reconnecting, and the live-thread-exit invariant.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN (user-approved Option A): re-run of `v3-23-mic-auto-reconnect-r-r`, reusing record branch `escalated/v3-23-mic-auto-reconnect-r-r` (`6f86e14d`, where all 110 radius tests and 10/10 consecutive `V323_REG` runs already pass).
Apply ONLY the two remaining items from `.forge/items/v3-23-mic-auto-reconnect-r-r/14-auditor.result.md`:
1. `controller.py:857`: restore flags when `was_reconnecting or was_recoverable` (not only `was_reconnecting`) on the `apply_settings` save-`OSError` path, plus 1 deterministic barrier test covering wind-down + save-`OSError`.
2. Add a real-`Listener` test asserting `"recoverable" not in event` for permanent errors (no enabled commands, and bad `model_path`) so mutating `listener.py` to mark them recoverable fails the test.
Base branch: dev. The auditor judges it fresh.

## Builder diff (00d4bd85da955b6b70586a3a7314dbb22dd08300..337d1215eb26b08ee238831a9535c75b275aa0c1)

```
diff --git a/controller.py b/controller.py
index ebece87..2e13d42 100644
--- a/controller.py
+++ b/controller.py
@@ -335,10 +335,15 @@ class AppController:
         if not started and was_recoverable:
             with self._run_lock:
                 if not self._closed and not self.reconnecting:
-                    # Hand the error the winding-down run already reported back
-                    # to it: its own _note_end arms the poll once it is gone.
+                    # Restore the error the winding-down run already reported.
+                    # Arming here is required: the run's end (_note_end) may
+                    # already have run in the refusal gap, seen the cleared
+                    # flags and NOT armed -- then no later event would ever
+                    # arm it (v3-23 audit major). The poll waits for/as `prior`
+                    # the still-live run, so it never re-inits under a stream.
                     self._allow_reconnect = True
                     self._recoverable_error = True
+                    self._arm_reconnect_locked(self._listener_thread)
         # Outside _toggle_lock: applying the pause hotkey may join the
         # `vcv-hotkey` thread, and that thread reaches this very method
         # through toggle() (gate 1 note 2). Before _notify(), so a refused
@@ -991,6 +996,7 @@ class AppController:
             # Refreshing the picker while the poll waits for the microphone must
             # not leave the controller disarmed (the user did not pause).
             was_reconnecting = self.reconnecting
+            was_recoverable = self._recoverable_error
             pending = self._cancel_reconnect_locked()
         rearm = False
         try:
@@ -1004,6 +1010,18 @@ class AppController:
                     stale = (not listening and self._listener_thread is not None
                              and self._listener_thread.is_alive())
                 if (listening or stale) and not self._stop_locked():
+                    # The stop was refused (the run outlived its budget): the
+                    # entry cancel above cleared the policy flags while the user
+                    # only waited for the microphone. Restore them and let the
+                    # finally arm the poll; the poll's own busy check waits for
+                    # the still-live thread, so it never re-inits under it
+                    # (v3-23 audit minor).
+                    if was_reconnecting or was_recoverable:
+                        with self._run_lock:
+                            if not self._closed and not self.listening:
+                                self._allow_reconnect = True
+                                self._recoverable_error = True
+                                rearm = True
                     return None, RESTART_MESSAGE
                 try:
                     self._reinitialize_audio_seam()
@@ -1013,7 +1031,7 @@ class AppController:
                     # disarmed while the user is only waiting for the mic
                     # (v3-23 audit major): restore the policy flags, then let
                     # the caller see the failure as before.
-                    if was_reconnecting:
+                    if was_reconnecting or was_recoverable:
                         with self._run_lock:
                             if not self._closed and not self.listening:
                                 self._allow_reconnect = True
@@ -1022,7 +1040,8 @@ class AppController:
                     raise
                 failed = listening and not self._start_locked()
                 with self._run_lock:
-                    if was_reconnecting and not self._closed and not self.listening:
+                    if ((was_reconnecting or was_recoverable)
+                            and not self._closed and not self.listening):
                         self._allow_reconnect = True
                         self._recoverable_error = True
                         rearm = True
diff --git a/tests/test_mic_auto_reconnect.py b/tests/test_mic_auto_reconnect.py
index 4693734..2b378ee 100644
--- a/tests/test_mic_auto_reconnect.py
+++ b/tests/test_mic_auto_reconnect.py
@@ -155,6 +155,9 @@ class WindDownListener:
     def __init__(self, events, release):
         self.events = events
         self.release = release
+        # A stop budget that expires calls `listener.stop_event.set()`; the real
+        # drop listener has one (never used here: the run ends via `release`).
+        self.stop_event = threading.Event()
 
     def run(self):
         self.events.put({"type": "error",
@@ -787,6 +790,108 @@ def test_V323_REG_try_again_during_the_wind_down_window_keeps_the_poll_armed(
         app_helpers.close_controller(controller)
 
 
+def test_V323_REG_try_again_when_the_refused_run_ends_keeps_the_poll_armed(
+        tmp_path, model):
+    """REGRESSION: V323_REG -- "Try again" with the run ending in the refusal gap.
+
+    The existing wind-down test releases the run only after start_listener has
+    returned. Here the run exits INSIDE the refusal, after `_start_locked` has
+    decided and while start_listener still has to restore the policy flags: its
+    `_note_end` runs first, sees the cleared flags and does not arm, and the
+    later restore armed nothing. state=error stayed with reconnecting=False and
+    no poll forever (v3-23 audit major). The user asked to listen, so the poll
+    must be armed by the restore itself.
+    """
+    controller, seams, release, calls, handled = make_wind_down_controller(
+        tmp_path, model)
+    real_start_locked = controller._start_locked
+    try:
+        assert controller.start_listener() is True
+        assert handled.wait(timeout=10.0), \
+            "the recoverable error event was never dispatched"
+        assert app_helpers.listener_threads() != [], \
+            "the run ended before the refusal gap could be entered"
+        assert snapshot_flag(controller) is False
+
+        def start_locked_ending_the_run(config=None):
+            started = real_start_locked(config)
+            if not started:
+                # End the winding-down run BEFORE start_listener restores the
+                # flags: `_note_end` must run on the disarmed controller.
+                release.set()
+                assert app_helpers.wait_until(
+                    lambda: app_helpers.listener_threads() == []), \
+                    "the refused run never exited inside the start attempt"
+            return started
+
+        controller._start_locked = start_locked_ending_the_run
+        assert controller.start_listener() is False, \
+            "a run still winding down must refuse a second listener"
+
+        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+            "a run ending in the refusal gap disarmed auto-reconnect for good"
+        seams.present.set()
+        assert app_helpers.wait_until(lambda: controller.listening is True), \
+            "the listener did not restart after the microphone returned"
+        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+        assert app_helpers.wait_until(lambda: reconnect_threads() == [])
+        assert len(calls) == 2
+    finally:
+        controller._start_locked = real_start_locked
+        release.set()
+        app_helpers.close_controller(controller)
+
+
+def test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed(
+        tmp_path, model):
+    """REGRESSION: V323_REG -- a refused stop inside refresh_input_devices.
+
+    refresh_input_devices cancels the poll on entry, then returns early when
+    `_stop_locked` cannot stop a still-winding-down recoverable run. That early
+    return restored the policy flags only for `was_reconnecting`; with the
+    recoverable error recorded but `reconnecting=False` the flags stayed
+    cleared and the run's end (`_note_end`) therefore never armed the poll
+    (v3-23 audit minor). The user never paused.
+    """
+    controller, seams, release, calls, handled = make_wind_down_controller(
+        tmp_path, model)
+    real_stop_locked = controller._stop_locked
+    try:
+        assert controller.start_listener() is True
+        assert handled.wait(timeout=10.0), \
+            "the recoverable error event was never dispatched"
+        assert app_helpers.listener_threads() != [], \
+            "the run ended before the refresh window could be entered"
+        assert snapshot_flag(controller) is False
+
+        # The stop budget is refused, exactly as a run that ignores its stop
+        # event for longer than JOIN_TIMEOUT: the real _stop_locked clears
+        # `listening` before the join and keeps the run registered when the
+        # budget is exceeded, so the early return is taken.
+        def refusing_stop_locked():
+            with controller._run_lock:
+                controller.listening = False
+            return False
+
+        controller._stop_locked = refusing_stop_locked
+        names, message = controller.refresh_input_devices()
+        assert message == "could not restart, try again"
+
+        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+            "a refused refresh stop disarmed auto-reconnect for good"
+        release.set()
+        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
+        seams.present.set()
+        assert app_helpers.wait_until(lambda: controller.listening is True), \
+            "the listener did not restart after the microphone returned"
+        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+        assert len(calls) == 2
+    finally:
+        controller._stop_locked = real_stop_locked
+        release.set()
+        app_helpers.close_controller(controller)
+
+
 def test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed(
         tmp_path, model, monkeypatch):
     """REGRESSION: V323_REG -- the run ends INSIDE the settings save.
```

## Gate 1 decision (Architect)

APPROVE — minimal targeted fix on top of record branch `6f86e14d`

- **Answer to Question for Architect**: Yes — bring in the 5 scoped files from record branch `escalated/v3-23-mic-auto-reconnect-r-r` (`6f86e14d`) onto the working tree (`listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py`), do not re-implement from scratch on `dev`, and do not pull any `.forge/**` or `CLAUDE.md` changes. Apply only the two planned patches on top of `6f86e14d`.
- **Implementation notes for the builder**:
  - `controller.py:857`: widen `if was_reconnecting:` to `if was_reconnecting or was_recoverable:` on the `apply_settings` save-`OSError` early return, matching the successful-save path at `controller.py:932`.
  - In `test_V323_REG_real_listener_permanent_errors_are_not_recoverable`: assert explicitly that at least one `{"type": "error", ...}` event is emitted for each permanent-error case (no enabled commands, bad `model_path`, and optionally an unknown-word phrase so all three AC1 permanent paths are pinned) with `"recoverable" not in event` (not just a loop that could pass vacuously on zero error events), followed by `{"type": "stopped"}`.
  - In `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed`: keep it barrier-only (`wait_until`, no fixed sleeps) with `close_controller` in `finally`, and confirm the new test fails on unmodified `6f86e14d` before applying the 1-line fix.
  - Run the `V323_REG` regression command and the full 110+ test radius (`test_mic_auto_reconnect`, `test_smooth_meter`, `test_controller`, `test_tray`, `test_window`, `test_mic_picker`). Never edit `CLAUDE.md` or `.forge/**`.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `07-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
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