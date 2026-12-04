# Runner test rerun (16) — 2026-12-04T22:58:55.046Z

Item: v0-04-tray-app

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 12327
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 86%]
...........                                                              [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
83 passed, 1 warning in 10.94s
