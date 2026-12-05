# Fail-before (04) — 2026-12-05T13:26:12.661Z

Item: v2-01-ui-shell

command: py -3 -m pytest -q tests/test_ui_shell.py -k header
before commit: cc6752ed19e69ff2068ada67ec42322a75d8f268
after commit: a8300f1a914122470ee956645b8867573a4688fe
copied test files: self_test.py, tests/test_packaging.py, tests/test_tray.py, tests/test_ui_shell.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at cc6752ed)
exit: 1
timed_out: false

### output (last 40 lines)
        """REGRESSION: V2_01_UI_SHELL_REG -- the header orb/title/switch per state.
    
        Pre-fix the window has no header at all (a CTkTabview, no orb, no title and
        no master switch there), so this fails as an assertion, never a load error.
        """
        window_module = app_helpers.tray_module("window")
>       ui_theme = app_helpers.tray_module("ui_theme")
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_ui_shell.py:119: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'ui_theme'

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
E           Failed: ui_theme.py is not built yet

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
FAILED tests/test_ui_shell.py::test_the_header_shows_the_state_and_the_switch_follows_it
1 failed, 6 deselected, 1 warning in 1.14s

## After run (builder commit a8300f1a)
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
1 passed, 6 deselected, 1 warning in 2.75s
