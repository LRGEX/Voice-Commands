## Q1 — Does it fix the item completely? **PASS**

Root cause verified from code: the shell was a `CTkTabview` with a fixed `set_appearance_mode("dark")` and a plain-circle tray icon. The diff replaces every path:
- Tokens: `ui_theme.py:24-42` values match `design/ui-v2.html:9-31` exactly (win/surface/…/bad, light block redefines only surfaces, accents kept; orb tints recomputed correctly: `#d7f0e5/#1a332b` etc.).
- Window 480×660 / min 440×560: `window.py:99-100`; header orb 42/core 14 `:128-129`, `:366-396`; master switch → `controller.toggle()` on a worker `:1374-1383`, disabled on error and re-enabled on recovery `:1178-1182` (Gate note 1 pinned).
- Segmented tabs + 3 frames `:397-404`, `_show_frame/_on_tab_changed` `:646-673`, count re-label `:697-716`; breathe 150 ms (≤10 fps), id-pinned, cancelled on hide `:1234-1286`.
- Theme: `settings.py:38-39, 105-110, 222-229, 266`; live apply + serialised save `window.py:1401-1427`, `:963` (Gate note 2 pinned by the surviving-light test).
- Logo: `icons.py:46-93`; tray `tray.py:66-71`; window `iconbitmap` `window.py:231-234` (CTk override verified at `ctk_tk.py:62,74,236-247`); build `build_exe.py:88,93`. No image file is tracked (`git ls-files` empty).
- `version.VERSION` is not used in the shell; `STATUS_TAB` has no stale references.

**Tests I ran**
- `py -3 -m pytest -q tests/test_ui_shell.py` → **7 passed**.
- `py -3 -m pytest -q` → **188 passed, 2 skipped** (82 s).
- `py -3 -m pytest -q tests/test_tray.py tests/test_window.py tests/test_settings.py` → **67 passed**.
- Independent end-to-end icon proof (temp only, removed): a minimal `--onedir --windowed --icon <generated.ico> --clean` build exited 0 and the .exe embeds **6 RT_ICONs** (16/24/32/48/64/256), centre `(21,23,28)` pill and badge `(53,201,122)` ok — so `--clean` does not delete `<work>/<NAME>.ico` (PyInstaller 6.22.3 `build_main.py:1150-1170` appends specnm). The repo `dist/` is stale (default icon) but that is a build output, not the deliverable; the builder's temp build is plausible.

**Fail-before** (`04-failbefore.result.md`): before exit 1, after exit 0. It fails through the L18 guard as “ui_theme.py is not built yet” — the right absence (the new shell module) and it would catch a re-introduced header via `require_shell`.

**Test-quality note:** Real CTk on the main thread, real settings under `tmp_path`, real tray, no fakes/mocks. The regression's pre-fix failure is the missing new module rather than the header assertions themselves (L18-sanctioned), so those assertions are not exercised pre-fix; acceptable, but the docstring at `tests/test_ui_shell.py:16-18` says it fails as “the v2 header is not built yet”, while the actual message is “ui_theme.py is not built yet” (cosmetic).

## Q2 — Anything introduced? (minors only)

- **minor** — The shell's *own chrome* still uses CustomTkinter defaults: the root `fg_color` is never set to `ui_theme.WIN` (CTk default `gray14` = #242424 vs design #15171c), and `CTkSegmentedButton` renders `gray29`/selected `#1F6AA5` (measured from `ThemeManager`) instead of surface/surface-3; the footer has no design `border-top`. `WIN`, `SURFACE`, `SURFACE_2`, `SURFACE_3`, `BORDER`, `ACCENT_2` are defined but unused. Visual only (item defers the look check to the Architect), but it is the main gap against the locked design.
- **minor** — A saved theme is only applied once settings load (listening start / Commands tab / theme click). With `--paused` the window stays dark and the selector shows “Dark” even when the file says `light` until a load; the builder's own test documents this (`tests/test_ui_shell.py:299-318`). Not required by the item or Gate 1; no behaviour break.
- **minor** — `_count_commands` (`window.py:695-700`) falls back to the editor's count when the run has zero commands, so “Commands (n)” can show configured commands the running listener filtered out. Display only.
- No scope creep/regressions found; test change limited to the Gate-approved tray badge point (`tests/test_tray.py:33-47`), no assertion weakened; no protection violations, no real system touched.

## LESSONS PROPOSED
- A CTk root's default `fg_color` is `gray14` and `CTkSegmentedButton` defaults to `gray29`/`#1F6AA5`; a token-driven shell must set them explicitly, or the frame keeps CTk defaults (measured `ThemeManager.theme`).
- PyInstaller 6.22.3 `--clean` empties `<workpath>/<specnm>/`, not `<workpath>/`; an `.ico` written beside the specnm folder survives (verified: 6 embedded RT_ICONs).

VERDICT: ACCEPT
