# Runner test rerun (06) — 2026-12-12T03:53:53.601Z

Item: v3-31-state-paused-cues-r-r
total_duration_ms: 766002

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 766000
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 35%]
....s................................................................... [ 46%]
........................................................................ [ 58%]
..............................s......................................... [ 70%]
........................................................................ [ 81%]
........................................................................ [ 93%]
.......................................                                  [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
613 passed, 2 skipped, 1 warning in 762.74s (0:12:42)
