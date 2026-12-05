# Fail-before (04) — 2026-12-05T23:23:45.116Z

Item: v2-07-audible-sound

command: py -3 -m pytest -q tests/test_sound.py -k V2_07_SOUND_REG
before commit: 6c6bdc6968dc0b6e39682224b5f016092182c65a
after commit: da917863e1c500f86de43355bfc2d2009e5981a4
copied test files: tests/test_settings_tab.py, tests/test_sound.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 6c6bdc69)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_______ test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms ________

    def test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms():
        """REGRESSION: V2_07_SOUND_REG - a fired cue the user can actually hear.
    
        Measured on the user's PC (2026-12-05): the v2-04 cue (30 ms, 1 kHz,
        exp(-40t)) returned from PlaySound with no error and was NOT heard, while a
        400 ms 1 kHz tone at peak 0.5 played on the same endpoint WAS. Silence is
        not an error path here, so the cue is pinned by LENGTH: >= 120 ms, still a
        valid mono 16-bit WAV at the listener's rate, parseable by `wave`.
        """
        sounds = app_helpers.tray_module("sounds")
        data = sounds.click_wav()
    
        with wave.open(io.BytesIO(data), "rb") as handle:
            assert handle.getnchannels() == 1
            assert handle.getsampwidth() == 2
            assert handle.getframerate() == sounds.SAMPLE_RATE
            frames = handle.getnframes()
        duration_ms = frames / sounds.SAMPLE_RATE * 1000
>       assert duration_ms >= 120.0, f"the cue is only {duration_ms:.1f} ms"
E       AssertionError: the cue is only 30.0 ms
E       assert 30.0 >= 120.0

tests\test_sound.py:239: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_sound.py::test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms
1 failed, 7 deselected, 1 warning in 0.58s

## After run (builder commit da917863)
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
1 passed, 7 deselected, 1 warning in 0.29s
