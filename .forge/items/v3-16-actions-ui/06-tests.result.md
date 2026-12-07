# Runner test rerun (06) — 2026-12-07T21:13:59.985Z

Item: v3-16-actions-ui
total_duration_ms: 353799

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 353798
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 15%]
........................................................................ [ 30%]
.......................................s................................ [ 45%]
........................................................................ [ 60%]
......................................s................................. [ 75%]
........................................................................ [ 90%]
...............................................                          [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
477 passed, 2 skipped, 1 warning in 351.23s (0:05:51)
