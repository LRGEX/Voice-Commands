# Fail-before (04) — 2026-12-06T20:41:45.669Z

Item: v3-05-new-logo

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
before commit: 70fb832f75be6bfa57836fd1761f15e15200979d
after commit: c9b8df9f9e02386f9950c990c10c8094c270ea7c
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_self_test.py, tests/test_tray.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 70fb832f)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_____ test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark _____

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-1969/test_V3_05_TRAY_REG_the_tray_l0')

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

tests\test_logo_mark.py:107: AssertionError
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
1 failed, 13 deselected, 1 warning in 0.73s

## After run (builder commit c9b8df9f)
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
1 passed, 13 deselected, 1 warning in 0.59s

## NEW-TESTS-CMD run (worktree at 70fb832f)
command: py -3 -m pytest -q tests/test_logo_mark.py
exit: 1
timed_out: false

### output (last 40 lines)
E           AttributeError: module 'build_exe' has no attribute 'copy_assets'

tests\test_logo_mark.py:349: AttributeError
________________ test_copy_assets_copies_the_folder_unchanged _________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-1970/test_copy_assets_copies_the_fo0')

    def test_copy_assets_copies_the_folder_unchanged(tmp_path):
        build_exe = app_helpers.tray_module("build_exe")
        source = tmp_path / "assets"
        source.mkdir()
>       for name in build_exe.ASSET_NAMES:
                    ^^^^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'build_exe' has no attribute 'ASSET_NAMES'

tests\test_logo_mark.py:356: AttributeError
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
FAILED tests/test_logo_mark.py::test_a_vanished_logo_does_not_break_the_about_card
FAILED tests/test_logo_mark.py::test_a_build_without_assets_fails - Attribute...
FAILED tests/test_logo_mark.py::test_copy_assets_copies_the_folder_unchanged
ERROR tests/test_logo_mark.py::test_frames_are_scheduled_only_while_visible_and_listening
ERROR tests/test_logo_mark.py::test_a_pause_during_the_morph_ends_on_the_still_v
ERROR tests/test_logo_mark.py::test_reduced_motion_shows_the_end_shape_and_schedules_nothing
ERROR tests/test_logo_mark.py::test_a_minimised_window_has_no_timer - Attribu...
ERROR tests/test_logo_mark.py::test_the_header_mark_follows_the_three_states
ERROR tests/test_logo_mark.py::test_the_per_frame_main_thread_cost_is_measured
ERROR tests/test_logo_mark.py::test_no_footer_and_the_body_fills_the_height
ERROR tests/test_logo_mark.py::test_about_shows_developed_by_and_the_real_logo
5 failed, 1 passed, 1 warning, 8 errors in 1.31s
