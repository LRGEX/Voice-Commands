# Gate 2 request — item v3-33-layout-gaps (2026-12-12T07:07:19.570Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v3-33-layout-gaps (round 2, base `59d883d` → `bfb28a9`, item base `3a13a9d`)

**Q1 — does it fix the item?** PASS.

| # | Claim | Evidence (current tree) |
|---|---|---|
| 1 | F11 notices take 0 px | every Settings notice `grid_remove()`d at build (`window.py:1390,1414,1441,1468,1529,1564`) and driven only through `_notice` (`1300-1317`), which `grid()`s only when text is non-empty; `_update_visible` restores in place (`1903-1909`) |
| 2 | F12 editor rows | `delete_reason`/`editor_notice` (`1234,1240`), `recorder_hint` (`2459`), every `_form_message_label` (`1290-1297`), `form_message_label` (`2707`); all writers use `_notice`/`_set_field_message` (grep: no direct `.configure(text=…)` on them) |
| 3 | F13 scrollbar | `widgets.py:471-499`: the canvas `yscrollcommand` is re-pointed at `_sync_scrollbar`, which still calls `_scrollbar.set()` then grid/grid_remove on a fraction change; horizontal branch handled; no re-grid on theme (`ctk_scrollable_frame.py:_set_appearance_mode`/`_create_grid` only on radius/border) |
| 4 | F14 version once | Updates version label deleted (`window.py:1571` area); About is the only `version.VERSION` (`1612`; grep: 1 hit); idle/up-to-date line `_update_latest_text` (`1917-1922`) + `_update_checked_at` |
| 5 | F15 border | no inner body frame: `pause_recorder_body = pause_recorder_field` (`1488`), children inset `padx=10, pady=2`, text height 20 inside a 32 px field (`3700-3716`) — for placeholder, keycaps and armed label |
| 6 | F16 links | `_link_button` (`1319-1331`): ACCENT_TEXT, `width=1`+`anchor="w"`, CTkButton's own `cursor="hand2"` (`ctk_button.py:495-507`); pause link at the field's padx (`1519-1521`), editor link at the entry's padx (`2463-2464`) |
| 7 | F17 one column | `_setting_row` sets `minsize=182`, nothing right of col 1 (`1699-1726`); pause Save/Clear moved into `pause_actions` under the field (`1504-1518`); Sound Test is a link in the subtitle line (`1431-1435`) |
| 8 | F31/F32/F33/F38/F40 | header `COMMANDS_HEADER` (`142`, count label gone), `_update_visible(clear_button, bool(entries))` (`4859`), `_ellipsize_middle_px` (`5324-5369`) + "Show in folder" (`371`), `AVAILABLE_IN_EXE` (`autostart.py:36`), editor row `sticky="e"`, Save col 1 > Cancel col 0 (`2690-2698`) |

Root causes confirmed at file:line; siblings checked (no other version draw, no other `_ellipsize`, all four `setting_rows` share the column, all `ScrollFrame` users are the 3 tabs). Guards hold: `icons.py`, `ui_theme.py`, `listener.py`, `controller.py`, `settings.py`, `CLAUDE.md` have an **empty** diff and no morph/header lines changed; autostart change is the gate-approved string only.

**Tests I ran**
- `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed** (8.2 s), incl. the two-direction ScrollFrame test on real content and the "notice still appears" control.
- `py -3 -m pytest -q <29 UI/autostart files: actions_ui, activity, app, app_filter_ui, commands_cards, commands_editor, commands_recorder, commands_v33_ui, import_export_settings, logo_mark, mic_auto_reconnect, mic_picker, pause_hotkey_recorder, pause_hotkey_ui, quit, self_update_ui, settings_tab, ui_shell, v241_fixes, v33_polish, v34_polish, v36_contrast, v36_state_cues, window, window_loop_resilience, window_polish, window_responsiveness, window_switch_ring, autostart>` → **313 passed** (709 s).
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → **1 passed** (new module builds no root).

**Fail-before read (`07`)**: before `59d883d` exit 1 on a real assertion — `pause_hotkey still keeps a column right of its control: [(170,0,0,35),(170,0,60,35),(230,0,0,35)]`; after exit 0. That is the measured 48 px defect (a trailing Save/Clear column), not a tautology; a re-introduced trailing column fails it. `04`'s NEW-TESTS-CMD at `3a13a9d` = 4 failed / 1 passed; the one pass is `test_V336_a_notice_still_appears_in_place`, the intended control (it must pass pre-fix), so its before-mode fits. Test level B throughout, L68-style shared root, no fakes, no paid/real-desktop calls.

**Q2 — findings** (all minor):
- minor: two editor notices still keep their own hide/show instead of the new helper — `confidence_notice_label` (`window.py:3093-3097`) and `_set_picker_notice` (`3764-3772`), contrary to EXPECTED 1's "every … uses it". User-visible outcome is already correct (0 px when empty), so no defect remains.
- minor: the gate note asked to verify `cursor="hand2"` on **both** links; the test pins only the pause link (`tests/test_v36_layout.py:200`). Both come from `_link_button`, so risk is low.
- minor: Recent "Clear" is only pinned hidden-when-empty; no test pins it reappearing with entries (a "hidden forever" regression would pass).
- minor (docs, Architect-owned): `BUILD.md:183` still quotes "available in VoiceCommands.exe"; `CLAUDE.md:17` still says Sound "plus a Test button" and About "Open folder". **DOCS FOR ARCHITECT.**

## LESSONS PROPOSED
- A layout pin must read LIVE geometry (`grid_bbox`, `winfo_x()+winfo_width()`), not the configured `minsize`/`sticky`: `sticky="e"` read "right-aligned" while a trailing column in one row moved the pause field 48 px (fail-before `07`).
- When an item says "one helper, every notice uses it", grep every `…_notice_label`/`…message_label` writer, not only the F-numbered ones — two editor notices (`window.py:3093`, `3766`) still keep a private copy of the hide/show logic.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item?

| # | Claim | Verdict | Evidence (post-fix tree, HEAD 59d883d) |
|---|---|---|---|
| F11 | Empty Settings notices take 0 px | PASS | `window.py:1289-1315` (`_form_message_label` + `grid_remove`; `_notice` = text + `_update_visible`), applied at `1236/1240, 1388, 1412, 1440, 1466, 1522, 1557, 2105, 3987, 4042, 5098, 5172, 5285` |
| F12 | Same in the editor | PASS | all 6 rows via `_form_message_label`/`_notice`/explicit hide (`2444-2452, 2565-2571, 2724, 2928, 2964-2976, 3098`) |
| F13 | Scrollbar only while needed | PASS | `widgets.py:462-500`: canvas `yscrollcommand` → `_sync_scrollbar`, `grid_remove()` at (0,1), `grid()` otherwise. Both directions proven naturally in the standalone test; my probe shows the real Commands/Activity/Settings frames are wired to it |
| F14 | Version once, in About | PASS | only `window.py:1605`; `update_version_label` gone; `UPDATE_LATEST` `392`, `_update_latest_text` `1910-1913`, stamp `1938` |
| F15 | One unbroken border, every state | PASS | `1472-1495`: inner body frame gone, children inset `padx=10, pady=2`, field 32 high. I also probed the **set** state: keycaps frame is inset `padx 12 / pady 2` |
| F16 | Link-style "Type it instead" | PASS | `_link_button` `1317-1330` (ACCENT_TEXT, `width=1`+`anchor="w"`, CTk's `hand2`), used at `1512` and `2454` |
| F17 | One right-aligned control column | **FAIL** | see Q2 major |
| F31 | "Your commands" | PASS | `142`, `1214`; count label removed; tab still `Commands (1)` |
| F32 | Clear hidden on an empty list | PASS | `4847-4851` |
| F33 | Middle ellipsis + "Show in folder" | PASS | `_ellipsize_middle_px` `5317-5361` (keeps name, measured, `startswith("C:")`), `372` |
| F38 | Sentence case, no gap in the exe | PASS | `autostart.py:36`; `window.py:487` reads it; `_notice` hides it when empty |
| F40 | Editor actions right, Save rightmost | PASS | `2679-2691` (`sticky="e"`, Cancel col 0, Save col 1) |

**Commands run:** `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed** (8.4 s); `py -3 -m pytest -q` (TEST-CMD) → **624 passed, 2 skipped** (13 m 47 s). Fail-before file read, not re-run: the REG test fails pre-fix on the F11 assertion (`mic_notice_label still reserves its row`), i.e. for this defect, and it is not a mock/tautology.

**Test quality:** level B as documented, no fakes, no E2E claim needed; the two new helpers are reached behind `hasattr` and fail pre-fix as named assertions (L18-safe). `test_V336_a_notice_still_appears_in_place` passing pre-fix is the declared control, correct in that role.
- **major, test blind spot:** the F17 block (`tests/test_v36_layout.py:135-146`) reads back the `minsize` the builder just wrote and asserts `"e" in sticky` — true for `"ew"`. It therefore cannot see that the layout does not do what it claims (below). Only `grid_bbox`/`winfo_x` on the live rows can.
- minor: the REG test's pre-fix failure stops at its first block, so the F15/F16/F31/F32/F40 assertions are never reached pre-fix; their pre-fix failure is implied by the diff, not measured.
- minor: the runner's NEW-TESTS-CMD ran only `tests/test_v36_layout.py` while 6 test files were copied, so the 5 changed pins (`Only in the installed app`, idle update copy, `Play sample`, path ellipsis) were never exercised at 3a13a9d.

## Q2 — Findings

**major — F17/EXPECTED 6 is only partly delivered; the pause row's main control is still off the common column.**
`_setting_row` (`window.py:1691-1700`) gives every row `col0 weight=1`, `col1 minsize=170`. But `pause_hotkey_clear_button` is gridded at **column 3** (`1510-1511`) and is **never hidden** — `_paint_pause_hotkey_mode` (`3735-3751`) toggles only field/entry/save. Measured on the real window (withdrawn root, `grid_bbox`/`winfo_x`, physical px, scale 1.25): autostart/sound `col1 = 0..170`, appearance `0..182`, pause `col1 = 0..170` **plus `col3 = 170..230`** — so in a laid-out card the switch/theme right edge is the row's right edge while the pause field's right edge is **60 px (48 design px) in**, i.e. the same per-row right-edge disagreement F17 reports (the pre-fix file sat at the same offset). The Appearance column also measures **182 px, not the 170** of `SETTING_CONTROL_WIDTH` (`376`): the theme selector is 167 px and its scaled `padx=(12,0)` is 15 px, so `167+15=182 > 170` — the builder's constant comment ("wide enough … measures 167 px") forgot the padding. Both are 2-line fixes (reserve the trailing width in every row, or drop the padx from the constant); the test must assert positions, not the config. Evidence that would settle the intent question: a rendered 618×872 General card beside mockup scene 7 — but the measurement itself is unambiguous and contradicts the code's own comment "an extra button goes to column 2, never into the main column's place".

**minor:**
- `_render_settings_notice` (`window.py:5467-5476`) sets the Backup notice with `configure(text=…)+_update_visible` instead of `_notice`, contradicting EXPECTED 1's "every Settings notice uses it" (same effect, duplicated logic).
- `autostart.py:20` docstring still quotes the old user string `("available in VoiceCommands.exe")` — stale after the copy change at `:36`.
- F15 is pinned only in the empty state; the recording/set states are unasserted (verified by hand, they are inset — a pin would be cheaper than the hand check).
- Nothing out of scope: diff is exactly 9 files, no `icons.py`/`ui_theme.py`/`controller.py`/`settings.py`/`listener.py` change, no new deps, no token or recognition change, no destructive ops.

## LESSONS PROPOSED
- A layout regression must assert geometry, not configuration: `grid_columnconfigure(minsize)` + `"e" in sticky` passed while the real rows were 60 px out of line (v3-33 `grid_bbox` evidence).
- A "one column of N px" constant must include the row's own `padx`: 167 px control + 15 px scaled padx = a 182 px column behind a `minsize=170` (v3-33 Appearance row).
- [runner] `NEW-TESTS-CMD` should run every copied test file, not only the new one: 5 changed pins here were never exercised at the pre-fix commit.

VERDICT: REJECT: major — F17/EXPECTED 6 incomplete (pause field 48 design px left of the common right column behind an always-gridded Clear; Appearance column measures 182 px vs 170) and the REG test's F17 assertions read only the configured minsize/sticky, so they cannot catch either.

## Input 3

### Builder

last line: DONE bfb28a9

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 763713 ms)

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
The runner writes .forge/items/v3-33-layout-gaps/10-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 10)
