# Fail-before (04) — 2026-12-08T19:03:38.627Z

Item: v3-27-v34-polish

command: py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG
before commit: ad439f6b41d29a86c87952d30c3c3536e49de870
after commit: c38eb6416c0a1472c75a0fbaec4eb717a6947dc4
copied test files: tests/test_settings_tab.py, tests/test_v34_polish.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at ad439f6b)
exit: 1
timed_out: false

### output (last 40 lines)
polish_window = (<window.StatusWindow object at 0x000001CA30E4C110>, <controller.AppController object at 0x000001CA30E4C860>, WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2934/v3270/settings.json'))

    def test_V327_REG_command_toggle_keeps_cards(polish_window):
        """REGRESSION: V327_REG - a switch toggle must not rebuild any card."""
        window, controller, path = polish_window
        tokens = app_helpers.tray_module("ui_theme")
        editor_helpers.open_commands(window)
        window.drain()
        assert len(window.editor_rows) == 2
        before = [entry["card"] for entry in window.editor_rows]
    
        entry = row_for(window, 0)
        assert entry["switch"].get() == 1
        entry["switch"].toggle()                    # the user's click
        assert window.apply_running is True, "the switch started no apply"
        editor_helpers.wait_for_apply(window, controller)
    
        after = [row["card"] for row in window.editor_rows]
        assert len(after) == len(before)
>       assert all(now is old for now, old in zip(after, before)), (
            "the ON/OFF toggle destroyed and rebuilt the command cards")
E       AssertionError: the ON/OFF toggle destroyed and rebuilt the command cards
E       assert False
E        +  where False = all(<generator object test_V327_REG_command_toggle_keeps_cards.<locals>.<genexpr> at 0x000001CA4EB93850>)

tests\test_v34_polish.py:174: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v34_polish.py::test_V327_REG_periodic_update_poll - Failed:...
FAILED tests/test_v34_polish.py::test_V327_REG_pause_row_layout_and_footer - ...
FAILED tests/test_v34_polish.py::test_V327_REG_command_toggle_keeps_cards - A...
3 failed, 1 warning in 4.97s

## After run (builder commit c38eb641)
exit: 0
timed_out: false

### output (last 40 lines)
...                                                                      [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
3 passed, 1 warning in 4.47s
