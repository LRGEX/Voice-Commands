# Fail-before (05) — 2026-12-05T12:57:52.882Z

Item: v2-00b-test-hygiene

command: py -3 -m pytest -q tests/test_quit.py -k VC200B_REG
before commit: 85f840c45771c800fb3f9e03485c299cccfd2f9c
after commit: 87e804cece3fd4abed9bbb3429a8372f68c4e78c
copied test files: tests/test_app.py, tests/test_controller.py, tests/test_lock.py, tests/test_quit.py, tests/test_self_test.py
not copied (not a test file): conftest.py

verdict: fail-before ok

## Before run (worktree at 85f840c4)
exit: 1
timed_out: false

### output (last 40 lines)
        The production event name belongs to the user's running app. A test that holds
        a handle to it keeps the object alive, so a `--quit` probe never sees it gone
        and the installer cannot prove the app finished (L46). The suite-wide guard
        refuses the production name BEFORE the Win32 call. This is the canary: it never
        signals anything -- if the guard regresses, the call leaves only a handle,
        which is closed here at once (create/open + close neither signals nor removes
        the user's event, L42).
        """
        import quit_request
    
        def refused(call):
            """True when the guard refused `call`; a real handle is closed instead."""
            try:
                handle = call()
            except AssertionError as error:
                assert "production quit event" in str(error), error
                return True
            quit_request.close(handle)     # L42: a regressed guard must not leak it
            return False
    
>       assert refused(quit_request.create) is True, \
            "a test may create the user's real quit event"
E       AssertionError: a test may create the user's real quit event
E       assert False is True
E        +  where False = <function test_a_test_may_not_touch_the_production_quit_event_VC200B_REG.<locals>.refused at 0x000001588B4D6D40>(<function create at 0x000001588C6331A0>)
E        +    where <function create at 0x000001588C6331A0> = <module 'quit_request' from 'C:\\Users\\n1a1b1\\AppData\\Local\\Temp\\forge-failbefore-Enl2Q7\\w\\quit_request.py'>.create

tests\test_quit.py:193: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_quit.py::test_a_test_may_not_touch_the_production_quit_event_VC200B_REG
1 failed, 2 deselected, 1 warning in 0.38s

## After run (builder commit 87e804ce)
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
1 passed, 2 deselected, 1 warning in 0.21s
