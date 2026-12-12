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
