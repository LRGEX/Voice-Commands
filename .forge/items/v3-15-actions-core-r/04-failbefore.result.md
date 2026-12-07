# Fail-before (04) — 2026-12-07T20:05:39.036Z

Item: v3-15-actions-core-r

command: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG
before commit: f903afc378c63b44fdbc4c541cb466c79a08859d
after commit: eb835056ee5b5f675d46c6c1525d8fb586352584
copied test files: self_test.py, tests/conftest.py, tests/test_actions_core.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_mic_picker.py, tests/test_packaging.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at f903afc3)
exit: 1
timed_out: false

### output (last 40 lines)
        exe = tmp_path / "tool.exe"
        exe.write_text("", encoding="utf-8")
        path = write_entries(tmp_path, [
            command_dict("discord clip that", action_type="media",
                         action_value="play_pause"),
            command_dict("play some music", action_type="type",
                         action_value="hello world"),
            command_dict("the weather is nice today", action_type="launch",
                         action_value=str(exe), action_args='--name "two words"'),
        ])
        url_path = tmp_path / "url.json"
        url_path.write_text(json.dumps({"commands": [
            command_dict("discord clip that", action_type="url",
                         action_value="https://example.com/page")]}),
            encoding="utf-8")
    
        config, errors = settings.load(path)
        url_config, url_errors = settings.load(url_path)
    
        # Pre-existing observables FIRST (L62): pre-fix, load() drops every entry
        # (each has no hotkey) and falls back to the default command.
>       assert errors == []
E       AssertionError: assert ['commands[0]... the default'] == []
E         
E         Left contains 4 more items, first extra item: 'commands[0]: hotkey must be text'
E         Use -v to get more diff

tests\test_actions_core.py:135: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_actions_core.py::test_V315_REG_non_hotkey_commands_load_and_dispatch
1 failed, 31 deselected, 1 warning in 1.15s

## After run (builder commit eb835056)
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
1 passed, 31 deselected, 1 warning in 1.48s

## NEW-TESTS-CMD run (worktree at f903afc3)
command: py -3 -m pytest -rf -q tests/test_actions_core.py
exit: 1
timed_out: false

### output (last 40 lines)
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_actions_core.py::test_V315_REG_non_hotkey_commands_load_and_dispatch
FAILED tests/test_actions_core.py::test_a_legacy_hotkey_file_still_fires_through_send_key
FAILED tests/test_actions_core.py::test_unknown_action_type_is_dropped_by_name
FAILED tests/test_actions_core.py::test_an_invalid_media_key_is_dropped[] - A...
FAILED tests/test_actions_core.py::test_an_invalid_media_key_is_dropped[play]
FAILED tests/test_actions_core.py::test_an_invalid_media_key_is_dropped[PLAY_PAUSE]
FAILED tests/test_actions_core.py::test_an_invalid_media_key_is_dropped[5] - ...
FAILED tests/test_actions_core.py::test_an_invalid_media_key_is_dropped[None]
FAILED tests/test_actions_core.py::test_invalid_type_text_is_dropped[-must not be empty]
FAILED tests/test_actions_core.py::test_invalid_type_text_is_dropped[value1-must be at most 500 characters]
FAILED tests/test_actions_core.py::test_invalid_type_text_is_dropped[bad\x00text-must not contain a NUL character]
FAILED tests/test_actions_core.py::test_invalid_type_text_is_dropped[5-must be text]
FAILED tests/test_actions_core.py::test_a_missing_launch_file_loads_but_a_save_rejects_it
FAILED tests/test_actions_core.py::test_unclosed_launch_arguments_are_rejected
FAILED tests/test_actions_core.py::test_invalid_urls_are_rejected[https://-must be an http:// or https:// address with a host]
FAILED tests/test_actions_core.py::test_invalid_urls_are_rejected[file:///c:/x-must be an http:// or https:// address with a host]
FAILED tests/test_actions_core.py::test_invalid_urls_are_rejected[javascript:alert(1)-must be an http:// or https:// address with a host]
FAILED tests/test_actions_core.py::test_invalid_urls_are_rejected[https://exa mple.com-must not contain spaces or control characters]
FAILED tests/test_actions_core.py::test_invalid_urls_are_rejected[-must not be empty]
FAILED tests/test_actions_core.py::test_http_and_https_urls_are_accepted[http://example.com]
FAILED tests/test_actions_core.py::test_http_and_https_urls_are_accepted[HTTPS://example.com/x]
FAILED tests/test_actions_core.py::test_execute_dispatches_each_action_to_its_seam
FAILED tests/test_actions_core.py::test_execute_rejects_bad_input_before_any_seam
FAILED tests/test_actions_core.py::test_the_input_struct_is_40_bytes_on_64_bit
FAILED tests/test_actions_core.py::test_media_action_uses_the_exact_vk_and_an_extended_keyup
FAILED tests/test_actions_core.py::test_type_action_sends_utf16_code_units - ...
FAILED tests/test_actions_core.py::test_launch_starts_the_argv_without_a_shell
FAILED tests/test_actions_core.py::test_the_no_real_action_guard_refuses_an_uninjected_call
FAILED tests/test_actions_core.py::test_a_failing_action_warns_and_the_listener_keeps_firing
FAILED tests/test_actions_core.py::test_snapshot_and_history_carry_the_action
FAILED tests/test_actions_core.py::test_test_command_runs_off_thread_without_a_trigger
FAILED tests/test_actions_core.py::test_test_command_reports_a_failure - Type...
32 failed, 1 warning in 2.26s
