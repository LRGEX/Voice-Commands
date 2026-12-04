ITEM: v0-03b model in worktree — the test `model` fixture finds the gitignored Vosk model from any git worktree of this repo, so the runner's fail-before runs are real
TIER: 0
KIND: code
NEW-CODE: true
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured, v0-03 auditor + 04-failbefore.result.md):
`vosk-model-small-en-us-0.15/` is gitignored, and `tests/conftest.py:46-48` loads `Model(MODEL_PATH)` with the
relative path. The runner's fail-before runs the suite in a temporary `git worktree` at the pre-build commit; that
worktree has no model folder, so every model test dies in the fixture ("Failed to create a model"). Fail-before then
counts that as "the test fails before the fix", which proves nothing about the bug (lesson L13).

SCOPE:
1. A small resolver used ONLY by the tests (e.g. `tests/model_path.py` or a function in `tests/conftest.py`):
   - if `MODEL_PATH` (relative to the repo root of the current checkout) exists → use it (today's behaviour);
   - else find the MAIN checkout with `git rev-parse --git-common-dir` (its parent folder is the main repo root) and use
     `<main root>/vosk-model-small-en-us-0.15` when it exists;
   - else fail with a clear message naming both paths tried.
   Cite the git docs for `--git-common-dir`.
2. The `model` fixture uses the resolver. Product code (`listener.py`, `settings.py`) is NOT changed.
3. Tests of the resolver with REAL git in `tmp_path`: (a) a repo with the model folder → that path; (b) a `git worktree`
   of a repo whose MAIN checkout has a (dummy, empty-dir) model folder and the worktree does not → the main path;
   (c) neither → the clear error. Use a dummy directory for the model in these tests; do not copy the real model.
4. Prove it by hand once and write the result: create a temporary `git worktree` of THIS repo at HEAD outside the
   repo folder, run `py -3 -m pytest -q` in it → all tests pass using the main repo's model; then remove the worktree
   (`git worktree remove`) and confirm `git worktree list` shows only the main checkout.

OUT OF SCOPE: product code, the model folder itself (protected), runner config.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. Put proposed CLAUDE.md wording in
the result under "DOCS FOR ARCHITECT".

RULES: real git, no mocks of git; never run the real mic listener or send real keys; lessons L1–L13.
