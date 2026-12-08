# Runner test rerun (06) — 2026-12-08T15:17:49.459Z

Item: v3-24-v33-polish
total_duration_ms: 787898

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 787898
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 12%]
........................................................................ [ 25%]
........................................................................ [ 38%]
....s................................................................... [ 51%]
........................................................................ [ 64%]
.........................s.............................................. [ 77%]
........................................................................ [ 90%]
...................................................                      [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
553 passed, 2 skipped, 1 warning in 783.97s (0:13:03)
