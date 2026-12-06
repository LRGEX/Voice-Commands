## What changed
Reused record `73e0487` (12 files, minus `.forge`): `icons.py` (Pillow mark E: grey V / green bars / red error V, .ico + tray + window), `window.py` (header mark, 20 fps pre-rendered morph → bounce+halo loop → cubic-bezier reverse on pause, one job only while visible+listening, reduced motion, footer removed, About “Developed by” + 16 px CTkImage), `tray.py`, `ui_theme.py`, `self_test.py` (`OK assets`, 1039×215 size guard), `build_exe.py` (fails without `assets/`, copies it), `BUILD.md`, and 5 test files.

Gate 1 cleanup: removed the dead `color-mix` comment in `ui_theme.py`; replaced the absolute-ms per-frame assertion with a deterministic pin — every morph/loop/reverse frame shown is a pre-rendered cached object (54 frames) and `icons.draw_mark` is never called after warm-up; cost printed only as evidence.

## Test radius
- `py -3 -m pytest -q -rf` → **336 passed, 2 skipped**, 320.27 s (serial).
- Copied test files → **64 passed, 1 skipped**, 73.29 s.
- Mutation proofs (temp worktree, removed + pruned):
  - dot-only `OFF_STROKES` → **2 failed**: `test_V3_05_TRAY_REG…`, `test_the_mark_reads_the_same_at_24_and_256_px`.
  - loop-disabled in `anim_tick` → **2 failed**: `test_V3_05_BOUNCE_REG…`, `test_V3_05_REVERSE_REG…`.
- Fail-before on `dev` (investigator, record test copied): `tests/test_logo_mark.py:149: assert 255 == 0` → 1 failed.
- Per-frame evidence: 65.9 ms one-off for 54 frames; cached tick 2.415 ms mean, 4.767 ms max (54 ticks) — under the 50 ms budget.
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB; exe `--self-test --report` → `OK assets -- 2 logo(s) in …\dist\VoiceCommands\assets`, `RESULT: ok`, exit 0.

## Findings
- MAJOR bounce loop: pinned by `test_V3_05_BOUNCE_REG…` (mode, cache identity, 36 frames, per-bar cut-out heights/phases, halo); loop-off mutation fails it.
- `self_test.py` asset-size guard restored (`ASSET_SIZE=(1039,215)`); wrong/garbled/missing → raises/FAIL, tests green.
- `_start_animation` cancels before arming; one-job and zero-after-hide sequences green.
- Reverse morph + cubic-bezier retained; REGRESSION fails on `dev` by assertion (not load error); NEW-TESTS covers all five copied files.

REGRESSION: test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py
DONE e4548a5
