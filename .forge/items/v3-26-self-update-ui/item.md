TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: `controller.py` and `updater.py` now support checking GitHub Releases and installing updates in place, but the UI (`window.py`) has no **UPDATES** card in Settings, no "Check for updates" or "Update now" button, no download progress display, and no update banner on the Activity tab.
REPRO: Open `window.StatusWindow` on the Settings tab and Activity tab while `controller.snapshot()["update"]["status"] == "available"`. Neither tab shows the available version, a Check for updates button, an Update button, or download progress.
SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order if updated). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Dedicated **UPDATES** card in Settings (`window.py`):
   - Add a dedicated **UPDATES** card in Settings between **BACKUP** and **ABOUT** (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **UPDATES** → **ABOUT**).
   - Shows the current version (`v<VERSION>`) and a live status label (`update_status_label`) driven by `snapshot["update"]`:
     - `"idle"` → neutral ready text (e.g. `"Current version: v2.3.0"`)
     - `"checking"` → `"Checking for updates\u2026"`
     - `"up_to_date"` → `"You're up to date"`
     - `"available"` → `"Update available: v<latest_version>"` (plus a clear note when `can_install` is `False`, e.g. dev/source copy cannot self-update)
     - `"downloading"` → `"Downloading v<latest_version>\u2026 <N>%"` (when `progress` is a float `0.0..1.0`) or `"Downloading v<latest_version>\u2026"` (when `progress is None`)
     - `"installing"` → `"Installing update\u2026"`
     - `"error"` → `update["message"]` in `ui_theme.BAD`
   - Buttons:
     - **Check for updates** (`check_updates_button`): calls `controller.check_for_update(silent=False)`; disabled while `status in ("checking", "downloading", "installing")`.
     - **Update to v<latest>** (`install_update_button`, accent styling): shown (via `grid()`/`grid_remove()`, never rebuilding the Settings tab!) ONLY when `status == "available"` and `can_install` is `True`; disabled while `status in ("downloading", "installing")`; clicking calls `controller.install_update(on_teardown=...)`.
   - Download progress bar (`update_progress_bar`, `CTkProgressBar`): shown (via `grid()`/`grid_remove()`) during `"downloading"` / `"installing"`, reflecting `update["progress"]`.
   - All widget updates guard against redundant `configure(...)` calls (L64 / no per-drain redraw churn when `snapshot["update"]` hasn't changed).
2. Dismissible update banner on the Activity tab (`window.py`):
   - When `snapshot["update"]["status"] == "available"` and not dismissed for that `latest_version`, display a clean banner on the Activity tab (`"Update available: v<latest_version>"`) with:
     - an **Update** button (when `can_install` is `True`, invoking the same `install_update_clicked` handler), and
     - a **Dismiss** button (hides the Activity banner for that `latest_version`; a subsequent manual Check for updates or a newer `latest_version` clears the dismissal).
   - While `status in ("downloading", "installing")`, the Activity banner (if visible) shows the download/install status without offering a second click.
3. Safe teardown on `install_update`:
   - Clicking **Update** invokes `controller.install_update(on_teardown=...)` cleanly off the Tk main thread (controller already runs on `vcv-update`); `on_teardown` never calls Tk widget methods from the worker thread (posts a quit/close request to Tk or stops the tray safely, matching `app.py`'s existing exit path).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_self_update_ui.py`, create ONE module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` and injected `update_checker` / `update_downloader` / `update_launcher` / `is_installed` seams (NEVER hit the real network or spawn a real installer).
   - Cover: Settings **UPDATES** card presence & order (`MICROPHONE → GENERAL → BACKUP → UPDATES → ABOUT`), Check for updates → `up_to_date`, Check for updates → `available` showing `install_update_button` + Activity banner, Dismiss hides Activity banner, clicking **Update** renders `downloading` (progress %) → `installing` → calls `update_launcher`, and `can_install=False` (source/dev build) hides/disables Update with clear notice.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_ui.py` includes a `V326_REG` test that triggers `check_updates_clicked()` with an injected checker returning a newer version, asserts the Settings **UPDATES** card and Activity banner display `"Update available: v9.9.9"` and the **Update** button, clicks **Update**, and verifies `downloading` progress renders and `update_launcher` is invoked cleanly (and verifies Dismiss hides the Activity banner).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`
