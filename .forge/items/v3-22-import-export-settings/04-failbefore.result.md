# Fail-before (04) — 2026-12-08T02:46:12.139Z

Item: v3-22-import-export-settings

command: py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG
before commit: a7a49e76cba90458546b9a43017e0b5b40c669b2
after commit: e9dbb4f2ba436cb4ee4f8db82cf744d3480a78ca
copied test files: tests/conftest.py, tests/test_import_export_settings.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at a7a49e76)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_________________ test_V322_REG_import_refuses_and_roundtrip __________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2447/test_V322_REG_import_refuses_a0')
model = <vosk.Model object at 0x00000179D2670EF0>

    def test_V322_REG_import_refuses_and_roundtrip(tmp_path, model):
        """V322_REG: bad imports change nothing; a good export/import keeps v3.3."""
        path = write_full(tmp_path / "settings.json")
        controller = app_helpers.make_controller(path, model)
        try:
>           assert callable(getattr(controller, "import_settings", None))
E           AssertionError: assert False
E            +  where False = callable(None)
E            +    where None = getattr(<controller.AppController object at 0x00000179D377DF70>, 'import_settings', None)

tests\test_import_export_settings.py:152: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_import_export_settings.py::test_V322_REG_import_refuses_and_roundtrip
1 failed, 11 deselected, 1 warning in 1.19s

## After run (builder commit e9dbb4f2)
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
1 passed, 11 deselected, 1 warning in 1.36s

## NEW-TESTS-CMD run (worktree at a7a49e76)
command: py -3 -m pytest -q tests/test_import_export_settings.py
exit: 1
timed_out: false

### output (last 40 lines)
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2448/test_import_while_listening_re0')
model = <vosk.Model object at 0x0000021E0F497B00>

    def test_import_while_listening_restarts_with_the_imported_commands(tmp_path, model):
        path = write_full(tmp_path / "settings.json")
        imported_path = write_full(
            tmp_path / "other.json", commands=[FULL_COMMANDS[0]])
        controller = app_helpers.make_controller(path, model)
        try:
            assert controller.start_listener() is True
            assert len(controller.editor_state()["commands"]) == 2
    
>           ok, message = controller.import_settings(imported_path)
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^
E           AttributeError: 'AppController' object has no attribute 'import_settings'. Did you mean: 'apply_settings'?

tests\test_import_export_settings.py:279: AttributeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_import_export_settings.py::test_settings_export_and_import_round_trip_every_field
FAILED tests/test_import_export_settings.py::test_settings_export_refuses_invalid_settings_without_writing
FAILED tests/test_import_export_settings.py::test_settings_import_refuses_missing_and_invalid_files
FAILED tests/test_import_export_settings.py::test_V322_REG_import_refuses_and_roundtrip
FAILED tests/test_import_export_settings.py::test_controller_export_refuses_a_file_that_loaded_with_errors
FAILED tests/test_import_export_settings.py::test_a_failed_import_leaves_a_running_listener_untouched
FAILED tests/test_import_export_settings.py::test_import_while_paused_stays_paused_and_saves
FAILED tests/test_import_export_settings.py::test_import_while_listening_restarts_with_the_imported_commands
ERROR tests/test_import_export_settings.py::test_ui_export_runs_off_the_tk_thread_and_shows_the_outcome
ERROR tests/test_import_export_settings.py::test_ui_a_cancelled_export_is_a_clean_no_op
ERROR tests/test_import_export_settings.py::test_ui_an_invalid_import_explains_itself_and_changes_nothing
ERROR tests/test_import_export_settings.py::test_ui_a_valid_import_is_applied_and_announced
8 failed, 1 warning, 4 errors in 1.74s
