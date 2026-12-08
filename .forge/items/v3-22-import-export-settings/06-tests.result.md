# Runner test rerun (06) — 2026-12-08T03:01:56.324Z

Item: v3-22-import-export-settings
total_duration_ms: 660139

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 660139
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
....s................................................................... [ 54%]
........................................................................ [ 68%]
...s.................................................................... [ 81%]
........................................................................ [ 95%]
.........................                                                [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
527 passed, 2 skipped, 1 warning in 656.76s (0:10:56)
