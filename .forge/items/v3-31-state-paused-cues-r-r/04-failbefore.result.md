# Fail-before (04) — 2026-12-12T03:20:26.461Z

Item: v3-31-state-paused-cues-r-r

command: py -3 -m pytest -q tests/test_v36_state_cues.py -k F1_REG
before commit: a964049f8e700bfe484cdbf2250109ff518792e4
after commit: 20681084146dbb6eb347c88426a9bb67d8a86d45
copied test files: tests/test_activity.py, tests/test_app.py, tests/test_ui_shell.py, tests/test_v36_state_cues.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at a964049f)
exit: 1
timed_out: false

### output (last 40 lines)
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-3106/test_v36_state_F1_REG_first_pa0')
model = <vosk.Model object at 0x00000259A53A3C20>
windows = <function windows_on.<locals>.build at 0x00000259A9B0C2C0>

    def test_v36_state_F1_REG_first_paint_counts_the_loaded_commands(
            tmp_path, model, windows):
        """REGRESSION: V36_STATE_REG -- a paused start's first paint shows the truth.
    
        Pre-fix the lazy settings load is armed only when a tab is opened, so the
        first paint draws "Commands (0)" above the two loaded command cards and the
        Microphone card says "Windows default" (measured on the base commit).
        """
        path = settings_file(tmp_path)
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            first_paint(window)
    
>           assert tab_label(window) == "Commands (2)", tab_label(window)
E           AssertionError: Commands (0)
E           assert 'Commands (0)' == 'Commands (2)'
E             
E             - Commands (2)
E             ?           ^
E             + Commands (0)
E             ?           ^

tests\test_v36_state_cues.py:115: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_state_cues.py::test_v36_state_F1_REG_first_paint_counts_the_loaded_commands
1 failed, 8 deselected, 1 warning in 2.55s

## After run (builder commit 20681084)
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
1 passed, 8 deselected, 1 warning in 3.46s

## NEW-TESTS-CMD run (worktree at a964049f)
command: py -3 -m pytest -q tests/test_v36_state_cues.py
exit: 1
timed_out: false

### output (last 40 lines)
model = <vosk.Model object at 0x000002312A98F5C0>
windows = <function windows_on.<locals>.build at 0x000002314791FF60>

    def test_v36_state_f36_paused_subtitle_names_count_and_microphone(
            tmp_path, model, windows):
        """Paused shows "Paused · <n> commands · <mic>", like the listening copy."""
        path = settings_file(tmp_path)
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            first_paint(window)
    
>           assert window.header_subtitle.cget("text") == (
                "Paused \u00b7 2 commands \u00b7 " + MIC_NAME)
E               AssertionError: assert 'Turn on to l...your commands' == 'Paused · 2 c...rX QuadCast S'
E                 
E                 - Paused · 2 commands · HyperX QuadCast S
E                 + Turn on to listen for your commands

tests\test_v36_state_cues.py:321: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_state_cues.py::test_v36_state_F1_REG_first_paint_counts_the_loaded_commands
FAILED tests/test_v36_state_cues.py::test_v36_state_f1_lazy_load_keeps_the_tab_label_and_the_mic_name
FAILED tests/test_v36_state_cues.py::test_v36_state_f2_first_paint_names_the_saved_microphone
FAILED tests/test_v36_state_cues.py::test_v36_state_f3_paused_empty_says_paused_and_offers_start_listening
FAILED tests/test_v36_state_cues.py::test_v36_state_f21_listening_empty_names_up_to_three_enabled_phrases
FAILED tests/test_v36_state_cues.py::test_v36_state_f9_off_meter_has_no_coloured_fill
FAILED tests/test_v36_state_cues.py::test_v36_state_f10_mic_help_says_to_turn_listening_on
FAILED tests/test_v36_state_cues.py::test_v36_state_f35_saved_edit_flashes_the_card_border
FAILED tests/test_v36_state_cues.py::test_v36_state_f36_paused_subtitle_names_count_and_microphone
9 failed, 1 warning in 17.09s
