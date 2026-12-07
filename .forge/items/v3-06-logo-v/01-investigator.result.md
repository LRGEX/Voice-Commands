ITEM / TIER
v3-06 Static logo = the V everywhere; the bars only in the header animation / TIER 1

SYMPTOM
observed evidence — temp scripts (`%TEMP%\v306_*.py`, repo untouched; `git status --porcelain` shows only the runner's `.forge` files):
- `icons.write_ico(...)` → 256 px layer probe: `(60,60)` middle-bar centre = `(0,0,0,0)` → **BARS**; `(36,60)` left-bar centre cut; `(46,59)` (a V arm) = opaque green. .ico sizes `{16,24,32,48,64,256}` intact.
- `tray.IMAGES`: listening `(60,60)=0`, arms `(254,253)` opaque, dot `0` → **BARS**; paused/error arms `0,0`, dot `0`, centre opaque → V (already correct).
- Baseline green: `py -3 -m pytest -q -rf tests/test_tray.py tests/test_logo_mark.py` → 31 passed, 15.44 s; logo/icon/self-test tests → 4 passed, 1 skipped, 4.23 s.

ROOT CAUSE
- `icons.py:150` `image = mark(max(sizes), colour, on=True)` → `icons.py:144` picks `ON_STROKES`: the static .ico is BARS. Callers: `build_exe.py:114` (exe/Start-menu) and `icons.window_icon_path` `icons.py:166` ← `window.py:517` `iconbitmap` (window icon). MEASURED (probes above).
- `tray.py:69` `icon_image(colour, on=(state == STATE_LISTENING))` → `tray.py:66` `mark(..., on=on)` → BARS while listening. MEASURED (listening arms opaque, centre cut).
- Header animation is separate and correct: `window.py:2578/2602/2623` call `icons.draw_mark(..., strokes)` with explicit `ON_STROKES`/`OFF_STROKES`, never `mark()` — grep: `mark()` has no window.py caller. HYPOTHESIS-free.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. `icons.py`: `mark(size, colour)` drops `on`, always `OFF_STROKES` (icons.py:142-145); `write_ico` call loses `on=True` (icons.py:150); docstrings updated. Nothing else needs `on` (grep: window.py never calls `mark()`).
2. `tray.py`: `icon_image(colour)` drops `on` (tray.py:64-66); `IMAGES` all three states = V (tray.py:69); docstring "green bars while listening" → V (tray.py:31, COLOURS comments).
3. `self_test.py:120` drop `on=True` — the ONLY caller outside SCOPE; without it `_check_tray` raises TypeError → `--self-test` FAIL and `tests/test_self_test.py` fails (it runs the full self-test). See QUESTION.
4. `tests/test_logo_mark.py`: replace `test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark` with **`test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark`** (tray listening: both arms `alpha<8`, dot `==0`, left-bar centre (36,60) + centre (60,60) = body green; paused/error keep their V probes + per-state body; .ico 24/256: arms + body(16,60) green); drop `on=` kwargs in `test_the_mark_reads_the_same_at_24_and_256_px` (bars half → V). `tests/test_ui_shell.py:465` drop `on=True` + bar probes → V probes.
5. REGRESSION: `tests/test_logo_mark.py::test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark`, run `py -3 -m pytest -q "tests/test_logo_mark.py::test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark"` — **MEASURED fail-before by assertion** on pre-existing `tray.IMAGES`/`icons.write_ico`: `FAIL ... AssertionError('left arm not cut')` and `FAIL ... AssertionError((24, 'left arm'))`; passes post-fix (simulated V mark probed: all pass).
   Stay green: `tests/test_logo_mark.py`, `tests/test_tray.py`, `tests/test_ui_shell.py`, `tests/test_self_test.py` (measured green now); builder runs full `py -3 -m pytest -q`.
   **MEASURED probe budget for the builder (24 px):** dot alpha 40, centre alpha 237, left-bar RGB off by 10 (LANCZOS) → strict `dot==0` / `centre≥245` / tol-3 body probes ONLY at 256; at 24 px probe arms (`<8`, measured 1/0) + body (16,60) (measured (60,219,131,252) ✓); .ico-24 (ICO-writer downscale) arms read 1/17 → use `<32`, not `<8`.

ALTERNATIVES CONSIDERED
1. Keep `on` on `mark()`/`icon_image()` and pass `on=False` at the static sites — rejected: no caller needs it afterwards (grep), it leaves the static API able to silently draw bars again (the very bug), and the item asks for removal when nothing else needs it.
2. Delete `mark()` and have static sites call `draw_mark(size, size, colour, OFF_STROKES)` directly — rejected: `mark()` serves 4 call sites (write_ico, tray, 2 tests) and keeps size/colour handling in one place; bigger diff, no behaviour gain.

RISK / BLAST RADIUS
Change surface: `icons.py`, `tray.py`, `self_test.py:120` (one kwarg), 2 test files. Must NOT change: header animation frames (`window.py:2578-2639`, `_still_image("on")` still bars under reduced motion — window.py untouched), colours (`COLOURS`/`OK`/`MARK_*`), `ICO_SIZES`, `window_icon_path` temp-once + `discard_window_icon`, tray identity refresh (`image is not self._image`), `build_exe.py`. Stale doc: `CLAUDE.md:17` says "tray STILL: grey V paused / green bars listening" → DOCS FOR ARCHITECT (roles never edit CLAUDE.md).

QUESTION FOR ARCHITECT
SCOPE lists only `icons.py`, `tray.py`, tests, but removing `on` from `tray.icon_image` breaks `self_test.py:120` (`icon_image(..., on=True)` → TypeError → `--self-test` FAIL). May the builder edit that one line (delete `on=True`)?

## LESSONS PROPOSED
- At 24 px — and harder through the ICO writer's downscale of the 256 px source — LANCZOS ringing relaxes every cut/body probe: V dot alpha 40, centre 237, left-bar green off by 10, .ico-24 arm alpha 17. Strict `==0`/`<8`/tol-3 body probes belong at 256; 24 px keeps arm cuts + one far body pixel (existing test already says "24 px is narrower than the dot").
- A static-API `on` kwarg's non-test caller list can be just `self_test._check_tray` — and `tests/test_self_test.py` runs the whole `--self-test` in-process, so a stale kwarg fails both the exe self-test and pytest; grep `icon_image|mark(` before removing a kwarg.
