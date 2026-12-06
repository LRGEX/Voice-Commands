# Fail-before (08) — 2026-12-06T04:45:46.273Z

Item: v3-01-window-responsiveness

command: py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG
before commit: 8f1f20e21578e47fc77e06e39bc9d4cbb201abf7
after commit: 384502ae28e03ae921684a3056a7c97412afa99f
copied test files: tests/test_ui_shell.py, tests/test_window.py, tests/test_window_responsiveness.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 8f1f20e2)
exit: 1
timed_out: false

### output (last 40 lines)
        with controller._run_lock:
            for index in range(21):
                controller.history.append({"time": float(index),
                                           "phrase": f"phrase {index}",
                                           "hotkey": "alt+c", "confidence": 1.0,
                                           "outcome": "fired"})
        window.drain()
        try:
            map_hidden(window)
            scrollers = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
            assert len(scrollers) == 1, scrollers
            canvas = scrollers[0]._parent_canvas
            box = canvas.bbox("all")
            assert box is not None
            content = box[3]
            view = canvas.winfo_height()
            assert content > view, (content, view)
    
            before = canvas.yview()[0]
            canvas.event_generate("<MouseWheel>", delta=-120, when="now")
            root.update()
            after = canvas.yview()[0]
            moved = (after - before) * content
>           assert moved >= 40, f"one notch moved {moved:.1f} px of content"
E           AssertionError: one notch moved 20.0 px of content
E           assert 20.0 >= 40

tests\test_window_responsiveness.py:164: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_window_responsiveness.py::test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines
1 failed, 13 deselected, 1 warning in 2.66s

## After run (builder commit 384502ae)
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
1 passed, 13 deselected, 1 warning in 2.51s
