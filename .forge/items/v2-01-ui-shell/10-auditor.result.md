## AUDIT — v2-01 UI shell (second/adversarial auditor)

### Q1 — Does it fix the item completely? PASS

Verified at file:line (not from the diff text):

| Claim | Evidence |
|---|---|
| tokens, one module, values = design | `ui_theme.py:22-58` — I parsed `design/ui-v2.html` and compared programmatically: **all 13 tokens OK** in both modes, `RADIUS 10 / RADIUS_S 7` OK, fonts 13/17/11 (+`FONT_SUB 12` = HTML `.sub`). |
| shell reads them (not CTk defaults) | `window.py:238` root `fg_color=WIN`; `:399-406`; `:429-438`; `:410-416`; `:445-457`; `:673-687`; `:630-641`. Pinned by `test_ui_shell.py:335-379` on real `cget()`s. |
| header per state + Gate note 1 | `window.py:379-417`, `_render_header:1262-1279`, `_header_subtitle:1281-1291`; switch disabled on error `:1232-1237`; test `test_ui_shell.py:196-241` pins disabled → `toggle()` no-op → tray retry → `normal`/ON/L19 (matches Gate note 1 exactly). |
| segmented tabs replace CTkTabview | `window.py:419-440`, `_show_frame:725`, `_tab_name:737`, `_sync_commands_tab:760`; start segment explicitly `set()` (`:440`, matches ctk source: `set()` early-returns on equal value, `ctk_segmented_button.py:377`). |
| content moved, no behaviour change | `_build_status`→Activity, `_build_editor`→Commands, `_build_settings`→Settings; `test_window/commands_editor/mic_picker/autostart.py` **unchanged** in the whole item (`git diff cc6752e..1a4952f`), 93 passed. Only the mic Apply/Refresh buttons and headings gained token colours (no behaviour). |
| theme: default/invalid/old-file, live apply, serialised save, note 2 | `settings.py:35-39,105-109,224-228,266`; `window.py:236,1016-1021,1469-1516`; tests `test_ui_shell.py:352-377` (Light → `get_appearance_mode()=="Light"`, file `"theme":"light"`, then an edited-command Save keeps it = Gate note 2), `:404-426` (old file/invalid). Fixed `set_appearance_mode("dark")` gone (only `:236`). |
| logo / tray / window / .exe icon | `icons.py:29-92`; `tray.py:58-71`; `window.py:241-247` (`iconbitmap` — CTk's `after(200)` job respects the flag, `ctk_tk.py:240-247`, measured myself); `build_exe.py:87-91` + `--icon`; spec line 42. **Extra evidence:** extracted the built exe's icon: corner `(0,0,0,0)`, centre `(21,23,28)`, badge `(53,201,122)` = the ok logo, not PyInstaller's. `git ls-files '*.ico'` = none. |
| manual check (L43) | `dist/VoiceCommands/VoiceCommands.exe` 16:43:29 > newest source 16:40:37; `%TEMP%\vcv-self-test.txt`: `OK imports -- 12 modules … RESULT: ok`. |
| §6 no `version.VERSION` in chrome | grep: only `version=state["version"]` (`:1016`). |
| Gate notes 3/4/5 | tray test change verbatim (`test_tray.py:35-49`, 3-distinct + green/red kept); ico written once to a temp dir, discarded in `close()` (`window.py:344`), failed delete ignored (`icons.py:86-93`); breathe `BREATHE_MS=150` (≥100), plain `breathe_tick`, re-arms only when visible+listening, tests assert job ids (`test_ui_shell.py:504-546`). |

**Fail-before (08):** before mode is the sanctioned `ui_theme.py is not built yet` guard, after 1 passed. Valid for this feature item — the test does not exist to pass pre-fix, and a reverted shell still fails (`require_shell` + `header_title`/`orb_colour`/`state=="disabled"` assertions), so it catches a re-introduction.

**Commands I ran** (real CTk, tmp settings, root withdrawn; no window shown):
- `py -3 -m pytest -q tests/test_ui_shell.py` → **12 passed**
- `… tests/test_ui_shell.py tests/test_tray.py tests/test_settings.py` → **59 passed**
- `… test_window test_commands_editor test_mic_picker test_autostart test_controller` → **93 passed**
- `… test_self_test test_packaging` → **4 passed, 1 skipped** (slow build only)
- temp-icon leak: `%TEMP%\vcv-icon-*` 21 before my runs → **21 after** (m3 cleanup works).

**Test-quality note:** the frame is genuinely pinned now — token test reads widgets (not the module), breathe reads `orb_core.cget("width")` and asserts `max == CORE_SIZE`, the theme test reads the file, the ico test reads `sizes()`. Remaining soft spots: the tray assertion compares the drawn pixel to `tray.COLOURS`, the constant that drew it (`test_ui_shell.py:497-503`), and nothing pins `ui_theme` to the HTML (§minor 2). Fail-before is runner-proven for the labelled test only; all other new tests are guard-protected but unproven (acceptable).

### Q2 — What it introduces (no blockers, no majors)

minors:
1. **Palette is duplicated, not "one place"**: `tray.py:59-64` hardcodes `(53,201,122)/(242,177,62)/(239,93,93)` and `icons.py:29-30` `#15171c/#35c97a`, while `ui_theme.OK/WARN/BAD` exist. Values are identical today (checked), so no behaviour defect — but paused→grey or any drift would pass every test.
2. **Token values are not pinned to `design/ui-v2.html`**: `test_the_shell_paints_the_design_tokens` compares widgets to `ui_theme.*` constants only; only `#35c97a`/`#15171c` are hardcoded anywhere (logo test). A token typo would pass. I verified all 13 by parsing the CSS (all match), so this is drift protection, not a fault.
3. **Cosmetic write can abort startup**: `window.py:244-247` catches only `tkinter.TclError`; `icons.window_icon_path()` (`icons.py:69-82`) can raise `OSError` on an unwritable/full `%TEMP%` → an icon becomes a crash. Catch `OSError` too.
4. Gate note 4's "delete on Exit" is implemented (`window.py:344`) but not pinned: the icon test calls `discard_window_icon()` directly (`test_ui_shell.py:560-579`); removing the `close()` line would only leak a temp folder, silently.
5. `_render_theme`'s "a save was lost" branch (`window.py:1250-1258`, `THEME_NOT_SAVED`) is untested; only the broken-settings branch is (`:1484-1490`, test `:431-458`). L40.
6. A **saved theme is not applied on a paused start**: with `py -3 app.py --paused` nothing loads settings, so `controller.theme` stays `None` (`controller.py:398-407`; loaded only in `ensure_editor_ready:378-395` or a start) and `window.py:1247-1256` returns — the window shows Dark until the Commands tab or a start. Normal/autostart startup listens, so the user sees the saved theme; edge case, untested.
7. Stale wording after paused became warn/amber: `tests/test_tray.py:140` ("the icon turns grey") and `CLAUDE.md:16` ("green listening / grey paused / red error" — Architect-owned). `tray.COLOURS` now amber `#f2b13e`, per item 5.
8. Observation, not a defect: the correction round also restyled a few *content* widgets (`window.py:630-641, 673-687`) that v2-02..04 will redo; no assertion was weakened and no existing test file changed except Gate note 3.

Scope/protection: no new deps, no `CLAUDE.md`/`.forge/` edits, model folder and installer untouched, all product changes committed (`git status` clean), real `%APPDATA%\settings.json` (14:10) and the installed exe (08:54) untouched. `theme` is threaded through every `_start_apply` caller (grep: only `editor_state()` dicts, all carry the key).

## LESSONS PROPOSED
- A design-token test that compares widgets to the token module is a tautology about the *design*: parse the approved CSS once (`:root`/`:root.light`) and compare — v2-01's whole palette could have been wrong and stayed green.
- State colours duplicated into a non-widget surface (tray icon tuples, build-time hex) need a test that maps them to the tokens, or the "one place" rule silently ends at the tray.

VERDICT: ACCEPT
