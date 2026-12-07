ITEM / TIER · v3-11 per-command foreground app filter UI (Commands cards + inline editor + running-app picker) · TIER 2 · KIND code

SYMPTOM observed evidence:
- `grep -n "apps" window.py` → no output, exit 1 (**MEASURED**): window.py has zero references to `apps` — no badge, no field, no picker, no seam.
- Repro script `C:\Users\n1a1b1\AppData\Local\Temp\v311_investigator_repro.py` (real CTk root `withdrawn`, real controller, tmp settings, no mic/keys/listener start; `EXIT=0`):
  `BEFORE settings.json: {... 'apps': ['Wow.exe']}` → `editor_state[0]: Command(... apps=('Wow.exe',))` → `has apps_var on window: False` → `_form_command() -> Command(..., apps=())` → `Save button state: normal` → `apply_message: ''` → `AFTER settings.json: {... 'apps': []}`. **MEASURED**: one Edit+Save silently wipes `apps`.

ROOT CAUSE (**MEASURED**, file:line):
1. `window.py:1697-1700` `_form_command()` builds `settings.Command` from only `phrase_var/hotkey_var/confidence_var/cooldown_var` — no `apps=` → dataclass default `apps=()` (`listener.py:147 apps: tuple[str, ...] = ()`; `settings.py:32` re-exports that class). `form_save_clicked` (`window.py:1955` builds it, `:1969` writes it into `commands[self.editing_index]`) then `_start_apply` → `controller.apply_settings` → `settings.save` persists `apps: []`.
2. Nothing feeds the field back in: `edit_command_clicked` (`window.py:1849-1876`) reads only the four fields; `_build_command_card` (`window.py:1418-1513`) never renders `command.apps`; no `apps_var` exists (`_build_editor` `window.py:948-966` creates only the four vars).
3. Latent once the field is added: `_update_form`'s `by_field` (`window.py:1756-1759`) has no `"apps"` key, so the loop at `:1760-1765` drops `validate_command`'s `apps: …` problem — Save would stay enabled live (the click itself is still blocked by `form_save_clicked:1957` re-running `validate_command`).

INVESTIGATOR AGREEMENT: single investigator.

PLAN + TEST RADIUS (files/functions):
- `window.py:StatusWindow.__init__` (~:375): add `list_running_apps=None` → `self._list_running_apps = list_running_apps or foreground_app.running_app_names` (module exists since v3-10).
- `window.py:_build_editor` (:948): add `self.apps_var` (StringVar) + trace → `_field_changed("apps")`; `add_command_clicked` (:1822) sets `""`, `edit_command_clicked` (:1867) sets `", ".join(command.apps)`.
- `window.py:_build_editor_card` (rows 14→18): insert "Only in apps" `CTkEntry` (`apps_entry`), `pick_app_button` → `pick_app_clicked` (reads seam, appends with case-insensitive dedupe; empty list → muted message, never raises), `apps_problem_label = _form_message_label(...)`; renumber buttons/message rows; add `apps_entry` to `_set_form_fields_enabled` (:2014).
- `window.py:_form_command` (:1697): parse `apps_var` (split `,`, strip, drop empty tokens; KEEP invalid/duplicate tokens) → `apps=tuple(...)`; `window.py:_update_form` (:1756): add `"apps"` to `by_field` + `_set_field_message(apps_problem_label, help_text="Empty = any app (e.g. Wow.exe)")`.
- `window.py:_build_command_card` (:1418): muted badge `"Only in: A, B"` only when `command.apps` (new entry key); empty `apps` → today's card byte-for-byte.

REGRESSION: `test_edit_and_save_keeps_apps_APPFILTER_UI_REG` in `tests/test_app_filter_ui.py` (edit+save a command with `apps=("Wow.exe",)`; assert `settings.json` keeps `["Wow.exe"]` — pre-fix asserts `[]`, fails by assertion). Run: `py -3 -m pytest -q -rf tests/test_app_filter_ui.py`. Card badge / live validation / picker tests in the same file, behind an `editor_helpers`-style `require_apps_form` `pytest.fail` guard so pre-fix fails as a named assertion, never `AttributeError`/load error (L18, RL10). Must stay green: `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_commands_recorder.py`, `tests/test_app_filter.py` (builder then one full `py -3 -m pytest -q -rf`).

ALTERNATIVES CONSIDERED:
- Merge-on-save (`dataclasses.replace` of the stored command with only the form's four fields): rejected — `_form_command` is shared with live validation, two sources of truth, and an explicit "clear the field" must save `()`.
- `CTkOptionMenu`/Tk popup as the only control: rejected — an app not running right now could not be entered, and driving a posted Tk menu in tests needs real pointer interaction; entry + button keeps tests on `StringVar.set`.

RISK / BLAST RADIUS: whole change is `window.py` + tests; the wipe's blast radius is exactly `_form_command`'s two callers (`:1752` `_update_form`, `:1955` `form_save_clicked`) — no other module rebuilds commands (`grep "Command(" window.py tray.py app.py controller.py` → only `:1697`). Must NOT change: cards with `apps=()` (no badge; `editor_helpers.row_texts`/`CARD_KEYS` untouched), `_start_apply` save+restart flow, ui_theme tokens/theme-switch/scrollbar/switch-knob behaviour, and `settings.py`/`controller.py`/`listener.py`/`foreground_app.py` (scope). Editor-card row renumbering must keep `grid_info() != {}` pins true (`tests/test_commands_recorder.py:288-301`, `tests/test_commands_cards.py:396`).

QUESTION FOR ARCHITECT: none.

## LESSONS PROPOSED
- `controller.snapshot()["commands"]` is filled only by a listener start/active apply (`controller.py:318,600`); `editor_state()["commands"]` (`:477`) is the editor's source — a UI repro that never starts a listener sees `snapshot()["commands"] == ()`.
- `app_helpers.write_settings` needs a `pathlib.Path` (uses `path.write_text`, `app_helpers.py:70`), not a str.
