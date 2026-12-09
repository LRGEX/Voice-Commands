## What changed
- `tests/test_model_path_reuse.py` (only file, +93/−76): replaced the pure fake `FakeModelFactory` (tagged `SimpleNamespace`) with `RealModelLoad`, a wrapper over the **real** `vosk.Model` (the `SlowModel`/`FlakyModel` pattern): it records every path, may hold a load on the test's `threading.Event` (no sleeps), and keeps the object it really built.
- A and B are two strings for the ONE real model folder — `BASE = model_locator.model_path(MODEL_PATH)` and `BASE + os.sep` — so the recorded path tells them apart; every stored-model assertion is `controller.model is load.loaded[i]` (plus `is not load.loaded[0]` for the superseded load), i.e. the real load for that path. Failed-load test uses a real missing folder (`tmp_path/"no-model-here"`), not a fake failure. Injected-model test injects the real session `model` fixture. All 5 test names kept; `V329REG` stays on exactly one test.

## Test radius (exit codes checked)
- `py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG` → 1 passed, 4 deselected (1.65 s)
- `py -3 -m pytest -q tests/test_model_path_reuse.py` → 5 passed (4.24 s and 4.42 s; budget ≤10 s)
- `py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_model_path.py` → 28 passed (57.84 s)
- full suite `py -3 -m pytest -q` → 596 passed, 2 skipped (680.41 s). No typecheck exists in this project.

## Fail-before warning (structural, measured in the packet)
This item's defect is test-only, and the item base **3e97285 already holds v3-29's product fix**; `failbefore.ts` copies the changed test file onto that base, so the packet's own measurement ("rebuilt file at HEAD 3e97285: 5 passed") predicts the runner's verdict `test cannot fail`. The packet's pre-fix base (`263da5f`, where the rebuild fails 3× by assertion) predates the product fix, not the item base. The legal TEST-ONLY route is refused at TIER 0 (`src/item.ts`: "TEST-ONLY: true is only valid with TIER 1 or 2"). Recommendation: accept this commit by hand, or re-queue from a base without `dfd108c` as TIER 1/2 with `TEST-ONLY: true`.

## LESSONS PROPOSED
- A real `vosk.Model` load measures 0.49-0.56 s, not L69's ~60 s: a controller model-path test can afford 5-6 real loads (whole file 4.2-4.6 s, budget 10 s).
- Two path strings for the ONE model folder (absolute, and the same + `os.sep`) both load and give DISTINCT `vosk.Model` objects — enough to prove "the stored model is the new path's" without a second copy.
- Assert `len(wrapper.loaded) == N` before indexing it: `is loaded[1]` fails pre-fix as IndexError, which is not a valid fail-before assertion.
- Test model paths come from `model_locator.model_path`, never `app_dir()`-relative: a fail-before worktree has no model folder, so a relative path resolves to that missing folder.
- [runner] A test-only defect at TIER 0 cannot pass fail-before (the base already has the right product code; the copied fixed test passes) and `TEST-ONLY: true` is refused below TIER 1 (`src/item.ts`) — such an item needs TIER 1|2 + TEST-ONLY, or a base that predates the product fix.

REGRESSION: test_a_load_for_another_path_is_never_reused_V329REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py
DONE dfd108c
