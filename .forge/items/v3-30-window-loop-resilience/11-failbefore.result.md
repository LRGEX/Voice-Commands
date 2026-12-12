# Fail-before (11) — 2026-12-12T01:04:12.832Z

Item: v3-30-window-loop-resilience

command: py -3 -m pytest -q tests/test_window_loop_resilience.py -k VC330G_REG
before commit: 20b36aece7d03492ac25c982a94eb69b7ef6f2cc
base: correction round 1: base 20b36aec
after commit: 40e90b5d75eff20ecc7c675966eeba27311cec74
copied test files: tests/test_window_loop_resilience.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 20b36aec)
exit: 1
timed_out: false

### output (last 40 lines)
                        show_request.request_show(show_name)
                        app_helpers.wait_until(
                            lambda: len(windows[0].shown_from) >= expected, timeout=3)
                finally:
                    self.on_exit()
    
            def stop(self):
                pass
    
        monkeypatch.setattr(app, "AppController", make_controller)
        monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
        monkeypatch.setattr(app, "TrayIcon", RecordingTray)
    
        code = app.main(start_listening=False, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name)
    
        assert code == 0
        assert windows, "app.main() did not build the window"
        window = windows[0]
>       assert window.shown_from == ["MainThread", "MainThread"], \
            f"a second start was ignored after the first: {window.shown_from}"
E       AssertionError: a second start was ignored after the first: ['MainThread']
E       assert ['MainThread'] == ['MainThread', 'MainThread']
E         
E         Right contains one more item: 'MainThread'
E         Use -v to get more diff

tests\test_window_loop_resilience.py:463: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_loop_resilience.py::test_every_second_start_asks_the_window_to_show_VC330G_REG
1 failed, 7 deselected, 1 warning in 7.00s

## After run (builder commit 40e90b5d)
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
1 passed, 7 deselected, 1 warning in 3.81s

## NEW-TESTS-CMD run (worktree at 20b36aec)
command: py -3 -m pytest -q tests/test_window_loop_resilience.py
exit: 1
timed_out: false

### output (last 40 lines)
                        show_request.request_show(show_name)
                        app_helpers.wait_until(
                            lambda: len(windows[0].shown_from) >= expected, timeout=3)
                finally:
                    self.on_exit()
    
            def stop(self):
                pass
    
        monkeypatch.setattr(app, "AppController", make_controller)
        monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
        monkeypatch.setattr(app, "TrayIcon", RecordingTray)
    
        code = app.main(start_listening=False, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name)
    
        assert code == 0
        assert windows, "app.main() did not build the window"
        window = windows[0]
>       assert window.shown_from == ["MainThread", "MainThread"], \
            f"a second start was ignored after the first: {window.shown_from}"
E       AssertionError: a second start was ignored after the first: ['MainThread']
E       assert ['MainThread'] == ['MainThread', 'MainThread']
E         
E         Right contains one more item: 'MainThread'
E         Use -v to get more diff

tests\test_window_loop_resilience.py:463: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_loop_resilience.py::test_every_second_start_asks_the_window_to_show_VC330G_REG
1 failed, 7 passed, 1 warning in 16.71s
