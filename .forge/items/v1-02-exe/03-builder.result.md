Everything is committed and the tree is clean. Here is the report.

## What changed

- **`listener.py`** — new public `app_dir()` (the .exe's folder when `sys.frozen`/`sys.executable`, else the source folder) and `resolve_model_path()` (absolute kept, relative joined to `app_dir()`); `Listener.__init__` resolves `model_path` (root cause: it stored the settings string verbatim and `Model(self.model_path)` then resolved it against the cwd).
- **`controller.py`** — `_load_model_in_background` loads `Model(resolve_model_path(model_path))` (the tray app's shared load had the same cwd dependency). `settings.json` still stores `model_path` relative.
- **`self_test.py`** (new) — `run_self_test(settings_path, report_path)`: per-check OK/FAIL lines (imports incl. `keyboard` un-hooked, read-only settings, model via the resolver, grammar recognizer, `sd.query_devices()` with no stream, withdrawn-and-destroyed CTk root + `gc.collect()`, pystray icon image, never `run()`), `RESULT: ok|failed`, writes `--report` (a windowed .exe has `sys.stdout = None`), exit 1 on any failure; creates no settings file.
- **`app.py`** — `--self-test` / `--settings` / `--report`, branched **above** `instance_lock.InstanceLock`, lazily importing `self_test`.
- **`build_exe.py`** (new) — `py -3 -m PyInstaller` one-folder, `--windowed`, `--name VoiceCommands`, `--collect-all vosk`, the measured `--exclude-module` list, then `shutil.copytree` of the model beside the exe; every option has its pyinstaller.org URL in the docstring. `--dist/--work/--spec/--model` for a tmp build.
- **`BUILD.md`** (new), **`pytest.ini`** (`slow` marker), **`.gitignore`** (`build/`, `dist/`).
- Tests: `tests/test_model_path.py` (+4: source, frozen, absolute, foreign-cwd regression), `tests/test_self_test.py` (new: CLI from a foreign cwd with `APPDATA` pointed at tmp, both lock orders with a test-unique mutex, env-gated slow frozen build), `tests/test_settings.py` + `tests/test_startup_bats.py` follow the now-absolute `Listener.model_path` / the new local module.

## Test radius

| command | result |
|---|---|
| `py -3 -m pytest -q tests/test_model_path.py` | 7 passed |
| `py -3 -m pytest -q tests/test_self_test.py` | 2 passed, 1 skipped |
| `py -3 -m pytest -q tests/test_model_path.py tests/test_settings.py tests/test_listener.py tests/test_controller.py` | 63 passed |
| `py -3 -m pytest -q tests/test_self_test.py tests/test_startup_bats.py tests/test_app.py tests/test_lock.py` | 18 passed, 1 skipped |
| `py -3 -m pytest -q` | **158 passed, 1 skipped** (the slow one) |
| `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow -s` | **1 passed in 30.4 s**, `frozen dist: 177 MB` |

Slow test output: `1 passed, 158 deselected` — the built `VoiceCommands.exe --self-test --settings <tmp> --report <tmp>`, started from another cwd, exit 0 and all 7 checks OK; build (cache cleared) + 68 MB model copy + run took ~30 s wall. No failures at the pre-fix commit to report (no failing test outside the item).

## DOCS FOR ARCHITECT (CLAUDE.md, not edited)

Files list, after the `window.py` entry:
- `self_test.py`: `app.py --self-test [--settings PATH] [--report PATH]` loads every part once (imports, READ-ONLY settings, the Vosk model through `listener.resolve_model_path`, the command grammar, `sounddevice.query_devices()` with no stream, a withdrawn CustomTkinter root, the pystray icon image), shows no window, opens no mic, presses no key, writes no settings file, and runs BEFORE the single-instance lock (works while the tray app runs). A windowed .exe has no stdout, so `--report` is the evidence; any FAIL exits 1.
- `build_exe.py` + `BUILD.md`: one-folder windowed PyInstaller build → `dist\VoiceCommands\VoiceCommands.exe` with the model copied beside it (measured 177 MB, ~30 s); `build/`/`dist/` gitignored; `pytest.ini` registers the `slow` marker; the frozen check is `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`.
- `listener.app_dir()` / `resolve_model_path()`: a relative `model_path` resolves against the .exe's folder when frozen (`sys.frozen`/`sys.executable`), else the source folder — never the cwd. settings.json keeps `model_path` relative.
- Pending task 4 is partly done: the .exe exists, but Start.bat / the autostart VBS still start `pyw -3 app.py` (out of scope; the user decides).

## LESSONS PROPOSED

- PyInstaller 6 onedir: `--add-data "src;."` lands in `_internal/`, never beside the .exe — a runtime folder the app looks up in its own folder needs a post-build `copytree` (measured again here).
- `--collect-all vosk` alone is 267 MB because `vosk → tqdm → tqdm.std → pandas` drags scipy/matplotlib/fsspec/pydantic in; excluding those gives 177 MB *with* the 68 MB model and the frozen self-test still passes.
- A `--windowed` exe has `sys.stdout = None` and `print()` there is a silent no-op, so a frozen self-test's only usable evidence is its `--report` file.
- Pointing a test subprocess's `APPDATA` at tmp also moves `site.USER_SITE`, so `--user` packages vanish (`No module named 'keyboard'`); add `PYTHONPATH=site.getusersitepackages()`.

REGRESSION: tests/test_model_path.py::test_listener_model_path_is_the_app_folder_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_model_path.py -k app_folder_REG
DONE f34b773
