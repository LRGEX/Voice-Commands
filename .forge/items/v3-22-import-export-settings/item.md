TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Users cannot back up, share, or restore their Voice Commands configuration from the app; there is no Export or Import settings JSON workflow.
REPRO: Open the Settings tab in `window.StatusWindow`. There are no Export or Import buttons, and `settings.py` / `controller.py` provide no validated `export_settings` / `import_settings` helpers that refuse corrupt or invalid JSON files without touching active settings.
SCOPE: settings.py, controller.py, window.py, tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. `settings.py` export & import helpers:
   - `export_settings(config, path)` validates `config` (refusing invalid `Settings` with `ValueError`, matching `save()`) and writes it atomically to `path` via `save(config, path)` (temp file + `os.replace`, UTF-8 JSON).
   - `import_settings(path)` reads and validates the file strictly:
     - Missing file, unreadable file, invalid JSON, non-object JSON, or any settings/command validation error returns `(None, errors)` where `errors` is a non-empty list of human-readable strings (note: `settings.load()` returns defaults when a file does not exist — `import_settings()` MUST treat a missing file as an error, NOT silently import defaults!).
     - Valid file returns `(Settings, [])` with every field preserved (`commands` including `enabled`, `aliases`, `apps`, `action_type`/`action_value`/`action_args`, `refire_on_silence`, `silence_delay_sec`; plus `mic_device`, `model_path`, `theme`, `sound_on_trigger`, `pause_hotkey`, `version`).
2. `controller.py` export & import methods:
   - `controller.export_settings(path) -> tuple[bool, str]`: loads current settings if needed; if current settings have load errors (`self.settings_errors`), refuses with `(False, ...)` instead of exporting broken defaults; otherwise writes atomically to `path` via `settings.export_settings(...)` and returns `(True, "")` (or `(False, error_message)` on OS/write failure).
   - `controller.import_settings(path) -> tuple[bool, str]`: validates `path` via `settings.import_settings(path)` FIRST; on any error, leaves active in-memory settings, the active `settings.json`, and the running listener completely untouched and returns `(False, error_message)`. On success, applies the imported `Settings` through `self.apply_settings(imported)` (atomic save to `self.settings_path`, updates theme/sound/pause_hotkey, restarts listener if listening, stays paused if paused) and returns `(ok, message)`.
3. `window.py` Settings tab UI:
   - Add **Export…** and **Import…** buttons (and an inline status/error notice label) in the Settings tab's About card (near Settings file / Open folder, without disturbing existing About rows or the LRGEX developer logo).
   - Add optional injectable seams `browse_export_path=None` and `browse_import_path=None` on `StatusWindow.__init__`, resolved AT CLICK TIME (never bound in `__init__`, matching `action_browse_clicked` / L67) to `tkinter.filedialog.asksaveasfilename` (defaultextension `.json`, filetypes JSON) and `tkinter.filedialog.askopenfilename` (filetypes JSON).
   - Cancelling the dialog (`""` or `None`) is a clean no-op (no file written, no error).
   - Export and Import run off the Tk main thread (worker thread → `requests` queue, like `_start_apply`) so Tk never blocks on disk I/O or listener restart; buttons disable while an operation is in flight; completion shows a clear success or error message in the notice label and refreshes theme / Commands / Settings state on Import.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_import_export_settings.py`, cover core round-trip, missing/corrupt/invalid JSON refusal (active `settings.json` byte-identical after failed import), controller pause-stays-paused / listening-restarts behavior, and UI Export/Import + cancel + error notice using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and injected `browse_export_path` / `browse_import_path` seams (NEVER open real OS dialogs, real mic streams, or touch real `%APPDATA%`).
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_import_export_settings.py` includes a `V322_REG` test that calls `controller.import_settings(bad_path)` on both a missing file and a corrupt/invalid JSON file, asserting `(False, msg)` is returned and the active `settings.json` is byte-identical afterward, AND calls `export_settings` + `import_settings` round-trip preserving all v3.3 command fields (`enabled`, `aliases`, `refire_on_silence`, `silence_delay_sec`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`
