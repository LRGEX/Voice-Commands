## What changed
- `settings.py`: added `export_settings(config, path)` (validates with `load()`'s own rules — `validate_command` per command incl. duplicate phrases/aliases, theme/sound/mic/model_path/pause_hotkey — raising `ValueError` without writing, then atomic `save()`) and `import_settings(path)` (missing file is an error, never `load()`'s default creation; any load error → `(None, errors)`; valid → `(Settings, [])`).
- `controller.py`: `export_settings(path)` loads settings if needed, refuses on `settings_errors`, maps `OSError`/`ValueError` to `(False, msg)`; `import_settings(path)` validates first (no state touched on failure) then delegates to `apply_settings` (atomic save, restart only when listening, stays paused while paused).
- `window.py`: About-card **Export…**/**Import…** buttons + one notice label; `browse_export_path`/`browse_import_path` seams resolved at click time; each action runs on a `vcv-settings` worker with both buttons disabled until the `drain` completion branch re-enables them; successful import adopts the theme before repaint and refreshes the Commands/Settings views.
- `tests/conftest.py`: `no_real_filedialog` also guards `tkinter.filedialog.asksaveasfilename`.
- `tests/test_import_export_settings.py` (new): helpers + controller behavior + UI on one module-scoped `StatusWindow`/`shared_root` with injected dialog seams.

## Test radius
- `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG` → 1 passed.
- `py -3 -m pytest -q tests/test_import_export_settings.py` → 12 passed.
- Packet radius (`test_settings`, `test_settings_tab`, `test_controller`, `test_window`, `test_app`, `test_suite_hygiene`, `test_packaging`) → 95 passed.
- Full suite `py -3 -m pytest -q` → 527 passed, 2 skipped (10:32).

## LESSONS PROPOSED
- `load()` creating defaults for a missing path makes any “open the user’s picked file” helper need `os.path.exists` first; `import_settings` returns an error there instead of importing defaults.
- New worker completion kinds must add their own `drain` branch (window.py silently drops unknown tuples), or the buttons never re-enable.

REGRESSION: test_V322_REG_import_refuses_and_roundtrip
REGRESSION-CMD: py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_import_export_settings.py
DONE e9dbb4f
