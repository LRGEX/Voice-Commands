## Audit — v0-03b model in worktree

**Q1 — does it fix the item? PASS.**
Root cause confirmed in the pre-fix tree: `tests/conftest.py:46-48` (pre-fix) built `Model(MODEL_PATH)` where `MODEL_PATH = "vosk-model-small-en-us-0.15"` (`listener.py:44`), a cwd-relative path; `vosk-model-small-en-us-0.15/` is gitignored (`.gitignore:4`, `git check-ignore` confirms), so a fail-before worktree has no model. Post-fix the only loader is `tests/conftest.py:53` → `Model(str(model_path(MODEL_PATH)))`, and `model_locator.model_path` (`model_locator.py:42-56`) tries `<this checkout>/name` first, then `<parent of --git-common-dir>/name`. I verified both branches on the real repo: main checkout prints `.git` (relative → joined at `model_locator.py:33-34`), linked worktree prints the absolute `C:/.../DiscordClipVoice/.git` → fallback resolves to the main checkout's model. Error path names every path tried (`model_locator.py:54-56`, measured: `Vosk model folder 'nope-model' not found; tried <main>\nope-model`).
Sibling sweep for the faulty pattern: `grep -rn "MODEL_PATH\|Model("` — `listener.py:111` and `settings.py` deliberately keep the product-relative path (product runs from its own folder, which holds the model); nothing else in tests loads a model. Item-4 hand proof reproduced by me, independently.

**Commands / results**
- `py -3 -m pytest -q tests/test_model_path.py` → **3 passed** (0.86 s)
- `py -3 -m pytest -q` in the main checkout → **56 passed** (3.52 s)
- `git worktree add --detach -q $TEMP/audit-v03b-wt HEAD` (worktree has no `vosk-model-small-en-us-0.15`, checked) → `py -3 -m pytest -q` there → **56 passed**; in that tree `model_path(...)` printed `C:\Users\n1a1b1\Documents\DiscordClipVoice\vosk-model-small-en-us-0.15`. `git worktree remove --force` done; `git worktree list` shows only the main checkout; `git status` unchanged (only the runner's `.forge` files).

**Test-quality note.** `tests/test_model_path.py` uses real `git init` / `git worktree add --detach` in `tmp_path` and dummy empty model dirs — no git mock, no real model copy. Test (b) is the defect-targeted one: it asserts the worktree *lacks* the folder, then asserts the main path is returned — it fails if the fallback is removed and would catch a re-introduction. Test (a) is a necessary control (local wins), (c) pins the both-paths message. Fail-before (`03-failbefore.result.md`) exited 4 with `ModuleNotFoundError: No module named 'model_locator'`, i.e. "before did not build", not a genuine assertion failure — acceptable under the NEW-CODE convention, but it proves nothing about the *fixture* symptom; the worktree run above is the actual proof. Real-cost proof: none.

**Q2 — findings**
- *minor* — Placement: the resolver landed at the repo root (`model_locator.py`) instead of the suggested `tests/model_path.py`; it is a product-directory module that only tests import (grep: `tests/conftest.py:14`, `tests/test_model_path.py:15`). No runtime impact (Start.bat imports listener only), but it blurs the test/product boundary and is why the fail-before tree died at import.
- *minor* — Nothing pins the wiring `conftest.model → model_path(...)`: reverting `tests/conftest.py:53` to `Model(MODEL_PATH)` would still pass all 56 tests in the main checkout; only a worktree run detects it. A cheap pin (assert the fixture's resolved path was the main checkout's when the local folder is absent) would close it.
- *minor* — `tests/test_model_path.py:36` commits with the machine's global git identity; on a runner without `user.name`/`user.email` the helper fails. Passing `-c user.email=… -c user.name=…` to `commit` would make it hermetic.
- No blocker: diff is exactly 3 files (`model_locator.py`, `tests/conftest.py`, `tests/test_model_path.py`); `git diff df82a2c..c6a7e81 -- listener.py settings.py discord_clip_voice.py CLAUDE.md .forge` is empty, no test weakened or deleted, no new deps, no git/destructive operations beyond the temp worktree I created and removed.

## LESSONS PROPOSED
- A bug inside a session-scoped fixture has no in-suite regression test unless the whole suite runs from a worktree: pin the *wiring* (fixture resolves to the expected path), not just the helper — v0-03b's helper is covered, the one-line call into it is not.
- `[runner]` Fail-before copies only `test`-named paths, so a new top-level helper imported by `tests/conftest.py` is absent in the before tree: the run exits at collection (`ModuleNotFoundError`) instead of the real failure mode, and hides the symptom it was meant to reproduce (v0-03b, 03-failbefore.result.md).

VERDICT: ACCEPT
