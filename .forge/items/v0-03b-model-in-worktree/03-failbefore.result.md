# Fail-before (03) — 2026-12-04T21:27:55.147Z

Item: v0-03b-model-in-worktree

command: py -3 -m pytest -q tests/test_model_path.py -k test_model_path_ROOT_worktree_falls_back_to_main_checkout_REG
before commit: df82a2cbc68419b9c14a26f8bb5801b8c50aa0e9
after commit: c6a7e81ec7483814befc50e2d5b550867e9f1e93
copied test files: tests/conftest.py, tests/test_model_path.py
not copied (not a test file): -

verdict: fail-before ok (NEW-CODE: before did not build: ModuleNotFoundError)

## Before run (worktree at df82a2cb)
exit: 4
timed_out: false

### output (last 40 lines)
ImportError while loading conftest 'C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-HAuRaZ\w\tests\conftest.py'.
tests\conftest.py:14: in <module>
    from model_locator import model_path
E   ModuleNotFoundError: No module named 'model_locator'

## After run (builder commit c6a7e81e)
exit: 0
timed_out: false

### output (last 40 lines)
.                                                                        [100%]
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 2 deselected, 1 warning in 0.33s
