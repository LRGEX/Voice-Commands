```
ITEM / TIER
v2-05 A failed microphone save shows its error on the Settings tab and the picker reverts to the saved device · TIER 1 (code, risk high)

SYMPTOM            MEASURED (scratch script in %TEMP%, real CTk root + real AppController, tmp settings file, `settings.save` monkeypatched to raise OSError; repo untouched, HEAD fbabc99):
  `py -3 %TEMP%\vcv_repro_mic_error.py` →
    menu shows: 'Windows default'  saved mic_device: None  mic_message before: ''
    --- after the failed save ---
    menu shows: 'Microsoft Sound Mapper - Input'      <-- the UNSAVED pick
    mic_message: ''  mic_notice_label: ''
    apply_message: 'could not save the settings: disk full (injected)'
    file has mic_device? False                                                (exit 0)
  Matches the auditor's minor 1 exactly.

ROOT CAUSE         Two defects on the same failure path (both MEASURED above):
 1. window.py:1939 `self.apply_message = "" if ok else (message or "")` — the failure text goes to ONE sink,
    `apply_message`, which the picker never reads; it is painted only by `_render_editor` (window.py:1165-1166
    `lines.append(self.apply_message)` -> editor_notice_label) and `_update_form` (window.py:1559
    `form_message_label.configure(text=self.apply_message)`) — both on the Commands tab. `_render_microphone`
    (window.py:2022) paints only `self.mic_message`.
 2. window.py:2036 `if key == self._mic_key: return` — the key is `(state["mic_device"], names)` and a FAILED save
    leaves the saved device unchanged, so the picker is never rebuilt; `mic_menu.set(selected)` (window.py:2053)
    is never reached and the option menu keeps the label the user picked (CTk writes it on the pick itself,
    `_dropdown_callback`, ctk_optionmenu.py:365-395).
 Why `closes_form` cannot carry the origin: MEASURED (%TEMP%\vcv_repro_theme_sound.py) — the theme and the sound
 switch also apply with `closes_form=False` (window.py:2665, 2702) and produce their own notices
 (`theme_message: 'the theme was not saved'`, `sound_notice: 'the sound setting was not saved'`); a
 `closes_form=False` failure routed to `mic_message` would mislabel them.
 Controller side, MEASURED by source + repro: controller.py:552-555 returns `(False, "could not save the settings: …")`
 BEFORE any stop/start, so the listener state is untouched on a save failure ("paused stays paused"; and the
 prototype run showed "listening stays listening, same thread").
 Fix prototype (both scratch scripts, no repo edit) satisfies wanted 1-4: menu back to 'Windows default',
 mic_message == the controller's text, apply_message '', file byte-identical; and after a successful pick
 mic_message '' + menu/file hold the new device.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
 - window.py:__init__ (~:315): add `self._apply_mic = False` beside `_apply_closes_form`.
 - window.py:_start_apply (:1903): `self._apply_mic = mic_device is not _KEEP_MIC`. NO call-site change: only
   `mic_apply_clicked` (:2093) passes a mic choice; form/theme/sound all keep `_KEEP_MIC`, and `_KEEP_MIC` is module
   private so it is exactly "this apply carried a picker choice".
 - window.py:_finish_apply (:1935): read+clear the flag; on `ok` keep today's three lines; on `not ok and from_mic`:
   `apply_message = ""`, `mic_message = message or ""`, `_mic_key = None` (rebuilds from `state["mic_device"]`, so a
   RESTART_MESSAGE failure still shows the NEW saved device, never a stale label);
   otherwise (form or any other origin) today's `apply_message = message or ""`.
 - window.py:2015-2020 docstring: it still says the picker "Apply"s; one-line correction (auditor minor 3).
 - Commands tab after a mic failure: I choose "no error there" (`apply_message` stays "") — a bare
   "could not save the settings: …" on a tab where nothing was saved is misleading; the error appears once, on the
   tab that caused it. A Commands-form failure is unchanged (wanted 3).
 - REGRESSION (must fail pre-fix by assertion, MEASURED as the pre-fix values above):
   tests/test_mic_picker.py::test_a_failed_mic_save_shows_its_error_on_the_settings_tab_and_keeps_the_saved_device
   asserts mic_message == "could not save the settings: <injected>", mic_notice_label text == mic_message,
   mic_menu.get() == "Windows default", settings file bytes unchanged, apply_message == "", controller paused.
   A second, listening variant: test_a_failed_mic_save_while_listening_does_not_restart_the_run (one listener
   thread, same thread object, state "listening", menu reverted).
   Extend tests/test_commands_editor.py::test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab
   (:440) with `assert window.mic_message == ""` (guard, passes pre- and post-fix).
   Success side already pinned: test_a_pick_while_paused_saves_the_file_and_keeps_it_paused (file holds it, paused),
   test_apply_while_listening_restarts_one_listener_with_that_microphone (`mic_menu.get() == name`),
   test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it (`mic_message == ""` after a clean apply).
   RUN: `py -3 -m pytest -q tests/test_mic_picker.py -k failed_mic_save -rf`
   widen: `py -3 -m pytest -q tests/test_mic_picker.py tests/test_settings_tab.py tests/test_commands_editor.py -rf`
 - Must stay green (measured baseline: 37 passed in 22.8 s for test_mic_picker.py + test_settings_tab.py):
   test_mic_picker, test_settings_tab, test_commands_editor (shares `_finish_apply`), test_window, test_ui_shell
   (theme apply, shares `_finish_apply`-driven `_render_theme`). Full suite not required (not cross-cutting).

ALTERNATIVES CONSIDERED
 - Explicit `origin="form"|"mic"|"theme"|"sound"` parameter on `_start_apply`: 4 call sites churn for no gain — the
   theme/sound notices already come from their own renderers (window.py:2169-2178, 2705-2717), and only the mic
   origin needs the new sink. Rejected (bigger diff, one more value to keep in sync at 4 places).
 - Have the Settings tab paint `apply_message` (route the error by reading it in `_render_microphone`): rejected —
   one widget with two channels breaks wanted 3 (a failed form save would then paint the mic notice) and still
   leaves `_mic_key` stale, so the menu would keep the unsaved device.
 - `mic_menu.set(<previous label>)` instead of `_mic_key = None`: rejected — the picker must show what the file
   holds; on a restart failure the file already holds the NEW device, so restoring the old label would be a fresh lie.

RISK / BLAST RADIUS
 `_finish_apply` also serves the form Save/Delete, the theme and the sound switch: their branches (`apply_message`,
 `_close_form`, `_paint_editor`, `_dirty = True`) must stay exactly as today. Must NOT change: the no-op guards
 (`_on_mic_selected` :2071-2084), the label->value map (`_mic_values`), the success path (notice cleared, form
 closes on form saves), `mic_message` from a Refresh (`_finish_refresh` :2128). `_mic_key = None` costs one option-menu
 rebuild (<= ~10 values) on the failure path only. No settings/listener code touched; the save failure never stops the run.

QUESTION FOR ARCHITECT
 A theme or sound save that fails also leaves its text in `apply_message` (MEASURED: the Commands tab then shows
 "could not save the settings: …" although nothing was edited there — window.py:1939 with :2665/:2702). Cleaning that
 up is the same one-line rule for two more origins: in scope for this item, or a separate backlog line?

## LESSONS PROPOSED
- A control that moved tabs must carry its ERROR sink with it: `apply_message` is the Commands form's channel and
  only the Commands tab paints it (window.py:1166, 1559), so a mic pick on Settings fails silently
  (measured: `mic_message: ''`, `apply_message: 'could not save the settings: …'`). (v2-05)
- A `_mic_key`-style cache keyed on the SAVED value cannot repaint a REFUSED pick: the key didn't change, so the
  option menu keeps the label CTk already wrote (window.py:2036 vs :2053). A revert must clear the cache key, not
  guess the old label. (v2-05)
- `closes_form=False` does not identify the microphone origin: the theme and the sound switch pass it too and have
  their own notices (window.py:2665, 2702). Use the presence of `mic_device is not _KEEP_MIC` instead. (v2-05)
```
