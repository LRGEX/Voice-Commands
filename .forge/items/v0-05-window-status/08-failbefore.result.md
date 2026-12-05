# Fail-before (08) — 2026-12-05T00:17:16.808Z

Item: v0-05-window-status

command: py -3 -m pytest -q tests/test_app.py -k ITEM05_REG
before commit: 1ef93316094cbf628b463f78c84896b9eccb1739
after commit: 41e6ca7f2c2096b9563cc5841f9fdae2c2f797b8
copied test files: tests/app_helpers.py, tests/conftest.py, tests/test_app.py, tests/test_tray.py, tests/test_window.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 1ef93316)
exit: 1
timed_out: false

### output (last 40 lines)
        callback this test supplies). A worker thread -- pystray's thread in the app --
        clicks "Open window" (the default item) and starts the listener, so the
        dispatcher notifies the window from ITS thread; then it clicks Exit.
    
        Every Tk-touching window method records an off-main call in `tk_violations`
        and raises, and a subscriber that raises is swallowed into `controller.errors`
        (L20). Both are asserted AFTER `main()` returns, i.e. after the dispatcher
        notified and the main thread drained, so `on_open=window.show` (Tk off the
        tray thread) or a Tk call in `on_state_changed` cannot pass here. `show()` is
        overridden only to record its thread: a test must not map a window.
        """
        app = app_helpers.tray_module("app")
        settings_path = tmp_path / "VoiceCommands" / "settings.json"
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
        controllers, windows, notified, drains, failures = [], [], [], [], []
    
        def make_controller():
            made = app_helpers.make_controller(settings_path, model)
            made.subscribe(lambda: notified.append(threading.current_thread().name))
            controllers.append(made)
            return made
    
>       class RecordingWindow(app.StatusWindow):
                              ^^^^^^^^^^^^^^^^
E       AttributeError: module 'app' has no attribute 'StatusWindow'

tests\test_app.py:115: AttributeError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_app.py::test_the_app_bridge_queues_every_tray_click_ITEM05_REG
1 failed, 2 deselected, 1 warning in 1.02s

## After run (builder commit 41e6ca7f)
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
1 passed, 2 deselected, 1 warning in 1.45s
