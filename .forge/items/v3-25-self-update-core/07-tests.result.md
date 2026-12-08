# Runner test rerun (07) — 2026-12-08T17:17:53.429Z

Item: v3-25-self-update-core
total_duration_ms: 818055

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 818054
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 12%]
........................................................................ [ 24%]
........................................................................ [ 37%]
....s................................................................... [ 49%]
........................................................................ [ 61%]
.........................s.............................................. [ 74%]
........................................................................ [ 86%]
........................................................................ [ 98%]
......                                                                   [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
580 passed, 2 skipped, 1 warning in 813.95s (0:13:33)
