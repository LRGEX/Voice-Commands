**What changed**
- `icons.py`: mark E drawn with Pillow (`mark(size, colour, on)`, `draw_mark`, blended/morph-ready strokes). 4× L-mask → `putalpha` → LANCZOS; round caps/dot are endpoint ellipses (Pillow lines have no caps). `write_ico` now uses the ON green-bars mark.
- `ui_theme.py`: `MARK_ON #3ddc84`, `MARK_OFF #8a9099`, `MARK_ERROR #ef5d5d` (theme-independent hex, one frame cache).
- `tray.py`: still images only — listening = green bars, paused = grey V, error = red V `#ef5d5d`; tooltip untouched.
- `window.py`: header orb → 42 px cell with a 34 px mark (halo 0.85–1.25 × 34 = 28.9–42.5 px, radius side × 0.25 ≈ 10.6 px, ~1 px stroke at 100 % DPI, clipped only where alpha ≈ 0). 20 fps; 9-frame ON morph, 36-frame periodic bounce (offsets 9/3/−3) + halo; frames rendered once lazily at `42 × DPI scaling`; one job at most; `<Map>`/`<Unmap>` on the root idempotently arm/cancel; hidden, minimised, paused, error, reduced-motion = zero animation jobs. Pause shows the still V immediately (0 frames ≤ 9). Removed the footer frame, rule and both texts (body now reaches the root bottom). About gains “Developed by” + `CTkImage` from `assets/`, 77×16 px, LANCZOS, right-side value column, one image per theme; missing file skips without raising.
- `self_test.py`: `OK assets` (both PNGs beside the app, 1039×215). `build_exe.py`: `copy_assets()` validates both PNGs (build fails if absent) and copies `assets/` beside the exe; `BUILD.md` updated.
- Tests: `tests/test_logo_mark.py` added; `test_ui_shell.py` (orb/breathe → mark/animation, footer token removed, logo → mark), `test_window.py` (error mark), `test_tray.py` (docstring point), `test_self_test.py` (`assets` is check 8 of 9). The old breathe test was removed and replaced by the animation tests in the new file.

**Test radius**
- `py -3 -m pytest -q tests/test_logo_mark.py` → 14 passed.
- `py -3 -m pytest -q tests/test_ui_shell.py tests/test_window.py tests/test_tray.py tests/test_self_test.py tests/test_packaging.py tests/test_window_polish.py` → all green after fixes.
- `py -3 -m pytest -q -rf` → **328 passed, 2 skipped**, 263 s. (An intermediate run failed `test_the_exit_request_ends_every_thread_and_destroys_the_root` because the new test fixture leaked `vcv-dispatch` threads; the fixture now calls `controller.exit()`, and the final run is green.)
- Per-frame cost (measured): **44.4 ms one-off** for 45 pre-rendered PIL frames, **0.091 ms/frame** cached swap (max 0.102 ms; 36 frames).
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB, 29 s; exe `--self-test` exit 0:
  `OK assets -- 2 logo(s) in C:\Users\n1a1b1\Documents\DiscordClipVoice\dist\VoiceCommands\assets`
  `RESULT: ok`

## LESSONS PROPOSED
- `CTkImage` builds its `PhotoImage` with `ImageTk.PhotoImage(source)` and no master (ctk_image.py:88-104), binding to `tkinter._default_root`; with a second Tk root (tests) the label fails with `image "pyimageN" doesn't exist`. A thin subclass passing the window's root fixes it.
- Pre-render at `size × DPI scaling` and swap cached `CTkImage`s: 45 frames cost 44 ms once, then 0.09 ms/frame on the Tk thread.

REGRESSION: test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py
DONE c9b8df9
