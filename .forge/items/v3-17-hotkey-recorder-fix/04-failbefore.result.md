# Fail-before (04) — 2026-12-07T21:42:20.469Z

Item: v3-17-hotkey-recorder-fix

command: py -3 -m pytest -q tests/test_hotkey_recorder_keys.py -k ARABIC_LAYOUT_REG
before commit: d2466f09fba256a23c41edc5c30b87bacb896e10
after commit: 27d4caa49069422e2e660907042e85d299fa7d59
copied test files: tests/test_commands_recorder.py, tests/test_hotkey_recorder_keys.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at d2466f09)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
______________ test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record ______________

    def test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record():
        """REGRESSION: ARABIC_LAYOUT_REG - layout-independent names and modifiers.
    
        The 3-argument fallback assertions run first (they fail today by assertion,
        not by a TypeError), then the Win32 keycode path that fixes the Arabic
        layout, F13-F24, Pause, Scroll_Lock and the Win modifier.
        """
>       assert widgets.hotkey_from_event("F13", "", 0) == "f13"
E       AssertionError: assert None == 'f13'
E        +  where None = <function hotkey_from_event at 0x00000275E5F65EE0>('F13', '', 0)
E        +    where <function hotkey_from_event at 0x00000275E5F65EE0> = widgets.hotkey_from_event

tests\test_hotkey_recorder_keys.py:146: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_hotkey_recorder_keys.py::test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record
1 failed, 5 deselected, 1 warning in 0.59s

## After run (builder commit 27d4caa4)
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
1 passed, 5 deselected, 1 warning in 0.31s

## NEW-TESTS-CMD run (worktree at d2466f09)
command: py -3 -m pytest -q tests/test_hotkey_recorder_keys.py tests/test_commands_recorder.py::test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint
exit: 1
timed_out: false

### output (last 40 lines)
    def test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint(recorder):
        """Execute has no printable char and no `keyboard` name; Pause now does."""
        window, root = recorder
        editor_helpers.require_recorder(window)
        window.hotkey_var.set("alt+m")
    
        arm(window)
        press(root, "Execute")
    
        assert window.hotkey_var.get() == "alt+m"
        assert window.recorder_hint_label.cget("text") == \
            "That key cannot be recorded. Try another one, or type it instead."
    
        # v3-17: Pause is a named Win32 VK now, so it records instead of hinting.
        press(root, "Pause")
>       assert window.hotkey_var.get() == "pause"
E       AssertionError: assert 'alt+m' == 'pause'
E         
E         - pause
E         + alt+m

tests\test_commands_recorder.py:255: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_hotkey_recorder_keys.py::test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record
FAILED tests/test_hotkey_recorder_keys.py::test_commands_recorder_shows_held_ctrl_and_records_arabic_ctrl_c
FAILED tests/test_hotkey_recorder_keys.py::test_commands_recorder_records_f12_and_f13
FAILED tests/test_hotkey_recorder_keys.py::test_commands_recorder_swallows_releases_and_unbinds_both
FAILED tests/test_hotkey_recorder_keys.py::test_pause_recorder_shows_held_ctrl_and_records_arabic_ctrl_c
FAILED tests/test_hotkey_recorder_keys.py::test_pause_recorder_keeps_armed_while_focus_moves_inside_or_alt_held
FAILED tests/test_commands_recorder.py::test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint
7 failed, 1 warning in 11.40s
