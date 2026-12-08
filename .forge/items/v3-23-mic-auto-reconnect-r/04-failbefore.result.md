# Fail-before (04) — 2026-12-08T05:08:29.780Z

Item: v3-23-mic-auto-reconnect-r

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: a39e7638479d485eb1a721b69c6e1537ab9463e3
after commit: 72f9cb160bdea81160b7e7ad59a2bf3119731791
copied test files: tests/test_mic_auto_reconnect.py, tests/test_smooth_meter.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at a39e7638)
exit: 1
timed_out: false

### output (last 40 lines)
    def test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed(
            reconnect, action):
        """REGRESSION: V323_REG -- a settings apply / device refresh keeps the poll.
    
        apply_settings and refresh_input_devices cancel the waiting `vcv-reconnect`
        poll on entry. Before this fix they never re-armed it while the controller
        was ALREADY waiting (listening is False in that state), so a theme save, a
        mic change or opening the picker left state=error, reconnecting=False and no
        poll forever -- only "Try again" recovered. The user never paused, so the
        reconnect must survive the call and still restart listening when the
        microphone returns.
        """
        controller, seams, used, started, _ = reconnect
    
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        used[0].kill()
>       assert app_helpers.wait_until(lambda: snapshot_flag(controller)), \
            "the disconnect never entered the reconnecting state"
E       AssertionError: the disconnect never entered the reconnecting state
E       assert False
E        +  where False = <function wait_until at 0x00000150EDAC6020>(<function test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed.<locals>.<lambda> at 0x00000150FAB7A520>)
E        +    where <function wait_until at 0x00000150EDAC6020> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:527: AssertionError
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
4 failed, 8 deselected, 1 warning in 22.10s

## After run (builder commit 72f9cb16)
exit: 0
timed_out: false

### output (last 40 lines)
....                                                                     [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
4 passed, 8 deselected, 1 warning in 3.32s
