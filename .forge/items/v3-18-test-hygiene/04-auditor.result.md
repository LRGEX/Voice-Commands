## Audit — v3-18 test hygiene (7f65dcd vs e4610c1)

### Q1 — Does it fix the item completely? **FAIL**
The mechanical changes are real and correct in what they do:
- `tests/app_helpers.py:285-295` `close_controller()`: my probe (10 idle controllers) reproduces `exit()` = 0.251/0.261/0.264 s and `close_controller` = 0.000/0.000/0.000 s → the 0.25 s `POLL_TIMEOUT` idle (`controller.py:41`, `_dispatch` `events.get(timeout=POLL_TIMEOUT)` at `controller.py:834`) is genuinely removed for the ~159 teardown sites (≈41 s max). A 100-iteration idle race probe found no outlier >50 ms (max 0.6 ms); a *listening* controller goes 0.855 s (`exit()`) → 0.676 s (`close_controller`, dominated by the listener join) — so no wake race observed.
- Session root: `tests/conftest.py:396` + 15 module fixtures alias it; my complementary check confirms `app_helpers.tk_root()`/`CTk()` remains only in the 3 mapped recorders (`test_commands_recorder.py:46`, `test_hotkey_recorder_keys.py:88`, `test_pause_hotkey_recorder.py:141`) plus conftest/app_helpers.

But the item's outcome is a wall-time cut below the 390 s limit (gate1: "proceed with cutting suite wall time below 390 s"), and that is not delivered. Builder skipped WANTED step 2's folding/shared-window reuse and WANTED 2's fixed-sleep replacement (`test_sound.py` still has `time.sleep(0.2/0.3)` at lines 102/120/138, plus the 5-10 s poll budgets).

### Test commands + results (my runs, HEAD 7f65dcd)
- `py -3 -m pytest -q -p no:cacheprovider tests/test_suite_hygiene.py` → 1 passed (0.51 s).
- `… tests/test_controller.py tests/test_pause_hotkey.py tests/test_actions_core.py tests/test_actions_ui.py` → 88 passed, 23.24 s.
- Paired A/B, same machine, my own throwaway worktree at e4610c1:
  - 5 files (window, activity, actions_ui, smooth_meter, logo_mark; 95 tests): before 107.66 s, after 125.08 s.
  - 2 files (window, activity; 46 tests): before 54.23 s, after 52.91 s.
  → the deltas are inside this PC's ±5-10 % noise; no robust multi-second suite saving beyond the 41 s teardown arithmetic.
- Full serial suite at HEAD (`py -3 -m pytest -q -rf --durations=25`, one full run): **484 passed, 2 skipped, 604 s**; top costs are unchanged (test_commands_editor 18.85 s, window_responsiveness 7.56 s, ui_shell 7.08 s, actions_ui 6.39 s — none addressed).
- Builder's own report: 621 s before/after comparison; even baseline 468 s − ~41 s teardown − ~17 root creations ≈ 420 s, still > 390 s.

### Test-quality note
No tests removed, renamed, folded or weakened; no mutation proofs were therefore required (none claimed). No fake touched. The new AST guard is not vacuous: pre-fix the 15 module fixtures called `app_helpers.tk_root()`, so it would have failed; its exclusion set is exactly the 3 mapped recorders (L27/L56). No product code, scope is `tests/**` only (30 files, +284/−198; `git diff --name-status` shows only A/M under `tests/`).

### Q2 — Findings
- **major** — Item goal unmet: suite is still ~604 s (my run; builder's own 621 s) against the 390 s limit, and the approved plan's remaining accelerations (folding, shared/read-only window reuse, sleep→barrier) were dropped. A re-run will immediately re-trigger `test hygiene due`.
- **minor** — `tests/test_pause_hotkey.py:177`: an in-test `controller.exit()` whose subject is exit-time unregistration was switched to `close_controller`; gate1 note 3 asked exit-subject tests keep the direct call. Assertions still pass, so no behaviour loss.
- **minor** — `close_controller` queues the wake *before* `exit()` internally calls `_stop_hotkey()` + `stop_listener()`, so a dispatcher scheduled in that window can still idle 0.25 s; not reproduced in 100 idle runs, but the docstring's "0.000 s" is best-case, not guaranteed.
- **minor** — fixed-sleep sites named by the item were left untouched (WANTED 2).
No protection/law violations (no real mic/keys/sound/registry touched), nothing outside `tests/**` changed.

## LESSONS PROPOSED
- The 0.25 s `exit()` idle is only ~41 s over the whole suite: a teardown micro-optimisation cannot close a 78 s overshoot alone; measure the projected total against `testHygiene.maxSuiteSec` before declaring a hygiene item done (v3-18: 604 s after the fix).
- `[runner]` Three leftover detached worktrees from earlier v3-18 roles remain (`%TEMP%\vcv-audit-before|after|wt`, commits cac11c0/00ad5d5); roles should remove their own worktree so the next role is not blocked or confused by stale trees.

VERDICT: REJECT: major — suite still 604 s (builder 621 s), above the 390 s limit; only ~41 s of teardown savings; the approved folding/shared-window/sleep work was skipped.
