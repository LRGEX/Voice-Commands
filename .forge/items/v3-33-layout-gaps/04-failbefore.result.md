# Fail-before (04) — 2026-12-12T05:47:31.500Z

Item: v3-33-layout-gaps

command: py -3 -m pytest -q tests/test_v36_layout.py -k V336_REG
before commit: 3a13a9d049c1c51565d38341504dad770176b4cb
after commit: 59d883d0532a8d42eed10bbc3c18661f40aab51b
copied test files: tests/test_autostart.py, tests/test_self_update_ui.py, tests/test_settings_tab.py, tests/test_v36_contrast.py, tests/test_v36_layout.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 3a13a9d0)
exit: 1
timed_out: false

### output (last 40 lines)
        (35 px each), the Commands header reads "Commands" + a separate "1", the
        version appears three times, every setting row has its own control columns
        (the Sound switch 73 px left of the others), the pause field's inner frame
        sits at pady 0 (the border notch), "Type it instead" is MUTED, Clear is
        gridded on an empty history, the About path ends in an ellipsis, the
        Commands scrollbar is gridded with a full-height thumb, and the editor's
        empty message rows and left-aligned button row are unchanged.
        """
        window_module = app_helpers.tray_module("window")
        path = settings_file(tmp_path)
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            open_settings(window)
            window.drain()
            window.root.update_idletasks()
    
            # F11 -- an empty notice takes no row at all
            for name in EMPTY_NOTICES:
                label = getattr(window, name)
                assert label.cget("text") == "", name
>               assert label.winfo_manager() == "", f"{name} still reserves its row"
E               AssertionError: mic_notice_label still reserves its row
E               assert 'grid' == ''
E                 
E                 + grid

tests\test_v36_layout.py:122: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_layout.py::test_V336_REG_layout_gaps_are_closed - Asser...
1 failed, 4 deselected, 1 warning in 3.35s

## After run (builder commit 59d883d0)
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
1 passed, 4 deselected, 1 warning in 4.09s

## NEW-TESTS-CMD run (worktree at 3a13a9d0)
command: py -3 -m pytest -q tests/test_v36_layout.py
exit: 1
timed_out: false

### output (last 40 lines)
E             + grid

tests\test_v36_layout.py:297: AssertionError
_______________ test_V336_the_path_ellipsis_keeps_the_file_name _______________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-3145/test_V336_the_path_ellipsis_ke0')
model = <vosk.Model object at 0x000002C897A63B00>
windows = <function windows_on.<locals>.build at 0x000002C8B815E5C0>

    def test_V336_the_path_ellipsis_keeps_the_file_name(tmp_path, model, windows):
        """A middle ellipsis: the name stays readable inside the same 240 px."""
        window_module = app_helpers.tray_module("window")
        path = settings_file(tmp_path)
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            open_settings(window)
            window.drain()
            font = window.about_path_label.cget("font")
            middle = getattr(window, "_ellipsize_middle_px", None)
>           assert middle is not None, "the middle ellipsis is not built yet"
E           AssertionError: the middle ellipsis is not built yet
E           assert None is not None

tests\test_v36_layout.py:329: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_layout.py::test_V336_REG_layout_gaps_are_closed - Asser...
FAILED tests/test_v36_layout.py::test_V336_the_notice_helper_hides_an_empty_line
FAILED tests/test_v36_layout.py::test_V336_scrollbar_shows_only_while_the_content_overflows
FAILED tests/test_v36_layout.py::test_V336_the_path_ellipsis_keeps_the_file_name
4 failed, 1 passed, 1 warning in 7.60s
