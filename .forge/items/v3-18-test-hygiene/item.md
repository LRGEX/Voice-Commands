ITEM: v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08: "Let's do the test hygiene. Let's run it fast." (triggered by `test hygiene due: suite 468 s > 390 s` after v3-17).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. **Measure ONCE (keep budget tight — max ONE full `--durations=25` run per role):**
   - Run `py -3 -m pytest -q --durations=25` once to identify the top 15–20 slowest tests and setup/teardown hotspots (especially in test files added since `v3-02b`: `test_logo_mark.py`, `test_window_polish.py`, `test_window_switch_ring.py`, `test_app_filter.py`, `test_app_filter_ui.py`, `test_pause_hotkey.py`, `test_pause_hotkey_ui.py`, `test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_actions_core.py`, `test_actions_ui.py`, `test_hotkey_recorder_keys.py`, plus existing slow tests).
2. **Speed up the top slowest tests WITHOUT weakening any proof:**
   - Reuse session-scoped Tk roots (`app_helpers.tk_root()` / shared fixture) where tests unnecessarily spin up fresh `CTk()` roots or `AppController` model loads.
   - Replace fixed `time.sleep(...)` waits or slow poll intervals with Event barriers / faster `wait_until` polls where safe (L55).
   - Fold duplicate test cases into `@pytest.mark.parametrize` where the same setup is repeated unnecessarily.
   - Remove a test case ONLY with a mutation proof in a throwaway `git worktree` under OS temp (`git worktree add --detach <dir> HEAD`, removed via `git worktree remove --force <dir>` + `git worktree prune`, F117), printing the mutation and the remaining test that catches it. NEVER remove a `REGRESSION` test without that proof.
3. **Report before/after suite wall time** (serial `py -3 -m pytest -q`) and total test count + test lines changed.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.
