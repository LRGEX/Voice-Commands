# Fail-before (04) — 2026-12-07T16:16:29.598Z

Item: v3-13-pause-hotkey-ui

command: py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py -k ITEM13_REG
before commit: c4253b63851a3e7eda2d34b1db294cbe88c2e691
after commit: 76d653eef40ba59579a951004f6ad69178c460c5
copied test files: tests/test_pause_hotkey_ui.py, tests/test_settings_tab.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at c4253b63)
exit: 1
timed_out: false

### output (last 40 lines)
_______ test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG _______

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2203/test_a_window_apply_preserves_0')
model = <vosk.Model object at 0x0000029043C74890>
windows = <function windows_on.<locals>.build at 0x00000290452E23E0>

    def test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG(
            tmp_path, model, windows):
        """Toggling Sound on trigger must not erase pause_hotkey (then "")."""
        path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
        controller, made, starts = build_controller(path, model)
        window = windows(controller)
        try:
            window.drain()
            open_settings_tab(window)
            window.drain()
            assert [item.hotkey for item in made] == ["ctrl+alt+p"]
            assert made[0].registered is True
    
            window.sound_switch.toggle()             # what a real click runs
            editor_helpers.wait_for_apply(window, controller)
    
>           assert written(path)["pause_hotkey"] == "ctrl+alt+p"
E           AssertionError: assert '' == 'ctrl+alt+p'
E             
E             - ctrl+alt+p

tests\test_pause_hotkey_ui.py:138: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey_ui.py::test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG
1 failed, 5 deselected, 1 warning in 3.84s

## After run (builder commit 76d653ee)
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
1 passed, 5 deselected, 1 warning in 3.22s

## NEW-TESTS-CMD run (worktree at c4253b63)
command: py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py
exit: 1
timed_out: false

### output (last 40 lines)
            window.drain()
            assert [item.hotkey for item in made] == ["ctrl+alt+p"]
            assert made[0].registered is True
    
            window.sound_switch.toggle()             # what a real click runs
            editor_helpers.wait_for_apply(window, controller)
    
>           assert written(path)["pause_hotkey"] == "ctrl+alt+p"
E           AssertionError: assert '' == 'ctrl+alt+p'
E             
E             - ctrl+alt+p

tests\test_pause_hotkey_ui.py:138: AssertionError
_____________ test_the_row_shows_the_saved_hotkey_and_its_wording _____________
the pause hotkey row is not built yet
___ test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener ____
the pause hotkey row is not built yet
_____________________ test_clear_persists_and_unregisters _____________________
the pause hotkey row is not built yet
_________ test_invalid_input_shows_the_parser_error_and_saves_nothing _________
the pause hotkey row is not built yet
_____________ test_a_refused_registration_is_surfaced_on_the_row ______________
the pause hotkey row is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey_ui.py::test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG
FAILED tests/test_pause_hotkey_ui.py::test_the_row_shows_the_saved_hotkey_and_its_wording
FAILED tests/test_pause_hotkey_ui.py::test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener
FAILED tests/test_pause_hotkey_ui.py::test_clear_persists_and_unregisters - F...
FAILED tests/test_pause_hotkey_ui.py::test_invalid_input_shows_the_parser_error_and_saves_nothing
FAILED tests/test_pause_hotkey_ui.py::test_a_refused_registration_is_surfaced_on_the_row
6 failed, 1 warning in 9.84s
