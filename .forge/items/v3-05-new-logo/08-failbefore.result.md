# Fail-before (08) — 2026-12-06T21:09:06.964Z

Item: v3-05-new-logo

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_REVERSE_REG
before commit: 70fb832f75be6bfa57836fd1761f15e15200979d
after commit: 28a01cc5be0a473f23e746a4feca64afe13293ad
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_self_test.py, tests/test_tray.py, tests/test_ui_shell.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 70fb832f)
exit: 1
timed_out: false

### output (last 40 lines)
E                                                                        [100%]
=================================== ERRORS ====================================
_ ERROR at setup of test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v _

monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x0000012CC72E4740>
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-1991/test_V3_05_REVERSE_REG_a_pause0')
model = <vosk.Model object at 0x0000012CC72B2060>
windows = <function windows_on.<locals>.build at 0x0000012CC77FD6C0>

    @pytest.fixture
    def animating(monkeypatch, tmp_path, model, windows):
        """A real window with reduced motion OFF; returns (window, controller, module)."""
        window_module = app_helpers.tray_module("window")
>       monkeypatch.setattr(window_module, "reduced_motion", lambda: False)
E       AttributeError: <module 'window' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-Dcoywi\\w\\window.py'> has no attribute 'reduced_motion'

tests\test_logo_mark.py:53: AttributeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
ERROR tests/test_logo_mark.py::test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v
15 deselected, 1 warning, 1 error in 1.35s

## After run (builder commit 28a01cc5)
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
1 passed, 15 deselected, 1 warning in 1.87s

## NEW-TESTS-CMD run (worktree at 70fb832f)
command: py -3 -m pytest -q tests/test_logo_mark.py
exit: 1
timed_out: false

### output (last 40 lines)
tests\test_logo_mark.py:410: AttributeError
________________ test_copy_assets_copies_the_folder_unchanged _________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-1992/test_copy_assets_copies_the_fo0')

    def test_copy_assets_copies_the_folder_unchanged(tmp_path):
        build_exe = app_helpers.tray_module("build_exe")
        source = tmp_path / "assets"
        source.mkdir()
>       for name in build_exe.ASSET_NAMES:
                    ^^^^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'build_exe' has no attribute 'ASSET_NAMES'

tests\test_logo_mark.py:417: AttributeError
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
FAILED tests/test_logo_mark.py::test_the_morph_uses_the_design_cubic_bezier
FAILED tests/test_logo_mark.py::test_a_vanished_logo_does_not_break_the_about_card
FAILED tests/test_logo_mark.py::test_a_build_without_assets_fails - Attribute...
FAILED tests/test_logo_mark.py::test_copy_assets_copies_the_folder_unchanged
ERROR tests/test_logo_mark.py::test_frames_are_scheduled_only_while_visible_and_listening
ERROR tests/test_logo_mark.py::test_a_pause_during_the_morph_reverses_to_the_still_v
ERROR tests/test_logo_mark.py::test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v
ERROR tests/test_logo_mark.py::test_reduced_motion_shows_the_end_shape_and_schedules_nothing
ERROR tests/test_logo_mark.py::test_a_minimised_window_has_no_timer - Attribu...
ERROR tests/test_logo_mark.py::test_the_header_mark_follows_the_three_states
ERROR tests/test_logo_mark.py::test_the_per_frame_main_thread_cost_is_measured
ERROR tests/test_logo_mark.py::test_no_footer_and_the_body_fills_the_height
ERROR tests/test_logo_mark.py::test_about_shows_developed_by_and_the_real_logo
6 failed, 1 passed, 1 warning, 9 errors in 1.55s
