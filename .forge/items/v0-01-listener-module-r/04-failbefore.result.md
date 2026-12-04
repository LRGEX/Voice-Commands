# Fail-before (04) — 2026-12-04T20:55:14.006Z

Item: v0-01-listener-module-r

command: py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG
before commit: 3e78a61fbe274e305e962ef4fbe363a1b502faec
after commit: ca3e0b30ac23964dd95415581e3b218f02547032
copied test files: tests/conftest.py, tests/fixtures/make_fixtures.ps1, tests/fixtures/other.wav, tests/fixtures/phrase.wav, tests/fixtures/phrase_twice.wav, tests/test_listener.py
not copied (not a test file): -

verdict: fail-before ok (NEW-CODE: before did not build: ModuleNotFoundError)

## Before run (worktree at 3e78a61f)
exit: 4
timed_out: false

### output (last 40 lines)
ImportError while loading conftest 'C:\Users\n1a1b1\AppData\Local\Temp\forge-failbefore-wNHU7r\w\tests\conftest.py'.
tests\conftest.py:14: in <module>
    from listener import MODEL_PATH
E   ModuleNotFoundError: No module named 'listener'

## After run (builder commit ca3e0b30)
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
1 passed, 5 deselected, 1 warning in 0.63s
