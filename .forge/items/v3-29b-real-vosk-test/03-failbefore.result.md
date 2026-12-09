# Fail-before (03) — 2026-12-09T02:55:43.604Z

Item: v3-29b-real-vosk-test

command: py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG
before commit: 3e972854ecc232075d244a48c51c4bbef52d7f9f
after commit: dfd108c732d78ac96f453aa0c2ff76068ec77cd2
copied test files: tests/test_model_path_reuse.py
not copied (not a test file): -

verdict: test cannot fail (REGRESSION-CMD passed at the pre-fix commit 3e972854)

## Before run (worktree at 3e972854)
exit: 0
timed_out: false

### output (last 40 lines)
.                                                                        [100%]
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 4 deselected, 1 warning in 1.95s

## NEW-TESTS-CMD run (worktree at 3e972854)
command: py -3 -m pytest -q tests/test_model_path_reuse.py
exit: 0
timed_out: false

### output (last 40 lines)
.....                                                                    [100%]
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
5 passed, 1 warning in 4.24s
