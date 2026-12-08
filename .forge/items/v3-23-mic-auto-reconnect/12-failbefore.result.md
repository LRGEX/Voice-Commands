# Fail-before (12) — 2026-12-08T04:32:56.218Z

Item: v3-23-mic-auto-reconnect

command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
before commit: 83de5dfdcb4902a3b078642e4a77421c432c78df
after commit: 73d2da6aaca3815d4313b7c51d1d16d61a54578c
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

reconnect = (<controller.AppController object at 0x0000021DDE4D2510>, <test_mic_auto_reconnect.MicSeams object at 0x0000021DDE72E3...sPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2505/test_V323_REG_recoverable_disc0/settings.json'))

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
E        +  where False = <function wait_until at 0x0000021DDF916020>(<function test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels.<locals>.<lambda> at 0x0000021DDFA3D080>)
E        +    where <function wait_until at 0x0000021DDF916020> = app_helpers.wait_until

tests\test_mic_auto_reconnect.py:224: AssertionError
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
1 failed, 8 deselected, 1 warning in 6.74s

## After run (builder commit 73d2da6a)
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
1 passed, 8 deselected, 1 warning in 1.52s

## NEW-TESTS-CMD run (worktree at 83de5dfd)
command: py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py
exit: 1
timed_out: false

### output (last 40 lines)
        monkeypatch.setattr(listener_module.sd, "RawInputStream", RecordingStream)
        run = Listener(events=queue.Queue(), send_key=app_helpers.Sender(),
                       audio_source=None, mic_device=None)
        audio = queue.Queue()
    
        source = run._open_source(audio, threading.Event())
    
        assert len(RecordingStream.opened) == 1
        kwargs = source.kwargs
        assert kwargs["blocksize"] == BLOCK_FRAMES
        assert kwargs["samplerate"] == 16000
        assert kwargs["dtype"] == "int16"
        assert kwargs["channels"] == 1
        assert kwargs["device"] is None
        # v3-23: PortAudio reports a device loss through this callback.
>       assert callable(kwargs["finished_callback"])
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       KeyError: 'finished_callback'

tests\test_smooth_meter.py:252: KeyError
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
FAILED tests/test_mic_auto_reconnect.py::test_a_portaudio_open_failure_reconnects_when_the_mic_returns
FAILED tests/test_mic_auto_reconnect.py::test_finished_callback_marks_the_stream_dead_and_recoverable
FAILED tests/test_mic_auto_reconnect.py::test_a_ui_only_apply_keeps_auto_reconnect_armed
FAILED tests/test_mic_auto_reconnect.py::test_a_disconnect_during_a_settings_apply_keeps_auto_reconnect
FAILED tests/test_mic_auto_reconnect.py::test_toggle_while_reconnecting_cancels_and_never_restarts
FAILED tests/test_mic_auto_reconnect.py::test_exit_cancels_and_joins_the_reconnect_thread
FAILED tests/test_mic_auto_reconnect.py::test_the_ui_and_the_tray_say_they_wait_for_the_microphone
FAILED tests/test_smooth_meter.py::test_the_mic_stream_opens_with_a_1600_frame_block
9 failed, 19 passed, 1 warning in 48.85s
