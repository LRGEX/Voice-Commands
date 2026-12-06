# Gate 2 request — item v3-02b-slow-tests (2026-12-06T16:29:49.099Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE b6e286a

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 263664 ms)

## Item

ITEM: v3-02b Test hygiene — make the ~10 slowest tests faster without losing what they prove
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-06 I30 ("A approved": instead of parallel tests, speed up the slowest tests) + I19 (the suite must not keep getting slower)
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — the suite takes ~180-200 s serially (305 pass + 2 skipped) and runs ~5x per item. Parallel
runs gave only ~11 % (v3-02, Architect measurement: `-n 4` 175 s, `-n 8` 176 s; logs in
`.forge/items/v3-02-parallel-tests/architect-xdist-n4.log`, `architect-xdist-n8.log`), because a few long tests
dominate. Slowest under 8 workers (inflated by load; the serial numbers are the investigator's to measure):
`test_commands_editor.py::test_ten_fast_saves_never_leave_two_listeners` 56 s,
`test_window_responsiveness.py::test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` 28 s,
`test_window_responsiveness.py::test_every_tab_wheel_step_is_os_like` 23 s,
`test_commands_editor.py::test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing` 21 s,
`test_commands_editor.py::test_add_a_second_command_through_the_form_EDITOR_REG` 16 s,
`test_ui_shell.py::test_the_theme_is_dark_by_default_and_light_is_applied_and_saved` 15 s,
`test_commands_cards.py::test_the_slider_and_stepper_hold_the_designs_bounds` 15 s,
`test_window_responsiveness.py::test_a_small_wheel_delta_is_not_dropped` 15 s.

MEASURE BUDGET (binding — v3-02 escalated because its measure plan exceeded the 1750 s role limit):
- Investigator: ONE serial full run `py -3 -m pytest -q -p no:cacheprovider --durations=25` (~200 s), then only
  targeted runs of single tests/files. No repeated full-suite runs, no `-n` runs. Write the packet as soon as the
  top ~10 causes are known.
- Builder: per changed test, run that test/file; ONE full suite run at the end (the runner reruns TEST-CMD anyway).

WANTED:
1. For each of the ~10 slowest tests (serial): measure WHERE its time goes (setup/fixture vs call; model load, window
   build, sleeps, `wait_until` polls that run to timeout, listener start/stop waits, real thread joins). Cite file:line.
2. Make each faster while it still proves the same thing: e.g. share an expensive fixture at module scope when the
   tests do not mutate it; replace a fixed `time.sleep` with an event/`wait_until` on the real condition; avoid
   building a second window/controller when the session root suffices; stop waiting for a timeout on a path that is
   expected to succeed. Keep the cycle count of `test_ten_fast_saves_never_leave_two_listeners` at 10 (v3-00: 3 cycles
   lost the catch) — make each cycle faster instead, if possible.
3. No test removed, no product code changed (TEST-ONLY). Every changed test keeps its failure mode: for each one,
   show ONE mutation of product code that it caught before and still catches after (temp `git worktree` under the OS
   temp dir, removed after; print "mutation applied").
4. Report: serial suite wall time before/after (one run each is enough: the runner's TEST-CMD rerun gives a second
   number), and per changed test before/after seconds.

SCOPE: `tests/**` only.

OUT OF SCOPE: product code, `.github/**`, parallel runs / pytest-xdist config, `CLAUDE.md`, `.forge/**`,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; never open the real mic, send real keys, play real sound, show a visible
window, or touch the user's real app, settings, Run value or install (L42, L46, F117); the user's installed
VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; a mutation prints that
it applied (L48) and is always reverted; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-02b-slow-tests/06-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 06)
