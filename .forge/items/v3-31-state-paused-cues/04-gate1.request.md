# Gate 1 request — item v3-31-state-paused-cues (2026-12-12T02:34:57.436Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-31-state-paused-cues / Tier 1 (code)

SYMPTOM            MEASURED. `py -3 /tmp/vcv-repro/repro.py` (exit 0; real withdrawn CTk root, real AppController, settings.json = 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started):
  first drain tabs `['Activity','Commands (0)','Settings']`, mic `'Windows default'`,
  last empty `'Say one of your commands. It shows here.'`, subtitle `'Turn on to listen for your commands'`,
  both meters `('#35c97a','#35c97a')` value 0, Settings help `'Speak to test. The bar should move; …'`.
  After `show_commands_tab()`: tabs STILL `'Commands (0)'`, `_dirty False`, editor rows 2 — the label never catches up.
  In a `git archive HEAD` copy at `/tmp/vcv-gate1-check` with the candidate fix: `repro5.py` first paint (`start(); root.update()`) = `['Activity','Commands (2)','Settings']`, mic `'HyperX QuadCast S'`; `repro6.py` (lazy path, no `start()`) after the click = `'Commands (2)'`, `_dirty True`, after drain mic HyperX.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` calls `_sync_commands_tab` (window.py:3782) and `_render_mic_card` (:3779); `drain` renders only on `work or self._dirty` (:803-804). `_on_tab_changed` (:1646) → `_paint_editor` (:1732) never re-labels; `ensure_settings_ready` (controller.py:867) / `ensure_editor_ready` (:938) notify nobody. `_dirty` starts True (:586), so the first drain paints with `settings is None` → Commands (0)/Windows default. F1/F2 need a load BEFORE that first drain.
  (1b) NEW, MEASURED, contradicts the gate's prescription taken literally: the unconditional `start()` load fails `tests/test_app.py:81` (`"--paused must not even load the settings"`) — on the archive copy + one-line `start()` fix: `py -3 -m pytest -q tests/test_app.py::test_paused_mode_brings_up_a_tray_with_no_listener` → `1 failed`. Cause: `settings.load()` CREATES a missing settings.json (settings.py:431-437; repro4: absent→present in 9.1 ms). With an existence guard, 12 pass, but `test_app.py::test_app_main_migrates_the_old_start_bat_vbs` then fails: its REAL `AppController()` has `settings_path=None`, so any path lookup in `start()` trips tests/conftest.py:44 (`"a test resolved the real APPDATA settings path"`, controller.py:936 → `default_path`). Giving that test's controller `settings_path=tmp_path/"settings.json"`: `tests/test_app.py tests/test_lock.py tests/test_quit.py` → `13 passed` (exit 0).
  (2) F3/F21 MEASURED: `_render_last` (:4419) caches key `None` for "no trigger" and only ever shows the constant `LAST_EMPTY` (:417, grid :1027); no state/phrase input, no button.
  (3) F9 MEASURED: off branch `bar.set(0); bar.configure(progress_color=ui_theme.OK)` (:4569-4571) and `_build_meter` starts OK (:1121).
  (4) F10 MEASURED: the help is an unstored local at :1285 with constant `SETTINGS_HELP` (:352); no state dependency.
  (5) F35 MEASURED (prior repro2): an edited Save closes the form (`_close_form` :3020, `editing_index=None` :3025) and repaints border 0/BORDER (:1981-1982); nothing remembers the index.
  (6) F36 MEASURED: `_header_subtitle` returns `HEADER_PAUSED_HINT` for every non-listening state (:3997-3999).

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file): self.controller.ensure_settings_ready()` BEFORE `after(0, self.drain)`; `__init__`/`drain()` stay load-free (tests/test_commands_editor.py:727-742 stayed green in the copy). A no-file first run shows the true defaults (measured: Commands (0), Windows default, file not created).
- window.py `_on_tab_changed`: SETTINGS branch `_dirty = True` before return; COMMANDS branch `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` + `_dirty = True` after `_paint_editor()` (measured: label correct immediately after the click).
- F3/F21 in `_render_last`: key on `(state, enabled phrases)`; paused → `LAST_PAUSED` + `Start listening` button `command=self._on_switch` (disabled in STATE_ERROR, hidden unless paused-and-empty; `_on_switch` :4789 untouched); listening → `Say “p1” or “p2”. The result shows here.` (≤3 ENABLED phrases from `snapshot["commands"]`, " …" when more; 0 enabled keeps LAST_EMPTY). F9: off → `progress_color=SURFACE_2` (:4570) + `_build_meter` start colour. F10: store the label, key the text on state (`SETTINGS_HELP_PAUSED`). F36: paused branch → `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label`. F35: `form_save_clicked` passes `flash_index=self.editing_index` into `_start_apply` (:3676) and `_finish_apply` (:3718) flashes `editor_rows[i]["card"]` (dict at :2068) `border_width=1/border_color=ACCENT` after `_paint_editor()`, restore after 1500 ms (cancel before re-arm, `winfo_exists`, never on Add/Delete; `close()` cancels all after jobs :899-904; CTkFrame runtime border configure MEASURED working).
- REGRESSION: `tests/test_v36_state_cues.py` — `test_v36_f1_commands_label_first_paint_after_start`, `test_v36_f1_commands_label_after_lazy_load`, `test_v36_f2_mic_name_first_paint`, `test_v36_f3_paused_empty_says_paused_and_starts`, `test_v36_f21_listening_empty_names_phrases`, `test_v36_f9_off_meter_has_no_colour_fill`, `test_v36_f10_help_follows_listening`, `test_v36_f35_saved_edit_flashes_border`, `test_v36_f36_paused_subtitle_names_count_and_mic`. Run `py -3 -m pytest -q tests/test_v36_state_cues.py`. Level B (real StatusWindow + real AppController, injected model/audio/hotkey, shared_root + close_controller). Pre-fix failures are assertions on PRE-EXISTING observables: label/option texts, `cget("progress_color")`, `grid_info()`, border width/colour, and a child scan for the button / for the help text (NOT new attributes, L62). The first-paint tests call `start()` then the drain body (`root.update()`/`drain()`); the flash test asserts immediately, then `wait_until` the restore (≤3 s).
- Must stay green: the item's 13 TEST-CMD files PLUS `tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py` (gate) AND `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py` (every `app.main()` driver; measured 13 passed with the guard + the one test edit). Old-copy pins to change: tests/test_ui_shell.py:133 (`HEADER_PAUSED_HINT`), tests/test_activity.py:500-501 (LAST_EMPTY on a paused empty window).

ALTERNATIVES CONSIDERED
- Controller-side `ensure_settings_ready(only_if_exists=True)` (2 lines, path stays in the controller, respects the "window never resolves APPDATA" comment at window.py:606-609): equivalent to the measured window check; not run, so the measured variant is the one to build.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a window neither reads nor creates settings.json.
- Deferred repaint only (`_dirty` in `_on_tab_changed`) — rejected by the gate and by repro.py: the first paint still says Commands (0)/Windows default.

RISK / BLAST RADIUS   The start() load surfaces a broken-file error banner and registers the saved pause hotkey at startup (controller.py:886; blank default = no-op, measured `_hotkey None`), and builds the Commands/Settings rows on the first drain (measured 2 rows, no extra timer). It must NOT create settings.json on a first run (measured: the guard prevents it). `tests/test_app.py:81` and the migration test are the app.main drivers. Copy changes break the two pins above; `last_empty_label` must stay gridded while paused (tests/test_activity.py:498). The flash must not appear on Add/Delete, must restore the card's ORIGINAL border (1/WARN when skipped), and must not raise on a rebuilt/destroyed card. The off-meter change must not touch rise/fall or the listening colour (test_activity.py:333 WARN/OK). MUST NOT change: icons.py, mark frames/morph, listener.py, settings.py, actions.py, updater.py, installer, recognition, the toggle path (`_on_switch` reused).

QUESTION FOR ARCHITECT   May the radius include `tests/test_app.py`? The measured fix needs exactly ONE test edit there: `test_app_main_migrates_the_old_start_bat_vbs`'s `make_controller()` must pass `real_controller(settings_path=tmp_path/"settings.json")`, because its real controller has `settings_path=None` and the startup settings read trips conftest's real-APPDATA guard. With that edit + the existence guard: test_app+test_lock+test_quit = 13 passed and test_app.py:81 ("--paused must not even load the settings") stays green; the unconditional load breaks it (1 failed).

## LESSONS PROPOSED
- `settings.load()` CREATES a missing settings.json (settings.py:431-437), so a startup hook that loads settings must check the file exists first: an unconditional `window.start()` load fails test_app.py:81 ("--paused must not even load the settings").
- tests/conftest.py:44 makes any `controller.settings_file` / `settings.load(None)` resolution in a test an assertion failure, so app.main drivers that build `AppController()` with no explicit path (test_app.py::test_app_main_migrates…) must pass a tmp settings path once startup reads settings.

## Input 2

### Investigator packet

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

## Item

ITEM: v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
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
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py tests/test_activity.py tests/test_ui_shell.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_settings_tab.py tests/test_smooth_meter.py tests/test_v33_polish.py tests/test_v34_polish.py tests/test_v241_fixes.py tests/test_logo_mark.py tests/test_window_loop_resilience.py tests/test_mic_auto_reconnect.py

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-31-state-paused-cues/04-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 04)
