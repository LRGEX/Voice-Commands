```
ITEM / TIER
v2-00b test hygiene · Tier 0 · code

SYMPTOM            NOT REPRODUCED after 70 attempts, but the hazard is real and measured:
  · 30× `py -3 -m pytest -q tests/test_controller.py -k unknown_word_warning` → pass=30 fail=0
  · 8× the whole file → pass=8 fail=0 · 20× the test with 6 CPU burners I started and killed → pass=20 fail=0
  · reason it is rare here: the bad window lasts 1.1 ms (temp probe, 20 runs: delta between the two subscriber
    notifies min 0.90 ms / median 1.09 ms / max 1.33 ms), so a 10 ms `wait_until` landed in it 0/20; on a loaded
    full suite the dispatcher can be descheduled past one poll, which matches the Architect's 1/3 at cdeba1c.
  · the second symptom IS measured: a passive temp plugin (`PYTHONPATH=<temp> pytest -p quitwatch`, no repo edit,
    full suite 180 passed / 2 skipped, 74 s) recorded the PRODUCTION event `Local\VoiceCommands.Quit` being created
    by exactly 4 tests — tests/test_app.py::test_paused_mode…, ::test_the_app_bridge…ITEM05_REG,
    ::test_app_main_migrates_the_old_start_bat_vbs and tests/test_lock.py::test_tray_main_releases_the_lock_when_setup_fails
    (the item's list misses test_lock.py:92 and does not need test_lock.py:73: the held lock returns at app.py:67).

ROOT CAUSE         A. MEASURED race. The listener queues `warning` per unknown word (listener.py:297 via :233) and
  queues `listening` later (listener.py:248) with only the surviving commands. Meanwhile the controller has ALREADY
  set the pre-filter values when the run started — controller.py:286-288 `self.listening = True;
  self.command_count = len(config.commands); self.state = STATE_LISTENING` (2 commands / "listening") — and only the
  `listening` event handler narrows them: controller.py:577-580 `self.command_count = len(event["commands"])` (1).
  So after the `warning` notify the controller reads (warnings=1, command_count=2, state="listening"); probe output:
  `(0.11 s, warnings 1, count 2, 'listening')` then `(0.11 s, warnings 1, count 1, 'listening')` — the first notify
  carrying a warning has count 2 (10/10 busy-poll runs). tests/test_controller.py:117 waits only on
  `controller.warnings != []` and :121 asserts `command_count == 1` → the audit's `test_controller.py:121`.
  NOTE for the fix: :120 `state == "listening"` is ALREADY true when `start_listener()` returns, so waiting on state
  alone cannot fix it; the wait must include `command_count == 1`.
  B. MEASURED default leak. app.py:73-74 `quit_request.create(quit_request.EVENT_NAME if quit_event_name is None …)`;
  the 4 tests above call `app.main()` without `quit_event_name`, so a test process holds a handle to the user's real
  event — while it lives, a `--quit`'s OpenEventW probe never returns FILE_NOT_FOUND (quit_request.py:129-136), i.e.
  the "app is gone" proof used by the installer (L46). test_quit.py:143/test_installer.py:265 already pass unique names.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
 1. tests/test_controller.py:117-121 — one `app_helpers.wait_until` over the exact conjunction
    `controller.warnings != [] and controller.state == "listening" and controller.command_count == 1`; no assertion
    removed or weakened (the 1.1 ms gap is far inside the 2 s budget).
 2. tests/conftest.py — `unique_quit_event_name` fixture (`Local\VoiceCommands.Test.Quit.<uuid>`, same shape as
    test_quit.py:37) + autouse `no_real_quit_event` that swaps `quit_request._kernel32` for a proxy rejecting the
    production name (normcased) on `CreateEventW`/`OpenEventW`, raising AssertionError BEFORE the Win32 call, so it
    also covers `create()`, `_open()` and `request_quit()`.
 3. Pass `quit_event_name=unique_quit_event_name` at tests/test_app.py:73,156,228 and tests/test_lock.py:92 (measured
    4th site), plus tests/test_self_test.py:99,111 for the greppable rule (they return at app.py:59 before the event).
 4. REGRESSION `test_a_test_may_not_touch_the_production_quit_event_VC200B_REG` in tests/test_quit.py — asserts
    `create()` (production default) and `_open(SYNCHRONIZE, EVENT_NAME)` are refused, and that a unique name still
    creates+closes. L42-safe: never `SetEvent`/`request_quit` on the real name, and each fallback branch closes the
    probe handle if the guard ever regresses (create/open+close neither signals nor removes the user's event).
    Run: `py -3 -m pytest -q tests/test_quit.py -k VC200B_REG`
 5. Must stay green (guard is autouse suite-wide): tests/test_quit.py, test_app.py, test_lock.py, test_self_test.py,
    test_installer.py (spawns `--quit` with its own name, test_installer.py:265), test_controller.py; then the 30×
    loop, the full suite 3× (baseline here: 180 passed, 2 skipped, 74 s) and `git diff --name-status -M`.

ALTERNATIVES CONSIDERED
 · Wait for `command_count == 1` only, or drop the assertion → equivalent but weaker/masking; rejected (the item
   forbids weakening, and the conjunction states the two facts the test is about).
 · Require an explicit quit event name in `app.main()` (no product default) → product change, out of scope, and a
   forgotten kwarg would still be silent; the runtime guard catches it instead.
 · Static check that every `app.main(` line passes `quit_event_name` → brittle source scanning; grep cannot see a
   nested call or a subprocess, so it stays the runtime guard.

RISK / BLAST RADIUS   The autouse guard is the only wide change: it fails ANY test whose product path touches the
 production event — measured over the full suite as exactly the 4 tests above, all fixed in step 3. Must NOT change:
 recognition logic, controller event order, app.py's default (a real `--quit` still uses EVENT_NAME), the installer's
 own event name, and the "event gone ⇒ lock free" ordering (app.py:148). Test-time only; no product behaviour.

QUESTION FOR ARCHITECT   Scope lists 3 sites; I measured a 4th (tests/test_lock.py:92) and 2 harmless self-test calls —
include all 6 so `grep "app.main(" tests | grep -v quit_event_name` is empty, or keep the diff to the 4 that reach
the event?

## LESSONS PROPOSED
- The controller is "listening" before the run reports: `_start_locked` sets `state`/`command_count` from the RAW
  config (controller.py:286-288) and only the `listening` event narrows them to the vocabulary-filtered list
  (:577-580). A test that waits on `state == "listening"` is already satisfied — the filtered `command_count` is the
  thing to wait for. (measured: count 2 at the first warning notify, 10/10)
- Reading which tests touch a real system object without editing the repo: a passive pytest plugin in OS temp
  (`PYTHONPATH=<temp> pytest -p myplugin`, proxy around the module's Win32 object printed in a session fixture) gave
  the exact 4 production quit-event call sites plus a green full suite as proof it changed nothing.
```
