# Fail-before (07) — 2026-12-08T14:09:15.760Z

Item: v3-23-mic-auto-reconnect-r-r-r

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: 00d4bd85da955b6b70586a3a7314dbb22dd08300
base: correction round 1: base 00d4bd85
after commit: 337d1215eb26b08ee238831a9535c75b275aa0c1
copied test files: tests/test_mic_auto_reconnect.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 00d4bd85)
exit: 1
timed_out: false

### output (last 40 lines)
            assert handled.wait(timeout=10.0), \
                "the recoverable error event was never dispatched"
            assert app_helpers.listener_threads() != [], \
                "the run ended before the refresh window could be entered"
            assert snapshot_flag(controller) is False
    
            # The stop budget is refused, exactly as a run that ignores its stop
            # event for longer than JOIN_TIMEOUT: the real _stop_locked clears
            # `listening` before the join and keeps the run registered when the
            # budget is exceeded, so the early return is taken.
            def refusing_stop_locked():
                with controller._run_lock:
                    controller.listening = False
                return False
    
            controller._stop_locked = refusing_stop_locked
            names, message = controller.refresh_input_devices()
            assert message == "could not restart, try again"
    
>           assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
                "a refused refresh stop disarmed auto-reconnect for good"
E               AssertionError: a refused refresh stop disarmed auto-reconnect for good
E               assert False
E                +  where False = <function wait_until at 0x00000289A1C7A2A0>(<function test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed.<locals>.<lambda> at 0x00000289A1A10D60>)
E                +    where <function wait_until at 0x00000289A1C7A2A0> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:880: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_try_again_when_the_refused_run_ends_keeps_the_poll_armed
FAILED tests/test_mic_auto_reconnect.py::test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed
2 failed, 12 passed, 8 deselected, 1 warning in 16.60s

## After run (builder commit 337d1215)
exit: 0
timed_out: false

### output (last 40 lines)
..............                                                           [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
14 passed, 8 deselected, 1 warning in 6.97s
