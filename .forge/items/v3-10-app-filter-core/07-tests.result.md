# Runner test rerun (07) — 2026-12-07T04:21:09.762Z

Item: v3-10-app-filter-core
total_duration_ms: 257225

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 257224
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 19%]
...............................................................s........ [ 38%]
........................................................................ [ 57%]
..........s............................................................. [ 76%]
........................................................................ [ 95%]
..................                                                       [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
376 passed, 2 skipped, 1 warning in 254.90s (0:04:14)
