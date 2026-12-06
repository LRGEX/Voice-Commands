# Fail-before (12) — 2026-12-06T21:36:03.280Z

Item: v3-05-new-logo

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_ONE_JOB_REG
before commit: 70fb832f75be6bfa57836fd1761f15e15200979d
after commit: 252c5ba49d40a214754e35cb58248bdadbcda078
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_self_test.py, tests/test_tray.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 70fb832f)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
____ test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer _____

animating = (<window.StatusWindow object at 0x00000224096A4620>, <controller.AppController object at 0x00000224096A5E50>, <module 'window' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-jVMWIn\\w\\window.py'>)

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
>       assert len(animation_job_ids(window)) == 1
E       assert 0 == 1
E        +  where 0 = len([])
E        +    where [] = animation_job_ids(<window.StatusWindow object at 0x00000224096A4620>)

tests\test_logo_mark.py:247: AssertionError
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
1 failed, 17 deselected, 1 warning in 2.25s

## After run (builder commit 252c5ba4)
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
1 passed, 17 deselected, 1 warning in 1.86s

## NEW-TESTS-CMD run (worktree at 70fb832f)
command: py -3 -m pytest -q tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py
exit: 1
timed_out: false

### output (last 40 lines)
tests\test_window.py:333: AttributeError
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
FAILED tests/test_logo_mark.py::test_the_mark_reads_the_same_at_24_and_256_px
FAILED tests/test_logo_mark.py::test_frames_are_scheduled_only_while_visible_and_listening
FAILED tests/test_logo_mark.py::test_a_pause_during_the_morph_reverses_to_the_still_v
FAILED tests/test_logo_mark.py::test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer
FAILED tests/test_logo_mark.py::test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v
FAILED tests/test_logo_mark.py::test_the_morph_uses_the_design_cubic_bezier
FAILED tests/test_logo_mark.py::test_reduced_motion_shows_the_end_shape_and_schedules_nothing
FAILED tests/test_logo_mark.py::test_a_minimised_window_has_no_timer - Attrib...
FAILED tests/test_logo_mark.py::test_the_header_mark_follows_the_three_states
FAILED tests/test_logo_mark.py::test_the_per_frame_main_thread_cost_is_measured
FAILED tests/test_logo_mark.py::test_child_map_events_never_touch_the_animation
FAILED tests/test_logo_mark.py::test_no_footer_and_the_body_fills_the_height
FAILED tests/test_logo_mark.py::test_about_shows_developed_by_and_the_real_logo
FAILED tests/test_logo_mark.py::test_a_vanished_logo_does_not_break_the_about_card
FAILED tests/test_logo_mark.py::test_a_build_without_assets_fails - Attribute...
FAILED tests/test_logo_mark.py::test_copy_assets_copies_the_folder_unchanged
FAILED tests/test_self_test.py::test_cli_self_test_runs_from_a_foreign_cwd - ...
FAILED tests/test_self_test.py::test_self_test_runs_before_the_lock - Asserti...
FAILED tests/test_ui_shell.py::test_the_header_shows_the_state_and_the_switch_follows_it
FAILED tests/test_ui_shell.py::test_the_segmented_tabs_swap_the_panels_and_count_the_commands
FAILED tests/test_ui_shell.py::test_the_segmented_control_starts_on_the_activity_segment
FAILED tests/test_ui_shell.py::test_the_shell_paints_the_design_tokens - Fail...
FAILED tests/test_ui_shell.py::test_the_theme_is_dark_by_default_and_light_is_applied_and_saved
FAILED tests/test_ui_shell.py::test_a_saved_light_theme_is_applied_when_the_settings_load
FAILED tests/test_ui_shell.py::test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported
FAILED tests/test_ui_shell.py::test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes
FAILED tests/test_window.py::test_status_agrees_after_an_error - AttributeErr...
28 failed, 32 passed, 1 skipped, 1 warning in 46.82s
