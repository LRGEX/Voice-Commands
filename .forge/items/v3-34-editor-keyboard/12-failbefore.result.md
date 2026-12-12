# Fail-before (12) — 2026-12-12T10:33:44.189Z

Item: v3-34-editor-keyboard

command: py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG
before commit: 6ea147aea1fdccc0bcb700f24c8c030e7afa18e6
base: correction round 1: base 6ea147ae
after commit: 6f792db5a804398786c7d01593d66adf7c84ee73
copied test files: tests/test_v36_editor_keyboard.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 6ea147ae)
exit: 1
timed_out: false

### output (last 40 lines)
    
        # collapsing while a HIDDEN field holds the focus must move the keyboard (and
        # its ring) onto the visible disclosure: Tk keeps the focus on a
        # `grid_remove`d widget, so the keystrokes would land in a field the user
        # cannot see.
        more_button.invoke()
        root.update_idletasks()
        cooldown_baseline = ring_state(window.cooldown_entry)
        window.cooldown_entry._entry.focus_set()
        root.update()
        assert int(window.cooldown_entry.cget("border_width")) == RING_WIDTH
        more_button.invoke()
        root.update()
        assert window.more_open is False
        assert window.cooldown_var.get() == "3", "the collapse changed a hidden value"
        focused = root.focus_get()
        assert focused is not None
>       assert str(focused).startswith(str(more_button)), (
            "the collapsed section kept the keyboard focus in a hidden field",
            focused)
E       AssertionError: ('the collapsed section kept the keyboard focus in a hidden field', <tkinter.Entry object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry>)
E       assert False
E        +  where False = <built-in method startswith of str object at 0x00000271D0E7EE70>('.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton')
E        +    where <built-in method startswith of str object at 0x00000271D0E7EE70> = '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry'.startswith
E        +      where '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry' = str(<tkinter.Entry object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry>)
E        +    and   '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton' = str(<customtkinter.windows.widgets.ctk_button.CTkButton object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton>)

tests\test_v36_editor_keyboard.py:430: AssertionError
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
1 failed, 11 deselected, 1 warning in 6.11s

## After run (builder commit 6f792db5)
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
1 passed, 11 deselected, 1 warning in 7.31s

## NEW-TESTS-CMD run (worktree at 6ea147ae)
command: py -3 -m pytest -q tests/test_v36_editor_keyboard.py
exit: 1
timed_out: false

### output (last 40 lines)
    
        # collapsing while a HIDDEN field holds the focus must move the keyboard (and
        # its ring) onto the visible disclosure: Tk keeps the focus on a
        # `grid_remove`d widget, so the keystrokes would land in a field the user
        # cannot see.
        more_button.invoke()
        root.update_idletasks()
        cooldown_baseline = ring_state(window.cooldown_entry)
        window.cooldown_entry._entry.focus_set()
        root.update()
        assert int(window.cooldown_entry.cget("border_width")) == RING_WIDTH
        more_button.invoke()
        root.update()
        assert window.more_open is False
        assert window.cooldown_var.get() == "3", "the collapse changed a hidden value"
        focused = root.focus_get()
        assert focused is not None
>       assert str(focused).startswith(str(more_button)), (
            "the collapsed section kept the keyboard focus in a hidden field",
            focused)
E       AssertionError: ('the collapsed section kept the keyboard focus in a hidden field', <tkinter.Entry object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry>)
E       assert False
E        +  where False = <built-in method startswith of str object at 0x00000296CF481110>('.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton')
E        +    where <built-in method startswith of str object at 0x00000296CF481110> = '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry'.startswith
E        +      where '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry' = str(<tkinter.Entry object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkframe7.!ctkframe2.!ctkentry.!entry>)
E        +    and   '.!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton' = str(<customtkinter.windows.widgets.ctk_button.CTkButton object .!ctkframe2.!ctkframe2.!ctkframe.!canvas.!scrollframe.!ctkframe2.!ctkframe2.!ctkbutton>)

tests\test_v36_editor_keyboard.py:430: AssertionError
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
1 failed, 11 passed, 1 warning in 36.28s
