# Fail-before (10) — 2026-12-05T22:42:15.329Z

Item: v2-06-smooth-meter

command: py -3 -m pytest -q tests/test_smooth_meter.py -k V2_06_LEVEL_REG
before commit: 9b43003b57c0a5b6d90bf5049b4887e42747496f
after commit: 421d06c65fcbfed96b3d9372dc01ebf5a3417446
copied test files: tests/test_app.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 9b43003b)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
____________ test_V2_06_LEVEL_REG_one_level_event_per_100ms_block _____________

model = <vosk.Model object at 0x00000148791B1880>

    def test_V2_06_LEVEL_REG_one_level_event_per_100ms_block(model):
        """REGRESSION: V2_06_LEVEL_REG -- a 2.76 s WAV reports ~27 levels, not ~6.
    
        The meter's data resolution used to be the mic/recognizer block (0.5 s), so
        `phrase.wav` gave 6 levels and the bar jumped twice a second. One level per
        full 1600-frame block gives 27 (2.76 s / 0.1 s); the trailing 960-frame
        partial block emits none, because `tests/test_activity.py` pins the rate at
        `<= 10 * seconds`. Pre-fix this is an assertion failure (6 != 27), never a
        load error.
        """
        data = wav_bytes("phrase.wav")
        full_blocks = len(data) // BLOCK_BYTES
        assert full_blocks == 27, f"the fixture changed: {len(data)} bytes"
    
        events, _ = run_listener(model, app_helpers.wav_chunks("phrase.wav"))
>       assert len(levels_of(events)) == full_blocks
E       AssertionError: assert 6 == 27
E        +  where 6 = len([0.11891267960614228, 0.08841553843615477, 0.04192831373115426, 0.0, 0.0, 0.0])
E        +    where [0.11891267960614228, 0.08841553843615477, 0.04192831373115426, 0.0, 0.0, 0.0] = levels_of([{'type': 'listening', 'commands': [{'phrase': 'discord clip that', 'hotkey': 'alt+c'}]}, {'type': 'level', 'rms': 0.1...477}, {'type': 'level', 'rms': 0.04192831373115426}, {'type': 'level', 'rms': 0.0}, {'type': 'level', 'rms': 0.0}, ...])

tests\test_smooth_meter.py:155: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_smooth_meter.py::test_V2_06_LEVEL_REG_one_level_event_per_100ms_block
1 failed, 18 deselected, 1 warning in 1.16s

## After run (builder commit 421d06c6)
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
1 passed, 18 deselected, 1 warning in 1.09s
