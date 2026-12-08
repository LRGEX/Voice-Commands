APPROVE — all three v2.4.1 fixes verified, fail-before confirmed on all three `V328_REG` tests, full suite passes, and audit accepts within scope.

Notes:
- Installer `[InstallDelete]` wipes `{app}\_internal` before `[Files]` without touching `{userappdata}\{#SettingsFolder}`, with Inno Setup docs cited.
- `tray.py` `_setup()` sets `icon.visible = True` before invalidating `_image`/`_title` and calling `_refresh_locked()` under `self._lock`, keeping `_ready.set()` and `stop()` wait outside the lock.
- `window.py` creates `banners_frame` with `height=0` and `grid_remove()`s it initially and whenever `specs` is empty, re-gridding only when banners are present.
- Auditor's two minor comment observations (`tray.py:110` stale comment and `FakeIcon` comment) have no behavioural impact and do not block acceptance.
