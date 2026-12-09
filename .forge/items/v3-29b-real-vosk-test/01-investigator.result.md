```
ITEM / TIER
v3-29b-real-vosk-test · TIER 0 · KIND code · single investigator

SYMPTOM            MEASURED (reproduced). `tests/test_model_path_reuse.py` is pure-fake: `FakeModelFactory.__call__` returns
                   `types.SimpleNamespace(tag=path)` (:45) and the docstring says "no real Vosk model is built here" (:7);
                   the only model-shaped assertions are `controller.model.tag == b` (:68, :82).
                   Cost assumption wrong (MEASURED, py -3, this machine): one real
                   `Model('.../vosk-model-small-en-us-0.15')` = 0.493 s; a second/third load = 0.491 / 0.559 s.
                   File today: `py -3 -m pytest -q tests/test_model_path_reuse.py` → 5 passed in 0.41 s.
                   Project pattern is a real-model wrapper: `SlowModel` (test_commands_editor.py:495, Event-held) and
                   `FlakyModel` (:627).

ROOT CAUSE         MEASURED. v3-29 priced a real load at ~60 s (lesson L69) instead of ~0.5 s, so the tests took the
                   cheap route and hand-rolled a mock. Consequence: the path identity they assert is a fake tag, so a
                   product change that returns "some object for the right string" without a real Vosk load would still
                   pass — the tests never prove the controller holds the REAL model of the requested path.
                   MEASURED blast radius: product path `controller._load_model_in_background` calls
                   `Model(resolve_model_path(model_path))` (controller.py:1039) and stores it at :1064; identity is
                   re-checked against `_model_path` at :1010/:1042/:1057. `FakeModelFactory` is imported by no other
                   file (grep: no hits outside this test file), so only this file changes.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS 1. tests/test_model_path_reuse.py only: replace `FakeModelFactory` with `RealModelLoad(real_model)`:
                   `__call__` appends the path to `self.calls`, sets `started`, `release.wait(10.0)`, then returns the
                   REAL `self._real_model(path)` and appends it to `self.loaded` (no sleep, no fixed-ms wait).
                   `make_controller` captures `controller_module.Model` BEFORE monkeypatching it (:1039 is the only
                   seam). Keep `app_helpers.tray_module` / `close_controller` / `wait_until` usage as today.
                 2. A and B = two strings for the ONE real folder: `BASE = str(model_locator.model_path(MODEL_PATH))`,
                   `PATH_A = BASE`, `PATH_B = BASE + os.sep` (MEASURED: Vosk loads both, distinct `vosk.Model`
                   objects; `resolve_model_path` keeps both verbatim, so the wrapper records `[PATH_A, PATH_B]`).
                   Derive from model_locator, NOT app_dir-relative: a fail-before worktree has no model folder and a
                   relative path would resolve to that missing folder.
                 3. Keep all five test names, incl. `test_a_load_for_another_path_is_never_reused_V329REG` (the only
                   test with that token). Assert order per test: `calls == [...]` then `len(loaded) == N` then
                   `controller.model is load.loaded[i]` — the len assert first keeps the pre-fix failure an AssertionError,
                   not IndexError (MEASURED: identity-first dies with IndexError pre-fix). Failed-load test uses a real
                   missing folder (`tmp_path/"no-model-here"`): the real `Model` raises `Exception("Failed to create a
                   model")` in 0.001 s. Injected-model test injects the REAL session `model` fixture.
                 4. REGRESSION: `test_a_load_for_another_path_is_never_reused_V329REG` in tests/test_model_path_reuse.py —
                   `py -3 -m pytest -q tests/test_model_path_reuse.py`.
                   MEASURED on the rebuilt file: post-fix (HEAD 3e97285, temp copy) 5 passed in 4.09/4.10/4.62 s;
                   pre-fix controller (263da5f, temp `git archive`) 3 failed BY ASSERTION (calls == [A] only;
                   `model_error` == 'Failed to create a model') and 2 passed.
                 5. Stay green: tests/test_model_path_reuse.py (5), tests/test_commands_editor.py (16, MEASURED 21
                   passed together in 57.9 s; it is NOT edited), tests/test_model_path.py (model resolution). Full suite
                   is the runner's TEST-CMD rerun; no product file is touched.
                   Wrapper stays local to the test file (no tests/app_helpers.py move).

ALTERNATIVES CONSIDERED  (1) Two real model folders (copy the 68 MB folder into tmp per test): distinct paths/folders,
                   rejected — +1-2 s copy and disk churn per test for no extra proof over a second path string.
                   (2) Relative + absolute via `resolve_model_path` (the item's example): rejected — both resolve to
                   the SAME absolute string, so the wrapper records one path twice and cannot tell A from B by the
                   record, and the relative form breaks in a fail-before worktree (no model folder there).
                   (3) Keep the fake but add one real-model smoke test: rejected by the item (every test uses the real model).

RISK / BLAST RADIUS Only this test file; no product behaviour can change. Must NOT change: controller.py, any other
                   test file, the single `V329REG` token, the model folder in the repo tree. Test cost rises
                   0.4 s → ~4.5 s (6 real loads, budget ≤10 s, MEASURED 4.09-4.62 s). `PATH_B` is the same folder
                   with a trailing separator — if `Model()` ever normalises/validates that string, the test breaks
                   loudly (it would raise), not silently. Vosk now prints ~5 LOG lines per load (6 loads per run).

QUESTION FOR ARCHITECT Is `PATH_B = PATH_A + os.sep` acceptable as the "two path strings for the same model folder",
                   or do you require the relative/absolute pair (which the wrapper cannot distinguish and which breaks
                   in the fail-before worktree, both MEASURED)? My recommendation: keep the trailing-separator pair.

## LESSONS PROPOSED
- A real `vosk.Model('vosk-model-small-en-us-0.15')` load measures 0.49-0.56 s here, so a controller model test can
  afford 1-2 REAL loads (~1 s per retarget test; whole file 4.1-4.6 s) — L69's "~60 s per real load" cost is wrong.
- Two path strings for the ONE real model folder (absolute, and the same + `os.sep`) both load and yield DISTINCT
  `vosk.Model` objects, which is how a test proves "the stored model is the new path's" without a second 68 MB folder.
- In a test that asserts on a list the pre-fix code may leave SHORT (e.g. `wrapper.loaded`), assert
  `len(...) == N` before indexing: `is loaded[1]` fails pre-fix as IndexError, which is not a fail-before assertion.
- Test model paths must come from `model_locator.model_path`, never `app_dir()`-relative: the fail-before worktree has
  no model folder, and a relative path there resolves to the missing worktree folder instead of the main checkout.
```
