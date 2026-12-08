APPROVE — plan is solid; export validation rule defined below and `tests/conftest.py` added to scope for the `asksaveasfilename` guard.

AMENDED SCOPE: settings.py, controller.py, window.py, tests/conftest.py (extend `no_real_filedialog` to also guard `tkinter.filedialog.asksaveasfilename`), tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.

Builder notes:
- **Answer to `export_settings` validation question**: Raise `ValueError` (without writing `path`) if:
  1. `config` is not a `Settings` instance, OR
  2. `config.commands` is not a non-empty sequence of `Command` instances, or any command fails `validate_command` (including duplicate phrases/aliases across commands), OR
  3. any scalar field fails `load()`'s field rules (`_theme_problem`, `_sound_problem`, `_mic_problem`, non-empty `str` `model_path`, or `validate_pause_hotkey`).
  Then write atomically via `save(config, path)`. Keep `save()` and `load()` semantics unchanged.
- **`controller.export_settings` / `import_settings`**:
  - `export_settings(path)`: call `ensure_settings_ready()` when `self.settings is None`; if `self.settings_errors` is non-empty, return `(False, ...)` without writing; catch `(OSError, ValueError)` from `settings.export_settings` and return `(False, str(exc))`; on success return `(True, "")`.
  - `import_settings(path)`: call `settings.import_settings(path)` first; on failure return `(False, "; ".join(errors))` without touching `self.settings`, `self.settings_path`, or the listener. On success, delegate to `self.apply_settings(imported)` and return `(ok, message or "")`.
- **`window.py`**:
  - On successful Import completion in `drain`, adopt `self.controller.theme` via `self.apply_theme(...)` before `_render()` (avoiding the false `THEME_NOT_SAVED` notice), clear `self._editor_key = None`, and ensure Settings controls (mic, sound, pause hotkey, theme) and Commands cards refresh from the imported settings.
  - Ensure both Export… and Import… buttons disable while an export/import worker is in flight and always re-enable when the worker posts its completion tuple to `requests`.
- **`tests/conftest.py`**: Add `monkeypatch.setattr(tkinter.filedialog, "asksaveasfilename", forbidden)` inside `no_real_filedialog` so no test can ever open a real OS Save dialog.
- **Test hygiene (L68)**: Use ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and `discard_window()` in `tests/test_import_export_settings.py`, and cite stdlib docs for `tkinter.filedialog.asksaveasfilename`.
