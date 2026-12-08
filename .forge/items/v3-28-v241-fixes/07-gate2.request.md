# Gate 2 request — item v3-28-v241-fixes (2026-12-08T20:32:07.280Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely?

**1. Installer stale `_internal` — PASS.** Root cause confirmed at `installer/VoiceCommands.iss` `[Files]` (`Source: {#SourceDir}\*; Flags: ignoreversion recursesubdirs…` only writes what the new build ships; nothing removed old files). Fix adds `[InstallDelete]` at iss:130-136 (`Type: filesandordirs; Name: "{app}\_internal"`), placed before `[Files]` (iss:138). Only the runtime is named — `{userappdata}\{#SettingsFolder}` is untouched; the settings prompt stays in `CurUninstallStepChanged` (iss:218-238). Doc URL cited.

**2. Tray startup race — PASS.** Root cause confirmed at `tray.py` `_setup` (old order: `refresh()` then `visible=True`; `_refresh_locked` skips `icon.icon` when `image is self._image`, so the pre-setup refresh left a stale/never-applied image). New `_setup` (tray.py:157-169) sets `visible = True` first, then `_image = None; _title = None; _refresh_locked()` under `self._lock`, with `_ready.set()` in `finally` outside the lock. `refresh()` (tray.py:115-122) and `stop()` (tray.py:103-112) follow the Gate-1 non-reentrant-lock note (`_refresh_locked` helper; no wait under lock). Only one tray construction site.

**3. Empty banner gap — PASS.** `_build_status` creates `banners_frame` with `height=0` and `grid_remove()` (window.py:988-993); `_render_banners` clears children and `grid_remove()`s on empty, `grid()`s on non-empty (window.py:4283-4293). No other grid/show site exists (grep: only these two). `_build` runs once (window.py:715), so the initial `grid_remove` cannot be bypassed by a stale `banner_key`.

**Test commands & results**
- `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG` → **3 passed**.
- `py -3 -m pytest -q tests/test_installer.py tests/test_tray.py tests/test_activity.py` → **38 passed, 1 skipped**.
- `py -3 -m pytest -q tests/test_self_update_ui.py tests/test_suite_hygiene.py` → **6 passed**.

Fail-before (`04-failbefore.result.md`): all three REG tests fail at `3b7a3f9` and pass at `a411fb4`; each fails for its own defect — installer test (no `[InstallDelete]`), tray test `assert 0 > 2` on the recorded event order, activity test `'grid' == ''`. Not tautological: the tray test drives the real `TrayIcon` and detects exactly the cache-before-visible ordering; the activity test pins `winfo_manager()`.

**Test-quality note.** No accept-anything fake of an external contract. `FakeIcon` is an event recorder for the pystray property setters (the real thing under test is `TrayIcon._setup`); `FakeController` supplies only the attributes `TrayIcon` reads. Installer test parses the real `.iss` rather than a fixture. L68 honoured: one module-scoped `StatusWindow` on `shared_root` with `close_controller()`. No mics/dialogs/network.

## Q2 — Introduced anything?

No scope creep: 4 files, all in SCOPE; `updater.py`/`controller.py`/etc. untouched. No weakened/deleted tests, no protection violation, no destructive ops. `stop()` still never waits under the lock; `_setup` cannot deadlock with it (lock released before `_ready.wait`).

Minors (no behaviour impact):
- `tray.py:110` comment "`_setup` sets `_ready` under it" is now inaccurate — `_ready.set()` is in the `finally` outside `self._lock`. Wording only.
- `FakeIcon` does not model pystray's "drop updates while hidden" rule; the test pins the observable ordering instead (sufficient, but the fake's name/comment could say so).

## LESSONS PROPOSED
- A non-reentrant lock added around an icon/shell setter also serialises `stop()`: keep `_ready.wait()`/`stop()` outside the lock and set the event in a `finally` outside it (tray.py:103-169), or Exit can block behind a slow `Shell_NotifyIcon`.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE a411fb4

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 864322 ms)

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-28-v241-fixes/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
