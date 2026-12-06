# Fail-before (08) — 2026-12-06T22:49:48.430Z

Item: v3-05-new-logo-r-r

command: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
before commit: 25225f09cc8fae6cd93dade10470f499db64545d
after commit: 04ee52d04a4cce991f55f581aab20115d0cdf3d0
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

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2099/test_V3_05_TRAY_REG_the_tray_l0')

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

tests\test_logo_mark.py:159: AssertionError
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
1 failed, 21 deselected, 1 warning in 0.75s

## After run (builder commit 04ee52d0)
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
1 passed, 21 deselected, 1 warning in 0.54s
