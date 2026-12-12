# Fail-before (04) — 2026-12-12T12:44:45.660Z

Item: v3-35-copy-help-icons

command: py -3 -m pytest -q tests/test_v36_copy_icons.py::test_V335_REG_copy_icons_help_and_local_test_error
before commit: cdee0206762b63869d3af72c7b91374a86c481d5
after commit: df623fda116fa687d5a4b4a2ccc7c946218d10b9
copied test files: tests/test_actions_core.py, tests/test_actions_ui.py, tests/test_activity.py, tests/test_app_filter_ui.py, tests/test_commands_cards.py, tests/test_commands_editor.py, tests/test_commands_v33_ui.py, tests/test_import_export_settings.py, tests/test_mic_picker.py, tests/test_packaging.py, tests/test_settings_tab.py, tests/test_v36_copy_icons.py, tests/test_v36_editor_keyboard.py, tests/test_window.py
not copied (not a test file): self_test.py

verdict: fail-before ok

## Before run (worktree at cdee0206)
exit: 1
timed_out: false

### output (last 40 lines)
windows = <function windows_on.<locals>.build at 0x000001AA4524B6A0>

    def test_V335_REG_copy_icons_help_and_local_test_error(tmp_path, model, windows):
        """REGRESSION: V335_REG - drawn icons with labels, plain copy, help, F26."""
        window_module = app_helpers.tray_module("window")
        opened = []
        controller = app_helpers.make_controller(settings_file(tmp_path), model)
>       window = windows(controller, open_url=opened.append)
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_v36_copy_icons.py:90: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
tests\app_helpers.py:84: in build
    window = make_window(made_controller,
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

controller = <controller.AppController object at 0x000001AA43BAC680>
root = <customtkinter.windows.ctk_tk.CTk object .>
kwargs = {'open_url': <built-in method append of list object at 0x000001AA43BC44C0>}

    def make_window(controller, root=None, **kwargs):
        """A real StatusWindow; `root=None` gives it its own (fresh) CTk root."""
        window_module = tray_module("window")
>       return window_module.StatusWindow(controller, root=root, **kwargs)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       TypeError: StatusWindow.__init__() got an unexpected keyword argument 'open_url'

tests\app_helpers.py:59: TypeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_copy_icons.py::test_V335_REG_copy_icons_help_and_local_test_error
1 failed, 1 warning in 1.26s

## After run (builder commit df623fda)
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
1 passed, 1 warning in 3.18s

## NEW-TESTS-CMD run (worktree at cdee0206)
command: py -3 -m pytest -q tests/test_v36_copy_icons.py
exit: 1
timed_out: false

### output (last 40 lines)
            failures.append(command.phrase)
            raise RuntimeError("the media key was refused")
    
        controller = controller_module.AppController(
            settings_path=settings_file(tmp_path), action_runner=failing_runner)
        controller.use_model(model)
        window = windows(controller)
        try:
            editor_helpers.open_commands(window)
            editor_helpers.require_cards(window)
            first, second = window.editor_rows[:2]
            first["test_button"].invoke()
    
            def painted():
                window.drain()
                label = window.editor_rows[0].get("test_error")
                return label is not None and label.cget("text") != ""
    
>           assert app_helpers.wait_until(painted, timeout=5.0), (
                window.editor_notice_label.cget("text"))
E               AssertionError: action: the media key was refused
E               assert False
E                +  where False = <function wait_until at 0x00000197AF7DA2A0>(<function test_a_failed_test_shows_under_its_own_card_only.<locals>.painted at 0x00000197ABA62340>, timeout=5.0)
E                +    where <function wait_until at 0x00000197AF7DA2A0> = app_helpers.wait_until

tests\test_v36_copy_icons.py:241: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_copy_icons.py::test_V335_REG_copy_icons_help_and_local_test_error
FAILED tests/test_v36_copy_icons.py::test_the_tooltip_is_a_drawn_popup_that_never_takes_the_focus
FAILED tests/test_v36_copy_icons.py::test_a_failed_test_shows_under_its_own_card_only
3 failed, 1 warning in 8.06s
