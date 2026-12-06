# Fail-before (04) — 2026-12-06T21:59:17.062Z

Item: v3-05-new-logo-r

command: py -3 -m pytest -q -rf tests/test_logo_mark.py -k V3_05_ONE_JOB_REG
before commit: 252c5ba49d40a214754e35cb58248bdadbcda078
after commit: 6b019278305d7c7906e12e82c4070b6aad721382
copied test files: self_test.py, tests/test_logo_mark.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 252c5ba4)
exit: 1
timed_out: false

### output (last 40 lines)

animating = (<window.StatusWindow object at 0x000002486E3600E0>, <controller.AppController object at 0x000002486E34BE30>, <module 'window' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-waz6hI\\w\\window.py'>)

    def test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer(
            animating):
        """REGRESSION: V3_05_ONE_JOB_REG -- at most one animation `after` job.
    
        A pause starts the bars -> V morph while the forward chain is still
        pending. Pre-fix `_start_reverse_morph` overwrote `_anim_job` without
        cancelling it, so TWO anim_tick jobs were live and a later hide() left the
        forward one armed. The job IDs are counted in Tk itself (a pre-existing
        observable), not only via `_anim_job` (L59).
        """
        window, _controller, window_module = animating
        start_animation(window, window_module)
        tick = getattr(window, "anim_tick", None)
        if tick is not None:
            tick()                                # a forward job is now pending
        assert len(animation_job_ids(window)) == 1
    
        # A DIRECT second arm must cancel the first (before this fix it left 2).
        window._start_animation()
>       assert len(animation_job_ids(window)) == 1
E       AssertionError: assert 2 == 1
E        +  where 2 = len(['after#5', 'after#4'])
E        +    where ['after#5', 'after#4'] = animation_job_ids(<window.StatusWindow object at 0x000002486E3600E0>)

tests\test_logo_mark.py:269: AssertionError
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
1 failed, 21 deselected, 1 warning in 2.41s

## After run (builder commit 6b019278)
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
1 passed, 21 deselected, 1 warning in 2.65s

## NEW-TESTS-CMD run (worktree at 252c5ba4)
command: py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py
exit: 1
timed_out: false

### output (last 40 lines)
        free_report = tmp_path / "free.txt"
        held_report = tmp_path / "held.txt"
    
>       assert app.main(self_test=True, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name,
                        settings_path=settings_path, report_path=free_report) == 0
E       AssertionError: assert 1 == 0
E        +  where 1 = <function main at 0x0000019149540360>(self_test=True, lock_name='Local\\VoiceCommands.Test.4996.b3fb4dd780fe4e1e88505bf82223a98a', quit_event_name='Local\\VoiceCommands.Test.Quit.347177eb21024278aeeb1734b0b2a3d5', settings_path=WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2040/test_self_test_runs_before_the0/settings.json'), report_path=WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2040/test_self_test_runs_before_the0/free.txt'))
E        +    where <function main at 0x0000019149540360> = <module 'app' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-waz6hI\\w\\app.py'>.main

tests\test_self_test.py:100: AssertionError
---------------------------- Captured stdout call -----------------------------
Voice Commands self-test
version: 2.1.0
frozen: False
executable: C:\Program Files\Python312\python.exe
app folder: C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-waz6hI\w
OK imports -- 13 modules
OK settings -- C:\Users\n1a1b1\AppData\Local\Temp\pytest-of-n1a1b1\pytest-2040\test_self_test_runs_before_the0\settings.json (missing, defaults)
FAIL model: RuntimeError: model folder not found: C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-waz6hI\w\vosk-model-small-en-us-0.15
OK devices -- 39 device(s)
OK tk -- withdrawn root created and destroyed
OK tray -- pystray 64x64 icon image
OK assets -- 2 logo(s) in C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-waz6hI\w\assets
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
3 failed, 61 passed, 1 skipped, 1 warning in 62.02s (0:01:02)
