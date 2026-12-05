Done. Final report:

## What changed
- **`ui_theme.py`** (new): the HTML's tokens as `(light, dark)` tuples (win/surface/2/3/border/text/muted/faint/accent/accent-2/ok/warn/bad), the precomputed 16 % orb tints, radii 10/7, the `"Segoe UI Variable Text"` → `"Segoe UI"` family with sizes 13/17/11. Only `ui_theme.font()` builds fonts.
- **`icons.py`** (new): `logo(size, colour)` = rounded square + dark pill, `write_ico()` drawn at 256 px (all six sizes), one temp `.ico` per process (`window_icon_path`, `discard_window_icon`, failed delete ignored).
- **`window.py`**: 480×660 / min 440×560; header (42 px orb with 14 px core, title/subtitle, MASTER Listening switch disabled on an error), `CTkSegmentedButton` Activity | Commands (n) | Settings swapping three frames, footer; old content moved with every attribute name kept; breathe at 150 ms/frame only while visible+listening, pinned by its own job id; `root.iconbitmap()`; theme applied live and saved through `_start_apply(theme=state["theme"])`.
- **`settings.py`**: `theme` last field; missing key → dark (no error), invalid → dark + one error, file never rewritten; written by `_as_dict`.
- **`controller.py`**: `theme` property + `"theme"` in `editor_state()` so the window never resolves the real APPDATA path.
- **`tray.py`**: per-state image = the logo in ok/warn/bad. **`build_exe.py`**: `--icon` with the generated .ico. **`self_test.py`**: imports `icons`, `ui_theme`. **`BUILD.md`**: "10 modules" → 12, icon note.
- **Deviation from the packet (flagged):** the theme is applied when the controller's loaded settings arrive, not before `CTk()`. Reading the file at window construction resolves `settings.default_path()` and trips the suite's real-APPDATA rail in the `app.main()` tests. Behaviour required by the item (live apply, persisted, restored) is unchanged; only a very brief default-theme moment before the first settings load.

## Test radius
- `py -3 -m pytest -q` → **188 passed, 2 skipped** (env-gated slow build tests).
- `py -3 -m pytest -q tests/test_ui_shell.py -k header` → 1 passed, 6 deselected (exit 0).
- Manual: `py -3 build_exe.py --dist/--work/--spec` in %TEMP% → 177 MB; `VoiceCommands.exe --self-test --report` → **RESULT: ok**, exit 0, "OK imports -- 12 modules"; the .exe carries one icon group, the build `.ico` holds 16/24/32/48/64/256.

## Changed existing test lines (why)
- `tests/test_tray.py::test_images_are_64_square_and_differ_per_state`: centre sample → badge point `(size//2, size//8)`; the logo's centre is the dark pill in all three states. "3 different colours" and the dominance asserts kept (Gate 1 note 3).
- `tests/test_packaging.py`: `PRODUCT_MODULES`/`LOCAL_MODULES` gain `icons`/`ui_theme`, else `imported == set(RUNTIME_PACKAGES)` fails on the new local imports (no new dependency).
- `BUILD.md`: self-test sample line.

## DOCS FOR ARCHITECT (CLAUDE.md, not edited)
> `ui_theme.py` holds the v2 tokens (light/dark tuples, radii, fonts); `icons.py` draws the logo (tray/window/.exe). The window is the v2 shell: header orb + master Listening switch (disabled on error; tray = retry until v2-02), segmented Activity | Commands (n) | Settings, footer. `settings.json` has `"theme"` (dark default, invalid → dark + one error); the theme is applied when the controller's loaded settings arrive, so the window never resolves the real APPDATA path. `build_exe.py` passes the generated .ico.

## LESSONS PROPOSED
- A big CTk tree built in `__init__` leaves a costly pending geometry pass: the first widget `configure` that calls CTk's own `update_idletasks` pays it inside a Tk callback (measured 88 ms; the picker Refresh's 100 ms budget failed at 103 ms until `root.update_idletasks()` ran once at the end of `_build`).
- A window must never resolve `settings.default_path()` itself: `tests/conftest.py` forbids it, and `app.main()` tests build a real `AppController` with no settings path — take the theme from the controller's loaded settings instead.

REGRESSION: test_the_header_shows_the_state_and_the_switch_follows_it
REGRESSION-CMD: py -3 -m pytest -q tests/test_ui_shell.py -k header
DONE a8300f1
