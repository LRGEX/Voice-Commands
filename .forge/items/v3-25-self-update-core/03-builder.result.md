What changed:
- `updater.py` (new, stdlib only): version parsing/comparison, `is_installed`, temp sweep, GitHub latest-release check, streaming SHA-256 download, and the suspended `CreateProcessW` handoff (`CREATE_SUSPENDED` → bounded teardown → `ResumeThread` → `os._exit`). Win32/GitHub/Inno docs are cited in the module docstring.
- `controller.py`: injected `update_checker` / `update_downloader` / `update_launcher` / `is_installed` seams, `snapshot()["update"]`, one `vcv-update` worker for check/install, cancel-aware `exit()` with bounded join.
- `app.py`: startup `sweep_leftovers()` + one silent background check.
- `installer/VoiceCommands.iss`: `HasRelaunchSwitch()` and a second `/RELAUNCH` `[Run]` entry; the original `skipifsilent` entry and all 3 `QuitRunningInstance();` calls untouched.
- `self_test.py`, `tests/test_packaging.py`: `updater` registered (L63).
- `tests/conftest.py`: raise-only real-`urlopen` guard and real-`SuspendedProcess.create` guard.
- `tests/test_self_update_core.py` (new): 27 tests, including `V325_REG` end-to-end.

Test radius results:
- `py -3 -m pytest -q tests/test_self_update_core.py` → 27 passed.
- `py -3 -m pytest -q tests/test_packaging.py tests/test_installer.py tests/test_controller.py tests/test_app.py tests/test_quit.py tests/test_self_test.py` → 26 passed, 2 skipped.
- Full suite `py -3 -m pytest -q` → 580 passed, 2 skipped (811 s).
- No pre-existing reds.

## LESSONS PROPOSED
- `vcv-update` workers must be canceled and bounded-joined in `exit()`; skip the join when the caller is the update thread or status is `installing`, or teardown waits on itself.

REGRESSION: test_V325_REG_end_to_end_check_download_suspended_launch_and_failures
REGRESSION-CMD: py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG
DONE 96d0c41
