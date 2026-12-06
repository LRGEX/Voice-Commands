# Runner test rerun (11) — 2026-12-06T23:04:25.745Z

Item: v3-05-new-logo-r-r
total_duration_ms: 326380

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 326379
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 21%]
........................s............................................... [ 42%]
..........................................s............................. [ 63%]
........................................................................ [ 85%]
..................................................                       [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
336 passed, 2 skipped, 1 warning in 323.56s (0:05:23)
