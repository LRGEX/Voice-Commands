## Q1 — Does it fix the item completely?

**The four re-run findings: PASS.**
1. Bounce-loop pin — restored `assert _anim_mode == "loop"` / `_anim_frames is _loop_images()` (`tests/test_logo_mark.py:324`, `:307`) plus the full 36-frame cycle test. I mutated `window.py:2692-2696` (removed the loop transition): `test_V3_05_BOUNCE_REG…` **FAILED** `assert 'forward' == 'loop'`, and `test_V3_05_REVERSE_REG…` also failed. PASS.
2. Asset-size guard — `self_test.ASSET_SIZE = (1039,215)` at `self_test.py:127`, checked at `:140-147`. I removed the check in a temp worktree: `test_self_test_rejects_a_wrong_size_logo` **FAILED** `DID NOT RAISE RuntimeError`; good. PASS.
3. `_start_animation` cancel-before-arm — `window.py:2643-2653`. Runner fail-before: 2 live `anim_tick` jobs before → 1 after. PASS. Same cancel shape is in `_start_reverse_morph` (`:2661-2677`) and `anim_tick` (`:2679-2685`).
4. Earlier fixes — reverse morph with `cubic-bezier(.4,0,.2,1)` (`window.py:240-266`, `:2705`), no job after `hide()` (`:2505`, test `:365`), reduced motion jumps to the end shape (`:2505`). PASS.

**But the item is not completely fixed (MAJOR, new):** the OFF "V" arms have no pixel probe. `test_V3_05_TRAY_REG` (`:132`), `test_the_mark_reads_the_same_at_24_and_256_px` (`:164`) and `test_the_logo_draws_the_mark_e…` (`test_ui_shell.py:449`) probe the **dot** (60,88) and body only. I mutated `icons.py:57-59` to `OFF_STROKES = (((60,88),(60,88)),)` (dot only, no arms): all three mark/tray/UI tests **passed** (3 passed). The item's TESTS require "pixel probes: inside the V/bars = transparent cut-out"; the two V arms are unpinned. On the real mark, (46,59)/(74,59) at 64 px and 256 px read alpha 0 while the body centre is opaque, so a one-line probe catches this.

**Commands run:**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **22 passed** (18.25 s).
- `py -3 -m pytest -q -rf tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (49.34 s).
- Loop/size/V mutations above (temp worktrees, removed + pruned).
- Measurement (item WANTED #2): cached swap **0.227 ms/frame**, max 0.458 ms, 36 frames; one-off **61.2 ms** for 54 pre-rendered frames. Not in the builder report, but measured here.

**Test-quality note:** `test_self_test_rejects_a_wrong_size_logo`'s true before-mode is `DID NOT RAISE` (valid), but the saved NEW-TESTS before-run shows it *passing* because the runner copied the product `self_test.py` into the before-tree (filename contains "test"); `test_self_test_rejects_a_garbled_logo`'s before-mode is `AttributeError` on the new `ASSET_SIZE` constant, not the garbled-load behaviour (it pins existing behaviour, acceptable per Gate 1 note 4, but its before-mode does not fit its purpose).

## Q2 — Findings by severity

**Major**
- OFF V arms unpinned (above): a core-logo regression passes the suite.

**Minor**
- Per-frame cost and the loop-disabling mutation output were not pasted in `03-builder.result.md` (Gate 1 note 5 / WANTED #2); evidence exists only in test stdout.
- Full suite reported at **324.77 s**, over `testHygiene.maxSuiteSec = 320`; the new 652-line file adds ~18 s. A hygiene decision is due.
- `test_V3_05_BOUNCE_REG` pins amplitude/loop presence but not the design phase offsets `BAR_OFFSETS = (9,3,-3)`; a wrong phase set passes.
- Re-showing the window while already listening restarts the full V→bars morph (grey V flash ≈0.45 s) because `hide()` cancels the frames (`window.py:2505`) and `show()` starts forward again; not tested.
- `self_test._check_tray` calls `icon_image(COLOURS[listening])` without `on=True`, so it draws the OFF V; harmless (size only).
- Halo rendering has no assertion at all (user-eyeballed only).

## LESSONS PROPOSED
- [runner] Fail-before treats any path containing "test" as a test file: it copied the product `self_test.py`, so the size-guard before-run used fixed code and the new wrong-size test passed pre-fix (04-failbefore: "copied test files: self_test.py"). Copy only `tests/` or `test_*` files.
- A mark's pixel probe must cover **every** stroke of the design: probing one of three strokes (the OFF dot) left the two V arms mutable with the suite green.
- Gate requests to "paste the mutation run" and "report the per-frame cost" are deliverables; prose summaries are not evidence.

VERDICT: REJECT: major — the OFF mark's two V arms have no pixel probe; a dot-only `OFF_STROKES` mutation passes every mark/tray/UI test, though the item requires inside-the-V cut-out probes.
