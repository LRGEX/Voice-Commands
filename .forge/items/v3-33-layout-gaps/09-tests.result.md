# Runner test rerun (09) — 2026-12-12T07:07:19.529Z

Item: v3-33-layout-gaps
total_duration_ms: 763714

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 763713
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 34%]
....s................................................................... [ 46%]
........................................................................ [ 57%]
..............................s......................................... [ 69%]
........................................................................ [ 80%]
........................................................................ [ 92%]
..................................................                       [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
624 passed, 2 skipped, 1 warning in 760.66s (0:12:40)
