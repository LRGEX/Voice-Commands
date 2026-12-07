# Fail-before (04) — 2026-12-07T20:57:29.797Z

Item: v3-16-actions-ui

command: py -3 -m pytest -q -rf tests/test_actions_ui.py -k V3_16_ACTION_REG
before commit: c59fad2fd14c598680bc4f78ac7791183167da18
after commit: de24acd7c8f3829476a58bc2a4f172e55bbc1698
copied test files: tests/conftest.py, tests/test_actions_ui.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at c59fad2f)
exit: 1
timed_out: false

### output (last 40 lines)
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2262/test_V3_16_ACTION_REG_editing_0')
model = <vosk.Model object at 0x00000155B38C3DD0>
windows = <function windows_on.<locals>.build at 0x00000155B5160CC0>

    def test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action(
            tmp_path, model, windows):
        """REGRESSION: V3_16_ACTION_REG - Edit+Save keeps action_type/action_value.
    
        Pre-fix `_form_command()` builds settings.Command without the three action
        fields, so it is a hotkey command with an empty value and Save stays
        disabled by the empty-hotkey rule (measured by the investigator).
        """
        path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
        controller = make_actions_controller(path, model)
        window = windows(controller)
        try:
            editor_helpers.open_commands(window)
            editor_helpers.require_cards(window)
            window.edit_command_clicked(0)
            assert window.form_open, "Edit opened no form"
            command = window._form_command()
>           assert command.action_type == "media"
E           AssertionError: assert 'hotkey' == 'media'
E             
E             - media
E             + hotkey

tests\test_actions_ui.py:117: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_actions_ui.py::test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action
1 failed, 7 deselected, 1 warning in 2.98s

## After run (builder commit de24acd7)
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
1 passed, 7 deselected, 1 warning in 3.37s

## NEW-TESTS-CMD run (worktree at c59fad2f)
command: py -3 -m pytest -q -rf tests/test_actions_ui.py
exit: 1
timed_out: false

### output (last 40 lines)
            tmp_path, model, windows):
        """Last Trigger and Recent show the action label, never empty keycaps."""
        path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
        controller = make_actions_controller(path, model)
        window = windows(controller)
        try:
            moment = 1_700_000_000.0
            entry = {"phrase": PHRASE, "hotkey": "", "confidence": 1.0,
                     "time": moment, "outcome": "fired", "action_type": "media",
                     "action_label": "Play / Pause"}
            with controller._run_lock:
                controller.last_trigger = dict(entry)
                controller.history.append(entry)
            window.drain()
    
            assert window.last_detail.grid_info() != {}
>           assert window.keys_frame is not None
E           assert None is not None
E            +  where None = <window.StatusWindow object at 0x00000269614CB560>.keys_frame

tests\test_actions_ui.py:371: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_actions_ui.py::test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action
FAILED tests/test_actions_ui.py::test_the_selector_swaps_the_input_panel_and_disarms_the_recorder
FAILED tests/test_actions_ui.py::test_saving_each_non_hotkey_type_persists_to_settings_json
FAILED tests/test_actions_ui.py::test_invalid_actions_explain_themselves_and_disable_save
FAILED tests/test_actions_ui.py::test_browse_uses_the_injected_seam_and_never_opens_a_dialog
FAILED tests/test_actions_ui.py::test_a_non_hotkey_card_shows_its_action_label_and_a_test_button
FAILED tests/test_actions_ui.py::test_a_failed_test_names_itself_and_clears_on_the_next_test
FAILED tests/test_actions_ui.py::test_the_activity_tab_renders_a_non_hotkey_action_label
8 failed, 1 warning in 8.88s
