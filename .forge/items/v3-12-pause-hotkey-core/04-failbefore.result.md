# Fail-before (04) — 2026-12-07T13:36:48.075Z

Item: v3-12-pause-hotkey-core

command: py -3 -m pytest -q tests/test_pause_hotkey.py -k ITEM12_REG
before commit: e87f525fe29b4dc98d60a2bd59b253647b4abfaa
after commit: 782dbf1c8aba31f8c8e623d9a9cf54806af1131d
copied test files: self_test.py, tests/conftest.py, tests/test_packaging.py, tests/test_pause_hotkey.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at e87f525f)
exit: 1
timed_out: false

### output (last 40 lines)
F                                                                        [100%]
================================== FAILURES ===================================
__________ test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG ___________

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-2181/test_pause_hotkey_loads_regist0')
model = <vosk.Model object at 0x0000022AA5571850>

    def test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG(tmp_path, model):
        """REGRESSION: ITEM12_REG - pause_hotkey loads, registers, toggles both
        ways and is unregistered by exit().
    
        Pre-fix `settings.load` drops the unknown `pause_hotkey` key (settings.py
        builds Settings from a fixed key set), so the first assertion fails there.
        """
        path = app_helpers.write_settings(tmp_path / "settings.json",
                                          pause_hotkey="ctrl+alt+p")
        config, errors = settings.load(path)
>       assert dataclasses.asdict(config).get("pause_hotkey") == "ctrl+alt+p"
E       AssertionError: assert None == 'ctrl+alt+p'
E        +  where None = <built-in method get of dict object at 0x0000022AA583CAC0>('pause_hotkey')
E        +    where <built-in method get of dict object at 0x0000022AA583CAC0> = {'commands': [{'phrase': 'discord clip that', 'hotkey': 'alt+c', 'min_confidence': 0.9, 'cooldown_sec': 3, ...}], 'version': 1, 'mic_device': None, 'model_path': 'vosk-model-small-en-us-0.15', ...}.get
E        +      where {'commands': [{'phrase': 'discord clip that', 'hotkey': 'alt+c', 'min_confidence': 0.9, 'cooldown_sec': 3, ...}], 'version': 1, 'mic_device': None, 'model_path': 'vosk-model-small-en-us-0.15', ...} = <function asdict at 0x0000022AA16B13A0>(Settings(commands=[Command(phrase='discord clip that', hotkey='alt+c', min_confidence=0.9, cooldown_sec=3, apps=())], version=1, mic_device=None, model_path='vosk-model-small-en-us-0.15', theme='dark', sound_on_trigger=False))
E        +        where <function asdict at 0x0000022AA16B13A0> = dataclasses.asdict

tests\test_pause_hotkey.py:154: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey.py::test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG
1 failed, 35 deselected, 1 warning in 1.16s

## After run (builder commit 782dbf1c)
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
1 passed, 35 deselected, 1 warning in 1.12s

## NEW-TESTS-CMD run (worktree at e87f525f)
command: py -3 -m pytest -q tests/test_pause_hotkey.py -rf
exit: 1
timed_out: false

### output (last 40 lines)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_pause_hotkey.py::test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[ctrl+alt+p-expected0]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[F9-expected1]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[ctrl+shift+f12-expected2]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[alt+space-expected3]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[pause-expected4]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[scroll lock-expected5]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[win+up-expected6]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[ctrl+page up-expected7]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_accepts_the_documented_combos[CTRL+ALT+P-expected8]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[   ]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[p]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[space]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[ctrl+alt]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[ctrl+bogus]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[ctrl+ctrl+p]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[ctrl+p+q]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[ctrl+]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[7]
FAILED tests/test_pause_hotkey.py::test_parse_pause_hotkey_rejects_the_unusable_combos[5]
FAILED tests/test_pause_hotkey.py::test_a_bare_letter_message_names_the_modifier_rule
FAILED tests/test_pause_hotkey.py::test_global_hotkey_parses_its_hotkey_before_any_thread
FAILED tests/test_pause_hotkey.py::test_global_hotkey_registers_with_norepeat_and_stops_cleanly
FAILED tests/test_pause_hotkey.py::test_a_trigger_that_raises_does_not_kill_the_hotkey_loop
FAILED tests/test_pause_hotkey.py::test_a_refused_registration_reports_a_clean_error
FAILED tests/test_pause_hotkey.py::test_changing_only_pause_hotkey_swaps_the_registration
FAILED tests/test_pause_hotkey.py::test_clearing_pause_hotkey_unregisters_without_error
FAILED tests/test_pause_hotkey.py::test_a_refused_registration_is_reported_not_raised
FAILED tests/test_pause_hotkey.py::test_ensure_settings_ready_registers_the_hotkey_without_a_listener
FAILED tests/test_pause_hotkey.py::test_an_old_file_without_pause_hotkey_loads_it_off
FAILED tests/test_pause_hotkey.py::test_an_invalid_pause_hotkey_is_off_with_one_error[5]
FAILED tests/test_pause_hotkey.py::test_an_invalid_pause_hotkey_is_off_with_one_error[None]
FAILED tests/test_pause_hotkey.py::test_an_invalid_pause_hotkey_is_off_with_one_error[ctrl+bogus]
FAILED tests/test_pause_hotkey.py::test_an_invalid_pause_hotkey_is_off_with_one_error[p]
FAILED tests/test_pause_hotkey.py::test_an_invalid_pause_hotkey_is_off_with_one_error[   ]
36 failed, 1 warning in 1.75s
