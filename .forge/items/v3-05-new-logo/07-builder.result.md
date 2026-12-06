## Result

**What changed**
- `window.py`: added `cubic_bezier()` / `morph_ease()` (cubic-bezier(.4,0,.2,1)); cached `_unmorph_images()`; new `_start_reverse_morph()` + `_reverse_tick()`. A visible pause now morphs the ON bars back to the OFF V over 9 frames, then shows the still V. Forward morph uses the same easing. `_sync_animation()` keeps one job, aborts the reverse on hide/minimise/error, and starts forward again if listening resumes mid-reverse. Added the missing `_assert_main_thread()` guard to `_reverse_tick`.
- `tests/test_logo_mark.py`: pause tests now assert the reverse morph; added `test_V3_05_REVERSE_REG...` (regression) and `test_the_morph_uses_the_design_cubic_bezier`; cost test warms the reverse frames too.
- Header mark remains 34 px in the 42 px cell; halo 28.9 → 42.5 px (clipped only at near-zero alpha).

**Test radius**
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → 16 passed.
- Radius `test_ui_shell, test_window, test_tray, test_self_test, test_activity, test_window_responsiveness, test_packaging` → 88 passed, 1 skipped.
- Full `py -3 -m pytest -q -rf` → 330 passed, 2 skipped, 0 failed (340 s).
- Intermediate full run caught `test_the_apply_never_touches_tk_from_the_worker_thread` (`_reverse_tick` unguarded); fixed with `_assert_main_thread`, then full green.
- After-build: `py -3 build_exe.py` → 177 MB; exe `--self-test` → exit 0, `RESULT: ok`, `OK assets -- 2 logo(s) in ...\dist\VoiceCommands\assets`.

**Per-finding replies (correction)**
1. REJECT — ON→OFF reverse morph missing: **fixed** (`_unmorph_images`, `_start_reverse_morph`, `_reverse_tick`).
2. REJECT — cubic-bezier easing missing: **fixed** for both directions (`morph_ease`), pinned by test.
3. REJECT — pause test encoded the snap: **fixed** (tests now assert reverse job then still V within 9 ticks).
4. Minor 1 (fps cap untested): not changed — non-blocking audit note.
5. Minor 2 (loose cost ceiling): not changed — non-blocking; cost still printed.
6. Minor 3/4 (self-test FAIL/one-PNG coverage): not changed — non-blocking; prior tests cover the guard and copy step.
7. Minor 5 (`copy_assets` after build): not changed — item only requires build failure.
8. Minor 6 (stale comments/dead ORB colours): not changed — style-only, outside this defect.
9. Minor 7/8 (self-test exact size; visual approximations): not changed — non-blocking; user judges the look.

## LESSONS PROPOSED
- A “no timer while paused” pin must allow a finite design morph: assert the reverse chain ends within `ANIM_MORPH_FRAMES` and leaves `_anim_job is None` on the final tick, otherwise the test locks in a snap.

NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py
REGRESSION: V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_REVERSE_REG
DONE 28a01cc
