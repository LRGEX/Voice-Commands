# Runner test rerun (07) — 2026-12-05T13:04:24.420Z

Item: v2-00b-test-hygiene

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 69374
retry: no

### output (last 40 lines of the final attempt)
...................................................s.................... [ 39%]
...........................................s............................ [ 78%]
.......................................                                  [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
181 passed, 2 skipped, 1 warning in 67.91s (0:01:07)
