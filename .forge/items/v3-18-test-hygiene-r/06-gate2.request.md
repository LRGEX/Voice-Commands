# Gate 2 request — item v3-18-test-hygiene-r (2026-12-08T00:16:56.384Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v3-18-test-hygiene-r (`a465bf4..5a523c3`)

### Q1 — Does it fix the item completely? **PASS**
- WANTED 1 (reuse `7f65dcd`): present in the diff — session-scoped `shared_root` (`tests/conftest.py:395-408`), 15 module fixtures aliasing it (`tests/test_activity.py:73`, `test_ui_shell.py:94`, `test_window.py:57`, …), `close_controller()` at the teardown sites, new `tests/test_suite_hygiene.py`.
- Minor 1: `tests/test_pause_hotkey.py:177` is a direct `controller.exit()` again (subject = exit-time unregistration); only its `finally:` uses `close_controller()`. Other exit-subject tests kept direct calls (`test_controller.py:169`, `test_window.py:534`).
- Minor 2: `tests/app_helpers.py:280-301` docstring now says "0.000 s is the BEST case", names the residual window (`exit()` still runs `_stop_hotkey()`/`stop_listener()`), and the implementation does stop-listener → queue `level` → `exit()`. Matches the code: `exit()` (`controller.py:444-455`) sets `_done` only *after* those stops, and the `level` branch (`controller.py:876-880`) is a no-notify branch that touches `level` only while listening — so the explanation is accurate.
- Minor 3: the four fixed sleeps in `tests/test_sound.py` are now `wait_until(lambda: not controller.listening)` barriers. They are sound: the run sets `listening = False` only in `_note_end` after `listener.run()` returns at WAV EOF, i.e. after every recognition event is queued; the outstanding "would a wrong click slip past?" guard is therefore not weakened (and a run that never ends now fails instead of silently sleeping). Remaining `time.sleep` is only the player fake's unused `sleep` parameter (`test_sound.py:52-62`, no caller passes nonzero).

### Commands + results (my runs, HEAD `5a523c3`)
- `py -3 -m pytest -q -p no:cacheprovider tests/test_suite_hygiene.py tests/test_sound.py tests/test_pause_hotkey.py` → **46 passed** (6.37 s).
- Cross-module shared-root check, one process: `tests/test_window.py test_ui_shell.py test_activity.py test_commands_cards.py test_smooth_meter.py test_logo_mark.py test_commands_recorder.py` → **116 passed** (180.6 s), including a mapped recorder after 6 shared-root modules.
- Paired A/B, my own throwaway worktree at pre-fix `a465bf4` (created under `%TEMP%`, removed: `git worktree remove --force` + `prune`), `tests/test_activity.py` 26 tests: before **21.08 / 20.85 s**, after **19.13 / 18.87 s** → **−10 %**, reproducing the claimed −12 %.
- No `NN-failbefore.result.md` exists for this item (`state.json`: "test-only fix … no fail-before"); no mutation proof is claimed and no test is removed or folded, so none is required.

### Test-quality note
The new AST guard is not vacuous: at `a465bf4` all 18 test modules called `app_helpers.tk_root()` (only the 3 mapped recorders are exempt), so the guard would fail pre-fix; post-fix it passes. It detects real `ast.Call`s only (a docstring/string mention like `test_ui_shell.py:522` is not a false positive). No fakes touched. Diff hygiene: `git diff --name-status` = 29 `M` + 1 `A`, all under `tests/**`; no product file, no deletion/rename/copy, no `.forge`/`CLAUDE.md` edit.

### Q2 — findings
- **minor** — `tests/test_sound.py:52-62,76`: the `RecordingPlayer.sleep` parameter is now dead (no caller passes a nonzero value). No behaviour impact.
- **minor** — `tests/test_suite_hygiene.py` / `conftest.shared_root` docstrings imply the 3 mapped recorders are the only extra roots, while `app_helpers.windows_on(own_root=True)` still builds transient per-test roots (`test_window.py:532`, 10+ in `test_window_responsiveness.py`); pre-existing and out of the guard's scope, but the wording overstates the invariant.
- **note for the Architect** — builder-measured full suite 581.8 s against `testHygiene.maxSuiteSec` 560 (same host band as the escalated 579.5 s); I54 explicitly waives an absolute target, but `forge status` may still print "test hygiene due".
- No scope creep, no weakened/deleted tests, no protection violations (no real mic/keys/sound/registry), no new deps, no Windows pitfalls.

## LESSONS PROPOSED
- A `TEST-ONLY` hygiene item still benefits from a fail-before record for its one new guard test: with no `NN-failbefore.result.md`, the auditor must re-derive non-vacuity by hand (here: `git grep "app_helpers.tk_root()" a465bf4 -- tests` = 18 modules).
- `[runner]` Three stale detached worktrees from the escalated v3-18 roles (`%TEMP%\vcv-audit-before|after|wt`) are still registered; they show up to every later role and obscure which trees are live.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 5a523c3

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 605638 ms)

## Item

ITEM: v3-18-test-hygiene-r (re-run of v3-18-test-hygiene) — v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08 I54: keep the −12 % paired A/B speedup from `escalated/v3-18-test-hygiene` (`7f65dcd`: one shared session Tk root + `app_helpers.close_controller()` fast teardown + `test_suite_hygiene.py` guard), fix the 3 minor findings from `04-auditor`, and raise `testHygiene.maxSuiteSec` to `560` (already done in config). Do NOT require an absolute `< 390 s` suite wall time (proven unreachable test-only under host load in `05-builder.result.md`).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. Reuse `escalated/v3-18-test-hygiene` (`7f65dcd`: session-scoped `shared_root` in `tests/conftest.py`, `app_helpers.close_controller()` across teardown sites, `tests/test_suite_hygiene.py` AST guard).
2. Fix the 3 minor findings noted in `.forge/items/v3-18-test-hygiene/04-auditor.result.md` and `05-builder.result.md`:
   - `tests/test_pause_hotkey.py:177` (whose subject is `AppController.exit()`): revert to direct `controller.exit()` instead of `close_controller()`.
   - `tests/app_helpers.py` `close_controller()` docstring: state "best case" / stop listener before waking dispatcher.
   - `tests/test_sound.py`: replace fixed `time.sleep(...)` waits with `wait_until` / Event barriers where safe (L55).
3. **Acceptance criterion (I54):** All tests pass (`py -3 -m pytest -q -rf`), `tests/**`-only diff (`TEST-ONLY: true`), and paired A/B on `test_window.py` (or targeted module) confirms speedup without weakening any proof. No absolute `< 390 s` target (host load varies; `maxSuiteSec` is now `560`). No test folding or test deletion required.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-18-test-hygiene, escalated — builder contract: result's last line is not DONE <sha>
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-18-test-hygiene/04-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-18-test-hygiene/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-18-test-hygiene-r/06-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 06)
