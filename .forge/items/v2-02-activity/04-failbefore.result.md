# Fail-before (04) — 2026-12-05T14:32:19.279Z

Item: v2-02-activity

command: py -3 -m pytest -q -rf tests/test_activity.py -k V2_02_LEVEL_REG
before commit: d8279a1b12bf29ae042fe681764f8ba5ec618031
after commit: b9b9763fc3d9f498ab3bbf6f37b7f7cd42b65e1e
copied test files: tests/test_activity.py, tests/test_commands_editor.py, tests/test_packaging.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at d8279a1b)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
________________ test_V2_02_LEVEL_REG_reports_the_input_level _________________

model = <vosk.Model object at 0x000001D091A61F40>

    def test_V2_02_LEVEL_REG_reports_the_input_level(model):
        """REGRESSION: V2_02_LEVEL_REG -- a WAV run reports its input level.
    
        The listener measures each chunk it ALREADY reads and emits
        {"type": "level", "rms": 0..1} at most 10 times per second of audio (the cap
        counts frames, because a fixture decodes ~46x faster than real time). Pre-fix
        it looks at no sample at all, so there is no level event: an assertion, never
        a load error.
        """
        levels = level_events(model, wav_chunks("phrase.wav"))
    
>       assert levels, "the listener reported no input level"
E       AssertionError: the listener reported no input level
E       assert []

tests\test_activity.py:126: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_activity.py::test_V2_02_LEVEL_REG_reports_the_input_level
1 failed, 23 deselected, 1 warning in 0.98s

## After run (builder commit b9b9763f)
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
1 passed, 23 deselected, 1 warning in 0.72s
