# Fail-before (04) — 2026-12-07T00:25:06.381Z

Item: v3-06-logo-v

command: py -3 -m pytest -q tests/test_logo_mark.py::test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark
before commit: ceeffad7ebb368dd391b6e1a582c5657ea963fef
after commit: f8b9f8c80c404d012e4698929b7c277106ea066a
copied test files: self_test.py, tests/test_logo_mark.py, tests/test_ui_shell.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at ceeffad7)
exit: 1
timed_out: false

### output (last 40 lines)
        """REGRESSION: V3_06_TRAY_REG -- every STATIC mark is the V (user I41/I42).
    
        Pre-fix `tray.IMAGES["listening"]` and `icons.write_ico` draw the ON bars
        (`mark(..., on=True)`), so the arm probes fail by assertion on the
        PRE-EXISTING `tray.IMAGES` / `icons.write_ico` code path: both arms read
        body (alpha 255), not a cut-out. Colour carries the state; the bars stay
        only in the header animation.
        """
        icons = app_helpers.tray_module("icons")
        tray = app_helpers.tray_module("tray")
    
        listening = tray.IMAGES["listening"]
        paused = tray.IMAGES["paused"]
        error = tray.IMAGES["error"]
        assert listening.size == paused.size == error.size == (64, 64)
        assert listening.mode == "RGBA"
    
        # All three states draw the SAME V: both arms and the dot are cut out of
        # the square, the outer-bar slot (36, 60) and the centre (60, 60) stay
        # body, and the body colour is the state's (green / grey / red).
        for image, colour in ((listening, MARK_ON), (paused, MARK_OFF),
                              (error, MARK_ERROR)):
            for x in (46, 74):                       # BOTH V arms, y=59
>               assert image.getpixel(unit_point(64, x, 59))[3] < 8, (colour, x)
E               AssertionError: ((61, 220, 132, 255), 46)
E               assert 254 < 8

tests\test_logo_mark.py:166: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_logo_mark.py::test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark
1 failed, 1 warning in 0.81s

## After run (builder commit f8b9f8c8)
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
1 passed, 1 warning in 0.55s

## NEW-TESTS-CMD run (worktree at ceeffad7)
command: py -3 -m pytest -q tests/test_logo_mark.py::test_the_mark_reads_the_same_at_24_and_256_px tests/test_ui_shell.py::test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes
exit: 0
timed_out: false

### output (last 40 lines)
..                                                                       [100%]
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
2 passed, 1 warning in 0.95s
