## ITEM / TIER
`v3-16-actions-ui` — Non-hotkey actions UI (editor Action Type selector + card/Activity display + Command Test button) · **TIER 2** · KIND code.

## SYMPTOM
Reproduced (OS-temp pytest probes driving the REAL window + REAL `settings.validate_command`; repo untouched):
```
CARDS [(0, 'media', 'play_pause', 'empty')]        # keycaps frame has 0 children
CARD_KEYS [... 'edit','index','keys','phrase','warn']   # no 'test_button'
form_open True / save_state disabled / form_command hotkey '' ''
PRE hotkey problem "'' is not a keyboard shortcut"
WRITTEN [{'phrase':'discord clip that','hotkey':'alt+c',...,
          'action_type':'hotkey','action_value':'','action_args':''}]   # media action LOST
LAST keys_holder children []      RECENT chip 'Pressed'
SNAPSHOT_KEYS [... 'warnings']    # no 'action_test_error'
RUNNER CALLS ['play some music']  # controller.test_command works today
```
Probes: `PYTHONPATH=<repo> py -3 -m pytest <temp>/test_v316_probe{,2,3}.py -p vcv_tests_conftest -q -s` (probe conftest loads the real `tests/conftest.py` by file path; all 3 exit 0 after fixes to the probe itself).

## ROOT CAUSE
All MEASURED (probe output + source read):
1. `window.py:1870-1885` `_form_command()` builds `settings.Command(phrase, hotkey, min_confidence, cooldown_sec, apps=…)` — the three action fields are never passed, so `Command`'s defaults (`listener.py:153-155`) make every form command a `hotkey` command with `action_value=""`. Probe 3 shows the written JSON.
2. `window.py:1949-1965` `_update_form()`'s `by_field` has only `phrase/hotkey/min_confidence/cooldown_sec/apps`, so `validate_action`'s `action_value: …` problems reach `problems` (Save blocked at `:1995-1998`) but are never displayed; `settings.py:319-322` already applies `validate_action(..., check_exists=True)`.
3. Card: `window.py:1572` `keys = widgets.keycaps(meta, command.hotkey)` with `hotkey=""` draws an empty frame (probe: 0 children); `window.py:1615-1651` builds only Edit/Delete, no Test.
4. Activity: `window.py:3281` `_set_keycaps(last.get("hotkey"))` → `:3284-3295` clears `keys_holder` and draws nothing for `""`; `_row_outcome` `:3532-3538` → chip `"Pressed"` (probe). History/last-trigger dicts DO carry `action_type`/`action_label` (`controller.py:855-868`, `:889-893`).
5. Data-shape facts for the fix: `editor_state()["commands"]` are `Command` objects (`controller.py:634`) — **no `action_label` attribute**; only `snapshot()["commands"]` dicts have it (`controller.py:67-76`). `snapshot()` has **no** `action_test_error` key (measured); the controller exposes the plain attribute (`controller.py:180`, set at `:966-972`).
6. `import tkinter` does not expose `filedialog` (measured `hasattr(tkinter,'filedialog') == False`) — the Browse seam needs an explicit `import tkinter.filedialog`.

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
- `StatusWindow.__init__` (`window.py:398`): add `browse_executable=None`, resolved in the body to `tkinter.filedialog.askopenfilename` (+ explicit `import tkinter.filedialog`); `_build_editor` (`:1018-1037`) gains `action_type_var`, `media_key_var`, `action_value_var`, `action_args_var` with `_field_changed` traces.
- `_build_editor_card` (`:1660`): "Action type" `CTkOptionMenu` (5 labels → `actions.ACTION_*`), wrap the existing hotkey block in `self.hotkey_panel`, add one panel frame per type in `self.action_panels = {"media"|"type"|"launch"|"url"}` with `media_key_menu`/`action_text_entry`/`action_path_entry`+`action_browse_button`+`action_args_entry`/`action_url_entry`, plus `action_problem_label`; show/hide with `grid_remove()`/`grid()` in `_paint_action_panel()` (L64), initial state read from `action_type_var` (a repaint rebuilds the card), and call `_stop_recording()` when leaving `hotkey`. Add new entries to `_set_form_fields_enabled` (`:2221`).
- `_form_command` (`:1870`) passes `action_type`/`action_value`/`action_args` (hotkey → `""`, `""`); `_update_form` (`:1949`) adds those three names to `by_field`, feeds `action_problem_label` (value/args) and leaves hotkey problems on `hotkey_problem_label`; Save stays disabled while any problem exists.
- Cards: hotkey path untouched (`:1572`); non-hotkey → badge label with `actions.action_summary(command)` in the same meta row; add `entry["test_button"]` → `controller.test_command(command)`; put `controller.action_test_error` into the `_render_editor` key (`:1505-1509`) and show it on `editor_notice_label` (never blocking).
- Activity: `_render_last`/`_set_keycaps` and `_render_recent`/`_update_recent_row`/`_row_outcome` branch on `entry.get("action_type","hotkey")`; hotkey rendering byte-identical (`Pressed Alt+C` is pinned), non-hotkey shows `entry["action_label"]`; `_render_recent`'s key (`:3406`) also includes the action fields.

REGRESSION: `test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action` in **`tests/test_actions_ui.py`**
`py -3 -m pytest -q -rf tests/test_actions_ui.py -k V3_16_ACTION_REG`
Pre-fix fails by assertion twice (MEASURED): `_form_command().action_type` is `hotkey`, and `form_save_button` is `disabled`; then Save and assert `settings.json` keeps `action_type="media"`, `action_value="play_pause"`.
Stay green: `tests/test_commands_cards.py`, `test_commands_editor.py`, `test_commands_recorder.py`, `test_app_filter_ui.py`, `test_activity.py`, `test_window.py` (chip `Pressed Alt+C` at `:204`, keycaps at `:235`), `test_multi_command.py`, `test_pause_hotkey_*`, `test_ui_shell.py`; builder runs the full suite once.

## ALTERNATIVES CONSIDERED
- Rebuild `Command` from a per-type dict of widgets instead of one panel per type: more branching in `_form_command`, no clean `grid_remove()` swap or testable visibility → rejected.
- Make `controller.snapshot()` carry `action_test_error` (as the item's snippet implies): `controller.py` is out of scope and the attribute already exists → rejected.

## RISK / BLAST RADIUS
`_build_editor_card`'s hard-coded rows 4–23 must be re-laid out for the new panels (no test pins form row numbers, but `recorder_field`/`hotkey_entry` visibility pins at `test_commands_recorder.py:288-301` and `confidence_notice_label` at `test_commands_cards.py:397` must keep working); `_render_editor`'s key must include the action type indirectly (a model-load repaint must not snap back to the hotkey panel) and `controller.action_test_error` (else the Test failure never paints). Must NOT change: hotkey card keycaps and rows 2/3 (apps badge/warn, `test_app_filter_ui.py:191-196`), `Pressed Alt+C`, keys without action keys in `history` (default `hotkey`), and any `actions.py`/`settings.py`/`controller.py`/`listener.py`/`tray.py` behaviour.

## QUESTION FOR ARCHITECT
`controller.snapshot()` has no `actor_test_error` key and `controller.py` is out of scope — approve reading the `controller.action_test_error` attribute directly (my plan), or do you want the item to allow a one-line `snapshot()` addition instead?

## LESSONS PROPOSED
- A probe outside the repo cannot reuse `tests/conftest.py` via `-p conftest`/`conftest.py` (root conftest wins / `ImportPathMismatchError` on `tests/conftest.py`); load it by file path in a uniquely named plugin module (`-p vcv_tests_conftest`) and add `-p`-only fixtures.
- `import tkinter` alone does NOT provide `tkinter.filedialog` (measured `hasattr == False`) — an injected Browse seam must import the submodule.
- `editor_state()["commands"]` are `Command` objects while `snapshot()["commands"]` are dicts with `action_label` (`controller.py:634` vs `:67-76`); cards must use `actions.action_summary(command)`.
