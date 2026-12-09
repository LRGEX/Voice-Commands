# Fail-before (04) — 2026-12-09T02:12:20.084Z

Item: v3-29-model-path-reuse

command: py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG
before commit: 263da5f80e4a6c83d202975076c59a99fffca584
after commit: caa23f6604f74d0999bff3aa9cc4efe9007ca6d5
copied test files: tests/test_model_path_reuse.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 263da5f8)
exit: 1
timed_out: false

### output (last 40 lines)
____________ test_a_load_for_another_path_is_never_reused_V329REG _____________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2971/test_a_load_for_another_path_i0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x00000282E291E1E0>

    def test_a_load_for_another_path_is_never_reused_V329REG(tmp_path, monkeypatch):
        """A request for B while A loads must end with B held, never A (the REGRESSION)."""
        controller_module = app_helpers.tray_module("controller")
        controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
        a, b = str(tmp_path / "A"), str(tmp_path / "B")
        fake.blocking.add(a)
        try:
            first = controller._request_model(a)
            assert fake.started[a].wait(5.0), "A's load never began"
            second = controller._request_model(b)
            assert second is first, "a second vcv-model thread was started"
            fake.release(a)
            assert wait_for_model_outcome(controller), "no load outcome"
>           assert controller.model.tag == b
E           AssertionError: assert 'C:\\Users\\n...er_path_i0\\A' == 'C:\\Users\\n...er_path_i0\\B'
E             
E             Skipping 86 identical leading characters in diff, use -v to show
E             - r_path_i0\B
E             ?           ^
E             + r_path_i0\A
E             ?           ^

tests\test_model_path_reuse.py:84: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_model_path_reuse.py::test_a_load_for_another_path_is_never_reused_V329REG
1 failed, 4 deselected, 1 warning in 0.98s

## After run (builder commit caa23f66)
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
1 passed, 4 deselected, 1 warning in 0.36s

## NEW-TESTS-CMD run (worktree at 263da5f8)
command: py -3 -m pytest -q tests/test_model_path_reuse.py
exit: 1
timed_out: false

### output (last 40 lines)
        controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
        a, b = str(tmp_path / "A"), str(tmp_path / "B")
        fake.blocking.add(a)
        returned = {}
    
        def load():
            returned["model"] = controller._load_model(b)
    
        try:
            controller._request_model(a)
            assert fake.started[a].wait(5.0), "A's load never began"
            waiter = threading.Thread(target=load, name="vcv-test-load", daemon=True)
            waiter.start()
            fake.release(a)                        # A's result is superseded by B
            waiter.join(10.0)
            assert not waiter.is_alive(), "the B request never returned"
>           assert returned["model"].tag == b
E           AssertionError: assert 'C:\\Users\\n..._new_path0\\A' == 'C:\\Users\\n..._new_path0\\B'
E             
E             Skipping 86 identical leading characters in diff, use -v to show
E             - new_path0\B
E             ?           ^
E             + new_path0\A
E             ?           ^

tests\test_model_path_reuse.py:132: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_model_path_reuse.py::test_a_load_for_another_path_is_never_reused_V329REG
FAILED tests/test_model_path_reuse.py::test_a_failed_load_for_another_path_is_not_reported
FAILED tests/test_model_path_reuse.py::test_load_model_for_a_new_path_returns_that_path
3 failed, 2 passed, 1 warning in 0.56s
