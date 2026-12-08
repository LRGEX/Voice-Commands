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
     - Calling `apply_settings(...)` (including save-`OSError` failure path) or `refresh_input_devices()` (including raising seam path) while ALREADY reconnecting (`was_reconnecting=True`, user did NOT pause) MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers and `wait_until(...)` (never bare `assert len(app_helpers.listener_threads()) == 1` immediately after `controller.listening is True`, because `_start_locked()` sets `self.listening = True` just before `thread.start()`!) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only, full, and save-`OSError`) and `refresh_input_devices()` (success and raising seam) while reconnecting keep auto-reconnect armed; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes `V323_REG` tests covering recoverable disconnect → auto-restart → Pause cancellation, `apply_settings`/`refresh_input_devices` (incl. failures) while reconnecting, and the live-thread-exit invariant.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN: re-run of `v3-23-mic-auto-reconnect-r`, which escalated at `08-failbefore` ONLY because `tests/test_mic_auto_reconnect.py:240` asserted `len(app_helpers.listener_threads()) == 1` without `wait_until` right after `controller.listening is True` (before `thread.start()` ran in `controller._start_locked()`).
Record branch: `escalated/v3-23-mic-auto-reconnect-r` at `644a968f` (all 542 tests passed there and all 3 auditor majors from `06-auditor` were already fixed).
The builder should reuse `escalated/v3-23-mic-auto-reconnect-r` (`644a968f`) and fix the bare `assert len(app_helpers.listener_threads()) == 1` race (and any similar bare thread-count checks right after `controller.listening is True`) with `app_helpers.wait_until(...)`, verify 10 consecutive `-k V323_REG` runs pass cleanly; the auditors judge it fresh.

## Builder diff (938ce6aadf66210c38ef08469fb76f806accf635..b9892423b07fa02b1c4c3fe75a1bbf68ced5e510)

```
diff --git a/controller.py b/controller.py
index 3041827..c1c43b1 100644
--- a/controller.py
+++ b/controller.py
@@ -323,10 +323,22 @@ class AppController:
         """
         with self._run_lock:
             # "Try again" cancels a pending poll: a manual start always wins.
+            # A run that is still winding down cannot be replaced yet (the
+            # start is refused below): keep the recoverable error it already
+            # reported so the poll is re-armed instead of staying disarmed
+            # forever (v3-23 audit minor, the same window as the apply fix).
+            was_recoverable = self._recoverable_error
             pending = self._cancel_reconnect_locked()
         with self._toggle_lock:
             started = self._start_locked()
         self._join_reconnect(pending)
+        if not started and was_recoverable:
+            with self._run_lock:
+                if not self._closed and not self.reconnecting:
+                    # Hand the error the winding-down run already reported back
+                    # to it: its own _note_end arms the poll once it is gone.
+                    self._allow_reconnect = True
+                    self._recoverable_error = True
         # Outside _toggle_lock: applying the pause hotkey may join the
         # `vcv-hotkey` thread, and that thread reaches this very method
         # through toggle() (gate 1 note 2). Before _notify(), so a refused
@@ -823,6 +835,11 @@ class AppController:
             # A poll already waiting for the microphone was cancelled above too;
             # the user did NOT pause, so the apply must re-arm it (v3-23 audit).
             was_reconnecting = self.reconnecting
+            # A recoverable error already recorded by a run whose thread is
+            # still winding down (its _note_end is ahead): the cancel clears
+            # the flag, so remember it to hand it back to that same run.
+            was_recoverable = self._recoverable_error
+            current = self._listener
             pending = self._cancel_reconnect_locked()
         rearm = False
         try:
@@ -887,8 +904,18 @@ class AppController:
                         # still cancelled the poll above; the run that survives
                         # it must keep its auto-reconnect armed, or a later
                         # disconnect would never recover (v3-23 audit major).
+                        # A recoverable error ALREADY recorded by this still
+                        # running run is kept on purpose: its thread has not
+                        # reached _note_end yet, and clearing the flag here
+                        # would disarm the poll it arms on the way out
+                        # (v3-23 audit major, the wind-down window).
                         self._allow_reconnect = True
-                        self._recoverable_error = False
+                        if was_recoverable and self._listener is current:
+                            # The SAME run, still on its way out, reported the
+                            # recoverable error: give the flag back so its own
+                            # _note_end arms the poll (a restarted run cleared
+                            # it in _start_locked and must not inherit it).
+                            self._recoverable_error = True
                     elif ((was_listening or was_reconnecting)
                           and not self._closed):
                         # The run died DURING this apply, or the user was already
diff --git a/tests/test_mic_auto_reconnect.py b/tests/test_mic_auto_reconnect.py
index a446f55..97de3c8 100644
--- a/tests/test_mic_auto_reconnect.py
+++ b/tests/test_mic_auto_reconnect.py
@@ -144,6 +144,26 @@ class FinishedStream:
         return False
 
 
+class WindDownListener:
+    """Emits a recoverable error, then blocks BEFORE its thread returns.
+
+    Models the measured window the audit reproduced: the dispatcher has already
+    recorded the recoverable error (controller._handle) while the run's end
+    (controller._note_end) is still ahead, so no poll is armed yet.
+    """
+
+    def __init__(self, events, release):
+        self.events = events
+        self.release = release
+
+    def run(self):
+        self.events.put({"type": "error",
+                         "message": "Input device unavailable [-9985]",
+                         "recoverable": True})
+        self.events.put({"type": "stopped"})
+        self.release.wait(timeout=10.0)
+
+
 def make_reconnect_controller(settings_path, model, factory, **seams):
     """A real AppController with the v3-23 seams, or the pre-fix constructor.
 
@@ -168,6 +188,39 @@ def reconnect_threads():
             if thread.name == RECONNECT_THREAD and thread.is_alive()]
 
 
+def make_wind_down_controller(tmp_path, model):
+    """A controller whose FIRST run errors recoverably and blocks before ending."""
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    seams = MicSeams()
+    release = threading.Event()
+    calls = []
+    streams = []
+    handled = threading.Event()
+
+    def factory(config, events, stop_event):
+        calls.append(config)
+        if len(calls) == 1:
+            return WindDownListener(events, release)
+        stream = FakeStream()
+        streams.append(stream)
+        return DropListener(stream, events=events, stop_event=stop_event,
+                            send_key=app_helpers.Sender(), model=model,
+                            commands=config.commands)
+
+    controller = make_reconnect_controller(
+        path, model, factory, reinitialize_audio=seams.reinitialize,
+        list_input_devices=seams.list_devices, reconnect_interval=0.02)
+
+    def watch():
+        # The dispatcher notifies AFTER _handle, so this is set once the
+        # recoverable error is recorded and the run's end is still ahead.
+        if controller.state == "error":
+            handled.set()
+
+    controller.subscribe(watch)
+    return controller, seams, release, calls, handled
+
+
 def drained(window, predicate, timeout=10.0):
     """Drain on the main thread until `predicate()` holds."""
     def check():
@@ -656,6 +709,84 @@ def test_V323_REG_refresh_failure_while_reconnecting_keeps_the_poll_armed(
     assert len(started) == 2
 
 
+def test_V323_REG_apply_during_the_wind_down_window_keeps_the_poll_armed(
+        tmp_path, model):
+    """REGRESSION: V323_REG -- an apply between the error event and the run's end.
+
+    The dispatcher records a recoverable error while the listener thread is
+    still alive (_note_end has not run yet), so nothing has armed the poll.
+    apply_settings used to cancel the poll and then CLEAR `_recoverable_error`
+    in its `listening` branch; the run's end then saw a disarmed controller, so
+    state=error stuck forever and only "Try again" recovered (v3-23 audit
+    major). The user never paused: the run's own end must arm the poll.
+    """
+    controller, seams, release, calls, handled = make_wind_down_controller(
+        tmp_path, model)
+    try:
+        assert controller.start_listener() is True
+        assert handled.wait(timeout=10.0), \
+            "the recoverable error event was never dispatched"
+        assert app_helpers.listener_threads() != [], \
+            "the run ended before the apply window could be entered"
+        assert snapshot_flag(controller) is False
+
+        applied = dataclasses.replace(
+            controller.settings,
+            sound_on_trigger=not controller.settings.sound_on_trigger)
+        assert controller.apply_settings(applied) == (True, None)
+        assert controller.listening is True, \
+            "a UI-only apply must not stop the winding-down run"
+
+        release.set()
+        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+            "an apply during the wind-down window disarmed auto-reconnect for good"
+        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [])
+        seams.present.set()
+        assert app_helpers.wait_until(lambda: controller.listening is True), \
+            "the listener did not restart after the microphone returned"
+        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+        assert len(calls) == 2
+    finally:
+        release.set()
+        app_helpers.close_controller(controller)
+
+
+def test_V323_REG_try_again_during_the_wind_down_window_keeps_the_poll_armed(
+        tmp_path, model):
+    """REGRESSION: V323_REG -- "Try again" between the error event and the run's end.
+
+    start_listener cancels the poll; while the previous run is still winding
+    down the start is REFUSED (a second listener would press the hotkeys
+    twice), and that refusal used to leave the poll disarmed for good
+    (v3-23 audit minor). The user asked to listen, so the poll must be armed
+    again and restart once that run is gone and the microphone is back.
+    """
+    controller, seams, release, calls, handled = make_wind_down_controller(
+        tmp_path, model)
+    try:
+        assert controller.start_listener() is True
+        assert handled.wait(timeout=10.0), \
+            "the recoverable error event was never dispatched"
+        assert app_helpers.listener_threads() != [], \
+            "the run ended before the apply window could be entered"
+        assert snapshot_flag(controller) is False
+
+        assert controller.start_listener() is False, \
+            "a run still winding down must refuse a second listener"
+
+        release.set()
+        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+            "a refused Try again disarmed auto-reconnect for good"
+        seams.present.set()
+        assert app_helpers.wait_until(lambda: controller.listening is True), \
+            "the listener did not restart after the microphone returned"
+        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+        assert len(calls) == 2
+    finally:
+        release.set()
+        app_helpers.close_controller(controller)
+
+
 def test_V323_REG_reinit_waits_for_the_listener_thread_to_exit(reconnect):
     """REGRESSION: V323_REG -- no PortAudio re-init under a live listener thread.
```

## Gate 1 decision (Architect)

APPROVE — reuse `escalated/v3-23-mic-auto-reconnect-r` (`644a968f`) unchanged on product code and fix the bare `listener_threads()` race in `tests/test_mic_auto_reconnect.py`.

Notes for the builder:
- **No `PRE-FIX` (answering the investigator's question):** Confirmed — `item.md` intentionally omits `PRE-FIX` per Architect re-run rule (1). The runner's `fail-before` runs against the `dev` base (where auto-reconnect does not exist yet), so `V323_REG` fails cleanly before and passes after; setting `PRE-FIX` to `644a968f` would falsely trigger "test cannot fail".
- **Race fix + hardening:** Apply `app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1)` at `tests/test_mic_auto_reconnect.py:240` AND include the investigator's recommended same-shape hardening at `:553`, `:614`, and `:651` (plus verify no other bare `listener_threads()` checks exist in that file after an async state transition). Keep `controller._start_locked()` unchanged so state/flags remain published before `thread.start()`.
- **Stability verification:** Run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` 10 consecutive times and confirm 10/10 green, alongside the full test radius (`test_mic_auto_reconnect.py`, `test_smooth_meter.py`, `test_controller.py`, `test_tray.py`, `test_window.py`, `test_mic_picker.py`).
- **Fresh audit readiness (`risk: high`):** Auditors will review the full `dev..HEAD` diff from `644a968f` + this fix. Include the installed-package/docs citations for any new external API calls introduced in `644a968f` (e.g., `sounddevice.RawInputStream` `finished_callback` / `active`) in the builder report so fresh auditors have complete evidence without an extra round, and keep any documentation notes under `DOCS FOR ARCHITECT` (never edit `CLAUDE.md` or `.forge/**`).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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