# Fail-before (08) — 2026-12-05T05:20:40.098Z

Item: v1-03-exe-startup

command: py -3 -m pytest -q tests/test_app.py -k V103_REG
before commit: 02d7ca9425d70589224b762ba4aa4d4f0397b61c
after commit: d59119cc2ca91543a1076efa0f241f858884b7a0
copied test files: self_test.py, tests/conftest.py, tests/test_app.py, tests/test_autostart.py, tests/test_packaging.py, tests/test_self_test.py, tests/test_tray.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 02d7ca94)
exit: 1
timed_out: false

### output (last 40 lines)
        folder and a throwaway Run key, then asserts the artifacts: the .vbs is gone,
        the Run value points at the running .exe and the status line is kept.
    
        Only `frozen` is a declared seam; everything else is the production code.
        """
        app = app_helpers.tray_module("app")
>       autostart = app_helpers.tray_module("autostart")
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_app.py:190: 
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
FAILED tests/test_app.py::test_app_main_migrates_the_old_start_bat_vbs_V103_REG
1 failed, 3 deselected, 1 warning in 0.58s

## After run (builder commit d59119cc)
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
1 passed, 3 deselected, 1 warning in 0.94s
