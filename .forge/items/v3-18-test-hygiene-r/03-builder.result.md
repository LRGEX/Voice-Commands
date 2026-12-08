Suite is green and the worktree is removed. Final state:

**What changed** (all under `tests/`, `A`/`M` only — 29 M + 1 A, no product file, no delete/rename/copy):
- Re-applied the escalated v3-18 work (`git diff e4610c1 7f65dcd -- tests/`, applied clean): `tests/conftest.py` session-scoped `shared_root`, 15 module fixtures aliasing it, `app_helpers.close_controller()` at the teardown sites, `tests/test_suite_hygiene.py` AST guard (3 mapped recorders keep their own module-scoped 1×1 roots).
- Minor 1: `tests/test_pause_hotkey.py` — the in-test `controller.exit()` at the exit-unregistration subject is restored; only its `finally:` sites use `close_controller()`.
- Minor 2: `tests/app_helpers.py` `close_controller()` docstring — 0.000 s declared the **best case**, names the residual window (exit() still runs `_stop_hotkey()`/`stop_listener()`, so a dispatcher scheduled there can still idle 0.25 s); stop-listener-then-wake order kept.
- Minor 3: `tests/test_sound.py` — the four fixed `time.sleep(0.2/0.3)` waits replaced by `assert app_helpers.wait_until(lambda: not controller.listening, timeout=10)` (fixture WAVs end in EOF). No other behaviour touched.

**Test radius**
- `py -3 -m pytest -q -rf tests/test_suite_hygiene.py tests/test_sound.py tests/test_pause_hotkey.py` → 46 passed in 6.67 s.
- Full suite once, after the fix: `py -3 -m pytest -q -rf` → **484 passed, 2 skipped, 0 failed** in 581.77 s (exit 0). No failing test to name; no pre-existing red.
- Paired A/B, throwaway detached worktree at pre-fix `a465bf4` (under OS temp, dependencies already global), `tests/test_activity.py` 26 tests: before 20.62 / 21.65 s, after 19.02 / 18.16 s → **−12 %** (median 21.1 → 18.6 s), matching the investigator's −7…−10 % and the parent −12 %. `tests/test_window.py` 20 tests: 33.25 → 31.57 s and 32.40 → 35.88 s — inside this host's ±10 % noise. Worktree removed (`git worktree remove --force`, `git worktree prune`); `git worktree list` shows only the repo (plus 3 pre-existing stale trees from earlier v3-18 roles that are not mine — left alone).
- Note for the Architect: on this host the patched suite measured 581.8 s against `testHygiene.maxSuiteSec` 560, under load from unrelated `python`/`hermes` processes; the escalated builder measured 579.5 s on the same patched code, so this is the same host band, and per I54 no absolute wall-time target is required.

## LESSONS PROPOSED
- A paired A/B on a single 20-test module is dominated by host noise (±3 s): `test_activity.py` (26 teardowns, ~21 s) showed the same reuse as −12 % in both orders where `test_window.py` showed none — pick the teardown-dense module for hygiene A/B.
- A re-run item must check `git merge-base --is-ancestor <escalated sha> dev` first: v3-18's record code was never on `dev`, so the re-run had to re-apply the whole `tests/` patch before touching any minor.

REGRESSION: none (test-only fix)
DONE 5a523c3
