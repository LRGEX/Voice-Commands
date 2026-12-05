# Fail-before (04) — 2026-12-05T04:41:05.240Z

Item: v1-02-exe

command: py -3 -m pytest -q tests/test_model_path.py -k app_folder_REG
before commit: cd2df08d269059a26c2d64a949dc37d0d8a28164
after commit: f34b7730ad0cba885cd7a2becf98f48898594a75
copied test files: self_test.py, tests/test_model_path.py, tests/test_self_test.py, tests/test_settings.py, tests/test_startup_bats.py
not copied (not a test file): pytest.ini

verdict: fail-before ok

## Before run (worktree at cd2df08d)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_______________ test_listener_model_path_is_the_app_folder_REG ________________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-798/test_listener_model_path_is_th0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x0000022F37FF3170>

    def test_listener_model_path_is_the_app_folder_REG(tmp_path, monkeypatch):
        """REGRESSION: the model is found from another working directory.
    
        Launching the app from a shortcut or the autostart entry leaves the cwd
        elsewhere; before v1-02 the Listener kept the relative string and Vosk could
        not open the model folder from that cwd.
        """
        monkeypatch.chdir(tmp_path)
    
>       assert Listener(model_path=MODEL_PATH).model_path == os.path.join(APP_DIR, MODEL_PATH)
E       AssertionError: assert 'vosk-model-small-en-us-0.15' == 'C:\\Users\\n...ll-en-us-0.15'
E         
E         - C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-LNLZsV\w\vosk-model-small-en-us-0.15
E         + vosk-model-small-en-us-0.15

C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-LNLZsV\w\tests\test_model_path.py:97: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_model_path.py::test_listener_model_path_is_the_app_folder_REG
1 failed, 6 deselected, 1 warning in 0.41s

## After run (builder commit f34b7730)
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
1 passed, 6 deselected, 1 warning in 0.19s
