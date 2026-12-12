# Fail-before (07) — 2026-12-12T00:34:04.867Z

Item: v3-30-window-loop-resilience

command: py -3 -m pytest -q tests/test_window_loop_resilience.py -k VC330A_REG
before commit: d94b8ded9db8f0b0d2969859d338fc8683f744ff
after commit: 20b36aece7d03492ac25c982a94eb69b7ef6f2cc
copied test files: tests/test_packaging.py, tests/test_window_loop_resilience.py
not copied (not a test file): conftest.py, self_test.py

verdict: fail-before ok

## Before run (worktree at d94b8ded)
exit: 1
timed_out: false

### output (last 40 lines)
        cancel_drain_jobs(window)
        assert drain_job_ids(window) == []
    
        def raising_render():
            raise RuntimeError("simulated _render failure")
    
        window._render = raising_render
        window._dirty = True
        window._running = True
        raised = []
        try:
            try:
                window.drain()
            except Exception as error:      # pre-fix the raise unwinds out of drain()
                raised.append(error)
        finally:
            window._running = False
    
        jobs = drain_job_ids(window)
        cancel_drain_jobs(window)
>       assert raised == [], "drain() must contain a failing pass and log it"
E       AssertionError: drain() must contain a failing pass and log it
E       assert [RuntimeError...der failure')] == []
E         
E         Left contains one more item: RuntimeError('simulated _render failure')
E         Use -v to get more diff

tests\test_window_loop_resilience.py:110: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_loop_resilience.py::test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG
1 failed, 5 deselected, 1 warning in 2.76s

## After run (builder commit 20b36aec)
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
1 passed, 5 deselected, 1 warning in 2.53s

## NEW-TESTS-CMD run (worktree at d94b8ded)
command: py -3 -m pytest -q tests/test_window_loop_resilience.py
exit: 1
timed_out: false

### output (last 40 lines)
        """
>       show_request = app_helpers.tray_module("show_request")
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests\test_window_loop_resilience.py:349: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

name = 'show_request'

    def tray_module(name):
        """Import a module this item adds, or fail the test as a plain assertion.
    
        `from None` keeps the interpreter's own message out of the output and the
        bare `except` keeps the exception class name out of the source excerpt: a
        fail-before run must read as an assertion failure, never as a load error.
        """
        try:
            return importlib.import_module(name)
        except Exception:                      # noqa: BLE001 - absent module = not built
>           raise pytest.fail.Exception(f"{name}.py is not built yet") from None
E           Failed: show_request.py is not built yet

tests\app_helpers.py:43: Failed
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_loop_resilience.py::test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG
FAILED tests/test_window_loop_resilience.py::test_later_requests_are_still_handled_after_a_raise_VC330B_REG
FAILED tests/test_window_loop_resilience.py::test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG
FAILED tests/test_window_loop_resilience.py::test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG
FAILED tests/test_window_loop_resilience.py::test_a_second_start_asks_the_running_window_to_show_VC330E_REG
FAILED tests/test_window_loop_resilience.py::test_a_test_may_not_touch_the_production_show_event_VC330F_REG
6 failed, 1 warning in 4.21s
