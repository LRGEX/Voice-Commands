# Fail-before (04) — 2026-12-05T03:54:47.499Z

Item: v1-01b-mic-picker

command: py -3 -m pytest -q tests/test_mic_picker.py -k MICNAME_REG
before commit: dc073b732470d6f03dbe53abffd146d0620f1330
after commit: bccff1be4e2290531411548481377a2f5cbf637e
copied test files: tests/test_mic_picker.py, tests/test_settings.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at dc073b73)
exit: 1
timed_out: false

### output (last 40 lines)
___ test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG ___

tmp_path = WindowsPath('C:/Users/n1a1b1/AppData/Local/Temp/pytest-of-n1a1b1/pytest-746/test_a_saved_microphone_name_r0')

    def test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG(tmp_path):
        """REGRESSION: MICNAME_REG - a saved NAME is loaded and resolved at start.
    
        A settings.json holding a real MME device name must load with no error and
        keep the name; the run's audio source then opens that name's INDEX, never the
        name itself: `sd.query_devices("<name>")` raises "Multiple input/output
        devices found" here (4 host APIs list the same mic), and a WASAPI index
        cannot open 16000 Hz at all.
        """
        inputs = mme_inputs()
        if not inputs:
            pytest.skip("this PC has no input device")
        index, name = inputs[-1]              # a real MME mic, not the Sound Mapper
        path = write_settings(tmp_path / "settings.json", mic_device=name)
    
        config, errors = settings.load(path)
    
>       assert errors == []
E       AssertionError: assert ['mic_device ... the default'] == []
E         
E         Left contains one more item: 'mic_device must be an integer device index or null, using the default'
E         Use -v to get more diff

tests\test_mic_picker.py:166: AssertionError
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_mic_picker.py::test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG
1 failed, 18 deselected, 1 warning in 0.55s

## After run (builder commit bccff1be)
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
1 passed, 18 deselected, 1 warning in 0.42s
