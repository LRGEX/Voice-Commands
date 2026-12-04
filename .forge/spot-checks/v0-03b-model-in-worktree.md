# Spot check — v0-03b-model-in-worktree (runner-picked, 2026-12-04, after v0-04 accept)

Order followed: symptom → actual diff (df82a2c..c6a7e81) → own verification → packets.

- Root cause (verified at file:line): pre-fix `tests/conftest.py:46-48` loaded `Model(MODEL_PATH)` relative to the
  checkout; `vosk-model-small-en-us-0.15/` is gitignored (`.gitignore`), so a worktree has no model. Confirmed.
- Fix: `model_locator.py` — local folder first, else `git rev-parse --git-common-dir` parent; relative `.git` resolved
  against root; clear FileNotFoundError naming every path. conftest uses it. Product code untouched (grep: only
  conftest imports it).
- Independent proof (Architect, own run): `git worktree add --detach <scratchpad>/spot-wt HEAD` (e3b5a1b) → 0 model
  folders in the worktree → `pytest tests/test_listener.py tests/test_multi_command.py` = 15 passed; worktree removed,
  `git worktree list` = main only.
- Scope: inside the blast radius (test infra only). Deviation: the item suggested a helper under `tests/`; the builder
  put `model_locator.py` at the root. Harmless now (committed in every later base), but it caused L15 for its own
  fail-before (NEW-CODE ModuleNotFoundError, graded correctly).
- Regression: `tests/test_model_path.py` uses REAL git repos + a real linked worktree in tmp_path → targets the bug.
- Packets vs diff: builder's hand proof (56 passed in a model-less worktree) matches my 15/15 model-test run.
  No omission or misstatement found.
- Leaks: none.
- Observation (not a leak, v0-04): NEW-CODE regression tests reach new modules through `tests/app_helpers.py`, which
  turns a missing module into `pytest.fail("… not built yet")`, so fail-before grades "ok" instead of
  "NEW-CODE: before did not build". Equivalent for a new module; the auditor's L-note asks to log the swallowed
  exception so a real syntax error stays visible. Process fix: lesson L20.
