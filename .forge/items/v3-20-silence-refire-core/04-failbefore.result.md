# Fail-before (04) — 2026-12-08T01:27:12.175Z

Item: v3-20-silence-refire-core

command: py -3 -m pytest -q tests/test_silence_refire.py -k SILENCE_REFIRE_REG
before commit: 92a06de7183952b502f48033e75ef74ee923d8b8
after commit: 9cb04989fdf9255d6e3c4c18fc9441d51257ed01
copied test files: tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_mic_picker.py, tests/test_silence_refire.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 92a06de7)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
___________ test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay ___________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2405/test_SILENCE_REFIRE_REG_fires_0')
model = <vosk.Model object at 0x0000026244689640>

    def test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay(tmp_path, model):
        """REGRESSION: SILENCE_REFIRE_REG - 1.0 s of quiet re-fires the action once.
    
        The command comes from the REAL settings.load (a pre-fix loader drops the
        two new keys, so the silence never re-fires), the audio is the phrase
        fixture followed by 0.5 s of loud audio and 2.2 s of silence.
        """
        path = write_settings(tmp_path / "settings.json",
                              refire_on_silence=True, silence_delay_sec=1.0)
        command = loaded_command(path)
        fires, events = run_listener(
            feed(wav_bytes("phrase.wav"), tone(0.5), silence(2.2)), model,
            commands=[command])
    
>       assert len(fires) == 2
E       AssertionError: assert 1 == 2
E        +  where 1 = len([{'type': 'triggered', 'phrase': 'discord clip that', 'hotkey': 'alt+c', 'confidence': 1.0, ...}])

tests\test_silence_refire.py:128: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_silence_refire.py::test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay
1 failed, 11 deselected, 1 warning in 1.39s

## After run (builder commit 9cb04989)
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
1 passed, 11 deselected, 1 warning in 1.17s

## NEW-TESTS-CMD run (worktree at 92a06de7)
command: py -3 -m pytest -q tests/test_silence_refire.py
exit: 1
timed_out: false

### output (last 40 lines)

tests\test_silence_refire.py:272: TypeError
_________________ test_triggered_history_marks_an_auto_refire _________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2406/test_triggered_history_marks_a0')
model = <vosk.Model object at 0x000001DC523FF590>

    def test_triggered_history_marks_an_auto_refire(tmp_path, model):
        """Activity's history row keeps the auto_refire flag, off by default."""
        import app_helpers
    
        made = app_helpers.make_controller(tmp_path / "settings.json", model)
        try:
            made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
                          "confidence": 1.0, "auto_refire": True})
            made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
                          "confidence": 1.0})
>           assert made.history[-2]["auto_refire"] is True
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           KeyError: 'auto_refire'

tests\test_silence_refire.py:288: KeyError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_silence_refire.py::test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay
FAILED tests/test_silence_refire.py::test_legacy_json_loads_the_defaults - At...
FAILED tests/test_silence_refire.py::test_validate_silence_refire_accepts_and_rejects
FAILED tests/test_silence_refire.py::test_load_reports_a_bad_silence_setting
FAILED tests/test_silence_refire.py::test_validate_command_carries_the_silence_fields
FAILED tests/test_silence_refire.py::test_command_rows_carry_the_silence_fields
FAILED tests/test_silence_refire.py::test_triggered_history_marks_an_auto_refire
7 failed, 5 passed, 1 warning in 2.71s
