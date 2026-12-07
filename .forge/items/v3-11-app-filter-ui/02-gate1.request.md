# Gate 1 request — item v3-11-app-filter-ui (2026-12-07T10:30:07.315Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v3-11 Per-command foreground app filter UI (Commands tab cards + inline editor + running-app picker)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I46 (locked): Commands tab displays each command's optional foreground app filter and lets the user edit it (comma-separated exe names or pick from running apps; empty = any app).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-10-app-filter-core` added `Command.apps`, `settings.validate_apps`, `foreground_app.running_app_names()`, and `controller.snapshot()["commands"][i]["apps"]`, but `window.py` has no UI for `apps`. Worse, `window.py:1697 _form_command()` constructs `settings.Command(...)` without `apps`, so editing and saving a command that already has `apps` silently wipes `apps` back to `()`.

WANTED:
1. Command cards on the Commands tab (`window.py`):
   - When `command["apps"]` is non-empty, display a subtle muted badge/label on the card showing the app filter (e.g. `"Only in: Wow.exe"` or `"Only in: Wow.exe, Discord.exe"`).
   - When `command["apps"]` is empty, show no extra badge (keep today's clean card layout unchanged).
2. Inline command editor (`window.py`):
   - Add an optional **"Only in apps"** field (between Cooldown and Cancel/Save buttons):
     - A `CTkEntry` (`self.apps_entry`, bound to `self.apps_var`) where the user can enter comma-separated executable names (e.g. `Wow.exe, Cyberpunk2077.exe`); empty = any app.
     - A **"Pick running app"** control (`self.pick_app_button` or `CTkOptionMenu` / popup menu) that reads `self._list_running_apps()` (an injectable seam on `StatusWindow.__init__` defaulting to `foreground_app.running_app_names`, so tests never depend on live desktop windows) and appends the chosen exe name to `apps_var` (skipping case-insensitive duplicates). When no running apps are returned, handle gracefully (e.g. show a muted status/disabled option, never crash).
     - A validation message label (`self.apps_problem_label`) using `settings.validate_apps(...)` on the parsed comma-separated list (live validation: disables Save when invalid, shows the error once touched or on Save, shows subtle help text `"Empty = any app (e.g. Wow.exe)"` when valid/empty).
   - Opening the editor for an existing command populates `apps_var` with `", ".join(command["apps"])`. Opening for a new command starts empty `""`.
   - `_form_command()` parses `apps_var` (split on `,`, strip each non-empty token; note: if a token is invalid or there are duplicates, pass the parsed list/tuple through `settings.Command(..., apps=...)` so `settings.validate_command` / `validate_apps` catches every invalid entry cleanly!) and preserves `apps` on Save.
3. Theme & layout hygiene:
   - Use existing `ui_theme` tokens (`SURFACE_2`, `SURFACE_3`, `BORDER`, `TEXT`, `MUTED`, `FAINT`, `BAD`, `RADIUS_S`, `font(...)`).
   - Do not break existing theme-switch speed, scrollbar drag, or switch knob behaviour.

SCOPE: `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `foreground_app.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_apps`, injected `list_running_apps`; no visible window, no mic, no real keys):
- **REGRESSION**: editing and saving an existing command that has `apps=("Wow.exe",)` preserves `apps=("Wow.exe",)` in `settings.json` (fails pre-fix: `_form_command` drops `apps` to `[]`).
- Card display: a command with `apps=("Wow.exe", "Discord.exe")` renders the app-filter label on its card; a command with `apps=()` renders no app-filter label.
- Editor live validation: invalid entry (e.g. `C:\Wow.exe` or duplicate `Wow.exe, wow.exe`) shows error on `apps_problem_label` and disables `form_save_button`; valid input enables Save and persists `apps` atomically to `settings.json` + restarts the listener.
- Running-app picker (with injected `list_running_apps=lambda: ["Discord.exe", "Wow.exe"]`): picking `"Wow.exe"` appends it to `apps_var`; picking `"Wow.exe"` a second time does not duplicate it; empty running-app list does not raise.
- Existing `tests/test_commands_cards.py` and `tests/test_commands_editor.py` stay green.

OUT OF SCOPE: pause hotkey (`v3-12`/`v3-13`), recognition logic, tray menu, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-11-app-filter-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
