# Fail-before (04) — 2026-12-12T23:14:34.004Z

Item: v3-38-no-default-commands

command: py -3 -m pytest -q tests/test_v38_no_default_commands.py -k V38_REG
before commit: 883961f13143fece2882ce66c27908ede76615f9
after commit: 21b00c33fc405c4e28f902099f88b7d9a1ef8709
copied test files: tests/test_activity.py, tests/test_app.py, tests/test_autostart.py, tests/test_command_aliases.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_controller.py, tests/test_import_export_settings.py, tests/test_mic_auto_reconnect.py, tests/test_multi_command.py, tests/test_settings.py, tests/test_tray.py, tests/test_v36_undo_duplicate.py, tests/test_v38_no_default_commands.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 883961f1)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
________________ test_V38_REG_missing_file_loads_zero_commands ________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-3424/test_V38_REG_missing_file_load0')

    def test_V38_REG_missing_file_loads_zero_commands(tmp_path):
        """REGRESSION: V38_REG - a fresh install has NO default command.
    
        Pre-fix the file is created with the shipped "discord clip that" command.
        """
        path = tmp_path / "VoiceCommands" / "settings.json"
        assert not path.exists()
    
        config, errors = settings.load(path)
    
        assert errors == []
>       assert config.commands == []
E       AssertionError: assert [Command(phra...elay_sec=2.0)] == []
E         
E         Left contains one more item: Command(phrase='discord clip that', hotkey='alt+c', min_confidence=0.9, cooldown_sec=3, apps=(), action_type='hotkey', action_value='', action_args='', enabled=True, aliases=(), refire_on_silence=False, silence_delay_sec=2.0)
E         Use -v to get more diff

tests\test_v38_no_default_commands.py:147: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v38_no_default_commands.py::test_V38_REG_missing_file_loads_zero_commands
1 failed, 12 deselected, 1 warning in 0.61s

## After run (builder commit 21b00c33)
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
1 passed, 12 deselected, 1 warning in 0.48s

## NEW-TESTS-CMD run (worktree at 883961f1)
command: py -3 -m pytest -q tests/test_v38_no_default_commands.py
exit: 1
timed_out: false

### output (last 40 lines)
        """The README intro says the app starts empty and the phrase is an EXAMPLE."""
        readme = (REPO / "README.md").read_text(encoding="utf-8")
    
>       assert "The default command is" not in readme
E       assert 'The default command is' not in '# Voice Com...ase steps.\n'
E         
E         'The default command is' is contained here:
E           r a URL.
E           
E           The default command is **"discord clip that"** and it presses **Alt+C**, Discord's clip shortcut.
E         ? ++++++++++++++++++++++
E           Say it during a game and the clip is saved without leaving the game....
E         
E         ...Full output truncated, use '-vv' to show

tests\test_v38_no_default_commands.py:477: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v38_no_default_commands.py::test_V38_REG_missing_file_loads_zero_commands
FAILED tests/test_v38_no_default_commands.py::test_V38_empty_list_is_valid_for_save_export_import
FAILED tests/test_v38_no_default_commands.py::test_V38_all_broken_entries_report_errors_without_default
FAILED tests/test_v38_no_default_commands.py::test_V38_controller_starts_no_listener_and_loads_no_model
FAILED tests/test_v38_no_default_commands.py::test_V38_toggle_at_zero_commands_is_a_safe_noop
FAILED tests/test_v38_no_default_commands.py::test_V38_first_command_autostarts_unless_the_user_paused
FAILED tests/test_v38_no_default_commands.py::test_V38_window_opens_on_commands_tab_with_empty_state
FAILED tests/test_v38_no_default_commands.py::test_V38_activity_offers_add_your_first_command
FAILED tests/test_v38_no_default_commands.py::test_V38_settings_saves_work_with_zero_commands
FAILED tests/test_v38_no_default_commands.py::test_V38_last_command_can_be_deleted_and_undo_restarts
FAILED tests/test_v38_no_default_commands.py::test_V38_tray_stays_grey_with_the_listening_item_disabled
FAILED tests/test_v38_no_default_commands.py::test_V38_self_test_reports_ok_without_commands
FAILED tests/test_v38_no_default_commands.py::test_V38_readme_documents_no_shipped_default_command
13 failed, 1 warning in 5.80s
