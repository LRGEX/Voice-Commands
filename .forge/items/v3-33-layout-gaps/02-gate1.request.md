# Gate 1 request — item v3-33-layout-gaps (2026-12-12T05:10:36.254Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-33-layout-gaps / Tier 1 (code, kind: code)

SYMPTOM
Measured on a `git archive HEAD` (3a13a9d) copy in OS temp — a scratch pytest with the real `StatusWindow` on the session root, the real `AppController`, an explicit tmp settings path and a model stand-in for the vocabulary check (`py -3 -m pytest -q tests/test_probe_measure.py -s`, 2 passed):
- Settings content **1517 px**; with the 7 empty notices `grid_remove()`d: **1202 px → 315 px dead space**, each empty notice **35 px** (`mic_notice/autostart_reason/sound/theme/pause_message/settings_notice`: `text=''`, `manager='grid'`).
- Editor card **1215 px**; empty message labels removed → **765 px**; 6 empty ones 35 px each (hotkey, action, refire, silence, form_message, recorder_hint).
- Version 3×: `['v2.4.1', 'Current version: v2.4.1', '2.4.1']` (F14).
- All three tabs: `_scrollbar.winfo_manager()='grid'`, `reqwidth=20`; content Activity **459 px**, Commands **234 px** vs a ~612 px viewport (660 px window minus titlebar/header/tabs) → fits, bar still gridded, `start/end=(0.0, 1.0)` = full-height thumb (F13).
- General rows have **2/3/2/4 grid columns**, bboxes 98/153/182/212 px → no common column; the Sound switch sits 73 px from the card edge (Test 65 px + padx 8) (F17).
- Pause "Type it instead": `text_color=('#5d6573','#9ba2ae')` (MUTED), `width=90` → the text is centred inside the button, off the field's left edge (screenshot `design/refine-before/dark-settings-2.png`) (F16).
- Pause field 137×35 (`border_width=1`); inner `pause_recorder_body` **88×35 at padx 10** → its right edge lands at x=98, exactly the notch in the screenshot (F15).
- About path: real path measures **350 px** vs the 240 px budget → `'C:\Users\n1a1b1\AppData\Roaming\VoiceC…'` (file name gone), button `'Open'` (F33).
- `autostart_reason_label` = `'available in VoiceCommands.exe'` (F38).
- Commands header labels `['Commands']` + a separate count label `'1'` (F31); Clear `manager='grid'`, `mapped=1` on an empty history (F32); editor buttons frame `sticky='w'`, Cancel x=0 (F40).

ROOT CAUSE (all MEASURED)
1. **F11/F12**: every notice/message label is gridded once at build and only ever `.configure(text=…)` — `mic_notice_label` window.py:1337/1340, `autostart_reason_label` :1360/:1363, `sound_notice_label` :1389/:1392, `theme_notice_label` :1415/:1418, `pause_hotkey_message_label` :1471/:1474, `settings_notice_label` :1506/:1509, `editor_notice_label` :1222/:1225, `delete_reason_label` :1218/:1221, `recorder_hint_label` :2386/:2390, and `_form_message_label` :1276-1283 (9 field lines). Only `_set_picker_notice` (:3696-3705) hides itself — the pattern exists, it is just not shared.
2. **F13**: CTk grids the scrollbar unconditionally (`customtkinter/windows/widgets/ctk_scrollable_frame.py:128`) and starts at `_start_value=0/_end_value=1` (ctk_scrollbar.py:63-64); `widgets.ScrollFrame` (:454-498) only rewires the *command*, never the visibility — 0 hits for `_scrollbar.grid_remove` in the tree.
3. **F14**: `update_version_label` (window.py:1516) + the `else` branch of `_render_update` (:1896, `UPDATE_CURRENT` :382) + About (:1565) each draw the version.
4. **F15**: `pause_recorder_field` has `grid_propagate(False)` (110×28 → 137×35 physical) but its inner `pause_recorder_body` CTkFrame is gridded `sticky="w"` at full interior height (:1431-1433), and a child window is opaque → its SURFACE_2 rectangle covers the field's 1 px border from x=10..98. (Exact clipping arithmetic HYPOTHESIS; the notch position = the body's right edge is measured.)
5. **F17/F16/F31/F33/F38/F40**: `_setting_row` (:1645-1666) creates a fresh 1-weighted-column frame per row and each caller drops its control into a different column (switch col1 :1352, Test col2 :1385, theme col1 :1414, field col1 :1430 + Save col2 + Clear col3); the link buttons are MUTED padded CTkButtons; the header reuses `COMMANDS_TAB` (:1197) plus `commands_count_label` (:1202); `_ellipsize_px` (:5255-5266) is tail-only; `AUTOSTART_UNAVAILABLE = autostart.AVAILABLE_IN_EXE` (:476, `autostart.py:36`); the editor's button row is `sticky="w"` (:2623).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `widgets.py` `ScrollFrame`: register its own `_sync_scrollbar(first, last)` as the canvas `yscrollcommand` (call `self._scrollbar.set(first, last)`, then `grid_remove()` when `first<=0 and last>=1`, `grid()` otherwise, only on a change). Wheel/`_scroll_command` untouched.
- `window.py` Settings: one `_notice(widget, text, color=None)` helper (configure + `grid()`/`grid_remove()`), the 6 Settings notices built hidden and set only through it; `_setting_row` gets ONE right-aligned control column (column 1, equal `minsize`) for the switch/theme/field (Save/Clear in column 2); Sound `Test` → `Play sample` ACCENT_TEXT link inside the subtitle line (keep the attribute `sound_test_button`); pause field without the inner body frame (placeholder/keycaps inset ≥2 px on every side), pause + editor "Type it instead" → text-only ACCENT_TEXT buttons `anchor="w"`; drop `update_version_label`, idle/up-to-date status → `You're on the latest version` (the window stamps a "checked at" time itself when it sees a check complete); `_form_message_label` hides when empty; editor button row `sticky="e"`.
- Copy/misc: header `Your commands` (delete `commands_count_label`), Recent Clear hidden when the history is empty (`_render_recent` :4771-4789), `_ellipsize_middle_px` keeping `…\VoiceCommands\settings.json` + button `Show in folder`, reason sentence case.
- REGRESSION: `tests/test_v36_layout.py`, level **B** (`shared_root` + one module-scoped window/controller, L68); run `py -3 -m pytest -q`. Every assertion reads a PRE-EXISTING observable and fails as an assertion pre-fix: `mic_notice_label.winfo_manager()==""`, editor card height/`hotkey_problem_label` manager, `canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 1.0)` → `_scrollbar.winfo_manager()==""` (verified: pre-fix stays `'grid'`, with the wrapper `''`/`'grid'`), one version string in Settings, `pause_recorder_field` children all gridded with `pady>=2`, both `type_instead` buttons `text_color==ACCENT_TEXT`, each setting row's column 1 `minsize>0` and equal, header/`Play sample`/`Show in folder` texts, `clear_button.winfo_manager()==""`, `about_path_label` ends with `settings.json` and fits 240 px.
- Existing tests to update (they pin the old layout/copy only): `test_v34_polish.py:146-148` (type-instead column/x), `test_settings_tab.py:141-172` (tail ellipsis; `"Test"` at :253/:317), `test_window.py:746` (+ `test_autostart.py:87` if `autostart.py` changes), `test_self_update_ui.py:104-126` (idle copy, `update_version_label`), `test_v36_contrast.py:219` (`commands_count_label`). Whole suite must stay green (L71: window.py → full `py -3 -m pytest -q`).

ALTERNATIVES CONSIDERED
- Rebuild the Settings/editor cards per change instead of a notice helper — rejected: L64, a rebuild loses typed text and costs a full card rebuild per keystroke; `grid_remove()` is the established pattern here.
- Keep the always-visible scrollbar and only recolour it — rejected: F13/mockup want absence, and the 20 px gutter costs the card width; the wrapper hook is 6 lines.
- Replace CTk's scrollbar with a plain `tkinter.ttk.Scrollbar` that self-hides — rejected: it changes the look (CTk's rounded thumb) and the theme tokens; grading is a layout gap, not a renderer swap.

RISK / BLAST RADIUS
11 findings, ~20 label sites + 4 layout structures in `window.py` plus `widgets.ScrollFrame`; every `*_notice_label`/`*_problem_label` text is asserted by many tests (they stay green as long as the helper still sets `text`). Must NOT change: the mark frames/morph (`icons.py` untouched), `ui_theme` token values, `_render_settings`' caching, `ScrollFrame`'s wheel/`_scroll_command` behaviour, and any measured copy of v3-31/v3-32. The `idle → "You're on the latest version"` line is a claim the controller cannot back: a *silent failed* startup check also lands on `idle` (controller.py:636), so after an offline start the card would claim "latest"; fixing that needs `controller.py` (out of SCOPE) — accept or reword. The new notice helper changes row privacy/height, so the Settings scrollbar may legitimately disappear (the F13 test must force overflow, as `test_window_responsiveness` already does).

QUESTION FOR ARCHITECT
May the builder edit `autostart.py:36` (`AVAILABLE_IN_EXE` → `"Only in the installed app"`) plus its two pins `tests/test_autostart.py:87` and `tests/test_window.py:746`? It is the ONE copy of the string (`window.py:476` aliases it, `autostart.reason()` and the tray use it), but `autostart.py` is not in SCOPE.

## LESSONS PROPOSED
- A `git archive HEAD | tar -x -C $TMP` copy with a scratch test under its `tests/` is a safe probe bed for UI measurements: the repo's conftest guards apply, and `app_helpers.make_controller(path, StandInModel())` avoids the model fixture (no `.git` → `model_locator` cannot fall back).
- A child Tk window is opaque over its parent's CTk canvas: an inner CTkFrame sized to the parent's interior height cuts a `border_width=1` field's border at the child's own right edge (measured field 137×35, body 88×35 at padx 10 → notch at x=98).
- A scrollbar wrapper is testable without a mapped window: `canvas.tk.call(canvas.cget("yscrollcommand"), first, last)` runs the registered Python callback, so `_scrollbar.winfo_manager()` is `''`/`'grid'` as the callback decides.

## Item

ITEM: v3-33-layout-gaps — no empty gaps, one control column, scrollbar only when needed, version shown once (Impeccable F11-F17, F31-F33, F38, F40)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 3, 4, 7)
SYMPTOM (Impeccable critique 2026-12-12; captures 618x872 from the source with the user's settings copy):
F11 (P2) Settings cards: empty notice CTkLabels still reserve ~28 px each (window.py ~1290, 1313, 1342, 1367, 1423,
   1458): dead gaps under the mic help, Sound, Appearance, Pause hotkey and Backup; Settings is ~4 screens tall.
F12 (P2) The same empty-label gaps in the inline editor (window.py ~2309, 2314, 2408, 2541, 2542, 2559).
F13 (P2) widgets.ScrollFrame shows its scrollbar with a full-height thumb when the content fits (Activity, Commands).
F14 (P2) The version shows 3 times (Updates "v2.4.1", "Current version: v2.4.1", About "Version 2.4.1").
F15 (P2) Settings › Pause hotkey field: an inner box breaks the field's right border (placeholder CTkLabel default width
   in a narrower `grid_propagate(False)` field, window.py ~1379-1389, 3563).
F16 (P2) "Type it instead" under the pause field floats off-axis and looks like static text.
F17 (P2) General card has no common control column (Start-with-Windows switch at the right edge, Sound switch ~75 px
   left because of its Test button, theme and pause controls their own widths).
F31 (P3) The Commands header "Commands 2" repeats the tab's count.
F32 (P3) Recent "Clear" is active on an empty list.
F33 (P3) About › Settings file: the end-ellipsis hides "settings.json"; the button says "Open".
F38 (P3) From source, Start with Windows shows "available in VoiceCommands.exe" as lower-case debug-looking text.
F40 (P3) The editor's Cancel/Save sit left-aligned at the bottom of the form.
EXPECTED (match the mockup):
1. One helper shows a notice label only when it has text (`grid()`) and removes it otherwise (`grid_remove()`); every
   Settings and editor notice uses it, so an empty notice takes 0 px (F11, F12). Messages still appear in place.
2. ScrollFrame hides its scrollbar while the content fits and shows it as soon as it does not (window resize, cards
   added/removed, theme switch); scrolling itself unchanged (F13).
3. Version appears ONCE, in About. The Updates card's idle status reads "You're on the latest version" (plus the
   last-check time if already known); update-available / progress / error states unchanged (F14).
4. Pause hotkey field draws one unbroken border at every state (empty, recording, set) (F15).
5. "Type it instead" (pause row and editor) is a link-style button: ACCENT_TEXT, aligned with its field's left edge,
   `cursor="hand2"` (F16).
6. General card: every row's main control sits in ONE right-aligned column of equal width; the Sound "Test" becomes a
   link "Play sample" inside the Sound subtitle line (F17). Mockup scene 7.
7. Commands header reads "Your commands" (no count; the tab keeps "Commands (n)") (F31).
8. Recent "Clear" hidden while the list is empty (F32).
9. About › Settings file: middle ellipsis that keeps the file name ("C:\Users\…\VoiceCommands\settings.json"), button
   "Show in folder" (F33).
10. From source: "Only in the installed app" in sentence case; in the exe no gap (helper of point 1) (F38).
11. Editor action row right-aligned, Save (primary) rightmost, Cancel left of it (F40).
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31/v3-32 behaviour and
  tokens unchanged; recognition logic frozen.
SCOPE: window.py, widgets.py, tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy.
  Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-33-layout-gaps/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
