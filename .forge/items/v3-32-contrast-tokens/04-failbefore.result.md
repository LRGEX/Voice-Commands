# Fail-before (04) — 2026-12-12T04:27:19.806Z

Item: v3-32-contrast-tokens

command: py -3 -m pytest -q tests/test_v36_contrast.py -k V36_CONTRAST_REG
before commit: f14a202967ee15c299999b7c19496c8af1b62b00
after commit: 00967d47b7d1d8b364251e0594924598b62a77e2
copied test files: tests/test_activity.py, tests/test_app_filter_ui.py, tests/test_commands_cards.py, tests/test_pause_hotkey_recorder.py, tests/test_pause_hotkey_ui.py, tests/test_ui_shell.py, tests/test_v36_contrast.py, tests/test_window.py, tests/test_window_polish.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at f14a2029)
exit: 1
timed_out: false

### output (last 40 lines)
        After the fix every text token clears 4.5:1 on all three surfaces it is
        painted on, in both themes, and a primary button's white label clears it
        on PRIMARY and PRIMARY_HOVER.
        """
        ui_theme = app_helpers.tray_module("ui_theme")
    
        for name in BASE_TEXT_TOKENS:
            colour = token(ui_theme, name)
            for index, theme in themes():
                for surface_name in ("WIN", "SURFACE", "SURFACE_2"):
                    surface = token(ui_theme, surface_name)
>                   assert_aa(colour[index], surface[index],
                              f"{name} on {surface_name} ({theme})")

tests\test_v36_contrast.py:156: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

colour = '#8a919c', surface = '#f6f7f9', label = 'FAINT on WIN (light)'

    def assert_aa(colour, surface, label):
        """Pin one text colour on one surface at WCAG AA's 4.5:1."""
        ratio = contrast(colour, surface)
>       assert ratio >= AA_TEXT, (
            f"{label}: {colour} on {surface} = {ratio:.2f}:1, below AA {AA_TEXT}:1")
E       AssertionError: FAINT on WIN (light): #8a919c on #f6f7f9 = 2.96:1, below AA 4.5:1
E       assert 2.9634177721868147 >= 4.5

tests\test_v36_contrast.py:96: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_contrast.py::test_v36_contrast_REG_every_text_token_meets_aa
1 failed, 5 deselected, 1 warning in 0.72s

## After run (builder commit 00967d47)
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
1 passed, 5 deselected, 1 warning in 0.30s

## NEW-TESTS-CMD run (worktree at f14a2029)
command: py -3 -m pytest -q tests/test_v36_contrast.py
exit: 1
timed_out: false

### output (last 40 lines)
>           assert check("the first paint") == window_module.THEME_LABELS[
                   ^^^^^^^^^^^^^^^^^^^^^^^^
                window.current_theme]

tests\test_v36_contrast.py:344: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

why = 'the first paint'

    def check(why):
        index = mode_index()
        selected = window.theme_selector.get()
        for value in window.theme_selector.cget("values"):
            colour, weight = drawn_segment(window.theme_selector, value)
            if value == selected:
>               assert colour == text[index], f"{why}: {value} draws {colour}"
E               AssertionError: the first paint: Dark draws #9ba2ae
E               assert '#9ba2ae' == '#e9ebf0'
E                 
E                 - #e9ebf0
E                 + #9ba2ae

tests\test_v36_contrast.py:335: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_v36_contrast.py::test_v36_contrast_REG_every_text_token_meets_aa
FAILED tests/test_v36_contrast.py::test_v36_contrast_f20_the_primary_buttons_use_primary
FAILED tests/test_v36_contrast.py::test_v36_contrast_f6_f7_labels_use_the_text_tokens
FAILED tests/test_v36_contrast.py::test_v36_contrast_f7_recent_chip_text_uses_the_text_tokens
FAILED tests/test_v36_contrast.py::test_v36_contrast_f19_the_selected_tab_reads_by_its_text
FAILED tests/test_v36_contrast.py::test_v36_contrast_f37_the_selected_appearance_segment_reads_by_its_text
6 failed, 1 warning in 4.38s
