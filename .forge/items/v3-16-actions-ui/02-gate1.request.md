# Gate 1 request — item v3-16-actions-ui (2026-12-07T20:40:11.962Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v3-16 Non-hotkey actions UI (Commands editor Action Type selector + card/Activity display + Command Test button)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I51 (locked): Commands tab inline editor has an Action Type selector (`Hotkey` / `Media key` / `Type text` / `Launch app` / `Open URL`) that swaps the input control per type (hotkey recorder, media dropdown, text entry, executable path + optional arguments + Browse button, URL entry), command cards and Activity Last Trigger / Recent display the action cleanly, and each command card has a "Test" button that runs `controller.test_command()`.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-15-actions-core-r` added `actions.py`, `Command.action_type`/`action_value`/`action_args`, `settings.validate_action`, and `controller.test_command()`, but `window.py` has no UI for non-hotkey actions:
1. `window.py` `_form_command()` rebuilds `settings.Command(...)` without `action_type`/`action_value`/`action_args`, so editing and saving a non-hotkey command silently resets it to `hotkey` and wipes `action_value` (L67).
2. Command cards show empty keycaps for non-hotkey commands, have no "Test" button, and Activity Last Trigger / Recent show empty keycaps for non-hotkey triggers.

WANTED:
1. Inline command editor (`window.py`):
   - Add an **Action type** selector (`self.action_type_menu` / `CTkOptionMenu` or `CTkSegmentedButton`, bound to `self.action_type_var`) with the 5 choices: `Hotkey`, `Media key`, `Type text`, `Launch app`, `Open URL` (mapped to `actions.ACTION_HOTKEY`..`ACTION_URL`).
   - Swap the action input area cleanly via `grid_remove()` / `grid()` (L64) when the action type changes:
     - `hotkey`: existing hotkey recorder + "Type it instead" + entry (unchanged behaviour).
     - `media`: `CTkOptionMenu` (`self.media_key_menu`, bound to `self.media_key_var`) listing the 6 `actions.MEDIA_KEYS` with human-readable labels (`Play / Pause`, `Next track`, `Previous track`, `Mute`, `Volume up`, `Volume down`).
     - `type`: `CTkEntry` (`self.action_text_entry`, bound to `self.action_value_var`) for the text to type.
     - `launch`: `CTkEntry` (`self.action_path_entry`, bound to `self.action_value_var`) + `"Browse…"` button (`self.action_browse_button`, calling an injectable `browse_executable` seam on `StatusWindow.__init__` defaulting to `tkinter.filedialog.askopenfilename`, so tests NEVER open a real OS file dialog!) + optional `"Arguments (optional)"` `CTkEntry` (`self.action_args_entry`, bound to `self.action_args_var`).
     - `url`: `CTkEntry` (`self.action_url_entry`, bound to `self.action_value_var`) for `https://...` / `http://...`.
   - Switching away from `hotkey` disarms the hotkey recorder cleanly.
   - Update BOTH `_form_command()` AND `_update_form()` `by_field` (L67) so `action_type`, `action_value`, and `action_args` are populated on Edit, validated live via `settings.validate_command` / `settings.validate_action(..., check_exists=True)` (showing problems on an `action_problem_label` / `hotkey_problem_label` and disabling Save when invalid), and preserved on Save.
2. Command cards (`window.py`):
   - For `action_type == "hotkey"`: keep today's keycaps display byte-for-byte identical.
   - For non-hotkey actions (`media`, `type`, `launch`, `url`): display `command["action_label"]` (or `actions.action_summary(...)`) in a clean styled badge/label instead of empty keycaps.
   - Add a **"Test"** button (`entry["test_button"]`) in the card's `actions` row alongside Edit and Delete: clicking it calls `self.controller.test_command(command)` (with a clean non-blocking status/error notice if `controller.snapshot()["action_test_error"]` is set, never blocking Tk).
3. Activity tab (`window.py`):
   - In Last Trigger card and Recent rows: when `entry.get("action_type", "hotkey") == "hotkey"`, render keycaps as today; for non-hotkey entries, display `entry.get("action_label") or entry.get("hotkey", "")` cleanly (no empty keycaps).

SCOPE: `window.py`, tests. No changes to `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_command` + injected `action_runner` and `browse_executable`; NEVER open real OS dialogs, NEVER fire real actions, NEVER show a visible window):
- **REGRESSION**: editing and saving an existing non-hotkey command (e.g. `action_type="media"`, `action_value="play_pause"`, `hotkey=""`) preserves `action_type="media"` and `action_value="play_pause"` in `settings.json` (fails pre-fix: `_form_command` resets it to `hotkey` / `""`).
- Editor type switching: selecting each of the 5 types shows the right input control and hides the others; switching away from `hotkey` disarms the recorder; saving a `media`, `type`, `launch` (existing tmp file + args), and `url` command persists cleanly to `settings.json`.
- Live validation: invalid URL (`javascript:alert(1)`), missing launch file path, and empty `type` text show an error and disable `form_save_button`; `browse_executable` seam populates `action_value_var` without opening a real dialog.
- Command card display + Test button: non-hotkey card displays `action_label` instead of empty keycaps; clicking the card's Test button invokes the controller's injected `action_runner` with that command without restarting the listener.
- Activity tab: a triggered non-hotkey event renders its `action_label` in Last Trigger and Recent rows.
- Existing `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_activity.py`, and `tests/test_app_filter_ui.py` stay green.

OUT OF SCOPE: hotkey recorder VK fix (`v3-17`), `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER open real file dialogs or fire real actions in tests (use injected seams + conftest guards, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-16-actions-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
