# Fail-before (04) — 2026-12-08T13:46:25.751Z

Item: v3-23-mic-auto-reconnect-r-r-r

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: d4832b796eaf6796dcc81a59440c72dc0fca797d
after commit: 00d4bd85da955b6b70586a3a7314dbb22dd08300
copied test files: tests/test_mic_auto_reconnect.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at d4832b79)
exit: 1
timed_out: false

### output (last 40 lines)
                                save_failing_after_the_run_ends)
            applied = dataclasses.replace(
                controller.settings,
                sound_on_trigger=not controller.settings.sound_on_trigger)
            ok, message = controller.apply_settings(applied)
            assert ok is False
            assert "could not save the settings" in message
            assert controller.listening is False, \
                "the run ended inside the failed save and must not be listening"
    
>           assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
                "a failed save with the run winding down disarmed auto-reconnect"
E               AssertionError: a failed save with the run winding down disarmed auto-reconnect
E               assert False
E                +  where False = <function wait_until at 0x000002393D1C2200>(<function test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed.<locals>.<lambda> at 0x000002393CDFDF80>)
E                +    where <function wait_until at 0x000002393D1C2200> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:932: AssertionError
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
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed[apply-ui]
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed[apply-full]
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed[refresh]
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_save_failure_while_reconnecting_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_refresh_failure_while_reconnecting_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_during_the_wind_down_window_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_try_again_during_the_wind_down_window_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_reinit_waits_for_the_listener_thread_to_exit
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed
11 failed, 1 passed, 8 deselected, 1 warning in 63.34s (0:01:03)

## After run (builder commit 00d4bd85)
exit: 0
timed_out: false

### output (last 40 lines)
............                                                             [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
12 passed, 8 deselected, 1 warning in 6.21s
