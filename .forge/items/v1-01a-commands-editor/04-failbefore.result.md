# Fail-before (04) — 2026-12-05T01:47:01.941Z

Item: v1-01a-commands-editor

command: py -3 -m pytest -q tests/test_commands_editor.py -k EDITOR_REG
before commit: 47eceec9c1c67dec5c2c82a7d5c955853df32676
after commit: 34e568f6def94da8ad618e37a9c402cf6dcf5c08
copied test files: tests/app_helpers.py, tests/editor_helpers.py, tests/test_commands_editor.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 47eceec9)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
____________ test_add_a_second_command_through_the_form_EDITOR_REG ____________
the commands editor is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_commands_editor.py::test_add_a_second_command_through_the_form_EDITOR_REG
1 failed, 11 deselected, 1 warning in 1.83s

## After run (builder commit 34e568f6)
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
1 passed, 11 deselected, 1 warning in 2.15s
