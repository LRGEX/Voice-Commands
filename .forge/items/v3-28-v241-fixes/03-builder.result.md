## What changed
- `installer/VoiceCommands.iss` — added `[InstallDelete]` (`Type: filesandordirs; Name: "{app}\_internal"`) before `[Files]`, with the Inno `[InstallDelete]` doc URL in the header and section comment. Nothing under `{userappdata}`/`{#SettingsFolder}`, no `{app}` root.
- `tray.py` — `self._lock = threading.Lock()` guards `_stopped`/`_image`/`_title` and icon writes; new `_refresh_locked()` shared by `refresh()` and `_setup()`. `_setup()` sets `icon.visible = True` FIRST, then invalidates `_image`/`_title`, then repaints; `_ready.set()` stays in `finally`. `stop()` reads/sets state under the lock but waits for `_ready` / calls `icon.stop()` outside it.
- `window.py` — `banners_frame` created with `height=0` and `grid_remove()`d initially; `_render_banners` `grid_remove()`s when `specs` is empty and `grid()`s before building banners otherwise.
- `tests/test_v241_fixes.py` — new: installer section parse/order/scope pin, tray FakeIcon ordering pin, module-scoped `StatusWindow` banner hide/show/hide pin (`winfo_manager()`), per L68.

## Test radius
- `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG` → 3 passed (pre-fix: 3 failed by assertion, verified before editing).
- `py -3 -m pytest -q tests/test_tray.py tests/test_installer.py tests/test_activity.py tests/test_self_update_ui.py tests/test_window.py` → 62 passed, 1 skipped, 1 failed; the failure (`test_one_version_in_version_py_the_iscc_call_and_the_report`) was my own comment containing a version literal in the `.iss`; fixed, then:
- `py -3 -m pytest -q tests/test_installer.py -k "not slow"` → 3 passed, 1 deselected.
- Full suite `py -3 -m pytest -q` → 591 passed, 2 skipped.
- Clean tree apart from the runner's pre-existing `.forge/**` bookkeeping; commit `a411fb4` holds only the four files above.

REGRESSION: V328_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG
DONE a411fb4
