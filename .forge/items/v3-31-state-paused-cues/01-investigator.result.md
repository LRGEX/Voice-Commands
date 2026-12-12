```
ITEM / TIER
v3-31-state-paused-cues / Tier 1 (code)

SYMPTOM            MEASURED. `py -3 /tmp/vcv-repro/repro.py` (exit 0; real CTk root withdrawn, real AppController,
  settings.json = 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started):
    A settings loaded before paint: False
    B after first drain tabs: ['Activity', 'Commands (0)', 'Settings']
    B mic card: 'Windows default'    B last empty: 'Say one of your commands. It shows here.'
    B subtitle: 'Turn on to listen for your commands'
    B activity/settings meter progress_color: ('#35c97a','#35c97a') value 0   (green, off)
    B settings help: 'Speak to test. The bar should move; the app listens only for your phrases.'
    C after Commands click: tabs 'Commands (0)', editor rows: 2, _dirty: False
    E back on Activity, two more drains: mic 'Windows default', subtitle unchanged
  `repro2.py`: after an EDIT save → `form_open False`, card0 `border_width 0` / BORDER, no new after job.
  `repro3.py`: `_visible=True` drains keep both off meters OK-green; listening with no trigger keeps LAST_EMPTY.
  Not reproduced: nothing in this item failed to reproduce.

ROOT CAUSE         (1) F1/F2 MEASURED: the only `_sync_commands_tab` caller is `_render()` (window.py:3782) and
  `drain()` renders only on `work or self._dirty` (window.py:803). The lazy loads `ensure_editor_ready`
  (window.py:1663) and `ensure_settings_ready` (:1657) notify nobody (controller.py:938/867 never notify), and
  `_paint_editor` (:1732) does not re-label the segment. `_render_mic_card` (:4504) is called only from `_render`
  (:3779), so a Settings-tab load never repaints the Activity mic name. Proof: C/E/F above (dirty False; the same
  data paints correctly after a forced render — repro2 shows "Commands (2)" after the save's `_dirty`).
  (2) F3/F21 MEASURED: `_render_last` (:4419) caches key `None` for "no trigger" (:4426-4432) and only ever shows
  the constant `LAST_EMPTY` (:417, grid at :1027); no button, no state/phrase input.
  (3) F9 MEASURED: the off branch draws `bar.set(0)` + `progress_color=ui_theme.OK` (window.py:4570-4571) and the
  builder starts every meter OK (:1121).
  (4) F10 MEASURED: the Settings help label is a LOCAL variable at :1285 with the constant `SETTINGS_HELP` (:352) —
  no attribute, no listening state.
  (5) F35 MEASURED: an edited save closes the form (`_apply_closes_form` → `_close_form`, window.py:3734-3735,
  :3020) and repaints cards with border 0/BORDER (:1981-1982); nothing remembers the saved index.
  (6) F36 MEASURED: `_header_subtitle` returns `HEADER_PAUSED_HINT` for every non-listening state (:3997-3999,
  :236) instead of "Paused · n commands · mic".
  HYPOTHESIS (only the trigger list is unmeasured): after the F3 button starts a listener, no other render site is
  needed — the start's REQUEST_REFRESH already repaints (window.py:799-803, controller.py:384-392).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `_on_tab_changed`: after either ensure call set `self._dirty = True`; in the COMMANDS branch call
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` right after `ensure_editor_ready()` so that
  tab's own paint is already right (no controller change needed — no notify hook).
- window.py `_render_last`: key on `(state, enabled phrases)`; paused → `LAST_PAUSED = "Paused. Your commands do
  nothing until you turn on Listening."` + a primary `Start listening` button (command `self._on_switch`, state
  `disabled` in STATE_ERROR, hidden unless paused-and-empty); listening → `Say “p1” or “p2”. The result shows here.`
  (≤3 ENABLED phrases, “”, " or " before the last, " …" when more; 0 enabled → keep LAST_EMPTY).
- window.py `_render_meter`: off → `progress_color=ui_theme.SURFACE_2` (track), still `set(0)`; listening keeps OK.
  `_build_meter` starts on SURFACE_2. `_render_settings` gains `SETTINGS_HELP_PAUSED = "Turn on Listening to test the
  microphone."` on a stored label (cache by state). `_header_subtitle` paused branch →
  `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label`.
- window.py `_start_apply(flash_index=…)`: `form_save_clicked` passes the EDITED index; `_finish_apply` flashes that
  card (`border_width=1`, `border_color=ui_theme.ACCENT`) after `_paint_editor()`, then restores the stored values
  after 1500 ms (`root.after`, job stored and cancelled before re-arming, `winfo_exists` guard; never on Add/Delete).
- REGRESSION: tests/test_v36_state_cues.py — `test_v36_f1_commands_label_after_lazy_load`,
  `test_v36_f2_activity_mic_after_settings_load`, `test_v36_f3_paused_empty_says_paused_and_starts`,
  `test_v36_f21_listening_empty_names_phrases`, `test_v36_f9_off_meter_has_no_colour_fill`,
  `test_v36_f10_help_follows_listening`, `test_v36_f35_saved_edit_flashes_border`,
  `test_v36_f36_paused_subtitle_names_count_and_mic`. Run: `py -3 -m pytest -q tests/test_v36_state_cues.py`.
  Level B (real StatusWindow + real AppController, injected Vosk model/audio/hotkey; shared_root + close_controller,
  L68). Pre-fix each fails by assertion on a pre-existing observable (label text/count, cget colours, subtitle text,
  `getattr(..., None) is not None`, border_width).
- Must stay green: the 13 TEST-CMD files, plus (they read the changed labels) tests/test_window.py,
  tests/test_window_responsiveness.py, tests/test_mic_picker.py, tests/test_app_filter_ui.py. Old-copy pins expected
  to change: tests/test_activity.py:500 (LAST_EMPTY text), tests/test_ui_shell.py:133 (HEADER_PAUSED_HINT).

ALTERNATIVES CONSIDERED
- Eager load in `StatusWindow.__init__`/first drain — rejected: tests/test_commands_editor.py:732 pins that building
  and draining a window must NOT read or create settings.json; also it would register a saved pause hotkey earlier.
- `_notify()` from `ensure_settings_ready`/`ensure_editor_ready` — rejected: wakes every subscriber (tray.refresh)
  and duplicates what the window already knows; a window-local `_dirty` is smaller and cannot disturb the tray.

RISK / BLAST RADIUS   The F36/F3/F21 copy changes break the two old pins above; `_sync_commands_tab` must keep the
  segment selection (`configure(values=…)` leaves it stale); one extra full `_render` per tab click only (the idle
  drain must keep reading no state); the off-meter change must not touch rise/fall, the 10/s poll or the listening
  path; the flash must not appear on Add/Delete nor clobber the skipped-word WARN outline and must not raise if the
  card is rebuilt/destroyed. MUST NOT change: icons.py, the mark frames/morph, listener.py, settings.py, actions.py,
  updater.py, installer, recognition, the toggle path (reuse `_on_switch`).

QUESTION FOR ARCHITECT   Is the deferred repaint enough (a paused start shows "Commands (0)"/"Windows default" until
  the first tab visit loads settings, then the dirty repaint fixes every tab), or must `window.start()` call
  `controller.ensure_settings_ready()` (1 ms, no model) before the first drain so the mockup's paused start is exact —
  which would also register a saved pause hotkey on a `--paused` start (today it does not)?

## LESSONS PROPOSED
- A lazy controller load has no UI notification by design: the window's `_dirty` flag is the only repaint request
  (`drain` renders on `work or _dirty`, window.py:803), so a lazy load is fixed window-side, not in the controller.
- tests/test_commands_editor.py:732 pins "building the window does not read or create settings.json": an eager
  first-paint fix must hook `StatusWindow.start()`, never `__init__`/`drain()`.
```
