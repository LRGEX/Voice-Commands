# Fail-before (06) — 2026-12-12T08:41:16.001Z

Item: v3-34-editor-keyboard

command: py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG
before commit: df59e2c9516591ea99b3ed25d9d98d26573a337b
after commit: 6ea147aea1fdccc0bcb700f24c8c030e7afa18e6
copied test files: tests/test_v36_editor_keyboard.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at df59e2c9)
exit: 1
timed_out: false

### output (last 40 lines)
================================== FAILURES ===================================
______________ test_V336_REG_editor_more_options_focus_and_keys _______________

window = <window.StatusWindow object at 0x00000190B042AF90>

    def test_V336_REG_editor_more_options_focus_and_keys(window):
        """REGRESSION: V336_REG -- no disclosure, no focus, no window keys.
    
        Pre-fix, on the base commit: the Add card grids all ~22 controls (no
        "More options" widget exists), every control's `-takefocus` is 0 so Tab
        never reaches one and nothing draws a focus cue, and `root.bind` returns ""
        for <Escape>, <Control-Key-n> and <Control-Key-1/2/3>. Every assertion below
        reads one of those pre-existing observables.
        """
        window, root, controller, path = window
        open_commands(window)
        window.add_command_clicked()
        assert window.form_open, "the Add command click opened no editor card"
        root.update_idletasks()
    
        # ---- F4: phrase + action first, the advanced fields behind the button
        more_button = getattr(window, "more_options_button", None)
>       assert more_button is not None, (
            "the More options disclosure is not built yet")
E       AssertionError: the More options disclosure is not built yet
E       assert None is not None

tests\test_v36_editor_keyboard.py:271: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_editor_keyboard.py::test_V336_REG_editor_more_options_focus_and_keys
1 failed, 8 deselected, 1 warning in 5.91s

## After run (builder commit 6ea147ae)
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
1 passed, 8 deselected, 1 warning in 7.63s

## NEW-TESTS-CMD run (worktree at df59e2c9)
command: py -3 -m pytest -q tests/test_v36_editor_keyboard.py
exit: 1
timed_out: false

### output (last 40 lines)
        window.phrase_var.set("discord clip that")
        window.hotkey_var.set("alt+c")
        root.update_idletasks()
        assert window.form_save_button.cget("state") == "disabled"
        press_on(root, window.phrase_entry._entry, "<Return>")
        assert window.apply_running is False, "Enter saved with Save disabled"
        assert window.form_open is True
    
        # a valid command: Enter in a text entry saves through the real apply path
        window.phrase_var.set(PHRASE)
        window.hotkey_var.set("alt+k")
        root.update_idletasks()
        assert window.form_save_button.cget("state") == "normal"
        press_on(root, window.phrase_entry._entry, "<Return>")
>       assert window.apply_running is True, "Enter started no apply"
E       AssertionError: Enter started no apply
E       assert False is True
E        +  where False = <window.StatusWindow object at 0x00000248AEE16EA0>.apply_running

tests\test_v36_editor_keyboard.py:681: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_editor_keyboard.py::test_V336_REG_editor_more_options_focus_and_keys
FAILED tests/test_v36_editor_keyboard.py::test_V336_more_options_opens_on_a_stored_value_and_on_a_field_error
FAILED tests/test_v36_editor_keyboard.py::test_V336_more_options_survives_a_structural_rebuild
FAILED tests/test_v36_editor_keyboard.py::test_V336_the_focus_ring_follows_focus_and_restores_the_baseline
FAILED tests/test_v36_editor_keyboard.py::test_V336_the_tab_rail_keeps_its_ring_after_a_value_rebuild
FAILED tests/test_v36_editor_keyboard.py::test_V336_tab_reaches_the_editor_in_visual_order
FAILED tests/test_v36_editor_keyboard.py::test_V336_space_and_enter_arm_a_focused_recorder
FAILED tests/test_v36_editor_keyboard.py::test_V336_window_keys_esc_ctrl_n_and_ctrl_digits
FAILED tests/test_v36_editor_keyboard.py::test_V336_enter_in_a_text_entry_saves_only_when_save_is_enabled
9 failed, 1 warning in 30.71s
