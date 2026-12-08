# Fail-before (04) — 2026-12-08T20:16:20.039Z

Item: v3-28-v241-fixes

command: py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG
before commit: 3b7a3f96c6fb083ea6b83e9b9262c10280223b29
after commit: a411fb4fd2d6f9f954f88e374af25793afc40fec
copied test files: tests/test_v241_fixes.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 3b7a3f96)
exit: 1
timed_out: false

### output (last 40 lines)
                    and event[1] is tray_module.IMAGES[tray_module.STATE_LISTENING]]
    
        assert visible_at, events
        assert green_at, events
        # The final green push happens AFTER the icon is shown (pre-fix the only
        # green push is the pre-setup one and `visible` comes last).
>       assert green_at[-1] > visible_at[0], events
E       AssertionError: [('icon', <PIL.Image.Image image mode=RGBA size=64x64 at 0x168EFC51D90>), ('title', 'listening'), ('visible', True)]
E       assert 0 > 2

tests\test_v241_fixes.py:155: AssertionError
_____________ test_V328_REG_activity_banners_collapse_when_empty ______________

activity_window = (<window.StatusWindow object at 0x00000168EFC53200>, <controller.AppController object at 0x00000168EFC530B0>)

    def test_V328_REG_activity_banners_collapse_when_empty(activity_window):
        """REGRESSION: V328_REG_activity_banners -- no gap when no banner shows."""
        window, controller = activity_window
    
        window._render_banners(controller.snapshot())
>       assert window.banners_frame.winfo_manager() == ""
E       AssertionError: assert 'grid' == ''
E         
E         + grid

tests\test_v241_fixes.py:183: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v241_fixes.py::test_V328_REG_install_delete_wipes_internal_only
FAILED tests/test_v241_fixes.py::test_V328_REG_tray_setup_shows_then_repaints
FAILED tests/test_v241_fixes.py::test_V328_REG_activity_banners_collapse_when_empty
3 failed, 1 warning in 3.07s

## After run (builder commit a411fb4f)
exit: 0
timed_out: false

### output (last 40 lines)
...                                                                      [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
3 passed, 1 warning in 3.26s
