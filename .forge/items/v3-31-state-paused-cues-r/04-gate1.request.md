# Gate 1 request — item v3-31-state-paused-cues-r (2026-12-12T02:51:49.792Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-31-state-paused-cues-r / Tier 1 (code)

SYMPTOM            MEASURED on HEAD `a5b529c` (`py -3 /tmp/vcv-repro/repro.py`, exit 0; real CTk root, real AppController, 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started): first drain tabs `['Activity','Commands (0)','Settings']`, mic `'Windows default'`, last empty `'Say one of your commands. It shows here.'`, subtitle `'Turn on to listen for your commands'`, both meters `('#35c97a','#35c97a')` at 0, Settings help `'Speak to test. The bar should move; …'`. After `show_commands_tab()`: settings loaded True, editor rows 2, label STILL `'Commands (0)'`, `_dirty False`; a further drain leaves (0)/`'Windows default'`. `repro2.py`: edit-save → form closed, both card borders `0/BORDER`, 3 live `after` jobs (no flash). `repro3.py`: off meters green at 0; listening-without-trigger keeps LAST_EMPTY. Not reproduced: nothing failed to reproduce.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` re-labels the segment (window.py:3782 via `_count_commands` :1710 — falls back to `editor_state()`) and paints the mic card (:3779); `drain` renders on `work or self._dirty` (:803), and `_dirty` starts True (:586), so the first drain paints with `settings is None`. `_on_tab_changed` (:1646): SETTINGS branch (:1655-1658) loads and paints settings but leaves `_dirty` False; COMMANDS branch (:1662-1665) calls `_paint_editor()` (:1732) and never `_sync_commands_tab()` (:1717). The lazy loads notify nobody (controller.py:867, :938). (2) F3/F21: `_render_last` (:4419) caches key `None` for "no trigger" and only shows constant LAST_EMPTY (:417, grid :1027); no state/phrase input, no button. (3) F9: off branch `bar.set(0)` + `progress_color=ui_theme.OK` (:4568-4571); `_build_meter` starts OK (:1121). (4) F10: help is an unstored local (:1285) from constant SETTINGS_HELP (:352). (5) F35: `form_save_clicked` (:3146) → `_finish_apply` (:3718) closes the form (:3737-3738) and the card repaints border 0/BORDER (:1981-1982); nothing remembers the saved index. (6) F36: `_header_subtitle` returns HEADER_PAUSED_HINT for every non-listening state (:3997-3999).
  MEASURED scope facts: with conftest's autouse `default_path` guard installed, a path-less `AppController().settings_file` RAISES (`repro_guard.py`); app.py:162 is the only `window.start()` caller and tests/test_app.py:225 builds a path-less real controller → the 1-line `settings_path` fixture edit is required. With an explicit tmp path: `exists False`, file NOT created (test_app.py:81 stays green). `settings.load()` CREATES a missing file (settings.py:431-437) ⇒ the start() hook must be an existence check. TEST RADIUS, MEASURED: 26 test files build a StatusWindow via `windows_on`/`make_window`/`editor_helpers`; item TEST-CMD has 26 files but only 22 of those 26 are window files; MISSING 4: tests/test_actions_ui.py, tests/test_pause_hotkey_ui.py, tests/test_window_polish.py, tests/test_window_switch_ring.py — ran them now: `24 passed in 43.58s`.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- **Only open gate finding is `item.md` TEST-CMD.** Replace its TEST-CMD line with this 30-file line (adds the 4 measured window files):
  `py -3 -m pytest -q tests/test_v36_state_cues.py tests/test_window.py tests/test_window_responsiveness.py tests/test_mic_picker.py tests/test_app_filter_ui.py tests/test_app.py tests/test_lock.py tests/test_quit.py tests/test_activity.py tests/test_ui_shell.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_commands_recorder.py tests/test_commands_v33_ui.py tests/test_hotkey_recorder_keys.py tests/test_import_export_settings.py tests/test_pause_hotkey_recorder.py tests/test_self_update_ui.py tests/test_settings_tab.py tests/test_smooth_meter.py tests/test_v33_polish.py tests/test_v34_polish.py tests/test_v241_fixes.py tests/test_logo_mark.py tests/test_window_loop_resilience.py tests/test_mic_auto_reconnect.py tests/test_actions_ui.py tests/test_pause_hotkey_ui.py tests/test_window_polish.py tests/test_window_switch_ring.py`
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file): self.controller.ensure_settings_ready()` BEFORE `after(0, self.drain)`; `__init__`/`drain()` stay load-free (tests/test_commands_editor.py:727).
- `_on_tab_changed`: SETTINGS branch after `_paint_settings()`: `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` + `_dirty = True`; COMMANDS branch same sync after `_paint_editor()` + `_dirty = True`.
- F3/F21 in `_render_last` keyed on `(state, enabled phrases)`: paused → LAST_PAUSED "Paused. Your commands do nothing until you turn on Listening." + primary `Start listening` button (`command=self._on_switch`, disabled in STATE_ERROR), gridded only paused-and-empty; listening → `Say “p1” or “p2”. The result shows here.` (enabled phrases only; 3 names joined `“a”, “b” or “c”`; >3 appends ` …` after the third; 0 enabled keeps LAST_EMPTY). F36 paused → `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label` (keep the `HEADER_PAUSED_HINT` constant: test_ui_shell.py:61 requires it); F9 off → `progress_color=ui_theme.SURFACE_2` (+ `_build_meter` start colour); F10 store the help label, SETTINGS_HELP_PAUSED = "Turn on Listening to test the microphone."
- F35: `form_save_clicked` passes `flash_index=self.editing_index` into `_start_apply`/`_finish_apply`; after `_paint_editor()` flash `editor_rows[i]["card"]` `border_width=1`/ACCENT, restore the stored values after 1500 ms (cancel before re-arm, `winfo_exists`, never on Add/Delete). MEASURED (customtkinter 6.0.0): configure → `1 ('#4c9eff',…)`, restore → `0 ('#dde1e7','#2f3440')`.
- tests/test_app.py:225 one line: `made = real_controller(settings_path=tmp_path / "settings.json")` (the migration test's path-less real controller; no file created, so test_app.py:81 stays green).
- REGRESSION: `tests/test_v36_state_cues.py`, 9 tests: `..._f1_commands_label_first_paint_after_start`, `..._f1_commands_label_after_lazy_load`, `..._f2_mic_name_first_paint`, `..._f3_paused_empty_says_paused_and_starts`, `..._f21_listening_empty_names_phrases`, `..._f9_off_meter_has_no_colour_fill`, `..._f10_help_follows_listening`, `..._f35_saved_edit_flashes_border`, `..._f36_paused_subtitle_names_count_and_mic`. Run `py -3 -m pytest -q tests/test_v36_state_cues.py`. Level B: real StatusWindow + real AppController, injected model/audio/hotkey; first-paint tests `own_root=True` + `close()` (cancels the 100 ms chain, :899-904). Pre-fix failures assert PRE-EXISTING observables (segment values, `cget("progress_color")`, `cget("text")`, `grid_info()`, border width/colour) — never a new attribute (L62).
- Must stay green: the 30 TEST-CMD files. Old-copy pins to change (both in radius, MEASURED green today: 37 passed, 33.98 s): tests/test_activity.py:501 (LAST_EMPTY on paused empty) and tests/test_ui_shell.py:133 (`HEADER_PAUSED_HINT`).

ALTERNATIVES CONSIDERED
- Deferred-only repaint (`_dirty` on tab change) — rejected: measured above, first paint still says Commands (0)/Windows default; Gate 1 round-1 named it.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a window neither reads nor creates settings.json.
- Controller notify hook in `ensure_settings_ready`/`ensure_editor_ready` — rejected: `notify()` wakes every subscriber (tray.refresh) and still cannot fix the first paint; a window-local load is smaller.

RISK / BLAST RADIUS   `start()` load also runs `_apply_hotkey` — MEASURED (`repro_load.py`): a file without `pause_hotkey` leaves `_hotkey None`/`_hotkey_key None`, so conftest's `no_real_hotkey` stays quiet; a saved hotkey would register at startup. It must NOT create settings.json on a first run (existence guard) and must not touch the model load. Copy changes break exactly the two pins above; the F3 button must be gridded only while paused-and-empty so tests/test_activity.py:498 (`last_empty_label.grid_info() != {}`) keeps meaning; the flash must not clobber a skipped-word WARN outline, and a second apply during the 1.5 s must cancel/guard the job. MUST NOT change: icons.py, the mark frames/morph/bounce, listener.py, settings.py, actions.py, updater.py, installer/, recognition, and the `_on_switch` path (reused as-is).

QUESTION FOR ARCHITECT   Apply the corrected 30-file `TEST-CMD` line above to `item.md` before Gate 1 — it is the only open finding (the 4 added window files are measured green, 24 passed/43.58 s); the technical plan needs no other change.

## LESSONS PROPOSED
- The window test radius cannot be grepped by `StatusWindow(`: windows are built through helpers (`app_helpers.windows_on`/`make_window`, `editor_helpers`, per-file `windows()` fixtures). Enumerate `grep -lE "windows_on|make_window|editor_helpers" tests/test_*.py` = 26 files and diff against the item TEST-CMD (v3-31 missed 4).
- [runner] `run.ts rerun` copies the parent `item.md`; a Gate 1 decision's named fixes are not written into `item.md` automatically, so the same reject repeats until the Architect edits the item — the re-run packet must restate the full corrected line.

## Input 2

### Investigator packet

```
ITEM / TIER
v3-31-state-paused-cues-r / Tier 1 (code)

SYMPTOM            MEASURED (re-measured on HEAD a5b529c, `py -3 /tmp/vcv-repro/repro.py`, exit 0; real withdrawn CTk root,
  real AppController, 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started):
  first drain tabs `['Activity','Commands (0)','Settings']`, mic `'Windows default'`, last empty `'Say one of your commands. It
  shows here.'`, subtitle `'Turn on to listen for your commands'`, both meters `('#35c97a','#35c97a')` at 0, Settings help
  `'Speak to test. The bar should move; …'`. After `show_commands_tab()`: settings loaded True, editor rows 2, label STILL
  `'Commands (0)'`, `_dirty False`; a further drain leaves (0) and `'Windows default'`. `repro2.py`: edit-save → form closed,
  both card borders `0/BORDER`, 3 live `after` jobs (no flash). `repro3.py`: off meters green at 0; listening-without-trigger
  keeps LAST_EMPTY. Not reproduced: nothing in the item failed to reproduce.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` re-labels the segment (window.py:3782 via `_count_commands` :1710 —
  it falls back to `editor_state()`, so a PRE-paint load is enough) and only `_render()` paints the mic card (:3779); `drain`
  renders on `work or self._dirty` (:803). `_on_tab_changed` (:1646) → `_paint_editor` (:1732) re-labels nothing; the lazy
  loads notify nobody (controller.py:867, :938). `_dirty` starts True (:586) so the FIRST drain paints with `settings is None`.
  (2) F3/F21: `_render_last` (:4419) caches key `None` for "no trigger" and only shows the constant LAST_EMPTY (:417, grid
  :1027); no state/phrase input, no button. (3) F9: off branch `bar.set(0)` + `progress_color=ui_theme.OK` (:4568-4571);
  `_build_meter` starts OK (:1121). (4) F10: the help is an unstored local (:1285) from constant SETTINGS_HELP (:352).
  (5) F35: `form_save_clicked` (:3146) → `_finish_apply` closes the form (:3020-3025) and repaints border 0/BORDER
  (:1981-1982); nothing remembers the saved index. (6) F36: `_header_subtitle` returns HEADER_PAUSED_HINT for every
  non-listening state (:3997-3999).
  NEW in this re-run, MEASURED on the SCOPE line: with conftest's autouse `default_path` guard installed, a path-less
  `AppController().settings_file` RAISES (`/tmp/vcv-repro/repro_guard.py`: "a test resolved the real APPDATA settings path");
  app.py:162 is the ONLY `window.start()` caller and tests/test_app.py:221-228 builds `real_controller()` with no path → the
  migration test needs the one-line `settings_path`. With an explicit tmp path: `exists False`, file NOT created
  (test_app.py:81 `--paused must not even load the settings` stays green). `settings.load()` CREATES a missing file
  (settings.py:431-437, measured absent→present) ⇒ the hook must be an existence check.
  TEST RADIUS, MEASURED (this is why the parent escalated): files that build a StatusWindow (`make_window`/`windows_on`/
  `editor_helpers`) = 26; item TEST-CMD covers 22 of them (+test_app/test_lock/test_quit + the new file). MISSING 4:
  tests/test_actions_ui.py, tests/test_pause_hotkey_ui.py, tests/test_window_polish.py, tests/test_window_switch_ring.py —
  ran them now: `24 passed in 53.20s`.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file): self.controller.ensure_settings_ready()`
  BEFORE `after(0, self.drain)`; `__init__`/`drain()` stay load-free (tests/test_commands_editor.py pins that).
- `_on_tab_changed`: SETTINGS branch `_dirty = True` before `return`; COMMANDS branch
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` after `_paint_editor()` + `_dirty = True`.
- F3/F21 in `_render_last` keyed on `(state, enabled phrases)`: paused → LAST_PAUSED "Paused. Your commands do nothing until
  you turn on Listening." + a primary `Start listening` button (`command=self._on_switch`, disabled in STATE_ERROR), gridded
  only when paused-and-empty; listening → `Say “p1” or “p2”. The result shows here.` (≤3 ENABLED phrases, " …" when more,
  0 enabled keeps LAST_EMPTY). F36 paused → `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label`;
  F9 off → `progress_color=ui_theme.SURFACE_2` (+ `_build_meter` start colour); F10 store the help label,
  SETTINGS_HELP_PAUSED = "Turn on Listening to test the microphone." (mockup :438; the mocked shorter listening text is NOT
  taken — the item says keep today's).
- F35: `form_save_clicked` passes `flash_index=self.editing_index` into `_start_apply`/`_finish_apply`; after `_paint_editor()`
  flash `editor_rows[i]["card"]` `border_width=1`/ACCENT, restore the stored values after 1500 ms (cancel before re-arm,
  `winfo_exists`, never on Add/Delete). MEASURED (customtkinter 6.0.0, /tmp/vcv-repro/repro_flash.py): runtime
  `configure(border_width=1, border_color=ACCENT)` → `1 ('#4c9eff',…)`, restore → `0 ('#dde1e7','#2f3440')`.
- REGRESSION: `tests/test_v36_state_cues.py` — `test_v36_f1_commands_label_first_paint_after_start`,
  `..._f1_commands_label_after_lazy_load`, `..._f2_mic_name_first_paint`, `..._f3_paused_empty_says_paused_and_starts`,
  `..._f21_listening_empty_names_phrases`, `..._f9_off_meter_has_no_colour_fill`, `..._f10_help_follows_listening`,
  `..._f35_saved_edit_flashes_border`, `..._f36_paused_subtitle_names_count_and_mic`.
  Run: `py -3 -m pytest -q tests/test_v36_state_cues.py`. Level B (real StatusWindow + real AppController, injected
  model/audio/hotkey, shared_root or `own_root=True` + close_controller, L68). Every pre-fix failure is an assertion on a
  PRE-EXISTING observable (option texts, `cget("progress_color")`, `cget("text")`, `grid_info()`, border width/colour, a
  child scan for the button/help) — never a new attribute (L62). The first-paint tests must build with `own_root=True` and
  `close()` (its after-cancel at :899-904) because `start()` arms a 100 ms chain.
- Must stay green: all 25 TEST-CMD files PLUS the 4 missing window files above. Old-copy pins to change (both already in the
  radius): tests/test_activity.py:501 (LAST_EMPTY text on a paused empty window) and tests/test_ui_shell.py:133
  (`HEADER_PAUSED_HINT`). MEASURED green today: the 4 additions (24 passed) and test_activity+test_ui_shell (37 passed).

ALTERNATIVES CONSIDERED
- Deferred-only repaint (`_dirty` on tab change) — rejected: measured above, the first paint still says Commands (0)/
  Windows default, and Gate 1 round-1 named it.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a
  window neither reads nor creates settings.json.
- A controller notify hook in `ensure_settings_ready`/`ensure_editor_ready` (the item's optional "dirty hook") — rejected:
  `notify()` wakes every subscriber (tray.refresh) and still cannot fix the first paint; a window-local load+dirty is smaller.

RISK / BLAST RADIUS   The `start()` load also runs `_apply_hotkey` — MEASURED (/tmp/vcv-repro/repro_load.py) that a settings
  file without `pause_hotkey` leaves `_hotkey None` / `_hotkey_key None`, so conftest's `no_real_hotkey` stays quiet; a file
  that HAS one would register at startup (controller.py:804-812). It must NOT create settings.json on a first run (existence
  guard) and must not touch the model load. Copy changes break exactly the two pins above; the F3 button must be gridded only
  while paused-and-empty so tests/test_activity.py:498 (`last_empty_label.grid_info() != {}`) keeps meaning, and the flash must
  not clobber a skipped-word card's WARN outline. MUST NOT change: icons.py, the mark frames/morph/bounce, listener.py,
  settings.py, actions.py, updater.py, installer/, recognition, and the toggle path (`_on_switch` is reused as-is).

QUESTION FOR ARCHITECT   The item's TEST-CMD is still 4 files short of "every test file that builds StatusWindow"
  (tests/test_actions_ui.py, tests/test_pause_hotkey_ui.py, tests/test_window_polish.py, tests/test_window_switch_ring.py —
  measured green now, 24 passed/53 s). Add them to TEST-CMD, or freeze the list as is?

## LESSONS PROPOSED
- This repo's window test radius cannot be grepped by "StatusWindow(": the windows are built through helpers
  (`app_helpers.make_window`/`windows_on`, `editor_helpers`, per-file `windows()` fixtures), so enumerate
  `grep -l "windows_on\|make_window\|editor_helpers" tests/test_*.py` = 26 files and diff against TEST-CMD (v3-31 missed 4).
```

## Item

ITEM: v3-31-state-paused-cues-r (re-run of v3-31-state-paused-cues) — v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
ARCHITECT NOTE: v3-31 escalated on an Architect item error (TEST-CMD narrower than the packet's test radius; Gate 1 rejected twice). This re-run carries the WHOLE window test radius (every test file that builds StatusWindow + the app/lock/quit/mic-picker files Gate 1 named) and the test_app.py fixture line in SCOPE. Gate 1 round-1 design note stays binding: a deferred-only repaint does NOT satisfy first-paint F1/F2/F36 on a paused start.
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, all critique findings; mockup design/ui-v3-refine.html scene 1 "Paused start" + scene 2)
SYMPTOM (Impeccable critique 2026-12-12, F1 verified by the Architect at file:line):
F1 (P1) A paused start shows the tab "Commands (0)" above 2 command cards. `controller.ensure_editor_ready()` /
   `ensure_settings_ready()` load settings.json lazily and never notify; `_on_tab_changed` (window.py:1646) calls
   `_paint_editor()` (window.py ~1700), which never calls `_sync_commands_tab()`; only `_render()` (window.py:3782) does,
   and `drain()` renders only on `work or self._dirty`.
F2 (P1) Same cause: Activity › Microphone shows "Windows default" while Settings shows the saved device (HyperX).
F3 (P1) While NOT listening, Activity › Last trigger still says "Say one of your commands. It shows here." (LAST_EMPTY).
F9 (P2) Activity and Settings meters draw a green dot at 0 when off (`bar.set(0)` with progress_color OK).
F10 (P2) Settings › Microphone help says "Speak to test. The bar should move" while paused (the bar cannot move).
F21 (P2) The listening empty state does not name the phrases to say.
F35 (P3) Saving an edited command closes the form silently.
F36 (P3) The paused subtitle drops the "N commands · mic" context the listening subtitle has.
EXPECTED (match the mockup's copy and states):
1. From the FIRST paint of every tab (paused or listening start), the Commands tab label count and the Activity mic name
   equal the loaded settings (F1, F2). A lazy settings load must leave the window consistent (e.g. mark dirty / repaint
   the tab label and mic name), never wait on the Tk thread.
2. Not listening: Last trigger empty text = "Paused. Your commands do nothing until you turn on Listening." plus a
   primary "Start listening" button that does exactly what the header switch does (same path, same guards) (F3).
   Listening with no trigger yet: 'Say "<p1>" or "<p2>". The result shows here.' naming up to 3 ENABLED phrases, then
   "…" (F21). An existing last trigger is shown as today.
3. A meter that is off shows no coloured fill (track colour only); while listening it behaves exactly as today (F9).
4. Settings › Microphone help when not listening: "Turn on Listening to test the microphone."; when listening keep the
   current help text (F10).
5. After Save of an EDITED command, that command's card border shows ACCENT for ~1.5 s (`after()`), then returns (F35).
6. Paused subtitle: "Paused · <n> commands · <mic name>" in the same shape as the listening subtitle (F36).
GUARDS: no change to icons.py, the header mark frames or the V -> bars morph/bounce code (user I66); recognition logic
  frozen; the Tk thread never waits; existing behaviour outside these points unchanged.
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new), tests/test_app.py (the 1-line `settings_path` fixture edit the v3-31 Gate 1 named).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py tests/test_window.py tests/test_window_responsiveness.py tests/test_mic_picker.py tests/test_app_filter_ui.py tests/test_app.py tests/test_lock.py tests/test_quit.py tests/test_activity.py tests/test_ui_shell.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_commands_recorder.py tests/test_commands_v33_ui.py tests/test_hotkey_recorder_keys.py tests/test_import_export_settings.py tests/test_pause_hotkey_recorder.py tests/test_self_update_ui.py tests/test_settings_tab.py tests/test_smooth_meter.py tests/test_v33_polish.py tests/test_v34_polish.py tests/test_v241_fixes.py tests/test_logo_mark.py tests/test_window_loop_resilience.py tests/test_mic_auto_reconnect.py

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues, escalated — gate1 rejected twice (last: TEST-CMD in item.md still misses 7 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`, `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py`), and `SCOPE` does not yet include the 1-line `settings_path` fixture edit in `tests/test_app.py`.) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-31-state-paused-cues-r/04-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 04)
