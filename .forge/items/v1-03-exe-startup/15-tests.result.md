# Runner test rerun (15) — 2026-12-05T05:52:00.068Z

Item: v1-03-exe-startup

## Command 1: py -3 -m pytest -q
status: PASS
exit: 0
duration_ms: 63256
retry: no

### output (last 40 lines of the final attempt)
........................................................................ [ 40%]
.....................................s.................................. [ 81%]
.................................                                        [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
176 passed, 1 skipped, 1 warning in 61.88s (0:01:01)
ERROR (VoskAPI:Model():model.cc:122) Folder 'C:\Users\n1a1b1\AppData\Local\Temp\pytest-of-n1a1b1\pytest-882\test_save_stays_disabled_while0\no-such-model' does not contain model files. Make sure you specified the model path properly in Model constructor. If you are not sure about relative path, use absolute path specification.
