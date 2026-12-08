TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I62 (locked)
SYMPTOM: Three bugs observed during the live `v2.3.0` → `v2.4.0` self-update test:
1. Upgrading over an existing install leaves stale files inside `%LOCALAPPDATA%\Programs\VoiceCommands\_internal` (a leftover `_internal\backports\zstd` folder from a previous build crashed the upgraded `v2.4.0` on startup with `AttributeError: module 'backports.zstd' has no attribute 'ZstdError'`).
2. On startup/relaunch, the tray icon occasionally stays grey (paused) even while Listening is ON because `tray.refresh()` runs before `tray._setup()` makes the icon visible (`icon.visible = True`), caching `self._image = green` early so `_setup()` skips re-applying it after `NIM_ADD`.
3. On the Activity tab, when there are no active banners, `self.banners_frame` (`CTkFrame` with CTk's default `height=200`) remains gridded at row 0, leaving a ~200 px empty gap above the **LAST TRIGGER** card.
REPRO:
1. Inspect `installer/VoiceCommands.iss`: there is no `[InstallDelete]` section wiping `{app}\_internal` before installing new files.
2. In `tray.TrayIcon`: call `refresh()` with `controller.state == STATE_LISTENING` BEFORE `_setup(icon)` runs; observe that `_setup(icon)` calls `self.refresh()` (which skips setting `icon.icon` because `image is self._image`) BEFORE `icon.visible = True`.
3. Open `window.StatusWindow` on the Activity tab with no banners: `self.banners_frame.winfo_manager()` is `"grid"` (still mapped at CTk's default `200 px` height) instead of unmapped via `grid_remove()`.
SCOPE: installer/VoiceCommands.iss, tray.py, window.py, tests/test_v241_fixes.py (new), tests/test_installer.py / tests/test_tray.py / tests/test_activity.py (only if an existing assertion conflicts). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Clean upgrade in `installer/VoiceCommands.iss`:
   - Add an `[InstallDelete]` section that removes `{app}\_internal` (`Type: filesandordirs; Name: "{app}\_internal"`) before `[Files]` extracts the new build, so no stale Python packages or DLLs ever survive an upgrade.
   - `%APPDATA%\VoiceCommands\settings.json` (`{userappdata}\{#SettingsFolder}`) MUST NOT be touched by `[InstallDelete]`.
2. Fix tray icon startup race in `tray.py`:
   - Add a `threading.Lock` (`self._lock`) protecting `_image`, `_title`, `_stopped`, and icon updates in `refresh()` and `_setup()`.
   - In `_setup(self, icon)`: set `icon.visible = True` FIRST (so pystray registers the Win32 tray icon via `NIM_ADD`), THEN invalidate `self._image = None` and `self._title = None` and call `self.refresh()` so the current controller state (green V when Listening, grey V when Paused, red V on Error) and tooltip are ALWAYS pushed to Windows *after* the icon is visible.
3. Collapse empty `banners_frame` on Activity tab (`window.py`):
   - In `_build_activity_tab`: create `self.banners_frame` with `height=0` and hide it initially with `self.banners_frame.grid_remove()`.
   - In `_render_banners(self, snapshot)`: when `specs` is empty, clear children and call `self.banners_frame.grid_remove()` (so it occupies 0 px above **LAST TRIGGER**); when `specs` is non-empty, build the banner(s) and call `self.banners_frame.grid()`.
   - Ensure showing a banner (e.g. update available or error) and then dismissing/clearing it cleanly collapses the gap back to 0 px (`self.banners_frame.winfo_manager() == ""`).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v241_fixes.py`:
     - Verify `installer/VoiceCommands.iss` contains `[InstallDelete]` deleting `{app}\_internal` and does NOT delete `{userappdata}` / `SettingsFolder`.
     - Verify `tray.TrayIcon` startup race: simulate `controller.state = STATE_LISTENING` + `tray.refresh()` BEFORE `_setup(fake_icon)` runs, and assert `fake_icon` records `visible = True` BEFORE the final `icon = IMAGES[STATE_LISTENING]` assignment (fails pre-fix because `self._image` was cached before `_setup` and `visible = True` happened after!).
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`: verify `banners_frame.winfo_manager() == ""` when there are no banners, `banners_frame.winfo_manager() == "grid"` when an update/error banner appears, and `banners_frame.winfo_manager() == ""` again once dismissed/cleared.
   - Never open real microphones, real OS dialogs, real network connections, or spawn real installers in unit tests.
   - Cite Inno Setup `[InstallDelete]` docs (`https://jrsoftware.org/ishelp/index.php?topic=installdeletesection`) in `installer/VoiceCommands.iss`.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v241_fixes.py` includes `V328_REG` tests covering all three fixes: (1) `[InstallDelete]` `{app}\_internal` in `installer/VoiceCommands.iss`, (2) `tray._setup()` setting `visible = True` then re-applying `IMAGES[STATE_LISTENING]` even after an earlier pre-setup `refresh()`, and (3) `window.banners_frame.winfo_manager() == ""` when no banners exist (fails pre-fix because `banners_frame` stayed gridded at 200 px height).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG`
