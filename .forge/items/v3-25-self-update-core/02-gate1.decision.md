APPROVE — solid, measured plan; re-scoped per L63 to register `updater` in `self_test.py` and `tests/test_packaging.py`.

AMENDED SCOPE: `updater.py` (new), `installer/VoiceCommands.iss`, `controller.py`, `app.py`, `self_test.py` (`_check_imports` only), `tests/test_packaging.py` (`PRODUCT_MODULES` and `LOCAL_MODULES` only), `tests/conftest.py`, `tests/test_self_update_core.py` (new). Do NOT touch `window.py`, `settings.py`, `listener.py`, `actions.py`, `tray.py`, `CLAUDE.md`, or `.forge/**`.

Builder notes:
1. **Network & process test guards (`tests/conftest.py`, `updater.py`, `controller.py`)**:
   - Keep `tests/conftest.py`'s `urllib.request.urlopen` autouse guard raise-only (`AssertionError`, no teardown touched-list) so the 4 in-process `app.main()` tests stay green.
   - In `updater.check_latest()` and `updater.download_installer()`, catch concrete network/HTTP/IO/parse errors (`OSError`, `urllib.error.URLError`, `http.client.HTTPException`, `json.JSONDecodeError`, `ValueError`, `KeyError`, `TypeError`) and wrap them in `UpdateError` — do **not** swallow `AssertionError`, so direct calls without `opener=` fail loudly on the guard.
   - In `controller.py`, the `vcv-update` worker catches `Exception` (so `silent=True` in the 4 `app.main()` tests quietly resets to `status="idle"`, `message=""` with no unhandled thread traceback).
   - Put the `updater.SuspendedProcess.create` autouse guard in `tests/conftest.py` (using `try: import updater except ImportError:` so fail-before still loads) so future UI tests (`v3-26`) are protected too; keep the `os._exit` autouse guard in `tests/test_self_update_core.py` and include canary assertions for the guards.
2. **Win32 `CreateProcessW` / `SuspendedProcess` details (`updater.py`)**:
   - Load `ctypes.WinDLL("kernel32", use_last_error=True)` and declare explicit `argtypes` / `restype` using `ctypes.wintypes` (`HANDLE`, `DWORD`, `BOOL`, `LPWSTR`, `LPVOID`) so 64-bit handles are never truncated.
   - Set `STARTUPINFOW.cb = ctypes.sizeof(STARTUPINFOW)` and pass a mutable `ctypes.create_unicode_buffer(cmdline)` for `lpCommandLine` (Win32 `CreateProcessW` may modify the buffer in place).
   - `build_command_line(setup_path, args=INSTALLER_ARGS)` must always quote `setup_path` and append `args`.
   - Check `ResumeThread(...) == 0xFFFFFFFF` (`(DWORD)-1`) for error; on failed resume or unresumed cleanup, call `TerminateProcess` and close both `hThread` and `hProcess` idempotently; after a successful resume, still close both handles.
   - Cite official docs for `CreateProcessW`, `CREATE_SUSPENDED`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, and Inno `ParamCount`/`ParamStr`.
3. **`is_installed` & `sweep_leftovers` (`updater.py`)**:
   - `is_installed(executable=None)`: when `executable is None`, require `bool(getattr(sys, "frozen", False))` AND `unins000.exe` beside `sys.executable`; when an explicit `executable` path is passed, check `unins000.exe` beside that path without requiring `sys.frozen` so tests can verify both branches.
   - `sweep_leftovers(temp_dir=None)`: remove only regular files matching `vcv-update-*-setup.exe` (non-empty token between prefix and suffix, skip directories/symlinks), ignoring `OSError`.
4. **Concurrency & teardown safety (`controller.py`, `updater.py`)**:
   - Keep `_update_lock` leaf-most (never hold it while invoking `update_checker`, `update_downloader`, `update_launcher`, `teardown`, or `exit()`). Initialize/refresh `can_install` in `__init__` / `check_for_update` / `install_update` so `snapshot()` performs no filesystem I/O.
   - In `controller.install_update()`, check `self._closed` / cancel event **after** download completes and **before** calling `update_launcher` so an `exit()` during download never launches the setup.
   - In `updater.launch_update()`, run `teardown()` inside a `try/except Exception` on its bounded daemon thread (`teardown_timeout`), then resume and call `exit_fn(0)` (default resolved at call time to `os._exit`).
   - In `controller.exit()`, set the update cancel event and skip joining `_update_thread` when `current is update_thread` OR update `status == "installing"` (avoids the 2 s join deadlock with `launch_update`'s teardown thread).
5. **Installer & self-test preservation**:
   - In `installer/VoiceCommands.iss`, leave the existing `skipifsilent` `[Run]` line and the 3 `QuitRunningInstance();` occurrences untouched (`tests/test_installer.py` pins them verbatim).
   - Never edit `CLAUDE.md` or `.forge/**`; put any documentation updates under `DOCS FOR ARCHITECT`.
