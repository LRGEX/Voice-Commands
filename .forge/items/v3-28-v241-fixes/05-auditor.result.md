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
