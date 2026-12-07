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
