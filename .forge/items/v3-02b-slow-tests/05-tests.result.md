# Runner test rerun (05) — 2026-12-06T16:29:49.056Z

Item: v3-02b-slow-tests
total_duration_ms: 263665

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 263664
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 23%]
........................s............................................... [ 46%]
....................s................................................... [ 70%]
........................................................................ [ 93%]
...................                                                      [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
305 passed, 2 skipped, 1 warning in 261.12s (0:04:21)
