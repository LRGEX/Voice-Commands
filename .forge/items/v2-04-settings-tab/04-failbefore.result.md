# Fail-before (04) — 2026-12-05T17:31:11.171Z

Item: v2-04-settings-tab

command: py -3 -m pytest -q tests/test_sound.py -k V2_04_SOUND_REG
before commit: 7371075d24c73b0a26189d69daddcf23d173aaa6
after commit: eb4e7b67c898ecd1285b08d7d2f981093f9816ff
copied test files: self_test.py, tests/test_mic_picker.py, tests/test_packaging.py, tests/test_settings.py, tests/test_settings_tab.py, tests/test_sound.py, tests/test_tray.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 7371075d)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
___________ test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once ____________
sound on trigger is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_sound.py::test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once
1 failed, 6 deselected, 1 warning in 0.78s

## After run (builder commit eb4e7b67)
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
1 passed, 6 deselected, 1 warning in 1.55s
