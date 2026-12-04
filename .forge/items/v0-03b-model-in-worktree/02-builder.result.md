Done. Report:

## What changed
| File | Why |
|---|---|
| `model_locator.py` (new, repo root) | `model_path(name, root=REPO_ROOT)`: local `<root>/<name>` first (today's behaviour) → else `git rev-parse --git-common-dir` (docs: <https://git-scm.com/docs/git-rev-parse#Documentation/git-rev-parse.txt---git-common-dir>, cited in the module docstring; parent = main checkout root; relative only in the main checkout) → `<main>/<name>` if a dir → else `FileNotFoundError` naming every path tried. Test support only; `listener.py`/`settings.py` unchanged and neither imports it. Outside `tests/` on purpose: fail-before copies added/changed test paths, so an in-`tests/` resolver is present pre-fix ("test cannot fail"). |
| `tests/conftest.py` | `model` fixture: `Model(MODEL_PATH)` → `Model(str(model_path(MODEL_PATH)))` (+ docstring note). No other conftest change; IO/APPDATA guards untouched. |
| `tests/test_model_path.py` (new) | Real `git init`/`commit`/`worktree add --detach` in `tmp_path`, dummy empty model dirs: local-checkout, worktree→main fallback (labelled REGRESSION), neither→error naming both paths. |

## Test radius
- `py -3 -m pytest -q tests/test_model_path.py -k …_REG` → 1 passed, 2 deselected (exit 0)
- `py -3 -m pytest -q` (full suite, once, after fix) → **56 passed**, exit 0 (53 pre-existing + 3 new; nothing red)
- Hand proof (SCOPE 4, this repo): `git worktree add --detach <tmp>/dcw-wt HEAD` → worktree had **no** model folder; `py -3 -m pytest -q` there → **56 passed, exit 0** (`--git-common-dir` → `C:/Users/n1a1b1/Documents/DiscordClipVoice/.git`, resolver → main model). `git worktree remove --force` + `git worktree list` → only the main checkout; `.git/worktrees` gone; tracked tree clean.

## DOCS FOR ARCHITECT (CLAUDE.md — I must not edit it)
Add to "Files": `- model_locator.py: test support only — finds the Vosk model from any checkout (a git worktree has no gitignored model, so it falls back to the main checkout via git rev-parse --git-common-dir). tests/conftest.py's model fixture uses it; product code never imports it.`

## LESSONS PROPOSED
- [runner] The copy rule (`isCopiedTestPath`) also copies `tests/conftest.py` (test-dir segment), so a fix in a conftest makes the pre-fix run pass; a fixture helper needed by a REGRESSION test must live outside test paths, which forces a NEW-CODE load-error before-run. Evidence: v0-03b, in-`tests/` = 56 passed pre-fix; root module = exit 4 `ModuleNotFoundError` (waived by `NEW-CODE: true`).
- A `--git-common-dir` resolver keeps "a stale model in the worktree wins" behaviour by checking the local folder first — pin that order with the local-checkout test, or the fallback silently becomes the default.

REGRESSION: test_model_path_ROOT_worktree_falls_back_to_main_checkout_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_model_path.py -k test_model_path_ROOT_worktree_falls_back_to_main_checkout_REG
DONE c6a7e81
