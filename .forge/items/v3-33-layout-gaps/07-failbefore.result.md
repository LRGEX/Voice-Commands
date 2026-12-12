# Fail-before (07) — 2026-12-12T06:35:47.331Z

Item: v3-33-layout-gaps

command: py -3 -m pytest -q tests/test_v36_layout.py -k V336_REG
before commit: 59d883d0532a8d42eed10bbc3c18661f40aab51b
base: correction round 1: base 59d883d0
after commit: bfb28a9b19605a97cc60447a209e5b5452083544
copied test files: tests/test_v36_layout.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 59d883d0)
exit: 1
timed_out: false

### output (last 40 lines)
        controller = app_helpers.make_controller(path, model)
        window = windows(controller)
        try:
            open_settings(window)
            window.drain()
            window.root.update_idletasks()
    
            # F17 -- ONE right-aligned control column, the same width on every row,
            # read from the LIVE geometry (grid_bbox / winfo_x), never from the
            # configured minsize/sticky: a trailing column that only one row owned
            # moved the pause field 48 design px left while `sticky="e"` still read
            # as "right-aligned" (audit r2).
            frames = {key: window.setting_rows[key][0].master
                      for key in ("autostart", "sound", "appearance",
                                  "pause_hotkey")}
            columns = {}
            for key, row in frames.items():
                column = row.grid_bbox(1, 0)
                trailing = [row.grid_bbox(index, 0) for index in range(2, 5)]
>               assert [box[2] for box in trailing] == [0, 0, 0], (
                    f"{key} still keeps a column right of its control: {trailing}")
E                   AssertionError: pause_hotkey still keeps a column right of its control: [(170, 0, 0, 35), (170, 0, 60, 35), (230, 0, 0, 35)]
E                   assert [0, 60, 0] == [0, 0, 0]
E                     
E                     At index 1 diff: 60 != 0
E                     Use -v to get more diff

tests\test_v36_layout.py:131: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_layout.py::test_V336_REG_layout_gaps_are_closed - Asser...
1 failed, 4 deselected, 1 warning in 3.33s

## After run (builder commit bfb28a9b)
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
1 passed, 4 deselected, 1 warning in 3.98s
