# Fail-before (04) — 2026-12-08T00:51:03.078Z

Item: v3-19-command-enable-aliases-core

command: py -3 -m pytest -q tests/test_command_aliases.py -k ITEM19_REG
before commit: 1834dd5b4dbc5a39f955718c3dd26a0ea91d480c
after commit: bacc84df8a9056c76c76d1926fbf495319b9b6ab
copied test files: tests/test_command_aliases.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_mic_picker.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1834dd5b)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_____ test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires ______

model = <vosk.Model object at 0x0000019E0B1EAD80>
tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2389/test_v3_19_ITEM19_REG_disabled0')

    def test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires(model,
                                                                          tmp_path):
        """REGRESSION: ITEM19_REG - a disabled command never fires; an enabled alias does."""
        path = write_settings(tmp_path / "settings.json", [
            command_dict("discord clip that", "alt+c", enabled=False),
            command_dict("the weather is nice today", "ctrl+f1",
                         aliases=["play some music"]),
        ])
    
        # The disabled command's own speech does nothing at all...
        sender, events = run_from_settings(path, ("phrase.wav",), model)
>       assert sender.calls == []
E       AssertionError: assert ['alt+c'] == []
E         
E         Left contains one more item: 'alt+c'
E         Use -v to get more diff

tests\test_command_aliases.py:95: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_command_aliases.py::test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires
1 failed, 13 deselected, 1 warning in 1.53s

## After run (builder commit bacc84df)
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
1 passed, 13 deselected, 1 warning in 1.15s

## NEW-TESTS-CMD run (worktree at 1834dd5b)
command: py -3 -m pytest -q tests/test_command_aliases.py
exit: 1
timed_out: false

### output (last 40 lines)

    def test_set_command_enabled_persists_and_restarts(tmp_path, model):
        path = write_settings(tmp_path / "settings.json", [
            command_dict("discord clip that", "alt+c"),
        ])
        controller = app_helpers.make_controller(path, model)
        try:
            assert controller.start_listener() is True
            assert app_helpers.wait_until(lambda: controller.state == "listening")
    
>           ok, message = controller.set_command_enabled(0, False)
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E           AttributeError: 'AppController' object has no attribute 'set_command_enabled'

tests\test_command_aliases.py:330: AttributeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_command_aliases.py::test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires
FAILED tests/test_command_aliases.py::test_alias_shares_the_primary_phrase_cooldown
FAILED tests/test_command_aliases.py::test_every_command_disabled_emits_the_new_error_and_stops
FAILED tests/test_command_aliases.py::test_unknown_alias_warns_and_drops_while_the_primary_fires
FAILED tests/test_command_aliases.py::test_unknown_primary_keeps_the_command_alive_through_a_known_alias
FAILED tests/test_command_aliases.py::test_non_bool_enabled_is_rejected - Ind...
FAILED tests/test_command_aliases.py::test_invalid_alias_syntax_is_rejected
FAILED tests/test_command_aliases.py::test_alias_must_not_duplicate_its_own_phrase_or_another_alias
FAILED tests/test_command_aliases.py::test_alias_must_not_collide_with_another_command
FAILED tests/test_command_aliases.py::test_legacy_json_without_the_new_keys_loads_enabled_and_alias_free
FAILED tests/test_command_aliases.py::test_save_writes_both_keys_and_round_trips
FAILED tests/test_command_aliases.py::test_validate_command_covers_enabled_and_aliases
FAILED tests/test_command_aliases.py::test_command_rows_carry_enabled_and_aliases
FAILED tests/test_command_aliases.py::test_set_command_enabled_persists_and_restarts
14 failed, 1 warning in 2.09s
