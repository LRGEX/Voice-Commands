# Fail-before (04) — 2026-12-06T22:34:16.755Z

Item: v3-05-new-logo-r-r

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
before commit: 25225f09cc8fae6cd93dade10470f499db64545d
after commit: e4548a54c3dd360f7aafd2520e5bcd9370def235
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_self_test.py, tests/test_tray.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 25225f09)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_____ test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark _____

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2079/test_V3_05_TRAY_REG_the_tray_l0')

    def test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark(tmp_path):
        """REGRESSION: V3_05_TRAY_REG -- the tray ON image is the cut-out bars mark.
    
        Pre-fix the tray image is the old badge with an opaque dark pill in the
        centre, so the cut-out assertion fails (alpha 255, not 0) on the PRE-EXISTING
        `tray.IMAGES` / `icons.mark` code path.
        """
        icons = app_helpers.tray_module("icons")
        tray = app_helpers.tray_module("tray")
    
        listening = tray.IMAGES["listening"]
        paused = tray.IMAGES["paused"]
        error = tray.IMAGES["error"]
        assert listening.size == paused.size == error.size == (64, 64)
        assert listening.mode == "RGBA"
    
        # ON: the middle bar is CUT OUT of the square, the body is the state colour.
>       assert listening.getpixel(unit_point(64, 60, 60))[3] == 0
E       assert 255 == 0

tests\test_logo_mark.py:149: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_logo_mark.py::test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
1 failed, 21 deselected, 1 warning in 0.71s

## After run (builder commit e4548a54)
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
1 passed, 21 deselected, 1 warning in 0.51s

## NEW-TESTS-CMD run (worktree at 25225f09)
command: py -3 -m pytest -q tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py
exit: 1
timed_out: false

### output (last 40 lines)
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_logo_mark.py::test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
FAILED tests/test_logo_mark.py::test_the_mark_reads_the_same_at_24_and_256_px
FAILED tests/test_logo_mark.py::test_frames_are_scheduled_only_while_visible_and_listening
FAILED tests/test_logo_mark.py::test_a_pause_during_the_morph_reverses_to_the_still_v
FAILED tests/test_logo_mark.py::test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer
FAILED tests/test_logo_mark.py::test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v
FAILED tests/test_logo_mark.py::test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars
FAILED tests/test_logo_mark.py::test_at_most_one_job_across_pause_resume_hide_show_and_theme
FAILED tests/test_logo_mark.py::test_the_morph_uses_the_design_cubic_bezier
FAILED tests/test_logo_mark.py::test_reduced_motion_shows_the_end_shape_and_schedules_nothing
FAILED tests/test_logo_mark.py::test_a_minimised_window_has_no_timer - Attrib...
FAILED tests/test_logo_mark.py::test_the_header_mark_follows_the_three_states
FAILED tests/test_logo_mark.py::test_animation_ticks_reuse_the_prerendered_frames
FAILED tests/test_logo_mark.py::test_child_map_events_never_touch_the_animation
FAILED tests/test_logo_mark.py::test_no_footer_and_the_body_fills_the_height
FAILED tests/test_logo_mark.py::test_about_shows_developed_by_and_the_real_logo
FAILED tests/test_logo_mark.py::test_a_vanished_logo_does_not_break_the_about_card
FAILED tests/test_logo_mark.py::test_a_build_without_assets_fails - Attribute...
FAILED tests/test_logo_mark.py::test_copy_assets_copies_the_folder_unchanged
FAILED tests/test_ui_shell.py::test_the_header_shows_the_state_and_the_switch_follows_it
FAILED tests/test_ui_shell.py::test_the_segmented_tabs_swap_the_panels_and_count_the_commands
FAILED tests/test_ui_shell.py::test_the_segmented_control_starts_on_the_activity_segment
FAILED tests/test_ui_shell.py::test_the_shell_paints_the_design_tokens - Fail...
FAILED tests/test_ui_shell.py::test_the_theme_is_dark_by_default_and_light_is_applied_and_saved
FAILED tests/test_ui_shell.py::test_a_saved_light_theme_is_applied_when_the_settings_load
FAILED tests/test_ui_shell.py::test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported
FAILED tests/test_ui_shell.py::test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes
FAILED tests/test_window.py::test_status_agrees_after_an_error - AttributeErr...
FAILED tests/test_self_test.py::test_cli_self_test_runs_from_a_foreign_cwd - ...
FAILED tests/test_self_test.py::test_self_test_runs_before_the_lock - Asserti...
30 failed, 34 passed, 1 skipped, 1 warning in 55.80s
