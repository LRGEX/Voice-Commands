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
