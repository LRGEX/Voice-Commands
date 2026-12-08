# Fail-before (04) — 2026-12-08T02:08:03.411Z

Item: v3-21-commands-v33-ui

command: py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG
before commit: 1ea596e1a2ead1cd95a2c59ff8e76b50151b7e42
after commit: 722e4c1dc7abd9e0c11d16c7090e67333d93df44
copied test files: tests/test_commands_v33_ui.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1ea596e1)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
__________________ test_V321_REG_edit_save_keeps_v33_fields ___________________

window = <window.StatusWindow object at 0x0000023309B0B8C0>

    def test_V321_REG_edit_save_keeps_v33_fields(window):
        """REGRESSION: V321_REG - saving an untouched edit keeps all four fields."""
        window, controller, path = window
        load_commands(controller, window, path, [V33_COMMAND])
        editor_helpers.open_commands(window)
        window.edit_command_clicked(0)
        assert window.form_open
        assert editor_helpers.save_form(window, controller) == ""
    
        on_disk = written(path)["commands"][0]
>       assert on_disk["enabled"] is False
E       assert True is False

tests\test_commands_v33_ui.py:92: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_commands_v33_ui.py::test_V321_REG_edit_save_keeps_v33_fields
1 failed, 4 deselected, 1 warning in 4.35s

## After run (builder commit 722e4c1d)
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
1 passed, 4 deselected, 1 warning in 6.35s

## NEW-TESTS-CMD run (worktree at 1ea596e1)
command: py -3 -m pytest -q tests/test_commands_v33_ui.py
exit: 1
timed_out: false

### output (last 40 lines)
    def test_cards_show_alias_and_refire_badges_only_when_set(window):
        window, controller, path = window
        load_commands(controller, window, path, [
            dict(V33_COMMAND, enabled=True, silence_delay_sec=1.5)])
        editor_helpers.open_commands(window)
        card = row_for(window, 0)
>       assert card["aliases"].cget("text") == 'Also: "clip that"'
               ^^^^^^^^^^^^^^^
E       KeyError: 'aliases'

tests\test_commands_v33_ui.py:141: KeyError
_______________ test_the_editor_round_trips_aliases_and_refire ________________

window = <window.StatusWindow object at 0x0000023CE4DADEB0>

    def test_the_editor_round_trips_aliases_and_refire(window):
        window, controller, path = window
        load_commands(controller, window, path, [V33_COMMAND])
        editor_helpers.open_commands(window)
        window.edit_command_clicked(0)
>       assert window.aliases_var.get() == "clip that"
               ^^^^^^^^^^^^^^^^^^
E       AttributeError: 'StatusWindow' object has no attribute 'aliases_var'. Did you mean: 'phrase_var'?

tests\test_commands_v33_ui.py:157: AttributeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_commands_v33_ui.py::test_V321_REG_edit_save_keeps_v33_fields
FAILED tests/test_commands_v33_ui.py::test_the_card_switch_turns_a_command_off_and_on_again
FAILED tests/test_commands_v33_ui.py::test_cards_show_alias_and_refire_badges_only_when_set
FAILED tests/test_commands_v33_ui.py::test_the_editor_round_trips_aliases_and_refire
4 failed, 1 passed, 1 warning in 5.62s
