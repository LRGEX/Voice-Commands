# Fail-before (04) — 2026-12-05T01:06:41.508Z

Item: v1-00-start-hidden-errors

command: py -3 -m pytest -q tests/test_startup_bats.py -k hidden_failure_exits_without_pause_REG
before commit: d9c4e83b1ccfa47d8463257a21596aa842f79ecb
after commit: 2dbde83a02249b2b8e6732ea810d532356c77102
copied test files: tests/test_startup_bats.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at d9c4e83b)
exit: 1
timed_out: false

### output (last 40 lines)
____________ test_start_bat_hidden_failure_exits_without_pause_REG ____________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-530/test_start_bat_hidden_failure_0')

    def test_start_bat_hidden_failure_exits_without_pause_REG(tmp_path):
        """REGRESSION: start_bat_hidden_failure_exits_without_pause_REG.
    
        At login the VBS runs `Start.bat /hidden` with window style 0, so a
        `pause` waits forever in a console nobody reads or closes. A failure in
        hidden mode must log, print the one dialog command (never shown here) and
        exit non-zero well within the timeout.
        """
        copy = copy_start_bat(tmp_path)
        result = run_bat(copy, {
            "VCV_DRY_RUN": "1",
            "VCV_FORCE_FAIL": "pip",
            "APPDATA": str(tmp_path / "appdata"),
        }, args=["/hidden"], timeout=10)
        output = result.stdout + result.stderr
    
>       assert result.returncode != 0, output
E       AssertionError: py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
E         start "" pyw -3 app.py
E         
E       assert 0 != 0
E        +  where 0 = CompletedProcess(args=['C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\pytest-of-n1a1b1\\pytest-530\\test_start_bat_hidden_f...disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter\nstart "" pyw -3 app.py\n', stderr='').returncode

tests\test_startup_bats.py:139: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_startup_bats.py::test_start_bat_hidden_failure_exits_without_pause_REG
1 failed, 6 deselected, 1 warning in 0.49s

## After run (builder commit 2dbde83a)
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
1 passed, 6 deselected, 1 warning in 0.37s
