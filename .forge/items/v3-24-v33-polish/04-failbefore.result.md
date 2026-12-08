# Fail-before (04) — 2026-12-08T15:02:12.313Z

Item: v3-24-v33-polish

command: py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG
before commit: c400d6f558373e417b7603cd9ed69df0dd15d077
after commit: 8286af01c5c6adc8e686b5f268efb3e76a59fb3b
copied test files: tests/test_settings_tab.py, tests/test_v33_polish.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at c400d6f5)
exit: 1
timed_out: false

### output (last 40 lines)
================================== FAILURES ===================================
____________ test_V324_REG_the_backup_card_holds_export_and_import ____________

settings_window = (<window.StatusWindow object at 0x000001E0C8D41490>, <controller.AppController object at 0x000001E0C8D64B90>)
model = <vosk.Model object at 0x000001E0C8FBD8B0>

    def test_V324_REG_the_backup_card_holds_export_and_import(settings_window,
                                                              model):
        """REGRESSION: V324_REG -- soft speech is not silence; Export/Import live
        in the BACKUP card.
    
        Both arms fail on the pre-fix tree: the fixed 0.02 cutoff fires the
        auto-refire while soft speech is still playing, and both buttons are
        children of the ABOUT card.
        """
        window, _controller = settings_window
    
        # --- the Settings BACKUP card --------------------------------------
        cards = card_titles(window)
>       assert [title for _card, title in cards] == [
            "MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]
E       AssertionError: assert ['MICROPHONE'...RAL', 'ABOUT'] == ['MICROPHONE'...KUP', 'ABOUT']
E         
E         At index 2 diff: 'ABOUT' != 'BACKUP'
E         Right contains one more item: 'ABOUT'
E         Use -v to get more diff

tests\test_v33_polish.py:234: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v33_polish.py::test_V324_REG_the_backup_card_holds_export_and_import
1 failed, 3 deselected, 1 warning in 4.37s

## After run (builder commit 8286af01)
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
1 passed, 3 deselected, 1 warning in 4.32s
