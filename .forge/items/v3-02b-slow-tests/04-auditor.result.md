## Q1 — Does it fix the item? PASS (within Gate 1's approved scope)

Claim: four stuck-listener tests no longer burn a real 2 s `thread.join(timeout=JOIN_TIMEOUT)` per refused stop, and CONSTRUCT builds 2 windows instead of 4.

- `controller.py:38` defines `JOIN_TIMEOUT = 2.0`; `controller.py:361` is the sole `thread.join(timeout=JOIN_TIMEOUT)`. The four tests now patch the module global to 0.25: `tests/test_commands_editor.py:366-367`, `tests/test_controller.py:272-273`, `tests/test_window.py:393-394`, `tests/test_window_responsiveness.py:853-854`.
- Every patched test blocks its listener on a test-held `Event` (`tests/test_controller.py:265-266`, `_StuckListener`), so the stop is refused at any budget — the budget value is not what they prove.
- Gate note 1 is obeyed: the real value is restored before `release_stuck()` / `exit()` (`test_commands_editor.py:397`, `test_window.py:426`, `test_window_responsiveness.py:880`, `test_controller.py:296`), and the post-`finally` thread-count assert in `test_controller.py:298` runs on the real budget.
- CONSTRUCT (`tests/test_window_responsiveness.py:177-180`) now runs `(dark, own_root=True)` + `(light, shared_root=False)`: both themes and both root paths still asserted, matching Gate 1.
- No product code, no test removed, no new test; diff is exactly 4 `tests/**` files (`git diff --name-only`).

All five changed tests pass; times match/beat the builder's table (mine: 3.29 / 1.56 / 1.34 / 0.79 / 0.55 s call).

## Commands and results

- `py -3 -m pytest -q -rf -p no:cacheprovider --durations=10 <5 changed tests>` → **5 passed in 9.27 s**.
- `py -3 -m pytest -q -rf -p no:cacheprovider tests/test_commands_editor.py tests/test_window.py tests/test_window_responsiveness.py tests/test_controller.py` → **66 passed in 96.30 s** (RL8: no full suite by a read-only role; runner reruns TEST-CMD).
- No `NN-failbefore.result.md` exists; `state.json` records "no fail-before" for this test-only item, so the mutation proofs below are the evidence.
- Mutation A (`_stop_locked` returns `True` for a still-alive thread; worktree at `b6e286a`, removed+pruned): **mutation applied** → 4 failed (all four tests). On the base-commit test files, same mutation → 4 failed.
- Mutation B (remove `window.py:385` first `self.root.withdraw()`): **mutation applied** → FAIL `('dark', True, ('normal', 0, '1.0'))`; loop order swapped in scratch → FAIL `('light', False, ('normal', 1, '0.0'))` (both root paths). Base-commit test → FAIL `('dark', True, ('normal', 0, '1.0'))`.
- No product/registry/mic/GUI probe was needed; the audit worktree was removed and `git worktree prune` run.

Test-quality: the trimmed CONSTRUCT still targets the actual defect (state at `iconbitmap`) and fails on both construction paths under the mutation; the JOIN_TIMEOUT patch does not mock the thing under test.

## Q2 — Findings

- **minor** — CONSTRUCT drops the cross-product: `(dark, shared)` and `(light, own)` combinations are no longer exercised (`tests/test_window_responsiveness.py:179`). Gate 1 explicitly accepted this as independent dimensions; a regression specific to one combination would now escape.
- **minor (accepted scope, not a defect)** — the real cost remains: `test_ten_fast_saves` (9.4 s; 10 cycles kept per item), the per-test ~0.5-0.7 s window build and `_clear()`'s `gc.collect()` (~60 ms/rebuild) are untouched; Gate 1 deferred them to backlog. Suite gain is the approved ~13 s (273.9 → 261.0 s), not a full fix of "slow suite".
- **minor** — explicit `JOIN_TIMEOUT` assignment in `finally` duplicates `monkeypatch` teardown (harmless; same value, and it satisfies the Gate note's ordering requirement).
- No scope creep, no weakened/deleted tests, no protection violation, no new dependency.

## LESSONS PROPOSED
- A stuck-listener test's 2 s join dominates its runtime and proves nothing extra: patch `JOIN_TIMEOUT` to 0.25 s, restore before cleanup, and keep the test-held `Event` as the determinism source (4 tests, −8.3 s).
- [runner] After fail-before/audit work, `git worktree list` still shows registered temp worktrees (`vcv-audit-before`, `vcv-audit-wt`, `vcv-audit-after`); the runner should prune its own leftovers, roles must not.

VERDICT: ACCEPT
