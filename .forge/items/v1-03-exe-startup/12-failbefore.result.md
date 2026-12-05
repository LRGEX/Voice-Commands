# Fail-before (12) — 2026-12-05T05:39:34.907Z

Item: v1-03-exe-startup

command: py -3 -m pytest -q tests/test_autostart.py -k V103_REG
before commit: 02d7ca9425d70589224b762ba4aa4d4f0397b61c
after commit: 0b4657e78d03b15ac92203094b488534c75c1c7b
copied test files: self_test.py, tests/conftest.py, tests/test_app.py, tests/test_autostart.py, tests/test_packaging.py, tests/test_self_test.py, tests/test_tray.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 02d7ca94)
exit: 1
timed_out: false

### output (last 40 lines)
    
        Before v1-03 the login entry was a Startup-folder .vbs that ran Start.bat and
        nothing in the app looked at the Run key: the .vbs stayed and no value was
        written. Now the value is enabled for this .exe, the .vbs is deleted, and one
        status line reports it.
        """
>       autostart = app_helpers.tray_module("autostart")
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_autostart.py:111: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'autostart'

    def tray_module(name):
        """Import a module this item adds, or fail the test as a plain assertion.
    
        `from None` keeps the interpreter's own message out of the output and the
        bare `except` keeps the exception class name out of the source excerpt: a
        fail-before run must read as an assertion failure, never as a load error.
        """
        try:
            return importlib.import_module(name)
        except Exception:                      # noqa: BLE001 - absent module = not built
>           raise pytest.fail.Exception(f"{name}.py is not built yet") from None
E           Failed: autostart.py is not built yet

tests\app_helpers.py:41: Failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_autostart.py::test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG
1 failed, 16 deselected, 1 warning in 0.54s

## After run (builder commit 0b4657e7)
exit: 0
timed_out: false

### output (last 40 lines)
.                                                                        [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 16 deselected, 1 warning in 0.19s
