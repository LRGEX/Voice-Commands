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
