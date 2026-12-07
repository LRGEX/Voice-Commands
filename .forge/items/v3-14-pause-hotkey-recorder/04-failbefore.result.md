# Fail-before (04) — 2026-12-07T19:07:45.865Z

Item: v3-14-pause-hotkey-recorder

command: py -3 -m pytest -q tests/test_pause_hotkey_cue.py -k V3_14_PAUSE_CUE_REG
before commit: f64af6a807045ed3f16cf15745e582757d5e2c97
after commit: a4c6fe60716928f262f87eb11dbefc0cf50417fc
copied test files: tests/test_pause_hotkey_cue.py, tests/test_pause_hotkey_recorder.py, tests/test_sound.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at f64af6a8)
exit: 1
timed_out: false

### output (last 40 lines)
    
        sound_on_trigger=True: firing the global pause hotkey from listening ->
        paused calls play_pause(), and paused -> listening calls play_resume(), each
        on `vcv-sound` (never on the trigger thread). Pre-fix the callback is plain
        toggle(), so no player method is ever called and the first `calls` assertion
        fails.
        """
        path = app_helpers.write_settings(
            tmp_path / "settings.json", commands=ONE_COMMAND,
            pause_hotkey="ctrl+alt+p", sound_on_trigger=True)
        controller, made, starts = build_controller(path, model)
        player = record(controller)
        try:
            assert controller.start_listener() is True
            assert app_helpers.wait_until(lambda: controller.listening)
            assert len(made) == 1, "the pause hotkey was not registered"
            assert made[0].registered is True
    
            made[0].fire()
            assert app_helpers.wait_until(lambda: not controller.listening)
>           assert app_helpers.wait_until(lambda: player.calls == ["pause"]), (
                f"pause played {player.calls!r}")
E               AssertionError: pause played []
E               assert False
E                +  where False = <function wait_until at 0x000001682F737380>(<function test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue.<locals>.<lambda> at 0x000001682F8853A0>)
E                +    where <function wait_until at 0x000001682F737380> = app_helpers.wait_until

tests\test_pause_hotkey_cue.py:142: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey_cue.py::test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue
1 failed, 2 deselected, 1 warning in 6.44s

## After run (builder commit a4c6fe60)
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
1 passed, 2 deselected, 1 warning in 1.18s

## NEW-TESTS-CMD run (worktree at f64af6a8)
command: py -3 -m pytest -q tests/test_pause_hotkey_cue.py tests/test_pause_hotkey_recorder.py tests/test_sound.py
exit: 1
timed_out: false

### output (last 40 lines)
the pause hotkey recorder is not built yet
_____ test_recording_a_valid_combo_saves_without_restarting_the_listener ______
the pause hotkey recorder is not built yet
___________ test_a_bare_key_shows_the_rules_error_and_saves_nothing ___________
the pause hotkey recorder is not built yet
__________ test_escape_cancels_recording_and_keeps_the_saved_hotkey ___________
the pause hotkey recorder is not built yet
______________ test_clear_works_in_record_mode_and_in_type_mode _______________
the pause hotkey recorder is not built yet
________________ test_arming_either_recorder_disarms_the_other ________________
the pause hotkey recorder is not built yet
__________________ test_a_tab_switch_cancels_pause_recording __________________
the pause hotkey recorder is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey_cue.py::test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue
FAILED tests/test_pause_hotkey_cue.py::test_the_rising_and_falling_wavs_are_distinct_150_ms_cues
FAILED tests/test_pause_hotkey_recorder.py::test_the_row_defaults_to_the_recorder_field_and_swaps_to_the_entry
FAILED tests/test_pause_hotkey_recorder.py::test_recording_a_valid_combo_saves_without_restarting_the_listener
FAILED tests/test_pause_hotkey_recorder.py::test_a_bare_key_shows_the_rules_error_and_saves_nothing
FAILED tests/test_pause_hotkey_recorder.py::test_escape_cancels_recording_and_keeps_the_saved_hotkey
FAILED tests/test_pause_hotkey_recorder.py::test_clear_works_in_record_mode_and_in_type_mode
FAILED tests/test_pause_hotkey_recorder.py::test_arming_either_recorder_disarms_the_other
FAILED tests/test_pause_hotkey_recorder.py::test_a_tab_switch_cancels_pause_recording
ERROR tests/test_pause_hotkey_recorder.py::test_the_row_defaults_to_the_recorder_field_and_swaps_to_the_entry
ERROR tests/test_pause_hotkey_recorder.py::test_recording_a_valid_combo_saves_without_restarting_the_listener
ERROR tests/test_pause_hotkey_recorder.py::test_a_bare_key_shows_the_rules_error_and_saves_nothing
ERROR tests/test_pause_hotkey_recorder.py::test_escape_cancels_recording_and_keeps_the_saved_hotkey
ERROR tests/test_pause_hotkey_recorder.py::test_clear_works_in_record_mode_and_in_type_mode
ERROR tests/test_pause_hotkey_recorder.py::test_arming_either_recorder_disarms_the_other
ERROR tests/test_pause_hotkey_recorder.py::test_a_tab_switch_cancels_pause_recording
9 failed, 10 passed, 1 warning, 7 errors in 18.23s
