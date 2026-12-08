# Fail-before (04) — 2026-12-08T17:44:28.244Z

Item: v3-26-self-update-ui

command: py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG
before commit: 47279accc0870c05365f5d45f2ce6e6cad367a32
after commit: 130084a3ede113f1eb889cbf6bafb38316f98906
copied test files: tests/test_self_update_ui.py, tests/test_settings_tab.py, tests/test_v33_polish.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 47279acc)
exit: 1
timed_out: false

### output (last 40 lines)
        """REGRESSION: V326_REG -- Settings and Activity show the available update,
        the download progress renders, and Update tears the app down cleanly.
    
        Both pre-fix observables already exist and fail on the old tree:
        `window.settings_titles` has no UPDATES card and `window.banner_texts` is
        empty while the controller reports "available".
        """
        window, controller, state, folder = updates
        state["mode"] = "available"
        state["installed"] = True
        state["latest"] = "v9.9.9"
        state["halfway"].clear()
        state["release"].clear()
        state["launched"].clear()
        state["calls"].clear()
        state["exited"].clear()
    
        # The card order is the pre-fix-failing observable (no handler yet in a
        # before-tree, so drive the controller's OWN check there).
>       assert [label.cget("text") for label in window.settings_titles] == \
            CARD_TITLES
E       AssertionError: assert ['MICROPHONE'...KUP', 'ABOUT'] == ['MICROPHONE'...TES', 'ABOUT']
E         
E         At index 3 diff: 'ABOUT' != 'UPDATES'
E         Right contains one more item: 'ABOUT'
E         Use -v to get more diff

tests\test_self_update_ui.py:183: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_self_update_ui.py::test_V326_REG_the_updates_card_and_banner_drive_a_clean_install
1 failed, 4 deselected, 1 warning in 2.97s

## After run (builder commit 130084a3)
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
1 passed, 4 deselected, 1 warning in 4.27s
