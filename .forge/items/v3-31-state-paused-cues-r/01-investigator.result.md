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
