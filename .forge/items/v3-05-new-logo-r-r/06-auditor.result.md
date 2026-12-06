## Audit — v3-05-new-logo-r-r

**Q1 — does it fix the item? PASS (implementation) / FAIL (verification of the two visible images).**

Root cause removed on every path: `icons.logo` is gone and has no callers (grep), `breathe`/`orb`/`footer` symbols are gone from product code (grep), and the new paths are coherent:
- Mark E drawn with supersampled mask: `icons.py:83-140` (`draw_mark`/`mark`), OFF V + ON bars `icons.py:53-58`, `.ico` at 256 `icons.py:143-146`.
- Header animation, one job, cancel-before-arm: `window.py:2505` (`_sync_animation`), `2643` (`_start_animation` cancels first), `2661` (`_start_reverse_morph`), `2679` (`anim_tick`), `2580` (`_loop_images`, 36 frames, phases), `2721` (`_cancel_animation`), `2743` (`_show_still`).
- Footer removed: `_build` no `_build_footer`, root grid is 3 rows (`window.py:_build`).
- Assets ship + guards restored: `self_test.py:126-147` (size `1039x215` + load), `:205`; `build_exe.py:85-100` (missing → `SystemExit`), `:131`; installer recursion already present (`installer/VoiceCommands.iss:126`). Assets are tracked (`git ls-files assets`).
- About: `window.py:1133-1190`, image created lazily `:3323`, 77x16 LANCZOS.

Test commands + results (serial, real model/Tk):
- `py -3 -m pytest -q tests/test_logo_mark.py` → **22 passed** (18.7 s).
- `py -3 -m pytest -q tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (54.2 s).
- Fail-before (04-failbefore.result.md): REGRESSION at dev `25225f09` fails by **assert 255 == 0** (old opaque badge), passes at `e4548a5` — right defect, pre-existing `tray.IMAGES` path, not a load error. NEW-TESTS-CMD covers every copied test file.
- Mutations (own temp worktree, removed): dot-only `OFF_STROKES` → 3 failed; loop transition removed → 3 failed; static loop bars (no bounce) → `BOUNCE_REG` failed; `_start_animation` without cancel → `ONE_JOB_REG` failed (2 jobs). Loop/job/asset findings are genuinely pinned.

**Test-quality note — MAJOR:** Neither rendered image is ever read back from its widget. No test reads `mark_label.cget("image")` or `about_logo_label.cget("image")`; tests only inspect the cached objects (`window._mark_image`, `about_developer_image`). Two mutations prove the holes:
- delete `self.mark_label.configure(image=image)` (`window.py:2752`) → **33 passed** (whole `test_logo_mark.py` + `test_ui_shell.py`);
- delete `self.about_logo_label.configure(image=image)` (`window.py:1172`) → the 2 About tests pass.

So the header could render an empty 42 px cell and the About card no logo, with a fully green suite. This is the same class of gap that previously rejected the bounce loop.

**Q2 findings**
- **major** — above (widget-level image wiring unpinned; primary deliverable can silently disappear).
- minor — some new tests' pre-fix mode is generic (`test_the_mark_reads…` AttributeError, `test_V3_05_REVERSE_REG` fails at `_anim_job is not None`); acceptable for new-feature tests, but not evidence for the item defect.
- No scope creep, no new deps, no new committed images beyond the two architect PNGs; dead ORB/footer/breathe references fully removed; asset-size guard restored; one-job and loop pins verified.

I did not run the full suite (read-only role, RL8); touched files above are the evidence.

## LESSONS PROPOSED
- A test for a rendered image must assert the WIDGET holds it (`label.cget("image")` / the bound `PhotoImage`), not only the cached PIL/CTkImage: deleting `configure(image=…)` otherwise passes every test (33 passed here).
- Keep asset-size self-test guards when restoring a removed one: the size assertion (`ASSET_SIZE`) is what makes a garbled/wrong logo a FAIL, not merely "it opened".

VERDICT: REJECT: major — header mark and About logo are never asserted on their widgets; removing `mark_label.configure(image=…)` / `about_logo_label.configure(image=…)` passes all relevant tests (33 passed; About tests 2 passed).
