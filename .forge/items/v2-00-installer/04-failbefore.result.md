# Fail-before (04) — 2026-12-05T11:45:43.440Z

Item: v2-00-installer

command: py -3 -m pytest -q tests/test_quit.py -k VC200_REG
before commit: 71b7b0c97c5241cf767dc7538a75d1bb6b2d5810
after commit: f938722a678c2a019f06d4dbd7edc531c90727a4
copied test files: self_test.py, tests/test_installer.py, tests/test_packaging.py, tests/test_quit.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 71b7b0c9)
exit: 1
timed_out: false

### output (last 40 lines)
unique_lock_name = 'Local\\VoiceCommands.Test.43504.f75756e765f64acf8d973254d5ff61cd'
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x0000024E7945B2F0>

    def test_quit_exits_a_running_instance_VC200_REG(
            tmp_path, model, unique_lock_name, monkeypatch):
        """REGRESSION: VC200_REG - --quit ends a running instance through its Exit path.
    
        The REAL `app.main()` runs on this (main) thread with a test-unique mutex and
        quit event, no listener and no tray icon (a recording `run()` starts the REAL
        CLI once the app is up). The CLI's return code 0 means the event object is
        GONE, i.e. the app closed its handle; `request_quit` only returns 0 when its
        OpenEventW probe reports ERROR_FILE_NOT_FOUND.
    
        After `main()` returns, the artifacts of the normal exit are asserted: the
        window destroyed its root, the tray was stopped, the mutex is free, no
        watcher thread is left, and `tk_violations` is empty (the watcher never
        touched Tk). A fallback timer ends a hung run so a broken fix fails the test
        instead of hanging the suite.
        """
        app = app_helpers.tray_module("app")
>       assert "quit_event_name" in inspect.signature(app.main).parameters
E       assert 'quit_event_name' in mappingproxy(OrderedDict({'start_listening': <Parameter "start_listening=True">, 'lock_name': <Parameter "lock_name=No..."self_test=False">, 'settings_path': <Parameter "settings_path=None">, 'report_path': <Parameter "report_path=None">}))
E        +  where mappingproxy(OrderedDict({'start_listening': <Parameter "start_listening=True">, 'lock_name': <Parameter "lock_name=No..."self_test=False">, 'settings_path': <Parameter "settings_path=None">, 'report_path': <Parameter "report_path=None">})) = <Signature (start_listening=True, lock_name=None, show=False, self_test=False, settings_path=None, report_path=None)>.parameters
E        +    where <Signature (start_listening=True, lock_name=None, show=False, self_test=False, settings_path=None, report_path=None)> = <function signature at 0x0000024E7552E2A0>(<function main at 0x0000024E7A69B920>)
E        +      where <function signature at 0x0000024E7552E2A0> = inspect.signature
E        +      and   <function main at 0x0000024E7A69B920> = <module 'app' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-XPs1DY\\w\\app.py'>.main

tests\test_quit.py:81: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_quit.py::test_quit_exits_a_running_instance_VC200_REG - ass...
1 failed, 1 deselected, 1 warning in 0.96s

## After run (builder commit f938722a)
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
1 passed, 1 deselected, 1 warning in 1.97s
