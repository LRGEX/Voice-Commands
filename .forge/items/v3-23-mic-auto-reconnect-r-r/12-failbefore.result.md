# Fail-before (12) — 2026-12-08T06:43:22.166Z

Item: v3-23-mic-auto-reconnect-r-r

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: 1f798bcc8e469d0d5660bdbc6c23831d08791aee
after commit: 6f86e14dfb42590d3634eb84fd907cfc86782793
copied test files: tests/test_mic_auto_reconnect.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1f798bcc)
exit: 1
timed_out: false

### output (last 40 lines)
    
        def slow_subscriber():
            if threading.current_thread().name == "vcv-listener":
                blocked.set()
                release.wait(timeout=10.0)
    
        controller.subscribe(slow_subscriber)
        try:
            assert controller.start_listener() is True
            assert app_helpers.wait_until(lambda: controller.state == "listening")
            used[0].kill()
>           assert blocked.wait(timeout=10.0), \
                "the listener never reached its final notify"
E               AssertionError: the listener never reached its final notify
E               assert False
E                +  where False = wait(timeout=10.0)
E                +    where wait = <threading.Event at 0x1ca7635ef30: unset>.wait

tests\test_mic_auto_reconnect.py:865: AssertionError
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
10 failed, 8 deselected, 1 warning in 57.89s

## After run (builder commit 6f86e14d)
exit: 0
timed_out: false

### output (last 40 lines)
..........                                                               [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
10 passed, 8 deselected, 1 warning in 5.64s
