Repo untouched (`git status` identical to before I started). Packet:

```
ITEM / TIER
v0-03b model in worktree · TIER 0 · KIND code (NEW-CODE: true)

SYMPTOM            MEASURED. Pre-fix suite in a worktree at HEAD (df82a2c) with no model folder:
                   `py -3 -m pytest -q` -> "40 passed, 1 warning, 13 errors in 0.87s", exit 1,
                   13 errors = "Exception: Failed to create a model" (2 mention lines each, grep=26).
                   Ran twice: `git archive HEAD | tar -x` copy and a real `git worktree` of a local
                   clone (both in OS temp; project repo never written).

ROOT CAUSE         MEASURED:
                   1. tests/conftest.py:46-48 `return Model(MODEL_PATH)` with the CWD-relative
                      listener.py:44 `MODEL_PATH = "vosk-model-small-en-us-0.15"`, gitignored
                      (.gitignore:4). A runner before-worktree (os.tmpdir/forge-failbefore-*/w) has
                      no such folder -> every model-fixture test dies in the fixture.
                   2. The mechanism the fix must use, measured with git 2.55.0.windows.3 in a real
                      linked worktree: `git rev-parse --git-common-dir` -> absolute
                      `<main>/.git` (from the worktree root AND a subdir); in the MAIN checkout it
                      prints `.git` (relative) -> join to the start dir. Parent = main root.
                      Docs: https://git-scm.com/docs/git-rev-parse#Documentation/git-rev-parse.txt---git-common-dir
                      (`--path-format=absolute` needs git >= 2.31).
                   3. The item as literally scoped (resolver under tests/) CANNOT be fail-before-tested:
                      fail-before copies every ADDED/CHANGED copy-rule test path into the before
                      worktree (failbefore.ts:352-360 `--diff-filter=AM`, :254-258 copyFileSync; rule
                      :314-322 = test/tests/__tests__/spec segment or `test_*.py`). pytest's default
                      python_files is a subset of that rule, so every collectible test file is copied
                      -> the fix is present pre-fix. MEASURED: a naive w/tests/model_path.py resolver
                      copied into the before worktree gave "56 passed", exit 0 = the runner's
                      "test cannot fail (REGRESSION-CMD passed at the pre-fix commit)" escalation.
                   4. With the resolver OUTSIDE tests/ (uncopied), the same before-tree fails:
                      exit 4, "ImportError while loading conftest 'tests/conftest.py' … from
                      model_locator import model_path / E ModuleNotFoundError: No module named
                      'model_locator'" -> names the project pattern `ModuleNotFoundError`
                      (.forge/runner.config.json failBefore.loadErrorPatterns) -> NEW-CODE:
                      "before did not build". The positive side was measured too: that worktree,
                      with the resolver, ran "56 passed" (model loaded from the main checkout).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS 1. NEW `model_locator.py` at the REPO ROOT (test support; nothing in
                   listener.py/settings.py imports it): `model_path(name, root=REPO_ROOT)`:
                   local `root/name` first (today's behaviour) -> else `git -C root rev-parse
                   --git-common-dir` (subprocess, timeout, relative output joined to root) -> its
                   parent -> `<main>/<name>` if it is a dir -> else FileNotFoundError naming every
                   path tried (dedupe: in the main checkout the two coincide).
                   2. tests/conftest.py: replace `Model(MODEL_PATH)` with `Model(str(model_path(MODEL_PATH)))`
                   (name still comes from listener.MODEL_PATH). No other conftest change.
                   3. NEW tests/test_model_path.py: real `git init`/`commit`/`worktree add --detach`
                   in tmp_path, dummy empty model dirs (never the real model):
                   `test_model_path_ROOT_uses_this_checkout`,
                   `test_model_path_ROOT_worktree_falls_back_to_main_checkout`,
                   `test_model_path_ROOT_missing_names_both_paths`.
                   REGRESSION: test_model_path_ROOT_worktree_falls_back_to_main_checkout ·
                   tests/test_model_path.py · `py -3 -m pytest -q` (repo root).
                   KIND code. NOTE: its pre-fix failure is the NEW-CODE load error of 4), not an
                   assertion — unavoidable (3) — see QUESTION.
                   4. Hand proof (SCOPE 4, builder, in THIS repo): `git worktree add --detach
                   <temp>/dcw-wt HEAD`, `py -3 -m pytest -q` there -> 56 passed; `git worktree
                   remove`; `git worktree list` shows only the main checkout. Measured on a clone:
                   56 passed, so the model really resolves across checkouts.
                   Must stay green: all 53 existing tests — tests/test_listener.py (5 use the
                   `model` fixture), tests/test_multi_command.py (8), tests/test_settings.py (40 of
                   the 53 run without the fixture). No new dependency.

ALTERNATIVES CONSIDERED 1. Keep `tests/model_path.py` as the item literally says (everything under
                   tests/): rejected — MEASURED "56 passed" in the before worktree, i.e. the runner
                   reports "test cannot fail" and escalates; the item becomes unlandable.
                   2. Add `failBefore.testPaths` to runner config so `tests/conftest.py` is not
                   copied: rejected — runner config is OUT OF SCOPE, and it changes the copy rule for
                   every future item's fail-before; the before-run would still fail by ImportError.
                   3. `pytest.skip` in the fixture when the model is absent: rejected — a skipped
                   before-run is exit 0 ("test cannot fail") and a genuinely missing model in the
                   main repo would silently skip 13 real tests.

RISK / BLAST RADIUS The session-scoped `model` fixture may now load a model from the main checkout;
                   every model test's behaviour is unchanged once loaded (measured: same 53 tests,
                   green). A stale model inside a worktree still wins (today's behaviour). Must NOT
                   change: recognition logic, key sending, settings validation, the conftest IO/
                   APPDATA guards, and `Model(MODEL_PATH)` semantics for non-worktree checkouts.
                   `model_locator.py` must never be imported by product code.

QUESTION FOR ARCHITECT Do you approve the resolver at the repo root (`model_locator.py`) instead of
                   `tests/model_path.py`? That is the only shape that keeps fail-before honest
                   (measured: in-tests/ = "test cannot fail" escalation), but it contradicts the
                   item's letter, and it also means the REGRESSION test's pre-fix failure is a named
                   ModuleNotFoundError (NEW-CODE "before did not build"), never an assertion.

## LESSONS PROPOSED
- [runner] fail-before copies ADDED/CHANGED test paths into the before tree (failbefore.ts:352-360, 254-258; rule :314-322 = test-dir segments or `test_*.py`), which covers every pytest-collectible file — so a fix living entirely under `tests/` makes the before-run PASS ("test cannot fail"). Put the helper in a non-test path; the before-run then fails with a NAMED ModuleNotFoundError. Evidence: v0-03b, 56 passed vs exit 4 ModuleNotFoundError, both in a worktree at HEAD.
- `git rev-parse --git-common-dir` prints the MAIN checkout's `.git` (already absolute) from any linked worktree, but `.git` (relative) in the main checkout itself; its parent is the main root. Recommended over `--git-dir` (per-worktree). git 2.55 measured; `--path-format=absolute` needs git >= 2.31.
- The runner's before-worktree has no gitignored model: 13 model tests error "Failed to create a model" (40 passed, exit 1). The same worktree with the resolver runs 56 passed — that pair is the real proof for L13-style item.
```
