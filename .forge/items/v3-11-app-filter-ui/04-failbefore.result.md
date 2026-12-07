# Fail-before (04) — 2026-12-07T12:02:40.883Z

Item: v3-11-app-filter-ui

command: py -3 -m pytest -q tests/test_app_filter_ui.py -k APPFILTER_UI_REG
before commit: a0f1ffafde82eb77a488fb4b4484860c6b14726a
after commit: 4098f16f8c8caf9d768a60f8f4923ef86401dfb8
copied test files: tests/test_app_filter_ui.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at a0f1ffaf)
exit: 1
timed_out: false

### output (last 40 lines)

    def test_edit_and_save_keeps_apps_APPFILTER_UI_REG(tmp_path, model, windows):
        """REGRESSION: APPFILTER_UI_REG - Edit+Save keeps the command's apps filter.
    
        Pre-fix `_form_command()` builds settings.Command without `apps`, so one
        Edit+Save silently rewrites the stored filter back to [].
        """
        path = app_helpers.write_settings(tmp_path / "settings.json", [
            {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
             "cooldown_sec": 3, "apps": ["Wow.exe"]}])
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            editor_helpers.open_commands(window)
            editor_helpers.require_cards(window)
            window.edit_command_clicked(0)
            assert window.form_open, "Edit opened no form"
            assert editor_helpers.save_form(window, controller) == ""
            on_disk = written(path)["commands"][0]
            # the fail-before: pre-fix Save wrote apps: [] here
>           assert on_disk["apps"] == ["Wow.exe"], on_disk
E           AssertionError: {'phrase': 'discord clip that', 'hotkey': 'alt+c', 'min_confidence': 0.9, 'cooldown_sec': 3.0, ...}
E           assert [] == ['Wow.exe']
E             
E             Right contains one more item: 'Wow.exe'
E             Use -v to get more diff

tests\test_app_filter_ui.py:122: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_app_filter_ui.py::test_edit_and_save_keeps_apps_APPFILTER_UI_REG
1 failed, 7 deselected, 1 warning in 3.44s

## After run (builder commit 4098f16f)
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
1 passed, 7 deselected, 1 warning in 2.75s

## NEW-TESTS-CMD run (worktree at a0f1ffaf)
command: py -3 -m pytest -q -rf tests/test_app_filter_ui.py
exit: 1
timed_out: false

### output (last 40 lines)
             "min_confidence": 0.9, "cooldown_sec": 3, "apps": ["Wow.exe"]}])
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            editor_helpers.open_commands(window)
            editor_helpers.require_cards(window)
            row = window.editor_rows[0]
            assert row["warn"] is not None, "the skip line is missing"
            badge = row.get("apps")
>           assert badge is not None, "the card shows no app-filter label"
E           AssertionError: the card shows no app-filter label
E           assert None is not None

tests\test_app_filter_ui.py:190: AssertionError
________ test_apps_live_validation_blocks_bad_input_and_saves_the_good ________
the app-filter form is not built yet
____________ test_the_running_app_picker_appends_and_deduplicates _____________
the running-app picker seam is not built yet
_______ test_an_empty_running_app_list_shows_a_notice_and_never_raises ________
the running-app picker seam is not built yet
__________ test_the_apps_field_disables_while_the_recorder_is_armed ___________
the app-filter form is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_app_filter_ui.py::test_edit_and_save_keeps_apps_APPFILTER_UI_REG
FAILED tests/test_app_filter_ui.py::test_the_command_card_shows_the_app_filter_label
FAILED tests/test_app_filter_ui.py::test_the_app_filter_label_and_the_skip_line_share_the_card
FAILED tests/test_app_filter_ui.py::test_apps_live_validation_blocks_bad_input_and_saves_the_good
FAILED tests/test_app_filter_ui.py::test_the_running_app_picker_appends_and_deduplicates
FAILED tests/test_app_filter_ui.py::test_an_empty_running_app_list_shows_a_notice_and_never_raises
FAILED tests/test_app_filter_ui.py::test_the_apps_field_disables_while_the_recorder_is_armed
7 failed, 1 passed, 1 warning in 7.98s
