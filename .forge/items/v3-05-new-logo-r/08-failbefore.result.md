# Fail-before (08) — 2026-12-06T22:17:57.352Z

Item: v3-05-new-logo-r

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
before commit: 252c5ba49d40a214754e35cb58248bdadbcda078
after commit: 73e0487c6560cee7dc43e4d802afb777faf91fe5
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_ui_shell.py
not copied (not a test file): -

verdict: test cannot fail (REGRESSION-CMD passed at the pre-fix commit 252c5ba4)

## Before run (worktree at 252c5ba4)
exit: 0
timed_out: false

### output (last 40 lines)
.                                                                        [100%]
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 21 deselected, 1 warning in 0.89s

## NEW-TESTS-CMD run (worktree at 252c5ba4)
command: py -3 -m pytest -q tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py
exit: 1
timed_out: false

### output (last 40 lines)
        free_report = tmp_path / "free.txt"
        held_report = tmp_path / "held.txt"
    
>       assert app.main(self_test=True, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name,
                        settings_path=settings_path, report_path=free_report) == 0
E       AssertionError: assert 1 == 0
E        +  where 1 = <function main at 0x0000028478C437E0>(self_test=True, lock_name='Local\\VoiceCommands.Test.24148.e4ad91f2aa934efaaa1ee63aa6700b9a', quit_event_name='Local\\VoiceCommands.Test.Quit.029deb3651254533ada8eec4c8c37efb', settings_path=WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2064/test_self_test_runs_before_the0/settings.json'), report_path=WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2064/test_self_test_runs_before_the0/free.txt'))
E        +    where <function main at 0x0000028478C437E0> = <module 'app' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-l74nR3\\w\\app.py'>.main

tests\test_self_test.py:100: AssertionError
---------------------------- Captured stdout call -----------------------------
Voice Commands self-test
version: 2.1.0
frozen: False
executable: C:\Program Files\Python312\python.exe
app folder: C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-l74nR3\w
OK imports -- 13 modules
OK settings -- C:\Users\n1a1b1\AppData\Local\Temp\pytest-of-n1a1b1\pytest-2064\test_self_test_runs_before_the0\settings.json (missing, defaults)
FAIL model: RuntimeError: model folder not found: C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-l74nR3\w\vosk-model-small-en-us-0.15
OK devices -- 39 device(s)
OK tk -- withdrawn root created and destroyed
OK tray -- pystray 64x64 icon image
OK assets -- 2 logo(s) in C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-l74nR3\w\assets
OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: on ("C:\Users\n1a1b1\AppData\Local\Programs\VoiceCommands\VoiceCommands.exe")
RESULT: failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_logo_mark.py::test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer
FAILED tests/test_self_test.py::test_cli_self_test_runs_from_a_foreign_cwd - ...
FAILED tests/test_self_test.py::test_self_test_runs_before_the_lock - Asserti...
3 failed, 61 passed, 1 skipped, 1 warning in 67.04s (0:01:07)
