# Runner test rerun (14) — 2026-12-12T01:35:59.332Z

Item: v3-30-window-loop-resilience
total_duration_ms: 230022

## Command 1: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py
status: PASS
exit: 0
duration_ms: 230022
retry: no

### output (last 40 lines of the final attempt)
.....................................s.................................. [ 70%]
..............................                                           [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
101 passed, 1 skipped, 1 warning in 227.23s (0:03:47)
