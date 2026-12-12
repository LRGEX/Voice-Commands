I have the measurements I need. Here is the packet.

```
ITEM / TIER
v3-31-state-paused-cues-r-r / Tier 1 (code)

SYMPTOM            MEASURED on HEAD a964049 (`py -3 %TEMP%\vcv-repro-rr\repro.py`, exit 0; real withdrawn CTk root, real
  AppController + 2 commands + `mic_device:"HyperX QuadCast S"`, real Vosk model injected, never started):
  first drain → tabs `['Activity','Commands (0)','Settings']`, mic card `'Windows default'`, last-empty
  `'Say one of your commands. It shows here.'` gridded, subtitle `'Turn on to listen for your commands'`, both meters
  `('#35c97a','#35c97a')` at 0, `_dirty False`, settings loaded False (F1,F2,F3,F9,F36). After `show_commands_tab()`
  + drain → settings loaded True, 2 editor rows, label STILL `'Commands (0)'`, mic still `'Windows default'`,
  `_dirty False` (F1,F2). repro3 (Settings tab): picker `'HyperX QuadCast S (not connected)'` while the Activity card
  says `'Windows default'`; help label `'Speak to test. The bar should move; …'`, meter transform 0, paused (F2,F10).
  repro2: real Edit-button + form Save → form closed, card `border_width 0` / `('#dde1e7','#2f3440')`, 3 live `after`
  jobs, no flash (F35); `_render_last({"last_trigger": None})` → `'Say one of your commands. It shows here.'` (F21).
  Not reproduced: nothing.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` re-labels the segment (window.py:3788 via `_count_commands` :1710,
  which falls back to `editor_state()`) and paints the mic card (:3782); `drain()` renders only on `work or self._dirty`
  (:803) and `_dirty` starts False after the first pass (:586), so the first paint happens with `settings is None`.
  `_on_tab_changed` (:1646) SETTINGS branch (:1655-1660) / COMMANDS branch (:1662-1668) load lazily and never mark dirty;
  `_paint_editor` (:1732) never calls `_sync_commands_tab` (:1717). The lazy loads notify nobody (controller.py:867, :938).
  (2) F3/F21 MEASURED: `_render_last` (:4419) reads only `snapshot["last_trigger"]`, caches key None and always grids
  the constant LAST_EMPTY (:417 grid :1027) — no state, no phrases, no button.
  (3) F9 MEASURED: off branch `bar.set(0)` + `progress_color=ui_theme.OK` (:4570-4571), `_build_meter` starts OK (:1121);
  `target = self.controller.level if self._listening else None` (:4550), so "off" is level None.
  (4) F10 MEASURED: help text is an unstored local CTkLabel (:1285) from SETTINGS_HELP (:352) — the label was found only
  by widget walk (type `CTkLabel`), no attribute, no state read.
  (5) F35 MEASURED: `form_save_clicked` (:3146) → `_start_apply` (:3676) → `_finish_apply` (:3718) closes the form
  (:3741-3743) and repaints cards `border_width 0` (:1981-1982); nothing remembers the saved index.
  (6) F36: `_header_subtitle` returns HEADER_PAUSED_HINT (:3999) for every non-listening state.
  MEASURED scope: path-less `AppController().settings_file` RAISES under conftest's `no_real_appdata` guard
  (`repro4.py`); `settings.load` CREATES a missing file (settings.py:431-437) ⇒ a `start()` hook must test existence.
  tests/test_app.py:225 is the only path-less real controller reaching `window.start()` (app.py:162; test_quit.py
  replaces StatusWindow, test_app.py:111 passes a path). Pins I ran now: `tests/test_activity.py tests/test_ui_shell.py
  tests/test_commands_editor.py tests/test_app.py` → 57 passed, 119.82 s.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file):
  self.controller.ensure_settings_ready()` BEFORE `after(0, self.drain)`; `__init__`/`drain` stay load-free
  (test_commands_editor.py:727 pins it). Gives the paused first paint F1/F2/F36 without a deferred-only repaint.
- `_on_tab_changed`: after `_paint_settings()` and after `_paint_editor()` add
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` + `self._dirty = True` (a lazy load leaves the
  window consistent). F36 `_header_subtitle` (:3990): paused → f"Paused · {n} command{s} · {mic}" from
  `_count_commands` + `_mic_label` (:4005); keep HEADER_PAUSED_HINT defined (:236, test_ui_shell.py:61 reads it).
- F3/F21 keyed in `_render_last` on (state, enabled phrases): paused → LAST_PAUSED "Paused. Your commands do nothing
  until you turn on Listening." + primary `Start listening` button `command=self._on_switch` (:4789, same toggle thread),
  gridded only paused-and-empty, `state` copied from `_render_status`'s switch guard (:3953-3954); listening → enabled
  phrases, ≤3 joined `“a” or “b”`, `…` after the third, 0 enabled keeps LAST_EMPTY; existing trigger unchanged.
- F9: off branch `progress_color=OK if self._listening else ui_theme.SURFACE_2` (:4570) with `_listening` in the cache
  key, `_build_meter` start colour SURFACE_2 (:1121) — `level is None` is ALSO listening-with-no-chunk (:4550), so the
  colour must not key on None alone. F10: store the help label (:1285) and switch it between SETTINGS_HELP and
  "Turn on Listening to test the microphone." from `_render_settings` by `snapshot["listening"]`.
- F35: `form_save_clicked` (:3146) passes `flash_index=self.editing_index` (never Add/Delete/card switch) through
  `_start_apply`/`_finish_apply`; after `_paint_editor()` set `editor_rows[i]["card"]` `border_width=1`/ACCENT and
  restore the stored values after 1500 ms (`after_cancel` before re-arm, `winfo_exists`, skip on failure and on a
  skipped-word WARN outline). tests/test_app.py:225 → `made = real_controller(settings_path=tmp_path / "settings.json")`.
  Old-copy pins to change (item allows): tests/test_ui_shell.py:133 and tests/test_activity.py:498-501.
- REGRESSION: `tests/test_v36_state_cues.py`, 9 Level B tests — `..._f1_commands_label_first_paint_after_start`,
  `..._f1_commands_label_after_lazy_load`, `..._f2_mic_name_first_paint`, `..._f3_paused_empty_says_paused_and_starts`,
  `..._f21_listening_empty_names_phrases`, `..._f9_off_meter_has_no_colour_fill`, `..._f10_help_follows_listening`,
  `..._f35_saved_edit_flashes_border`, `..._f36_paused_subtitle_names_count_and_mic`; run
  `py -3 -m pytest -q tests/test_v36_state_cues.py`. Real StatusWindow + real AppController with injected
  model/audio/hotkey; first-paint tests `own_root=True` + `close()`. Pre-fix failures assert PRE-EXISTING observables
  (segment values, `cget("text")`, `cget("progress_color")`, `grid_info()`, border width/colour) — never a new attribute
  (L62). TEST RADIUS = the item's `TEST-CMD` line as it now stands (whole suite): direct window construction is 28 files
  (`grep -lE "windows_on|make_window|editor_helpers|StatusWindow" tests/test_*.py`), and per the Architect note 41/49
  files reach the window indirectly.

ALTERNATIVES CONSIDERED
- Deferred-only repaint (`_dirty` on tab change alone) — rejected: measured, the first paint still shows Commands (0) /
  Windows default; Gate 1 round-1 named it.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a
  window neither reads nor creates settings.json.
- Controller notify hook in `ensure_settings_ready`/`ensure_editor_ready` — rejected: `notify()` wakes every subscriber
  (tray.refresh) and still cannot fix the first paint; a window-local existence-guarded load is smaller.

RISK / BLAST RADIUS   `start()`'s load also runs `_apply_hotkey` (controller.py:771): a file WITHOUT `pause_hotkey` leaves
  the hotkey off, so conftest's `no_real_hotkey` stays quiet on the migration test's tmp path; it must NOT create
  settings.json on a first run (existence guard) and must not touch the model load. Copy changes break exactly the two
  pins above (both measured green today) and the F3 button must stay gridded ONLY while paused-and-empty so
  test_activity.py:498 (`grid_info() != {}`) keeps meaning. The flash must not clobber a skipped-word WARN outline, must
  cancel a previous job, and a second apply during the 1.5 s must not crash a repainted card. MUST NOT change: icons.py,
  the header mark frames / V → bars morph/bounce, listener.py, settings.py, actions.py, updater.py, installer/,
  recognition, and the existing `_on_switch` path (reused as-is).

QUESTION FOR ARCHITECT   none — the two former gate findings (TEST-CMD radius, `tests/test_app.py` in SCOPE) are now
  correct in item.md; the technical plan is unchanged and measured.

## LESSONS PROPOSED
- A meter's "off" state in window.py is `level is None`, which is ALSO listening-with-no-chunk yet (`target = ... if
  self._listening else None`, window.py:4550): recolour by `self._listening` AND put it in the meter cache key, or the
  paused→listening-silent transition keeps the old colour.
- The Settings › Microphone help label is a local with no attribute (window.py:1285); a widget-text pin needs a recursive
  `cget("text")` walk (CTkLabel reports `winfo_class() == "Frame"`, a `winfo_class()=="CTkLabel"` filter finds nothing).
```
