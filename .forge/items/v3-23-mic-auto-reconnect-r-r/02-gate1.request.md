# Gate 1 request — item v3-23-mic-auto-reconnect-r-r (2026-12-08T05:46:21.628Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-23-mic-auto-reconnect-r-r · Tier 1 · KIND code · risk high · GATE-EFFORT high (re-run of v3-23-r @644a968f)

SYMPTOM
   Recorded (runner 08-failbefore, builder commit 644a968f):
     py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
     -> 1 failed, 6 passed;  tests\test_mic_auto_reconnect.py:240
        assert 0 == 1  where 0 = len(listener_threads())  where [] = ...
   NOT reproduced naturally on this machine: 32 local runs of that exact command on an OS-temp copy of
   644a968f (12 idle, 10 with 6 CPU burners, 10 with sys.setswitchinterval(1e-6)) = 0 failures.

ROOT CAUSE
   Test-side race only; product code is correct. MEASURED:
   - controller.py:386/400 publish `self.listening = True` / `self.reconnecting = False` inside the
     `_run_lock` block; `thread.start()` is only at controller.py:403 (thread built at :380). The
     observable flags precede the actual start by a few statements.
   - tests/test_mic_auto_reconnect.py:237 waits `controller.listening is True`, :239 waits
     `not snapshot_flag(controller)` (reconnecting is cleared in the same :386-400 block), then :240 is a
     BARE `assert len(app_helpers.listener_threads()) == 1` (tests/app_helpers.py:209-212 enumerates
     `vcv-listener`). Before `thread.start()` that list is empty -> `0 == 1`.
   - PROOF both ways (scratch copy in OS temp, not the repo): inserting `time.sleep(0.05)` between the
     locked flag block and `thread.start()` reproduces the recorded failure verbatim ("assert 0 == 1 ...
     tests\test_mic_auto_reconnect.py:240"); replacing :240 with
     `wait_until(lambda: len(app_helpers.listener_threads()) == 1)` passes under the same widened window,
     and 10/10 consecutive `-k V323_REG` runs pass on the unmodified controller.
   - The other bare counts (:553, :614, :651) are ordered by the preceding
     `wait_until(lambda: reconnect_threads() == [])`: `vcv-reconnect` only ends after `_start_locked()`
     returned, i.e. after `thread.start()`. Same for every other suite's count after a synchronous
     `start_listener()` (e.g. tests/test_controller.py:282). :240 is the only site that observes the flag
     from a DIFFERENT thread.

INVESTIGATOR AGREEMENT
   "single investigator"

PLAN + TEST RADIUS
   - Reuse `escalated/v3-23-mic-auto-reconnect-r` @644a968f unchanged: it already satisfies the item's
     product acceptance (listener recoverable classification incl. `finished_callback`/`active`;
     controller seams + `_arm_reconnect_locked`/`_reconnect_loop`/`_note_end` + apply/refresh re-arm;
     window banner+subtitle `RECONNECT_WAITING`; tray tooltip via `controller.tooltip`/`status_text`, so
     tray.py correctly needs NO edit — measured).
   - tests/test_mic_auto_reconnect.py:240 -> 
     `assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), "the restarted listener thread never appeared"`
   - Recommended same-shape hardening (zero behaviour change): :553, :614, :651 -> wait_until.
   - No product file changes; a race-free assertion adds no observable state, so no new test — REGRESSION is
     the existing V323_REG set plus the 10-run stability loop (verified 10/10 green here).
   - Must stay green: tests/test_mic_auto_reconnect.py (whole file), tests/test_smooth_meter.py,
     tests/test_controller.py, tests/test_tray.py, tests/test_window.py, tests/test_mic_picker.py.

ALTERNATIVES CONSIDERED
   - Start the thread before publishing the flags in `_start_locked` — rejected: the run's first events must
     already see `listening`/state, and the ordering windows stay in a foreign thread; the test's
     assumption is what is wrong.
   - Keep the bare assert and poll `controller._listener_thread` — rejected: private coupling and still
     requires a wait; `wait_until(len(listener_threads()) == 1)` is the suite's own idiom
     (tests/test_mic_picker.py:425).

RISK / BLAST RADIUS
   Test-only; the only change is the timing of one assertion. Must NOT change: no product file, no other
   test semantics, and the exactly-one-listener invariant (the wait still fails on 2 threads). PRE-FIX note:
   the open finding is a test defect, so no per-test before/after assert can exist — the parent's
   04-failbefore run at a39e763 already gives the pre-fix evidence (7 failures).

QUESTION FOR ARCHITECT
   Confirm this re-run needs no PRE-FIX (parent's 04-failbefore at a39e763 is the pre-fix evidence; the fix
   touches tests only)?

## LESSONS PROPOSED
- Waiting on a flag set BEFORE `thread.start()` (controller.py:386-403) is not waiting on the thread: assert
  the thread list itself with `wait_until`. When such a flake is rare (0/32 idle+loaded+1µs-switch runs),
  a widened-window probe (`time.sleep` before start in an OS-temp copy) reproduces it deterministically.
- [runner] A micro-race fail-before failure can be unreproducible on the investigator's machine; the
  recorded 08-failbefore output is the only evidence, so reason from it instead of re-flaking.
```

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-23-mic-auto-reconnect-r-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
