# Fail-before (04) — 2026-12-04T21:15:59.211Z

Item: v0-03-multi-command

command: py -3 -m pytest -q tests/test_multi_command.py -k ITEM03_REG
before commit: 0b6530fa0d1517935ef40be1016f534768b9ee7c
after commit: 8cd51905c42f89a30e5fae5ea428c43dbb16f375
copied test files: tests/conftest.py, tests/fixtures/make_fixtures.ps1, tests/fixtures/phrase_b.wav, tests/fixtures/phrase_then_b.wav, tests/test_listener.py, tests/test_multi_command.py, tests/test_settings.py
not copied (not a test file): -

verdict: fail-before ok

## Before run (worktree at 0b6530fa)
exit: 1
timed_out: false

### output (last 40 lines)
E                                                                        [100%]
=================================== ERRORS ====================================
_ ERROR at setup of test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey _

    @pytest.fixture(scope="session")
    def model():
        """The real Vosk model, loaded once (~0.5 s) for the whole session."""
>       return Model(MODEL_PATH)
               ^^^^^^^^^^^^^^^^^

tests\conftest.py:48: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <vosk.Model object at 0x000002759CA3E750>
model_path = 'vosk-model-small-en-us-0.15', model_name = None, lang = None

    def __init__(self, model_path=None, model_name=None, lang=None):
        if model_path is not None:
            self._handle = _c.vosk_model_new(model_path.encode("utf-8"))
        else:
            model_path = self.get_model_path(model_name, lang)
            self._handle = _c.vosk_model_new(model_path.encode("utf-8"))
        if self._handle == _ffi.NULL:
>           raise Exception("Failed to create a model")
E           Exception: Failed to create a model

..\..\..\..\Roaming\Python\Python312\site-packages\vosk\__init__.py:57: Exception
============================== warnings summary ===============================
..\..\..\..\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
ERROR tests/test_multi_command.py::test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey
8 deselected, 1 warning, 1 error in 0.21s
ERROR (VoskAPI:Model():model.cc:122) Folder 'vosk-model-small-en-us-0.15' does not contain model files. Make sure you specified the model path properly in Model constructor. If you are not sure about relative path, use absolute path specification.

## After run (builder commit 8cd51905)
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
1 passed, 8 deselected, 1 warning in 0.75s
