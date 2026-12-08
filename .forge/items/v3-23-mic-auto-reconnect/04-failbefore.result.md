# Fail-before (04) — 2026-12-08T03:39:22.052Z

Item: v3-23-mic-auto-reconnect

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: 83de5dfdcb4902a3b078642e4a77421c432c78df
after commit: 5cfcaa4d2d1950cf9b6c5e875c19627d9fdcb2c8
copied test files: tests/test_mic_auto_reconnect.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 83de5dfd)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_____ test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels ______

reconnect = (<controller.AppController object at 0x000001ACF50E0AD0>, <test_mic_auto_reconnect.MicSeams object at 0x000001ACF3DDD1...sPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2471/test_V323_REG_recoverable_disc0/settings.json'))

    def test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels(reconnect):
        """REGRESSION: V323_REG -- a gone mic reconnects by itself; Pause cancels it.
    
        Pre-fix nothing polls: `snapshot()["reconnecting"]` does not exist and the
        controller stays in STATE_ERROR forever after the stream dies, so the first
        wait fails as an assertion -- never a load error.
        """
        controller, seams, used, started, _ = reconnect
    
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
    
        # (a) the microphone disappears while listening.
        used[0].kill()
>       assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a recoverable PortAudio failure never entered the reconnecting state"
E       AssertionError: a recoverable PortAudio failure never entered the reconnecting state
E       assert False
E        +  where False = <function wait_until at 0x000001ACF50CA0C0>(<function test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels.<locals>.<lambda> at 0x000001ACF5624860>)
E        +    where <function wait_until at 0x000001ACF50CA0C0> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:182: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels
1 failed, 4 deselected, 1 warning in 6.64s

## After run (builder commit 5cfcaa4d)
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
1 passed, 4 deselected, 1 warning in 1.61s

## NEW-TESTS-CMD run (worktree at 83de5dfd)
command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py
exit: 1
timed_out: false

### output (last 40 lines)
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        used[0].kill()
>       assert app_helpers.wait_until(lambda: snapshot_flag(controller))
E       assert False
E        +  where False = <function wait_until at 0x000001FC454194E0>(<function test_exit_cancels_and_joins_the_reconnect_thread.<locals>.<lambda> at 0x000001FC5BBD80E0>)
E        +    where <function wait_until at 0x000001FC454194E0> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:268: AssertionError
__________ test_the_ui_and_the_tray_say_they_wait_for_the_microphone __________

reconnect_ui = (<controller.AppController object at 0x000001FC4663EF90>, <window.StatusWindow object at 0x000001FC4663E930>, <tray.Tr..._reconnect.MicSeams object at 0x000001FC4663FCE0>, [<test_mic_auto_reconnect.FakeStream object at 0x000001FC4663EEA0>])

    def test_the_ui_and_the_tray_say_they_wait_for_the_microphone(reconnect_ui):
        """(e) banner, header subtitle and tray tooltip show the waiting line."""
        controller, window, tray, seams, used = reconnect_ui
    
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        used[0].kill()
>       assert app_helpers.wait_until(lambda: snapshot_flag(controller))
E       assert False
E        +  where False = <function wait_until at 0x000001FC454194E0>(<function test_the_ui_and_the_tray_say_they_wait_for_the_microphone.<locals>.<lambda> at 0x000001FC5D74E660>)
E        +    where <function wait_until at 0x000001FC454194E0> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:308: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels
FAILED tests/test_mic_auto_reconnect.py::test_toggle_while_reconnecting_cancels_and_never_restarts
FAILED tests/test_mic_auto_reconnect.py::test_exit_cancels_and_joins_the_reconnect_thread
FAILED tests/test_mic_auto_reconnect.py::test_the_ui_and_the_tray_say_they_wait_for_the_microphone
4 failed, 1 passed, 1 warning in 23.75s
