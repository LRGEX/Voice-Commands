# Runner test rerun (05) — 2026-12-06T03:14:13.775Z

Item: v3-00-test-hygiene

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 184118
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 24%]
........................s............................................... [ 49%]
....................s................................................... [ 74%]
........................................................................ [ 99%]
.                                                                        [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
287 passed, 2 skipped, 1 warning in 182.26s (0:03:02)
