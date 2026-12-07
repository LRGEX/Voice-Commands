# Fail-before (05) — 2026-12-07T04:00:58.090Z

Item: v3-10-app-filter-core

command: py -3 -m pytest tests/test_listener.py -q -k ITEM10_REG
before commit: ea2ac7a08e648008b08b2305d1b58681ffbd4990
after commit: 252f2eb3595897bd162c7fe70145c7deba4bb41e
copied test files: self_test.py, tests/test_app_filter.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_listener.py, tests/test_mic_picker.py, tests/test_packaging.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at ea2ac7a0)
exit: 1
timed_out: false

### output (last 40 lines)

model = <vosk.Model object at 0x000001703E070FB0>
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2152/test_ITEM10_REG_wrong_app_bloc0')

    def test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown(model, tmp_path):
        """REGRESSION: ITEM10_REG - outside command.apps: no key, no cooldown spent.
    
        The command is built by the REAL settings.load from a settings.json that
        carries "apps": ["Wow.exe"] (the pre-fix loader drops that unknown key), so
        a pre-fix run fails on the asdict assert below -- an assertion, never a
        TypeError from the new foreground_app= seam.
        """
        path = tmp_path / "settings.json"
        path.write_text(json.dumps({"commands": [
            {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
             "cooldown_sec": 3, "apps": ["Wow.exe"]}]}), encoding="utf-8")
        config, errors = settings.load(path)
    
        assert errors == []
        command = config.commands[0]
>       assert dataclasses.asdict(command).get("apps") == ("Wow.exe",)
E       AssertionError: assert None == ('Wow.exe',)
E        +  where None = <built-in method get of dict object at 0x000001703EDF1480>('apps')
E        +    where <built-in method get of dict object at 0x000001703EDF1480> = {'phrase': 'discord clip that', 'hotkey': 'alt+c', 'min_confidence': 0.9, 'cooldown_sec': 3}.get
E        +      where {'phrase': 'discord clip that', 'hotkey': 'alt+c', 'min_confidence': 0.9, 'cooldown_sec': 3} = <function asdict at 0x000001703AE513A0>(Command(phrase='discord clip that', hotkey='alt+c', min_confidence=0.9, cooldown_sec=3))
E        +        where <function asdict at 0x000001703AE513A0> = dataclasses.asdict

tests\test_listener.py:139: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_listener.py::test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown
1 failed, 6 deselected, 1 warning in 1.26s

## After run (builder commit 252f2eb3)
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
1 passed, 6 deselected, 1 warning in 1.00s

## NEW-TESTS-CMD run (worktree at ea2ac7a0)
command: py -3 -m pytest tests/test_app_filter.py -q
exit: 1
timed_out: false

### output (last 40 lines)
FAILED tests/test_app_filter.py::test_foreground_exe_live_is_a_basename_or_none
FAILED tests/test_app_filter.py::test_the_real_process_query_names_this_process
FAILED tests/test_app_filter.py::test_no_foreground_window_is_none_and_opens_no_process
FAILED tests/test_app_filter.py::test_a_window_without_a_process_is_none_and_opens_no_process
FAILED tests/test_app_filter.py::test_a_process_that_will_not_open_is_none_and_closes_nothing
FAILED tests/test_app_filter.py::test_the_open_handle_is_always_closed[<lambda>-Wow.exe]
FAILED tests/test_app_filter.py::test_the_open_handle_is_always_closed[<lambda>-None]
FAILED tests/test_app_filter.py::test_the_open_handle_is_always_closed[_query_raises-None]
FAILED tests/test_app_filter.py::test_a_broken_probe_never_raises - Failed: f...
FAILED tests/test_app_filter.py::test_every_win32_signature_is_configured - F...
FAILED tests/test_app_filter.py::test_running_app_names_live_is_sorted_deduplicated_text
FAILED tests/test_app_filter.py::test_running_app_names_skips_hidden_empty_and_own_windows
FAILED tests/test_app_filter.py::test_running_app_names_never_raises - Failed...
FAILED tests/test_app_filter.py::test_an_old_file_without_apps_loads_cleanly
FAILED tests/test_app_filter.py::test_an_explicit_empty_apps_list_is_the_same_as_absent
FAILED tests/test_app_filter.py::test_apps_round_trip_through_save_and_load
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[Wow.exe-must be a list of executable names]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[7-must be a list of executable names]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[True-must be a list of executable names]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[None-must be a list of executable names]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps4-must be a list of executable names]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps5-entry 0 must be text]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps6-entry 0 must not be empty]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps7-entry 0 must not be empty]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps8-' Wow.exe' must not start or end with a space]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps9-'Wow.exe ' must not start or end with a space]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps10-'C:\\\\Wow.exe' must be a plain executable name, not a path]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps11-'a/b.exe' must be a plain executable name, not a path]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps12-'Wow:exe' must be a plain executable name, not a path]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps13-reason13]
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps14-duplicate app 'wow.exe']
FAILED tests/test_app_filter.py::test_a_bad_apps_list_drops_the_command[apps15-duplicate app 'DISCORD.EXE']
FAILED tests/test_app_filter.py::test_validate_apps_takes_the_list_and_the_tuple
FAILED tests/test_app_filter.py::test_validate_command_checks_apps_for_the_editor
FAILED tests/test_app_filter.py::test_foreground_none_blocks_the_command_and_keeps_the_cooldown
FAILED tests/test_app_filter.py::test_a_command_without_apps_never_probes_the_foreground
FAILED tests/test_app_filter.py::test_snapshot_commands_carry_the_apps_filter
FAILED tests/test_app_filter.py::test_a_wrong_app_event_stays_silent_in_recent_and_plays_no_click
FAILED tests/test_app_filter.py::test_changing_only_apps_restarts_the_listener
39 failed, 1 warning in 7.69s
