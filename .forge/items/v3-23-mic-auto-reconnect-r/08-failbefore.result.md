# Fail-before (08) — 2026-12-08T05:35:13.993Z

Item: v3-23-mic-auto-reconnect-r

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: a39e7638479d485eb1a721b69c6e1537ab9463e3
after commit: 644a968f272a3d94c6dc82875416cf8a8a35bfd7
copied test files: tests/test_mic_auto_reconnect.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: REGRESSION-CMD fails at the builder commit 644a968f (exit 1: F...... [100%] ================================== FAILURES =================================== _____ test_V323_REG_recov)

## Before run (worktree at a39e7638)
exit: 1
timed_out: false

### output (last 40 lines)
        controller, seams, used, started, _ = reconnect
        blocked = threading.Event()
        release = threading.Event()
    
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
E                +    where wait = <threading.Event at 0x1ae454f23f0: unset>.wait

tests\test_mic_auto_reconnect.py:679: AssertionError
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
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_reinit_waits_for_the_listener_thread_to_exit
7 failed, 8 deselected, 1 warning in 43.04s

## After run (builder commit 644a968f)
exit: 1
timed_out: false

### output (last 40 lines)
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
    
        # (a) the microphone disappears while listening.
        used[0].kill()
        assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "a recoverable PortAudio failure never entered the reconnecting state"
        assert app_helpers.wait_until(lambda: seams.reinitialize_calls >= 1), \
            "the poll never re-read PortAudio"
        assert seams.listener_alive_at_reinit and not any(seams.listener_alive_at_reinit), \
            "reinitialize_audio ran while the previous listener was still alive"
    
        # The device is still missing: no restart yet (one poll at a time).
        assert controller.listening is False
        assert len(app_helpers.listener_threads()) == 0
    
        # The microphone comes back: the controller resumes listening with no click.
        seams.present.set()
        assert app_helpers.wait_until(lambda: controller.listening is True), \
            "the listener did not restart after the microphone returned"
        assert app_helpers.wait_until(lambda: not snapshot_flag(controller))
>       assert len(app_helpers.listener_threads()) == 1
E       assert 0 == 1
E        +  where 0 = len([])
E        +    where [] = <function listener_threads at 0x000002AD3F296AC0>()
E        +      where <function listener_threads at 0x000002AD3F296AC0> = app_helpers.listener_threads

tests\test_mic_auto_reconnect.py:240: AssertionError
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels
1 failed, 6 passed, 8 deselected, 1 warning in 4.88s
