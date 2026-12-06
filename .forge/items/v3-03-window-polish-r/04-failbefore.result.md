# Fail-before (04) — 2026-12-06T17:54:03.891Z

Item: v3-03-window-polish-r

command: py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG
before commit: 337548a027ed5c1463bb56d028cb455df9e9699f
after commit: 2e74ef977e7f9367ef60981c4166ecacb8fce6cc
copied test files: tests/test_activity.py, tests/test_window.py, tests/test_window_polish.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 337548a0)
exit: 1
timed_out: false

### output (last 40 lines)
                                                                windows):
        """REGRESSION: V3_03_THEME_REG -- 20 Recent rows cost 0 observers.
    
        Pre-fix each row is a CTkFrame + 4 CTkLabels, and EVERY CTk widget registers
        its own AppearanceModeTracker callback plus a full `update idletasks`
        (appearance_mode_base_class.py:25-27, ctk_base_class.py:220-223): measured
        100 observers for the 20 rows and 247 ms per switch. The fix draws each row
        from plain Tk widgets and ONE list callback, so this is 0 and the 20 rows
        add fewer than 120 Tk windows (13 per row / 264 before, 5 per row after).
        The theme-switch ratio is kept as a reported number only (L55: the pre-fix
        1.895 sits inside the measured load spread).
        """
        window = windows(controller)
        empty_windows = _tk_windows(window.recent_frame)
        add_rows(controller)
        window.drain()
        try:
            assert len(window.recent_rows) == 20
            observers = _row_observers(window)
>           assert observers == [], (len(observers),
                                     [str(w) for w in observers[:5]])
E                                    AssertionError: (100, ['.!ctkframe2.!ctkframe.!ctkframe.!canvas.!scrollframe.!ctkframe4.!ctkframe.!ctkframe', '.!ctkframe2.!ctkframe.!...tkframe.!ctklabel3', '.!ctkframe2.!ctkframe.!ctkframe.!canvas.!scrollframe.!ctkframe4.!ctkframe.!ctkframe.!ctklabel4'])
E                                    assert [<customtkint...kframe2>, ...] == []
E                                      
E                                      Left contains 100 more items, first extra item: <customtkinter.windows.widgets.ctk_frame.CTkFrame object .!ctkframe2.!ctkframe.!ctkframe.!canvas.!scrollframe.!ctkframe4.!ctkframe.!ctkframe>
E                                      Use -v to get more diff

tests\test_window_polish.py:273: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_polish.py::test_V3_03_THEME_REG_recent_rows_add_no_appearance_work
1 failed, 4 deselected, 1 warning in 2.85s

## After run (builder commit 2e74ef97)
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
1 passed, 4 deselected, 1 warning in 3.18s

## NEW-TESTS-CMD run (worktree at 337548a0)
command: py -3 -m pytest -q tests/test_window_polish.py
exit: 1
timed_out: false

### output (last 40 lines)
    return super().cget(attribute_name)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <customtkinter.windows.widgets.ctk_frame.CTkFrame object .!ctkframe18.!ctkframe.!ctkframe.!canvas.!scrollframe.!ctkframe4.!ctkframe.!ctkframe>
attribute_name = 'bg'

    def cget(self, attribute_name: str):
        """ basic cget with bg_color, width, height support, calls cget of tkinter.Frame """
    
        if attribute_name == "bg_color":
            return self._bg_color
        elif attribute_name == "width":
            return self._desired_width
        elif attribute_name == "height":
            return self._desired_height
    
        elif attribute_name in self._valid_tk_frame_attributes:
            return super().cget(attribute_name)  # cget of tkinter.Frame
        else:
>           raise ValueError(f"'{attribute_name}' is not a supported argument. Look at the documentation for supported arguments.")
E           ValueError: 'bg' is not a supported argument. Look at the documentation for supported arguments.

..\..\..\..\Roaming\Python\Python312\site-packages\customtkinter\windows\widgets\core_widget_classes\ctk_base_class.py:151: ValueError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_polish.py::test_V3_03_SWITCH_REG_the_knob_stays_inside_the_track
FAILED tests/test_window_polish.py::test_V3_03_SCROLL_REG_recent_rows_do_not_trail_the_scroll
FAILED tests/test_window_polish.py::test_V3_03_THEME_REG_recent_rows_add_no_appearance_work
FAILED tests/test_window_polish.py::test_recent_rows_match_a_ctk_reference_row_at_the_current_scaling
FAILED tests/test_window_polish.py::test_every_recent_row_recolours_with_the_appearance_mode
5 failed, 1 warning in 7.71s
