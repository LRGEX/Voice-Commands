## What changed
- `build_installer.py` (`main()`): derive `app_dir = os.path.dirname(exe)` once; the default setup dir is now `os.path.dirname(app_dir)` (the `--dist` folder). `source_dir` still gets the app folder, so only the setup's location moves. `iscc_args`, `setup_path`, `build_installer` and the `.iss` untouched — root cause confirmed at `build_installer.py:135` exactly as the packet said.
- `tests/test_installer.py`: new fast test `test_main_writes_the_setup_beside_the_app_folder_V204B_REG` — fakes `build_exe.build` (exe under `tmp_path`, never the real `dist\`), `find_iscc`, and `build_installer.build_installer` (records `source_dir`/`output_dir`, writes the stub file `main()` calls `os.path.getsize` on). Three cases: default, explicit `--dist`, explicit `--setup-dir`.
- No doc change needed: `BUILD.md:107-108`, the docstring and the `--setup-dir` help already say `dist\`; the fix makes them true. Slow test not extended (as planned — it passes `output_dir` + a test-unique base to keep the real `dist\` untouched).

## Test radius
- `py -3 -m pytest -q tests/test_installer.py -m "not slow" -k V204B_REG -rf` → **1 failed** before the fix (assertion: output_dir was `...\dist\VoiceCommands`, expected `...\dist`), **1 passed** after.
- `py -3 -m pytest -q tests/test_installer.py -m "not slow" -rf` → 3 passed, 1 deselected.
- `py -3 -m pytest -q -rf` (full suite, once, after the fix) → **262 passed, 2 skipped** in 187 s.
- Tree: only `.forge/**` untracked (runner's bookkeeping); commit `4af7936`.

Side note for the Architect: the stale 65 MB `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` from the buggy run still sits in the app folder and will be swept into the next setup — recommend deleting it (I did not, it's outside this item).

## LESSONS PROPOSED
- `build_exe.build()` returns only the exe path; the resolved `--dist` stays internal, so a caller wanting "the dist folder" must derive `dirname(dirname(exe))` — that derivation is exactly what broke (v2-04b).
- A CLI default that no test exercises is invisible: no test called `build_installer.main()`, so its wiring was unpinned while everything was green; pin `main()` with monkeypatched `build*` (stub the output file, `main()` calls `os.path.getsize`).
- A faked `main()` run must target a temp dir for its output: a first-draft fake wrote into the real (gitignored) `dist\VoiceCommands`, invisible to `git status`.

REGRESSION: test_main_writes_the_setup_beside_the_app_folder_V204B_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_installer.py -k V204B_REG
DONE 4af7936
