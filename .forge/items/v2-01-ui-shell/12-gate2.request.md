# Gate 2 request — item v2-01-ui-shell (2026-12-05T14:03:29.426Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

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

## Input 3

### Builder

last line: DONE 1a4952f

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 87980 ms)

## Item

ITEM: v2-01 UI shell — design tokens from design/ui-v2.html, the new header (status orb + master Listening switch), segmented tabs Activity / Commands / Settings, footer, Dark/Light/System theme saved in settings, and the approved logo as the window, tray and .exe icon
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html (user: "everything approved the logo and everything", ledger I13) + Roadmap v2.1 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The window (window.py, ~1090 lines) uses CustomTkinter defaults: a CTkTabview with "Status" and "Commands", dark mode
fixed at window.py:166, the default CTk window icon, and a plain-circle tray icon (tray.py:63 `icon_image`). The user
approved the v2 design (design/ui-v2.html) as the locked spec. This item builds its FRAME; the tab contents are
rebuilt in v2-02 (Activity), v2-03 (Commands), v2-04 (Settings).

DESIGN (binding; the HTML is the reference — read its CSS tokens and layout, ignore its "Prototype controls" panel):
1. `ui_theme.py` (new): the design tokens as CustomTkinter colour tuples `(light, dark)` taken from the HTML's `:root`
   and `:root.light` blocks (win, surface, surface-2, surface-3, border, text, muted, faint, accent, accent-2, ok,
   warn, bad), radii (10 / 7) and the font family "Segoe UI Variable Text" → "Segoe UI" fallback with the HTML sizes
   (base 13, h1 17, label 11 bold uppercase). One place; every widget reads from it.
2. Window: 480 × 660 logical, min size 440 × 560, resizable. Top to bottom (HTML `.header`, `.tabs`, `.body`,
   `.footer`):
   - header: status orb (42 px circle, tinted background + 14 px core in ok/warn/bad by state; a slow breathe animation
     while listening via `root.after`, ≤ 10 frames/s, stopped when hidden), title "Listening"/"Paused"/"Microphone
     problem", subtitle ("2 commands · <mic name>" / "Turn on to listen for your commands" / the error), and the MASTER
     Listening switch on the right (`controller.toggle()`, follows the real state, disabled on error — L23).
   - a `CTkSegmentedButton` "Activity | Commands (n) | Settings" that swaps three frames (replace the CTkTabview).
   - footer: "Offline · nothing leaves this PC" left, "Close hides to tray" right (11 px, faint).
3. Content moves (no behaviour change; v2-02..04 restyle them): today's Status content → Activity; today's commands
   editor → Commands; today's Microphone section + Start with Windows switch → Settings. Every existing behaviour and
   test keeps working (state which test lines changed and why; no assertion weakened).
4. Theme: settings.json gains `"theme": "dark" | "light" | "system"` (default "dark"; invalid → default + error, the
   settings.py pattern; old files without the key load as "dark"). Settings tab gets the Dark/Light/System segmented
   control; `ctk.set_appearance_mode(...)` applies it live and Save persists it through the existing serialised save
   (L32). Replace the fixed `set_appearance_mode("dark")` at window.py:166.
5. Logo (HTML `.titlebar .logo`): a rounded square in the status colour with a dark vertical pill in the centre.
   - `icons.py` (new): draws it with Pillow at any size and colour (no image files committed except the generated
     `.ico`); tray icon = the logo in the state colour (ok/warn/bad) replacing tray.py's circle; window icon via
     `iconbitmap`/`iconphoto` (cite the docs; CTk may override the icon after start — the investigator MEASURES when to
     set it); `build_exe.py` passes `--icon <generated .ico>` (multi-size 16/24/32/48/64/256, ok colour) so the .exe,
     the Start-menu shortcut and Apps & features show it; the installer's `UninstallDisplayIcon` already points at the
     exe.
6. Footer/header text uses `version.VERSION` nowhere yet (About is v2-04).

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn; real settings under tmp_path; all
lessons; test-only lock/quit-event names, L46):
- the header shows the right title/subtitle/orb colour for listening, paused, error, and the master switch follows the
  state after toggles from the switch, the tray and the controller (L19);
- the segmented control shows each frame; "Commands (n)" follows the command count after an editor Save;
- theme: default dark; Settings → Light applies `get_appearance_mode() == "Light"` and saves `"theme": "light"`;
  old settings without the key load as dark; an invalid value → dark + one error;
- logo: `icons.logo(size, colour)` returns an RGBA image whose centre pixel is the dark pill and whose corner pixel is
  transparent; the tray image per state uses the right colour; the generated `.ico` holds the 6 sizes;
- the breathe animation stops while the window is hidden (no `after` job pending) and runs ≤ 10 frames/s;
- all existing window/editor/mic/autostart tests pass (moved, not weakened);
- REGRESSION: the header-follows-state test (pre-fix has no header orb/switch).

MANUAL CHECK (builder): build the exe (`py -3 build_exe.py`) and run its `--self-test` (RESULT ok). No screenshots:
never show (deiconify) a window on the user's desktop (L27). The Architect checks the look after accept.

OUT OF SCOPE: the Activity/Commands/Settings tab CONTENT redesign (v2-02..04), level meter, hotkey recorder, sound
on trigger, the installer (except that it picks up the new exe icon automatically), recognition changes,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call (CTkSegmentedButton, set_appearance_mode, iconbitmap/iconphoto, PIL ImageDraw rounded_rectangle,
PyInstaller --icon); only the main thread touches Tk (L22); never show a window or dialog (L27); never touch the
user's real app, Run value, settings or install (L42, L46).

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-01-ui-shell/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
