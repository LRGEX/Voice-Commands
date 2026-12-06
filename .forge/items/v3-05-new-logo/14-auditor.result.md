## Q1 — does it fix the item completely?

**Claim:** `_start_reverse_morph` overwrote `_anim_job` without cancelling the pending forward chain (root cause at `28a01cc:window.py` — old body simply did `self._anim_job = self.root.after(...)`). **PASS** — the fix cancels first (`window.py:2651-2669`). I re-introduced that exact bug in a throwaway worktree (removed the cancel block) and the new test failed at `assert 2 == 1` (`animation_job_ids` saw two live `anim_tick` jobs), so the regression genuinely targets THIS defect on the pause-then-hide path. Product paths check out: `_sync_animation` (2505-2534), `anim_tick` (2669-2693), `_reverse_tick` (2698-2709), `_cancel_animation` (2711), `hide()`/`show()` (640-655) all leave ≤1 job, and error/paused stills keep no timer.

**Caveat on the saved fail-before (`12-failbefore.result.md`):** before commit is the *item base* `70fb832`, so the before-run fails at `assert 0 == 1` (feature absent), **not** the documented “PRE-FIX: 2”. That file alone does not prove the test targets the double-job defect; my mutation above does.

## Test commands + results
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **18 passed** (14.14 s)
- `py -3 -m pytest -q -rf tests/test_ui_shell.py tests/test_self_test.py` → **13 passed, 1 skipped** (18.68 s)
- Temp-worktree reintroduction of the fixed bug → **1 failed** (`test_V3_05_ONE_JOB_REG`, `2 == 1`)
- Temp-worktree mutation “never enter the bounce loop” (`anim_tick` resets index instead of switching to `_loop_images()`) → **18 passed** — uncovered.

## Q2 findings

**MAJOR — the diff deletes the only pin on the bounce loop.** `test_V3_05_REVERSE_REG` dropped `assert window._anim_mode == "loop"` and replaced it with `_anim_job is not None` (`tests/test_logo_mark.py:284-290`). No other test asserts loop mode (`grep _anim_mode tests/` → only the reverse assertions). My mutation that disables the loop entirely (the item’s core “each bar bounces … infinite”) leaves the whole relevant suite green. The assertion did not need to be removed: `assert getattr(window, "_anim_mode", None) == "loop"` still fails at the item base and still passes at `28a01cc`, then reaches the pause assertion. Fix: restore a loop-mode pin (via `getattr` for L18-safety) and pin the transition frame count.

**MINOR — `self_test` asset size check deleted without replacement** (`self_test.py:139-143`). The item only requires “both files load”, so it doesn’t block, but a guard that validated `1039x215` was removed and nothing (before or after) pins asset dimensions.

**MINOR — `_start_animation` still overwrites `_anim_job` without cancelling** (`window.py:2643-2649`). Safe today only because its sole caller tests `_anim_job is None` (`window.py:2524`), and Gate 1 said “each arm cancels the earlier job id”. A future direct call re-introduces the same class of bug; make it self-protecting.

**MINOR — dangling comment** in `ui_theme.py:64` (“color-mix(state 16%…)”) now heads no constants after the `ORB_*` removal.

Scope otherwise clean: only `window.py`, `self_test.py`, `ui_theme.py`, tests; no forbidden paths, no new deps/images, `ORB_*` had no remaining references.

## LESSONS PROPOSED
- [runner] A follow-up fix commit’s fail-before must use the IMMEDIATE parent, not the item base: here the saved before-run failed at `0 jobs` (feature absent), while the defect’s mode is `2 jobs` — the test docstring’s “PRE-FIX: 2” contradicts the artifact. Evidence: `12-failbefore.result.md` before-run `assert 0 == 1`; manual regression at `28a01cc` gives `2 == 1`.
- Keep a pre-existing assertion when relaxing a test for fail-before reachability: `getattr(..., None) == "loop"` preserves it (validated by mutation). Evidence: loop-disabled mutation passes all 18 tests.

VERDICT: REJECT: major — the diff removes the only assertion pinning the bounce loop (`_anim_mode == "loop"`), and a loop-disabling mutation passes the entire relevant suite; also unpself_test asset-size guard removed and `_start_animation` still doesn't cancel-before-arm.
