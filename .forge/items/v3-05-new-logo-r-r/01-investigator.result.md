```
ITEM / TIER
v3-05-new-logo-r-r (re-run 2 of v3-05-new-logo) / Tier 2 — code (NO PRE-FIX: baseline = dev)

SYMPTOM
Not a product defect. The -r item escalated "test cannot fail" because its PRE-FIX (252c5ba) already
drew mark E. Measured on a temp `git archive` of dev (25225f0), record test file copied in:
  py -3 -m pytest -q -rf tests/test_logo_mark.py -k V3_05_TRAY_REG
  → 1 failed: tests/test_logo_mark.py:149  `assert 255 == 0`  (old badge pill, not a cut-out).
Same selection on the record (73e0487) → 1 passed; whole file → 22 passed (17.7 s).

ROOT CAUSE
Item-configuration error, not a code fault: PRE-FIX pointed at an implementation commit that already
had the feature, so the fail-before was vacuous. Against the real baseline (dev) the feature is absent
(dev icons.py = v2 pill, 93 lines vs record 179). The record 73e0487 already carries every -r audit fix
(all MEASURED in temp copies):
- V arms pinned: tray probes (46,59)/(74,59) at tests/test_logo_mark.py:153-160, ui_shell:461;
  dot-only OFF_STROKES mutation → 2 failed (TRAY_REG, 24/256 px), 20 passed.
- Bounce loop pinned: test_V3_05_BOUNCE_REG:332 asserts `_anim_mode == "loop"`, `_anim_frames is
  _loop_images()`, all 36 frames, BAR_OFFSETS==(9,3,-3), halo ring; loop-disabling mutation in anim_tick
  → 2 failed (BOUNCE_REG, REVERSE_REG), 20 passed.
- One job: window.py:2643 `_start_animation` cancels before arming; sequence test :385; zero after hide.
- Asset size guard restored: self_test.py:127 `ASSET_SIZE=(1039,215)`, checked :143; tests :649/:661.
- Reverse morph + cubic-bezier: window.py:2661, `morph_ease` :269.
  Record NEW-TESTS (5 files) → 64 passed, 1 skipped (68.6 s). No new code needed.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- Apply the 12 files in `git diff --name-status dev 73e0487` (minus .forge): icons.py, window.py, tray.py,
  ui_theme.py, self_test.py, build_exe.py, BUILD.md + 5 test files. No new code.
- REGRESSION: `test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark` in
  tests/test_logo_mark.py; run `py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG`
  (fails on dev: `assert 255 == 0`).
- NEW-TESTS-CMD: tests/test_logo_mark.py, test_tray.py, test_ui_shell.py, test_window.py, test_self_test.py
  (the copied files); keep them green, builder runs the full suite once.
- Re-paste in the result: dot-only OFF_STROKES → 2 fail; loop-disabling → 2 fail (evidence above).
- Per-frame (MEASURED): 69.8 ms one-off for 54 pre-rendered frames, 0.102 ms/frame cached (max 0.143),
  ≤ the 50 ms / 20 fps budget. Bounce cut-outs m1 8–16, m2 12–26, m3 8–16 px (full 16.1/26.0/16.1).

ALTERNATIVES CONSIDERED
- Pin the loop only with `_anim_mode == "loop"`: rejected — a mutation that keeps the frames but freezes
  the bars passes it; the BOUNCE test measures per-bar heights.
- Pin by pixel-equality against recomputed draw_mark math: rejected — re-implements production math in the
  test (tautology) and is AA-fragile.

RISK / BLAST RADIUS
Only the header animation scheduler, self-test asset check and build copy step. Must NOT change: mark
geometry/colours, tray stills/tooltip, footer removal, About logo, timer predicate (visible+listening+not
minimised, one job), reduced motion. Leftover minors in the record (not blockers): dead `ui_theme.py:64-65`
colour-mix comment (ORB_* gone); per-frame test uses an absolute ms bound (500x margin); full suite
320.29 s at the 320 s hygiene limit.

QUESTION FOR ARCHITECT
Should the builder also clean the two leftover minors in the record (delete the dead `ui_theme.py:64`
comment; keep or convert the absolute per-frame bound), or leave them so the diff equals 73e0487?

## LESSONS PROPOSED
- A re-run item's PRE-FIX must point at the PRODUCT baseline, never the previous attempt: otherwise the
  fail-before run is vacuous (measured: tray REG passed at 252c5ba, but fails at dev with `255 != 0`).
- [runner] Fail-before copies any path containing "test" (here the product `self_test.py`), so a
  product-side guard's before-run can silently use fixed code; keep REGRESSION on a test file the runner
  copies from the change (evidence: 08-failbefore "copied test files: self_test.py").
```
