# Fail-before (04) — 2026-12-05T00:46:13.597Z

Item: v0-06-startup

command: py -3 -m pytest -q tests/test_startup_bats.py -k start_bat_dry_run_names_tray_deps_and_pyw_app_REG
before commit: 96a22e019e13d893eb2c070ac7297d25017389a8
after commit: bb2e61d62f404cff5df058e674fab63f91ae9c4d
copied test files: tests/test_startup_bats.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 96a22e01)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
___________ test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG ____________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-520/test_start_bat_dry_run_names_t0')

    def test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG(tmp_path):
        """REGRESSION: Start.bat installs the tray dependencies and starts the tray
        app without a console (pyw), and the dry run performs none of it."""
        shims, log = python_shim_dir(tmp_path)
        result = run_bat(REPO / "Start.bat", {
            "VCV_DRY_RUN": "1",
            "PATH": with_shims(shims),
            "APPDATA": str(tmp_path / "appdata"),
        })
        output = result.stdout + result.stderr
    
        assert result.returncode == 0, output
        for package in RUNTIME_PACKAGES:
>           assert package in output, f"dry run does not name {package}: {output}"
E           AssertionError: dry run does not name vosk: 
E           assert 'vosk' in ''

tests\test_startup_bats.py:105: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_startup_bats.py::test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG
1 failed, 3 deselected, 1 warning in 0.54s

## After run (builder commit bb2e61d6)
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
1 passed, 3 deselected, 1 warning in 0.43s
