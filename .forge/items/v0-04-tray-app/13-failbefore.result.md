# Fail-before (13) — 2026-12-04T22:22:07.473Z

Item: v0-04-tray-app

command: py -3 -m pytest -q tests/test_app.py -k ITEM04
before commit: d76666c56607191c2e50a48a1ed986d3ec25eaaa
after commit: 8dff9fa9343a15a4d04b4db9c18d4c3bd005bcd4
copied test files: tests/app_helpers.py, tests/conftest.py, tests/test_app.py, tests/test_controller.py, tests/test_lock.py, tests/test_settings.py, tests/test_tray.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at d76666c5)
exit: 1
timed_out: false

### output (last 40 lines)
    def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
        """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
>       controller = app_helpers.make_controller(tmp_path / "settings.json", model)
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_app.py:16: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
tests\app_helpers.py:96: in make_controller
    controller_module = tray_module("controller")
                        ^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'controller'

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
E           Failed: controller.py is not built yet

tests\app_helpers.py:39: Failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_app.py::test_toggle_10_cycles_ITEM04_REG_one_listener_thread
1 failed, 1 deselected, 1 warning in 0.68s

## After run (builder commit 8dff9fa9)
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
1 passed, 1 deselected, 1 warning in 1.02s
