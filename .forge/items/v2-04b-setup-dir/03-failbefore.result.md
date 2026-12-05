# Fail-before (03) — 2026-12-05T18:06:52.745Z

Item: v2-04b-setup-dir

command: py -3 -m pytest -q tests/test_installer.py -k V204B_REG
before commit: a072f03f6442198c08d08ca99579b64b07c2739f
after commit: 4af793674854e2e80089a00085fbc39ce184f3e0
copied test files: tests/test_installer.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at a072f03f)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
_________ test_main_writes_the_setup_beside_the_app_folder_V204B_REG __________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-1242/test_main_writes_the_setup_bes0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x0000023971BC8860>

    def test_main_writes_the_setup_beside_the_app_folder_V204B_REG(tmp_path,
                                                                   monkeypatch):
        """The setup goes into the --dist folder; the app folder stays the SOURCE."""
        installer, calls = fake_main_builds(tmp_path, monkeypatch)
    
        assert installer.main([]) == 0
        default = calls[-1]
>       assert default["output_dir"] == str(tmp_path / "dist")
E       AssertionError: assert 'C:\\Users\\n...VoiceCommands' == 'C:\\Users\\n...up_bes0\\dist'
E         
E         Skipping 89 identical leading characters in diff, use -v to show
E         - p_bes0\dist
E         + p_bes0\dist\VoiceCommands

tests\test_installer.py:219: AssertionError
---------------------------- Captured stdout call -----------------------------
built: C:\Users\n1a1b1\AppData\Local\Temp\pytest-of-n1a1b1\pytest-1242\test_main_writes_the_setup_bes0\dist\VoiceCommands\VoiceCommandsSetup-None.exe
size: 0 MB
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_installer.py::test_main_writes_the_setup_beside_the_app_folder_V204B_REG
1 failed, 3 deselected, 1 warning in 0.47s

## After run (builder commit 4af79367)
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
1 passed, 3 deselected, 1 warning in 0.23s
