# Runner test rerun (07) — 2026-12-05T21:14:56.670Z

Item: v2-05-mic-error-on-settings

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 210675
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 27%]
........................s............................................... [ 54%]
....................s................................................... [ 81%]
..................................................                       [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
264 passed, 2 skipped, 1 warning in 208.44s (0:03:28)
