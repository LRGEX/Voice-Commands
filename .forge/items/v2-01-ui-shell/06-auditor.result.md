## AUDIT — v2-01 UI shell (second/adversarial)

### Q1 — Does it fix the item completely?
Claim by claim, checked at file:line:

| Claim (item) | Verdict | Evidence |
|---|---|---|
| 1. `ui_theme.py` tokens, "every widget reads from it" | **FAIL (major)** | Tokens are correct vs `design/ui-v2.html:11-31` (win/surface/…/ok/warn/bad, radii, font). But `ui_theme.WIN`, `SURFACE`, `SURFACE_2/3`, `BORDER`, `TEXT`, `ACCENT_2`, `RADIUS`, `RADIUS_S` are **never read** (grep: only MUTED/FAINT/WARN/OK/BAD/font are used in `window.py:137-145,387-417`). Measured on the real widget tree: `root.cget("fg_color") == ['gray92','gray14']` (the HTML maps `--win` → "CTk root fg_color", `ui-v2.html:12`), segmented button `selected_color=['#3B8ED0','#1F6AA5']`, `unselected_color=['#979DA2','gray29']`, `corner_radius=6` (design `--radius: 10`), header title `['gray10','#DCE4EE']` instead of `#e9ebf0`/`#1b1e24`. The approved palette is not what the shell paints. |
| 2. header: 42 px orb + 14 px core, title/subtitle, master switch | **PASS** | `window.py:369-398` (orb/core constants 131-134), `_render_header:1194-1212`, switch disabled on error `1180-1185`; breathe `1234-1300` (150 ms, stopped on hide). |
| 2. `CTkSegmentedButton` swaps three frames | **FAIL (major, state)** | Frames swap (`_show_frame:655-663`), but at build `_current_value` is `""` and nothing calls `tabs.set(ACTIVITY_TAB)`. Measured right after build+drain: `tabs.get() == ''` while `activity_tab` is gridded — the Activity segment is drawn unselected (visual regression vs the CTkTabview, which always showed a selection). It only heals on the first click or when the command count changes (`_sync_commands_tab:702-716` returns early while the label is still "Commands (0)"). |
| 3. content moves, no behaviour change | **PASS** | Activity=old status, Commands=old editor, Settings=mic+autostart (`_build_settings:565-631`); existing tests pass unchanged. |
| 4. theme in settings + live apply + serialised save | **PASS** | `settings.py:35-39,105-109,219-231,263-266`; `window.py:1401-1426`, `_start_apply:957-963`. Missing key → dark, invalid → dark + 1 error, no rewrite. |
| 5. logo / tray / window icon / .exe icon | **PASS (code), evidence stale (minor m5)** | `icons.py:39-91`; `tray.py:58-72`; `iconbitmap` measured OK (`_iconbitmap_method_called=True`, `wm_iconbitmap` set), `discard_window_icon()` removes the dir; `build_exe.py:87-92`. I rebuilt in an OS-temp `git archive` copy: PyInstaller logged "Copying icon to EXE", `.ico` has 6 sizes, `VoiceCommands.exe --self-test` → `RESULT: ok` (12 modules). |
| 6. footer/geometry | **PASS** | `window.py:96-97,405-419`. |

Commands I ran (real libs, no repo writes):
- `py -3 -m pytest -q tests/test_ui_shell.py tests/test_tray.py tests/test_packaging.py` → **18 passed**, 8.9 s.
- `py -3 -m pytest -q tests/test_window.py tests/test_commands_editor.py tests/test_mic_picker.py tests/test_autostart.py tests/test_settings.py` → **119 passed**, 54 s.
- Temp build + self-test (above), exit 0. Fail-before file read: pre-fix `ui_theme.py is not built yet` (module absent) → after 1 passed; a valid absence fail — but only `-k header` was checked, so 5 of 6 new tests have no per-test before-mode (L18).

Test-quality note: apart from the orb, **no test asserts a shell colour**, so the CTk-default palette above passes silently; the breathe test asserts `window._breathe_size` (bookkeeping set before the widget call) rather than `orb_core.cget("width")`, so a no-op `_set_core_size` still passes; nothing pins `icons.window_icon_path()`/`discard_window_icon()` (Gate note 4).

### Q2 — What it introduces
major:
- **M1** Tokens exist but the shell is painted by CTk defaults (measured above) — DESIGN item 1's "every widget reads from it" and the HTML's explicit CTk mappings (`win`→root fg_color, `radius`→corner_radius, `surface-3`→selected) are not implemented.
- **M2** Segmented control has no initial selected value (measured `tabs.get()==''`), and no test pins it.

minor:
- **m1** Header subtitle keeps the CTk default font (measured size 13) where the design's `.sub` is 12; `FONT_LABEL`/uppercase only reach the footer.
- **m2** Breathe test checks the internal size counter, not the widget.
- **m3** No test for the temp `.ico` lifecycle; `app_helpers.discard_window()` never calls `icons.discard_window_icon()`, so each pytest process leaves one `vcv-icon-*` folder (several observed in %TEMP%).
- **m4** A theme picked while `apply_running`/settings errors stand is applied live but not saved, and `_render_theme` then silently reverts it (no message).
- **m5** `dist/VoiceCommands/VoiceCommands.exe` is 08:54 (pre-change) and `build/VoiceCommands.spec` has no icon: the manual check was not left as evidence in the repo (I re-verified it in temp and it passes).
- **m6** `ui_theme.family()` reads the private `tkinter._default_root` and caches the fallback for the whole process if first called before a root exists.

No scope creep: no deps, no forbidden paths, no test deletions; tray paused grey→amber is design-mandated; guard/test isolation (tmp settings, unique tray name) respected.

## LESSONS PROPOSED
- A "design tokens" item must pin at least one MEASURED widget colour per token group (root `fg_color`, segmented `selected_color`): a green token module can coexist with a shell painted entirely by CTk defaults.
- Replacing CTkTabview with CTkSegmentedButton: pin `tabs.get()` right after build — `_current_value` starts `""` (ctk_segmented_button.py:60), so no segment is highlighted until a click or a count change.
- [runner] A fail-before selector like `-k header` leaves the other new tests' before-mode unrecorded; L18 asks for each new test's pre-fix failure mode.

VERDICT: REJECT: design tokens never applied to the shell chrome (root/tabs/header use CTk defaults) and the segmented control starts with no segment selected
