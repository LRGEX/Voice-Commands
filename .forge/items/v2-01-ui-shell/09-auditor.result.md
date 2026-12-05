## AUDIT — v2-01 UI shell (third; correction round on a8300f1..1a4952f)

### Q1 — Does it fix the item completely? (claims re-checked at file:line)

| Claim | Verdict | Evidence |
|---|---|---|
| 1 tokens exist AND the shell reads them (prev. **M1**) | **PASS** | `window.py:238` root `fg_color=ui_theme.WIN`; `:399-406` title `TEXT`/subtitle `MUTED`+`FONT_SUB` 12; `:429-438` rail `SURFACE`, selected `SURFACE_3`, unselected hover `SURFACE_2`, `corner_radius=RADIUS`, text `MUTED`; `:410-416` switch `SURFACE_3`/`ACCENT`; `:445-457` 1-px rule `BORDER` + footer `FAINT`/11; `:630-641` Settings buttons `SURFACE_2/3`, `ACCENT/ACCENT_2`; `:673-687` theme rail/radius; tokens themselves match `design/ui-v2.html:11-31` (`ui_theme.py:22-58`, orb tints 16 % over win recomputed by hand). Pinned by `test_the_shell_paints_the_design_tokens` (`test_ui_shell.py:335-379`) reading real `cget()`s per token group. |
| 2 segmented control has an initial selection (prev. **M2**) | **PASS** | `window.py:440 self.tabs.set(ACTIVITY_TAB)`; pinned by `test_ui_shell.py:283-301` (`tabs.get()` before and after drain). |
| 2 header/orb/switch + Gate note 1 | **PASS** | `window.py:379-417`, `_render_header:1262-1279`, switch follows state and is `disabled` on error `:1229-1239`; error→tray-recovery→normal pinned in `test_ui_shell.py:196-241` (widget `toggle()` on a disabled switch is a no-op, `ctk_switch.py:407-427`). |
| 3 content moves, no behaviour change | **PASS** | `_build_status`→Activity, `_build_editor`→Commands, `_build_settings`→Settings; `tests/test_window.py`, `test_commands_editor.py`, `test_mic_picker.py`, `test_autostart.py` are **unchanged** and green. |
| 4 theme in settings + live apply + serialised save (Gate note 2) | **PASS** | `settings.py:38-39,55,105-109,224-228,266`; `window.py:236,1016-1021` (`theme=state["theme"]`), `:1469-1516`; test sets Light, saves an edited command, re-reads the file → `"theme":"light"` (`test_ui_shell.py:352-377`). prev. **m4** closed: `_render_theme:1243-1260` reverts a change the file does not hold and prints `THEME_BROKEN_SETTINGS` (`:1499-1512`, test `:431-458`). |
| 5 logo/tray/window/.exe icon | **PASS** | `icons.py:29-92` (corner transparent, centre `(21,23,28)`, pill 6 sizes, `iconbitmap` only — CTk flag measured in the docstring), `tray.py:59-71`, `build_exe.py:87-91` + `--icon`, `build/VoiceCommands.spec:42`; `UninstallDisplayIcon={app}\{ExeName}` (`installer/VoiceCommands.iss:121`). prev. **m6** closed: `ui_theme.py:65-89` no longer caches a no-root guess; prev. **m2/m3** closed (breathe reads `orb_core` width; ico lifecycle test + conftest cleanup — my 4 pytest runs left **0** new `vcv-icon-*` folders). |
| 5 manual check (prev. m5) | **PASS** | `dist/VoiceCommands/VoiceCommands.exe` 16:43:29 > last source edit 16:40:33 (L43); report `%TEMP%\vcv-self-test.txt` 16:43:36 → `OK imports -- 12 modules` … `RESULT: ok`. |
| 6 no `version.VERSION` in the chrome | **PASS** | grep: only `state["version"]` at `:1016`. |

Commands run (real CustomTkinter, tmp settings, no window shown):
- `py -3 -m pytest -q tests/test_ui_shell.py -k header` → **1 passed**, exit 0 (same as fail-before's after-run).
- `… tests/test_ui_shell.py tests/test_tray.py tests/test_packaging.py tests/test_settings.py` → **61 passed**, exit 0.
- `… test_window test_commands_editor test_mic_picker test_autostart test_controller` → **93 passed**.
- `… test_self_test test_installer test_app test_listener test_multi_command test_model_path test_lock test_quit` → **39 passed, 2 skipped** (only the `slow` PyInstaller build). No failures anywhere; full-suite union covered, no file skipped except slow.

Test-quality: fail-before (`08`) is the labelled test only; its before mode is the sanctioned `ui_theme`-absent guard ("not built yet"), and a re-introduced CTkTabview/absent header trips `require_shell`, so it does catch re-introduction. The palette test now measures real widget colours (the hole the last audit found); the breathe test reads the widget, and `max(sizes) == CORE_SIZE` stops a no-op shrink. Remaining gap: the tray colour assertion compares the drawn pixel to `tray.COLOURS`, i.e. the same constants that draw it (see minor 1).

### Q2 — What it introduces
No blockers, no majors. No new deps, no forbidden path, no deleted/weakened test (`test_tray.py` change is Gate 1 note 3 verbatim: badge point `(size//2,size//8)`, 3-distinct + green/red dominance kept). The new `theme` key is traced through every `editor_state()` consumer (`window.py:757,778,1170-1173,1294,1480,1496`; all pass the dict to `_start_apply`, which reads `state["theme"]`).

minors (do not block):
1. The state palette is duplicated instead of referenced on the logo path: `tray.py:59-64` hardcodes `(53,201,122,255)/(242,177,62,255)/(239,93,93,255)` and `icons.py:29-30` hardcodes `#15171c/#35c97a`, while `ui_theme.OK/WARN/BAD` exist and `icons._rgba` accepts hex. Because the tests compare the image to those same constants (`test_ui_shell.py:497-500`, `test_tray.py:32-49`), a drift such as paused back to grey/`MUTED` passes every test — the one colour the design changed.
2. `self.root.iconbitmap(icons.window_icon_path())` is wrapped in `except tkinter.TclError` only (`window.py:244-247`), so an `OSError` while writing the temp `.ico` (`icons.py:69-82`) aborts startup for a cosmetic feature; catch `OSError` too.
3. The "a save was lost" branch of `_render_theme` (`window.py:1250-1258`, `THEME_NOT_SAVED`) is untested — only the broken-settings branch is. L40: a defensive message with no assertion can regress silently.
4. The new size assertions read CTk's DPI-scaled `cget()` values (`orb_core.cget("width")`, and the footer rule found by `cget("height") == 1`, `test_ui_shell.py:362-364,539-548`); they pass at this machine's scaling but would fail on a scaled display. Test portability only.

## LESSONS PROPOSED
- A palette test that samples an image against the constant that drew it is a tautology: pin the constant to the token (`ui_theme.OK`) and let the image test compare against the token, or a design colour can drift unnoticed (tray.py:59 vs ui_theme.py:39).
- Startup-critical writes with a cosmetic result (the temp `.ico` for `iconbitmap`) must catch `OSError` as well as `TclError`; otherwise an unwritable `%TEMP%` turns an icon into a crash (window.py:244-247).

VERDICT: ACCEPT
