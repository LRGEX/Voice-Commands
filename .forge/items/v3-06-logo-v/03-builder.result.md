All green. Final report:

**What changed (commit `f8b9f8c`, tree clean):**
- `icons.py` — `mark(size, colour, on=False)` → `mark(size, colour)` always drawing `OFF_STROKES` (the V); `write_ico` drops `on=True`; docstrings/comments updated (`OK` comment, `mark` docstring).
- `tray.py` — `icon_image(colour, on=False)` → `icon_image(colour)`; `IMAGES` builds all three states as the V; module docstring ("green bars while listening" → green V, user I41/I42) and `COLOURS` comment updated.
- `self_test.py:120` — dropped `on=True` (the approved 1-line re-scope; only caller outside icons/tray, keeps `--self-test` green).
- `tests/test_logo_mark.py` — replaced `test_V3_05_TRAY_REG_…_green_bars_mark` with **`test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark`**: full V probe set (both arms (46,59)/(74,59), dot (60,88), outer-bar (36,60) alpha + colour pin (31,60), centre (60,60), per-state body) across listening/paused/error, plus the .ico at 256 (arms, dot, bar slot, centre, green body — all measured exact) and 24 px (arms `< 32`, body (16,60), per measured LANCZOS tolerances); `test_the_mark_reads_the_same_at_24_and_256_px` now probes the V in both colours (no `on=`).
- `tests/test_ui_shell.py` — logo test: `on=True` + bar probes → V probes (arms/dot/bar-slot/centre/body at 256 px).

**Removed `on`:** parameter of `icons.mark`, parameter of `tray.icon_image`; kwargs dropped at `icons.write_ico`, `tray.IMAGES`, `self_test._check_tray`, and the two tests. Grep confirms no other caller (`window.py` uses `draw_mark` + explicit strokes only). Header animation, `window.py`, `build_exe.py`, colours, `ICO_SIZES` untouched.

**Test radius:**
- REGRESSION pre-fix (hand check): FAIL by assertion — `assert 254 < 8` (listening arm is body = bars) on pre-existing `tray.IMAGES`. Post-fix: PASS.
- `py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_self_test.py` → **44 passed, 1 skipped** (skip = `VCV_BUILD_TEST` gate).
- Full suite `py -3 -m pytest -q -rf` → **336 passed, 2 skipped, 307 s**, 0 failures by name.
- NEW-TESTS-CMD (the two other changed tests): 2 passed.

**AFTER-BUILD:** `py -3 build_exe.py` → `Build complete!` (177 MB). Exe `--self-test --report …` → exit 0:
```
OK imports -- 13 modules … OK tray -- pystray 64x64 icon image … OK assets -- 2 logo(s) …
RESULT: ok
```

**DOCS FOR ARCHITECT:** `CLAUDE.md:17` is now false — "tray STILL: grey V paused / green bars listening" → should read "tray: green V listening / grey V paused / red V error" (roles never edit `CLAUDE.md`). Also note: the commit body lost three backticked `on` tokens to shell substitution (cosmetic; ROOT CAUSE lines intact).

**## LESSONS PROPOSED**
- PIL's `LANCZOS` resize rings the RGB of an RGBA image near an alpha edge (measured: +8 G at 1.9 px from a stroke at 64 px), so a body RGB pin must sit ≥ ~4 px from any stroke; at the bar slot the alpha (`>= 245` vs 0 for bars) is the discriminator.
- Never put backticks in `git commit -m "…"`: bash command substitution silently eats them (three `on` tokens vanished from the message); write the message to a temp file and use `git commit -F`.

REGRESSION: test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py::test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py::test_the_mark_reads_the_same_at_24_and_256_px tests/test_ui_shell.py::test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes
DONE f8b9f8c
