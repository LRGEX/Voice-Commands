# Fail-before (04) — 2026-12-06T05:56:37.642Z

Item: v3-01-window-responsiveness-r

command: py -3 -m pytest -q tests/test_window_responsiveness.py -k V3_01_CONSTRUCT_REG
before commit: 9f4fc2a9f6fd6dd4ce5965a4efb3711207c15351
after commit: a22738caa71eeba5b2976538e5e697d5656f3df7
copied test files: tests/test_window.py, tests/test_window_responsiveness.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 9f4fc2a9)
exit: 1
timed_out: false

### output (last 40 lines)
                    if not own_root:
                        # A shared root that is already visible must be hidden by
                        # the constructor too. MAPPED only transparent off-screen:
                        # both are checked before deiconify (the mapping rule).
                        shared_root.geometry("480x660+32000+32000")
                        shared_root.attributes("-alpha", 0.0)
                        assert float(shared_root.attributes("-alpha")) == 0.0
                        assert "+32000+32000" in shared_root.wm_geometry()
                        shared_root.deiconify()
                        shared_root.update()
                        assert shared_root.wm_state() == "normal"
                        assert shared_root.winfo_x() >= shared_root.winfo_screenwidth()
                    built = window_module.StatusWindow(
                        controller, root=None if own_root else shared_root)
                    made.append((built, own_root))
                    state, ismapped, alpha = seen[-1]
                    assert built.current_theme == mode
>                   assert (state, ismapped) == ("withdrawn", 0), (
                        mode, own_root, seen[-1])
E                       AssertionError: ('dark', True, ('normal', 0, '1.0'))
E                       assert ('normal', 0) == ('withdrawn', 0)
E                         
E                         At index 0 diff: 'normal' != 'withdrawn'
E                         Use -v to get more diff

tests\test_window_responsiveness.py:199: AssertionError
---------------------------- Captured stdout call -----------------------------
tk init retry 1/5: TclError('Can\'t find a usable init.tcl in the following directories: \n    {C:\\Program Files\\Python312\\tcl\\tcl8.6}\n\nC:/Program Files/Python312/tcl/tcl8.6/init.tcl: couldn\'t read file "C:/Program Files/Python312/tcl/tcl8.6/init.tcl": No error\ncouldn\'t read file "C:/Program Files/Python312/tcl/tcl8.6/init.tcl": No error\n    while executing\n"source {C:/Program Files/Python312/tcl/tcl8.6/init.tcl}"\n    ("uplevel" body line 1)\n    invoked from within\n"uplevel #0 [list source $tclfile]"\n\n\nThis probably means that Tcl wasn\'t installed properly.\n')
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_responsiveness.py::test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap
1 failed, 17 deselected, 1 warning in 2.16s

## After run (builder commit a22738ca)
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
1 passed, 17 deselected, 1 warning in 3.59s
