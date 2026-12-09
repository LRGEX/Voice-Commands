```
ITEM / TIER       v3-29b-real-vosk-test-r · Tier 1 · KIND code · TEST-ONLY (R20) · record `dfd108c` judged fresh
SYMPTOM           MEASURED: `py -3 -m pytest -q tests/test_model_path_reuse.py` (dev) → "5 passed in 0.44s"; a real
                  vosk load costs 0.48 s here, so no real model is built. The file swaps `controller.Model` for a pure fake
                  (tests/test_model_path_reuse.py:57-58) returning `types.SimpleNamespace(tag=path)` (:45) and asserts
                  `.tag` (:84,:106,:152). MEASURED real-load cost: `Model(BASE)` 0.48 s, `Model(BASE+os.sep)` 0.47 s,
                  two loads = distinct objects (temp script).
ROOT CAUSE        MEASURED: the fake documents the controller's own bookkeeping, not the object it holds. Mutation on
                  dev's controller.py:1064 success branch, `self._model = types.SimpleNamespace(tag=model_path)` instead
                  of the real model → dev test file: 5 passed (exit 0), blind; record test file: 4 failed / 1 passed
                  (exit 1). Mechanism: the fake's return value IS the tagged namespace, so "stored model is for path B"
                  degrades to "the controller kept a string". The project pattern is a wrapper over the REAL model
                  (tests/test_commands_editor.py:495 SlowModel, :627 FlakyModel) — the record `dfd108c` follows it
                  (`RealModelLoad(controller_module.Model)` captured before monkeypatch, record:68-72; real load at :51).
                  Record verified in a sandbox (`git archive dfd108c` + model folder copied, outside the repo):
                  5 passed in 4.32/4.42/4.43 s (3 runs, budget 10 s).
INVESTIGATOR AGREEMENT   "single investigator"
PLAN + TEST RADIUS 1. Take `git show dfd108c:tests/test_model_path_reuse.py` (one file, M; no product/app_helpers change).
                  2. PATH_A = absolute model folder, PATH_B = same + os.sep (record:22-24); both really load (measured),
                     so A/B are told apart by the recorded path only.
                  3. Keep the identity pins (`controller.model is load.loaded[1]`, `is not loaded[0]`, record:96-99,118-121,
                     146-147,165-170) — a stale or fabricated model fails them (measured above).
                  4. One hardening: add `assert load.started[PATH_A].wait(5.0)` before `assert load.calls == [PATH_A]`
                     (record:165). `_request_model` returns right after `thread.start()`, so that assert can read `[]`
                     (HYPOTHESIS: latent race, 12/12 single-test runs passed; the dev file has the same pattern at :145).
                  5. REGRESSION: none (test-only fix) — the result must quote the fresh proof: record test on pre-fix product
                     code `263da5f` → exit 1, "3 failed, 2 passed" (V329REG, failed-load, `_load_model`; AssertionError ×6,
                     no load/import error), and the fabricated-model mutation (dev 5 passed vs record 4 failed).
                     Must stay green: tests/test_commands_editor.py, tests/test_model_path.py, tests/test_suite_hygiene.py.
                     Suite cost +~4 s of the 560 s budget (runner.config.json testHygiene).
ALTERNATIVES CONSIDERED   1. Two real model FOLDERS (copy the 68 MB tree into tmp_path): rejected — ~0.5 s/load either way, but
                     it copies 68 MB per test run and would need a temp write the model_locator does not cover; two strings
                     for the ONE folder prove the same path-keying with zero copying (record:22-24).
                     2. A shared wrapper in tests/app_helpers.py: rejected — only this file needs it; keeping it local leaves
                     `test_commands_editor.py`/`SlowModel` untouched (SCOPE's condition).
RISK / BLAST RADIUS       Only the test file changes; the mocked seam is `controller.Model` (controller.py:42,1039), so the
                  real load path is exercised. Each test keeps up to 2 live vosk.Models in `load.loaded` plus the session
                  `model` fixture (memory only). Import-time `model_locator.model_path(MODEL_PATH)` means a tree with no
                  model and no git common dir fails at collection; a linked worktree still falls back to the main checkout
                  (pinned by tests/test_model_path.py:59). Must NOT change: controller.py, app_helpers/SlowModel/FlakyModel,
                  the `V329REG` token staying on exactly one test.
QUESTION FOR ARCHITECT   none
```

## LESSONS PROPOSED
- A fake `controller.Model` cannot see a controller that fabricates a stand-in: storing `SimpleNamespace(tag=model_path)` kept the fake tests green (5 passed) while the real-model wrapper failed 4/5. Cheap proof: `git archive <sha>` into OS temp + copy the model folder, then same test file against an old `controller.py`.
- On Windows, `py -3` cannot open Git Bash's `/tmp/...` paths (it resolves them to `C:\tmp`): pass `cygpath -w` to the Python side or the heredoc script silently fails (a mutation went unapplied and both runs "passed" once).
