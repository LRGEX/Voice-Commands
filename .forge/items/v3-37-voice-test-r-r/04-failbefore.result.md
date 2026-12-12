# Fail-before (04) — 2026-12-12T22:04:28.414Z

Item: v3-37-voice-test-r-r

command: py -3 -m pytest -q tests/test_v37_voice_test.py -k microphone_error_turns
before commit: ba9fe497e9bba2038421aa4076913c317a7e4252
after commit: 36a996cbd6befbd3ba12b4cfa0cb41cb72ee9f0d
copied test files: tests/test_actions_ui.py, tests/test_v36_copy_icons.py, tests/test_v36_undo_duplicate.py, tests/test_v37_voice_test.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at ba9fe497)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
______ test_a_microphone_error_turns_the_panel_back_to_turn_on_listening ______
the card's voice test is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v37_voice_test.py::test_a_microphone_error_turns_the_panel_back_to_turn_on_listening
1 failed, 19 deselected, 1 warning in 3.41s

## After run (builder commit 36a996cb)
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
1 passed, 19 deselected, 1 warning in 2.84s
