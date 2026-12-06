# Fail-before (04) — 2026-12-06T20:04:47.311Z

Item: v3-04-switch-knob

command: py -3 -m pytest -q tests/test_window_switch_ring.py -k V3_04_SWITCH_RING_REG
before commit: adace746a9e5403f8e60b4fa0d0a300f9920f1c9
after commit: b88a4829d9612ac9f58ae62082ed9ddbb42b6187
copied test files: tests/test_window_switch_ring.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at adace746)
exit: 1
timed_out: false

### output (last 40 lines)
            switches = all_switches(window)
            for mode in ("light", "dark"):
                window.apply_theme(mode)
                window.root.update_idletasks()
                for checked in (False, True):
                    for switch in switches:
                        switch.select() if checked else switch.deselect()
                        window.root.update_idletasks()
>                       assert_ring(switch, mode, checked)

tests\test_window_switch_ring.py:229: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

switch = <customtkinter.windows.widgets.ctk_switch.CTkSwitch object .!ctkframe.!ctkswitch>
mode = 'light', checked = False

    def assert_ring(switch, mode, checked):
        """The real canvas: inset knob, ring of track colour, no card-coloured edge."""
        canvas = switch._canvas
        centre_x, centre_y, radius = knob_geometry(canvas)
        width, height = track_size(canvas)
        gap = ring_gap(canvas)
>       assert gap >= 2, (mode, checked, gap, centre_x, centre_y, radius,
                          width, height)
E       AssertionError: ('light', False, 0.0, 15.0, 15.0, 15.0, ...)
E       assert 0.0 >= 2

tests\test_window_switch_ring.py:168: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_switch_ring.py::test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour
1 failed, 4 deselected, 1 warning in 1.86s

## After run (builder commit b88a4829)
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
1 passed, 4 deselected, 1 warning in 1.75s

## NEW-TESTS-CMD run (worktree at adace746)
command: py -3 -m pytest -q tests/test_window_switch_ring.py
exit: 1
timed_out: false

### output (last 40 lines)
                    _x, _y, radius = knob_geometry(switch._canvas)
                    assert float(radius).is_integer(), (radius,)
                    assert int(radius) > 0, (radius,)
>                   assert_ring(switch, "light" if ctk.get_appearance_mode()
                                == "Light" else "dark", checked)

tests\test_window_switch_ring.py:326: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

switch = <customtkinter.windows.widgets.ctk_switch.CTkSwitch object .!ctkframe17.!ctkswitch>
mode = 'dark', checked = False

    def assert_ring(switch, mode, checked):
        """The real canvas: inset knob, ring of track colour, no card-coloured edge."""
        canvas = switch._canvas
        centre_x, centre_y, radius = knob_geometry(canvas)
        width, height = track_size(canvas)
        gap = ring_gap(canvas)
>       assert gap >= 2, (mode, checked, gap, centre_x, centre_y, radius,
                          width, height)
E       AssertionError: ('dark', False, 0.0, 15.0, 15.0, 15.0, ...)
E       assert 0.0 >= 2

tests\test_window_switch_ring.py:168: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_switch_ring.py::test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour
FAILED tests/test_window_switch_ring.py::test_the_ring_follows_select_deselect_and_a_theme_switch
FAILED tests/test_window_switch_ring.py::test_the_ring_survives_a_refused_sound_toggle_that_reverts
FAILED tests/test_window_switch_ring.py::test_hover_keeps_the_ring_and_the_knob_colour
FAILED tests/test_window_switch_ring.py::test_the_ring_at_widget_scaling_125
5 failed, 1 warning in 5.27s
