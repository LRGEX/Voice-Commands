# Runner test rerun (15) — 2026-12-12T11:52:54.928Z

Item: v3-34-editor-keyboard
total_duration_ms: 878182

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 878181
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 11%]
........................................................................ [ 22%]
........................................................................ [ 33%]
....s................................................................... [ 45%]
........................................................................ [ 56%]
..............................s......................................... [ 67%]
........................................................................ [ 78%]
........................................................................ [ 90%]
..............................................................           [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
636 passed, 2 skipped, 1 warning in 874.38s (0:14:34)
