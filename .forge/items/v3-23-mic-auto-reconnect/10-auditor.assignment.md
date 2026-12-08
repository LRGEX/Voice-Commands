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

## Builder diff (5cfcaa4d2d1950cf9b6c5e875c19627d9fdcb2c8..b340a169aef8753d8e352c86f80925740167629d)

```
diff --git a/controller.py b/controller.py
index cb7a31c..b94dd20 100644
--- a/controller.py
+++ b/controller.py
@@ -862,6 +862,14 @@ class AppController:
                     # settings must start a run, not claim what does not listen.
                     if not self._start_locked(new_settings):
                         failed = True
+                with self._run_lock:
+                    if self.listening:
+                        # A UI-only apply (theme, sound) needs no restart but
+                        # still cancelled the poll above; the run that survives
+                        # it must keep its auto-reconnect armed, or a later
+                        # disconnect would never recover (v3-23 audit major).
+                        self._allow_reconnect = True
+                        self._recoverable_error = False
         finally:
             # After _toggle_lock is released: the poll thread may be waiting for
             # that same lock (v3-23, the deadlock trap).
@@ -1046,7 +1054,7 @@ class AppController:
                                     and self._listener_thread.is_alive()))
                         config = self.settings
                     if busy:
-                        return
+                        continue           # a run is live: poll again later
                     try:
                         self._reinitialize_audio_seam()
                         names = self._input_device_names_seam()
diff --git a/tests/test_mic_auto_reconnect.py b/tests/test_mic_auto_reconnect.py
index ae10f65..b0b299c 100644
--- a/tests/test_mic_auto_reconnect.py
+++ b/tests/test_mic_auto_reconnect.py
@@ -14,11 +14,14 @@ pre-fix tree has no `reconnecting` key at all, so the regression's first
 assertion is a plain boolean (L18/RL10).
 """
 
+import dataclasses
+import queue
 import threading
 
 import pytest
 
 import app_helpers
+import listener as listener_module
 from listener import Listener
 
 WAITING = "Waiting for microphone\u2026"
@@ -102,6 +105,45 @@ def drop_factory(model, sender, streams, used):
     return factory
 
 
+class OpenFailListener(Listener):
+    """A real Listener whose microphone is gone BEFORE the stream opens.
+
+    `sd.RawInputStream(...)` raises `sd.PortAudioError` for an unplugged device
+    (listener.py:539-543 in the pre-fix tree); this subclass raises the same
+    class so the classification is exercised without any PortAudio call.
+    """
+
+    def __init__(self, events, stop_event, model, config):
+        super().__init__(events=events, stop_event=stop_event,
+                         send_key=app_helpers.Sender(), model=model,
+                         commands=config.commands)
+
+    def _open_source(self, audio, source_done):
+        raise listener_module.sd.PortAudioError("Device unavailable [-9985]")
+
+
+class FinishedStream:
+    """The allow-list fake `sd.RawInputStream` for the finished_callback path.
+
+    `finished_callback` is the real API's device-loss signal
+    (sounddevice.py:936-948); `active` mirrors sounddevice.py:1022-1035.
+    """
+
+    opened = []
+
+    def __init__(self, **kwargs):
+        self.kwargs = kwargs
+        self.active = True
+        FinishedStream.opened.append(self)
+
+    def __enter__(self):
+        return self
+
+    def __exit__(self, exc_type, exc, tb):
+        self.active = False
+        return False
+
+
 def make_reconnect_controller(settings_path, model, factory, **seams):
     """A real AppController with the v3-23 seams, or the pre-fix constructor.
 
@@ -236,6 +278,109 @@ def test_a_permanent_error_never_starts_the_reconnect_loop(tmp_path, model):
         app_helpers.close_controller(controller)
 
 
+def test_a_portaudio_open_failure_reconnects_when_the_mic_returns(tmp_path,
+                                                                 model):
+    """sd.PortAudioError while OPENING the stream is recoverable too (gate 1 note 6)."""
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    seams = MicSeams()
+    streams = [FakeStream()]
+    used = []
+    started = []
+    state = {"fail": True}
+    base = drop_factory(model, app_helpers.Sender(), streams, used)
+
+    def factory(config, events, stop_event):
+        started.append(config)
+        if state["fail"]:
+            state["fail"] = False
+            return OpenFailListener(events, stop_event, model, config)
+        return base(config, events, stop_event)
+
+    controller = make_reconnect_controller(
+        path, model, factory, reinitialize_audio=seams.reinitialize,
+        list_input_devices=seams.list_devices, reconnect_interval=0.02)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+            "a PortAudioError on OPEN was not classified as recoverable"
+        assert app_helpers.wait_until(lambda: seams.reinitialize_calls >= 1)
+        assert seams.listener_alive_at_reinit and not any(
+            seams.listener_alive_at_reinit)
+        assert "Device unavailable [-9985]" in (controller.message or "")
+
+        seams.present.set()
+        assert app_helpers.wait_until(lambda: controller.listening is True), \
+            "the listener did not restart after an OPEN failure cleared"
+        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+        assert len(started) == 2
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_finished_callback_marks_the_stream_dead_and_recoverable(
+        monkeypatch, model):
+    """The real device-loss signal: finished_callback -> _stream_finished -> dead.
+
+    `tests/test_smooth_meter.py` only pins that the callback stays callable;
+    this drives it, so removing the wiring would fail here (gate 1 note 6).
+    """
+    FinishedStream.opened = []
+    monkeypatch.setattr(listener_module.sd, "RawInputStream", FinishedStream)
+    events = queue.Queue()
+    run = Listener(events=events, send_key=app_helpers.Sender(),
+                   audio_source=None, mic_device=None, model=model)
+    thread = threading.Thread(target=run.run, daemon=True)
+    thread.start()
+    try:
+        assert app_helpers.wait_until(lambda: FinishedStream.opened)
+        stream = FinishedStream.opened[0]
+        finished = stream.kwargs["finished_callback"]
+        assert run._stream_dead(stream) is False
+        finished()                    # PortAudio ends the stream itself
+        assert run._stream_finished is not None and run._stream_finished.is_set()
+        assert run._stream_dead(stream) is True
+        thread.join(timeout=5)
+        assert not thread.is_alive(), "run() never noticed the dead stream"
+    finally:
+        run.stop_event.set()
+        thread.join(timeout=5)
+    drained = []
+    while True:
+        try:
+            drained.append(events.get_nowait())
+        except queue.Empty:
+            break
+    errors = [event for event in drained if event["type"] == "error"]
+    assert len(errors) == 1, errors
+    assert errors[0].get("recoverable") is True
+    assert "stopped unexpectedly" in errors[0]["message"]
+
+
+def test_a_ui_only_apply_keeps_auto_reconnect_armed(reconnect):
+    """A benign settings save while listening must not disable the retry.
+
+    apply_settings cancels a pending poll first; before the v3-23 audit fix it
+    also left `_allow_reconnect` False for a run that needed no restart, so the
+    NEXT disconnect stayed in STATE_ERROR forever.
+    """
+    controller, seams, used, started, _ = reconnect
+
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    applied = dataclasses.replace(controller.settings,
+                                  sound_on_trigger=not controller.settings.sound_on_trigger)
+    assert controller.apply_settings(applied) == (True, None)
+    assert controller.listening is True
+
+    used[0].kill()
+    assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
+        "a UI-only apply disabled auto-reconnect for the surviving run"
+    seams.present.set()
+    assert app_helpers.wait_until(lambda: controller.listening is True)
+    assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
+    assert len(started) == 2
+
+
 def test_toggle_while_reconnecting_cancels_and_never_restarts(reconnect):
     """(c) the global pause hotkey / Listening switch cancels the pending poll."""
     controller, seams, used, started, _ = reconnect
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