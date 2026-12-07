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
