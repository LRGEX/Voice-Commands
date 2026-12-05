# Fail-before (04) — 2026-12-05T21:01:10.645Z

Item: v2-05-mic-error-on-settings

command: py -3 -m pytest -q tests/test_mic_picker.py -k MICERR_REG
before commit: fbabc99c0f74e4783891a03c8d008797f1637f10
after commit: 2f55ddae1263b12464190f62de1a2e5c0b97535c
copied test files: tests/test_commands_editor.py, tests/test_mic_picker.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at fbabc99c)
exit: 1
timed_out: false

### output (last 40 lines)
        inputs = mme_inputs()
        if not inputs:
            pytest.skip("this PC has no input device")
        _, name = inputs[-1]
        path = write_settings(tmp_path / "settings.json")          # mic_device: null
        before = path.read_bytes()
        controller = make_controller(path, model)
        window = windows(controller)
        try:
            open_settings_tab(window)
            require_picker(window)
            assert window.mic_menu.get() == MIC_DEFAULT
            assert window.mic_message == ""
    
            def boom(*args, **kwargs):
                raise OSError("disk full (injected)")
    
            monkeypatch.setattr(settings, "save", boom)
            pick(window, name)                       # the save really runs and fails
            editor_helpers.wait_for_apply(window, controller)
    
            expected = "could not save the settings: disk full (injected)"
>           assert window.mic_message == expected
E           AssertionError: assert '' == 'could not sa...ll (injected)'
E             
E             - could not save the settings: disk full (injected)

tests\test_mic_picker.py:868: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_picker.py::test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab
1 failed, 31 deselected, 1 warning in 3.17s

## After run (builder commit 2f55ddae)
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
1 passed, 31 deselected, 1 warning in 2.66s
