**What changed**
- `foreground_app.py` (new): `foreground_exe()` / `running_app_names()`, stdlib `ctypes` only; explicit `argtypes`/`restype` on every call (the measured 64-bit `c_long` HANDLE truncation), `CloseHandle` in a `finally`, MSDN URL per API (GetForegroundWindow, GetWindowThreadProcessId, OpenProcess, QueryFullProcessImageNameW, CloseHandle, EnumWindows, IsWindowVisible, GetWindowTextLengthW/GetWindowTextW), never raises.
- `listener.py`: `Command.apps: tuple[str, ...] = ()`; injectable `foreground_app` seam (module imported under an alias — the param would shadow it); `_accept` gates after the confidence check, before cooldown/`send_key`, only when `apps` is non-empty → `ignored(reason="wrong-app")`, no key, no `last_fire` write; empty `apps` never probes (today's behaviour byte-for-byte).
- `settings.py`: reusable `validate_apps()` (list|tuple, basename, ≤128 chars, no `/ \ :`, no case-insensitive dupes) + `_apps_problem` wired into `_parse_command` (absent/`[]` → `()`, JSON must be a list) and `validate_command` (per Gate 1); save round-trips via unchanged `asdict`.
- `controller.py`: `_command_rows` carries `apps`; `_handle` skips the Recent row only for `reason=="wrong-app"` (cooldown/low-confidence rows unchanged); sound still only on `triggered`. Restart coverage = the `Command` dataclass diff, pinned by a test.
- Tests: REGRESSION in `tests/test_listener.py`; new `tests/test_app_filter.py` (39 tests); `ONE_COMMAND` fixtures gained `"apps": []` (the 4 exact saved-JSON pins); `tests/test_packaging.py` `LOCAL_MODULES`/`PRODUCT_MODULES` + `self_test.py` import list gained the new module.

**Test radius**
- `py -3 -m pytest tests/test_listener.py -q -k ITEM10_REG` → 1 passed (exit 0). Fail-before design: pre-fix `settings.load` drops `"apps"`, so the `asdict(...).get("apps")` assert fails as an assertion, before the new `foreground_app=` kwarg is reached.
- `py -3 -m pytest tests/test_app_filter.py -q` → 39 passed.
- Full suite `py -3 -m pytest -q -rf` → **376 passed, 2 skipped, 0 failed** (255 s, under the 390 s hygiene limit; the 2 skips are the pre-existing environment skips in `test_mic_picker`/`test_autostart`). One failure appeared mid-work and is fixed: `test_packaging.py::test_requirements_txt_covers_every_third_party_import` (the guard did not know the new local module).

**DOCS FOR ARCHITECT**
- No doc sentence became false (there is no README; root `CLAUDE.md` is off-limits to this role). Nothing deleted.
- Flag for `v3-11-app-filter-ui`: `window.py:1697 _form_command` rebuilds a `Command` from the form without `apps`, so an editor Save of an existing command drops its `apps` until v3-11 preserves it; `window.py` also passes `apps=()` through `validate_command` (now harmless: it validates `apps` too).

## LESSONS PROPOSED
- [project] A new product module must join `tests/test_packaging.py` `LOCAL_MODULES`/`PRODUCT_MODULES` (and `self_test._check_imports`) in the SAME change: the listener's import made `test_requirements_txt_covers_every_third_party_import` the suite's only red (measured).
- [project] A parametrized expected message built from `{entry!r}` needs a RAW expected string when the value holds a backslash (`r"'C:\\Wow.exe' ..."`), or repr-doubling makes the assert fail (measured).

REGRESSION: ITEM10_REG
REGRESSION-CMD: py -3 -m pytest tests/test_listener.py -q -k ITEM10_REG
NEW-TESTS-CMD: py -3 -m pytest tests/test_app_filter.py -q
DONE 252f2eb
