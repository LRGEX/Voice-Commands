# Runner test rerun (06) — 2026-12-08T01:04:55.695Z

Item: v3-19-command-enable-aliases-core
total_duration_ms: 619711

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 619711
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 14%]
........................................................................ [ 28%]
...........................................................s............ [ 43%]
........................................................................ [ 57%]
..........................................................s............. [ 72%]
........................................................................ [ 86%]
....................................................................     [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
498 passed, 2 skipped, 1 warning in 616.68s (0:10:16)
