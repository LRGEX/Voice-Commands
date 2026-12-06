## Result

Reused the record code (c9b8df9, 28a01cc, 252c5ba) onto this branch, then closed all four open findings.

**What changed**
- `window.py`: `_start_animation` now cancels any pending `after` job before arming — exactly like `_start_reverse_morph`.
- `self_test.py`: restored `ASSET_SIZE = (1039, 215)`; `_check_assets` now raises on a wrong-size PNG and keeps `OK assets`.
- `tests/test_logo_mark.py`:
  - extended `test_V3_05_ONE_JOB_REG…` with a direct second `_start_animation()` → exactly 1 Tk job (pre-fix: 2).
  - restored `_anim_mode == "loop"` / `_anim_frames is _loop_images()` in the reverse test.
  - new `test_V3_05_BOUNCE_REG…`: after the forward morph, drives one full 36-frame cycle, asserts every loop frame is shown, and measures each bar’s cut-out height. Measured: m1 8–16 px, m2 12–26 px, m3 8–16 px (full 16.1 / 26.0 / 16.1 px).
  - new five-action sequence test: pause → resume → theme change → hide → show, asserting ≤1 job throughout and zero after hide.
  - new wrong-size and garbled-PNG self-test tests.

**Per-finding replies**
1. **MAJOR bounce loop unpinned** — fixed: old assertion restored + full-cycle bounce test. Pre-fix mode: the loop existed at 252c5ba, so the guard is the mutation proof; disabling the loop now fails `test_V3_05_BOUNCE_REG…` (`assert _anim_frames is _loop_images()`).
2. **Asset-size guard removed** — fixed: exact 1039x215 check restored; wrong-size and garbled tests added. Pre-fix: a 10x10 PNG passed, now raises `RuntimeError`.
3. **`_start_animation` did not cancel-before-arm** — fixed. Pre-fix: two live jobs; the extended REGRESSION test asserts one and fails before.
4. **Earlier fixes intact** — reverse morph with `cubic-bezier(.4,0,.2,1)`, no timer after `hide()`, reduced-motion end shape: all still green; the REGRESSION test’s pre-fix mode is the measured 2-job double arm, not a missing attribute.

**Test radius**
- Focused five files: `py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py` → **64 passed, 1 skipped** (69.63 s).
- Full suite: `py -3 -m pytest -q -rf` → **336 passed, 2 skipped** (324.77 s), no failures.
- Mutation proof (throwaway worktree, loop wraps onto morph frames): `test_V3_05_BOUNCE_REG…` **FAILED** by assertion; worktree removed and pruned.
- Build: `py -3 build_exe.py` succeeded; exe `--self-test` exit 0 with:
  `OK assets -- 2 logo(s) in ...\dist\VoiceCommands\assets`
  `RESULT: ok`

**Docs for Architect:** none. Per Gate 1, `build_exe.py` was left unchanged (size check lives in `--self-test`).

## LESSONS PROPOSED
- A “removed assertion” audit finding is not fixed by adding a sibling test: restore the pin where the old one was, or a loop-disabling mutation stays invisible (measured previously 18/18 green).
- When fixing overwrite-without-cancel, grep every scheduling site: `_start_reverse_morph` was fixed while `_start_animation` kept the same shape two functions above.

REGRESSION: test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_logo_mark.py -k V3_05_ONE_JOB_REG
NEW-TESTS-CMD: py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py
DONE 6b01927
