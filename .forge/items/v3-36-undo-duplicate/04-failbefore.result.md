# Fail-before (04) — 2026-12-12T14:24:17.699Z

Item: v3-36-undo-duplicate

command: py -3 -m pytest -q tests/test_v36_undo_duplicate.py -k V336_UNDO_REG
before commit: 1c9bd96c8721e8228dc56f89e2c19e01632a748e
after commit: db97cae0566703e426f8bb6db5f0bee931a81b22
copied test files: tests/test_v36_undo_duplicate.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1c9bd96c)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
________________ test_V336_UNDO_REG_delete_undo_and_duplicate _________________
window.UNDO_MS is not built yet
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_undo_duplicate.py::test_V336_UNDO_REG_delete_undo_and_duplicate
1 failed, 1 deselected, 1 warning in 1.22s

## After run (builder commit db97cae0)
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
1 passed, 1 deselected, 1 warning in 11.11s

## NEW-TESTS-CMD run (worktree at 1c9bd96c)
command: py -3 -m pytest -q tests/test_v36_undo_duplicate.py
exit: 1
timed_out: false

### output (last 40 lines)
_______________ test_a_broken_settings_file_disables_duplicate ________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-3290/test_a_broken_settings_file_di0')
model = <vosk.Model object at 0x00000244F2B61F40>
windows = <function windows_on.<locals>.build at 0x00000244F41B6480>

    def test_a_broken_settings_file_disables_duplicate(tmp_path, model, windows):
        """F39 + rule 3: broken cards disable Duplicate exactly like Edit/Delete."""
        folder = tmp_path / "broken"
        folder.mkdir()
        path = folder / "settings.json"
        path.write_text(json.dumps({"commands": [
            {"phrase": FIRST, "hotkey": "alt+c"},
            {"phrase": FIRST, "hotkey": "ctrl+f1"},     # a phrase collision
        ]}), encoding="utf-8")
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            editor_helpers.open_commands(window)
            editor_helpers.require_cards(window)
            assert window.controller.editor_state()["errors"]
            row = window.editor_rows[0]
>           assert row["duplicate"].cget("state") == "disabled"
                   ^^^^^^^^^^^^^^^^
E           KeyError: 'duplicate'

tests\test_v36_undo_duplicate.py:352: KeyError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_undo_duplicate.py::test_V336_UNDO_REG_delete_undo_and_duplicate
FAILED tests/test_v36_undo_duplicate.py::test_a_broken_settings_file_disables_duplicate
2 failed, 1 warning in 2.44s
