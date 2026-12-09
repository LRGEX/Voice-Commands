# Runner test rerun (05) — 2026-12-09T03:24:28.610Z

Item: v3-29b-real-vosk-test-r
total_duration_ms: 6297

## Command 1: py -3 -m pytest -q tests/test_model_path_reuse.py
status: PASS
exit: 0
duration_ms: 6297
retry: no

### output (last 40 lines of the final attempt)
.....                                                                    [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
5 passed, 1 warning in 4.55s
