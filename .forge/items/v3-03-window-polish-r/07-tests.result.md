# Runner test rerun (07) — 2026-12-06T18:15:32.399Z

Item: v3-03-window-polish-r
total_duration_ms: 260771

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 260770
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 23%]
........................s............................................... [ 46%]
....................s................................................... [ 69%]
........................................................................ [ 92%]
........................                                                 [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
310 passed, 2 skipped, 1 warning in 258.01s (0:04:18)
