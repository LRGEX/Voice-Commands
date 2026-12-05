# Fail-before (04) — 2026-12-04T23:50:11.825Z

Item: v0-05-window-status

command: py -3 -m pytest -q tests/test_window.py -k ITEM05_REG
before commit: 1ef93316094cbf628b463f78c84896b9eccb1739
after commit: 12de626612af0d6697ed35fa963563ca063fc0bc
copied test files: tests/app_helpers.py, tests/conftest.py, tests/test_app.py, tests/test_tray.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1ef93316)
exit: 1
timed_out: false

### output (last 40 lines)
>       window = windows(controller)
                 ^^^^^^^^^^^^^^^^^^^

tests\test_window.py:363: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
tests\test_window.py:68: in build
    window = app_helpers.make_window(
tests\app_helpers.py:55: in make_window
    window_module = tray_module("window")
                    ^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'window'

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
E           Failed: window.py is not built yet

tests\app_helpers.py:40: Failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window.py::test_worker_thread_requests_never_touch_tk_ITEM05_REG
1 failed, 13 deselected, 1 warning in 1.05s

## After run (builder commit 12de6266)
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
1 passed, 13 deselected, 1 warning in 1.31s
