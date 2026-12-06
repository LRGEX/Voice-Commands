# Fail-before (04) — 2026-12-06T16:58:14.510Z

Item: v3-03-window-polish

command: py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG
before commit: dbc4fd1eeaae4369bb87b36549bd011a0baba136
after commit: e567dfe7868d90b8dc6083be5b7b0d8bcf08656f
copied test files: tests/test_activity.py, tests/test_window.py, tests/test_window_polish.py
not copied (not a test file): -

verdict: REGRESSION-CMD fails at the builder commit e567dfe7 (exit 1: F [100%] ================================== FAILURES =================================== ___________ test_V3_03_THEME_RE)

## Before run (worktree at dbc4fd1e)
exit: 1
timed_out: false

### output (last 40 lines)
windows = <function windows_on.<locals>.build at 0x0000015C0D25CE00>

    def test_V3_03_THEME_REG_recent_rows_add_no_appearance_work(controller,
                                                                windows):
        """REGRESSION: V3_03_THEME_REG -- 20 Recent rows cost 0 observers.
    
        Pre-fix each row is a CTkFrame + 4 CTkLabels, and EVERY CTk widget registers
        its own AppearanceModeTracker callback plus a full `update idletasks`
        (appearance_mode_base_class.py:25-27, ctk_base_class.py:220-223): measured
        100 observers for the 20 rows and 247 ms per switch. The fix draws each row
        from plain Tk widgets and ONE list callback, so this is 0 and a same-run
        median ratio (20 rows / rows destroyed) of <= 1.6 (L55).
        """
        window = windows(controller)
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

tests\test_window_polish.py:266: AssertionError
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
1 failed, 4 deselected, 1 warning in 3.08s

## After run (builder commit e567dfe7)
exit: 1
timed_out: false

### output (last 40 lines)
    
        Pre-fix each row is a CTkFrame + 4 CTkLabels, and EVERY CTk widget registers
        its own AppearanceModeTracker callback plus a full `update idletasks`
        (appearance_mode_base_class.py:25-27, ctk_base_class.py:220-223): measured
        100 observers for the 20 rows and 247 ms per switch. The fix draws each row
        from plain Tk widgets and ONE list callback, so this is 0 and a same-run
        median ratio (20 rows / rows destroyed) of <= 1.6 (L55).
        """
        window = windows(controller)
        add_rows(controller)
        window.drain()
        try:
            assert len(window.recent_rows) == 20
            observers = _row_observers(window)
            assert observers == [], (len(observers),
                                     [str(w) for w in observers[:5]])
            with_rows = statistics.median(_theme_ms(window) for _ in range(3))
            for row in window.recent_rows:
                row["frame"].destroy()
            window.recent_rows = []
            without_rows = statistics.median(_theme_ms(window) for _ in range(3))
            assert without_rows > 0
            ratio = with_rows / without_rows
>           assert ratio <= 1.6, (with_rows, without_rows, ratio)
E           AssertionError: (231.10910000104923, 103.96570000739302, 2.2229360258682913)
E           assert 2.2229360258682913 <= 1.6

tests\test_window_polish.py:275: AssertionError
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_polish.py::test_V3_03_THEME_REG_recent_rows_add_no_appearance_work
1 failed, 4 deselected, 1 warning in 3.23s

## NEW-TESTS-CMD run (worktree at dbc4fd1e)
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
5 failed, 1 warning in 8.25s
