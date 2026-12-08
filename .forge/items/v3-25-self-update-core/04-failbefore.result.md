# Fail-before (04) — 2026-12-08T16:58:19.318Z

Item: v3-25-self-update-core

command: py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG
before commit: 18b65f83c5fff8f09307cf424368db88bc7fa01c
after commit: 96d0c4140c05a95037f1960d458758c6552f923a
copied test files: tests/conftest.py, tests/test_packaging.py, tests/test_self_update_core.py
not copied (not a test file): self_test.py

verdict: fail-before ok

## Before run (worktree at 18b65f83)
exit: 1
timed_out: false

### output (last 40 lines)
        error instead of installing anything.
        """
>       updater = updater_module()
                  ^^^^^^^^^^^^^^^^

tests\test_self_update_core.py:492: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
tests\test_self_update_core.py:38: in updater_module
    return app_helpers.tray_module("updater")
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'updater'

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
E           Failed: updater.py is not built yet

tests\app_helpers.py:43: Failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_self_update_core.py::test_V325_REG_end_to_end_check_download_suspended_launch_and_failures
1 failed, 26 deselected, 1 warning in 0.67s

## After run (builder commit 96d0c414)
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
1 passed, 26 deselected, 1 warning in 0.97s
