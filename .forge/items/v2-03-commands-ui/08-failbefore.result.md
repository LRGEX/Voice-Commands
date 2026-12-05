# Fail-before (08) — 2026-12-05T16:42:41.990Z

Item: v2-03-commands-ui

command: py -3 -m pytest -q -rf tests/test_commands_recorder.py -k COMMANDS_RECORDER_REG
before commit: 53a75e3df507aac08f0afbd9c720116e96362916
after commit: a7762377656968eb76baf291f059d36591dd866a
copied test files: tests/editor_helpers.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_commands_recorder.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 53a75e3d)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_ test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG _
the commands recorder is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_commands_recorder.py::test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG
1 failed, 7 deselected, 1 warning in 2.13s

## After run (builder commit a7762377)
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
1 passed, 7 deselected, 1 warning in 3.13s
