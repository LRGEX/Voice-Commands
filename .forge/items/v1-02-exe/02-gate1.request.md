# Gate 1 request — item v1-02-exe (2026-12-05T04:32:28.149Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Investigation complete (repo untouched — `git status --porcelain` identical before/after; all builds in OS temp).

ITEM / TIER
v1-02-exe — PyInstaller one-folder tray build, bundled model, `--self-test`. KIND code. TIER 1.

SYMPTOM
Not a defect; capability gap, as stated. Three measured pieces of the gap:
- `cd /tmp/vcv-cwd-probe && py -3 -c "Model('vosk-model-small-en-us-0.15')"` → `ERROR (VoskAPI:Model():model.cc:122) Folder 'vosk-model-small-en-us-0.15' does not contain model files` + `FAILED Exception Failed to create a model`. A foreign cwd cannot find the repo model.
- `py -3 app.py --self-test --settings … --report …` → `app.py: error: unrecognized arguments`, **exit 2** (measured in the repo).
- No `build_exe.py`, no `BUILD.md`, no `build/`/`dist/` in `.gitignore` (`cat .gitignore`), no `pytest.ini`.

ROOT CAUSE
Claim A — the model folder is resolved against the **cwd**, at two Model() call sites (MEASURED):
- `listener.py:203` `self.model_path = model_path` → `listener.py:210` `Model(self.model_path)` (console wrapper `discord_clip_voice.py:32` and any production start reach this);
- `controller.py:359` `model = Model(model_path)` (`_load_model_in_background`, the tray app's shared model).
  `Listener(MODEL_PATH).model_path` is the literal `'vosk-model-small-en-us-0.15'`, `os.path.isdir(...)` False from a tmp cwd (measured). `MODEL_PATH` is `listener.py:56`; `settings.py:49/209` keep it relative (and `window.py:724` writes `state["model_path"]` back on Save — so resolution must NOT happen in `settings.load()`).
Claim B — no self-test surface: `app.py:96-102` has `--paused`/`--show` only; `app.py:40-42` takes `InstanceLock` as its first act (self-test must branch above it).
Claim C — the build is feasible and its size/needs are now known (MEASURED, scratch probe in temp, real Vosk model + DLLs, `--onedir --console --collect-all vosk`): frozen run → `import vosk`, `Model` 0.46 s, KaldiRecognizer grammar, `sd.query_devices()` 39, withdrawn CTk root `mapped=0`, pystray icon image → **ALL OK, exit 0**. `--add-data "marker.txt;."` lands in `_internal/marker.txt` (NOT next to the exe), so the model must be copy-tree'd after the build. `pyinstaller-hooks-contrib` already ships `hook-sounddevice.py` (collects `_sounddevice_data/portaudio-binaries`, 2.0 MB frozen), `hook-customtkinter.py`, `hook-pystray.py`. Untrimmed dist 267 MB (`vosk/` 52 MB: `libvosk.dll` 26 MB + `libstdc++-6.dll` 26 MB), cold build 2 m 18 s, because `vosk/__init__.py` imports `tqdm` → `tqdm.std → pandas` (graph edge measured) → scipy/matplotlib/fsspec/pydantic. With `--exclude-module pandas numpy scipy matplotlib pytest _pytest fsspec pydantic pydantic_core jinja2 pygments`: **112 MB**, 25 s warm, frozen probe still ALL OK; +68 MB model = 179 MB. A windowed exe has `sys.stdout = None`, and `print()` with stdout None is a silent no-op (measured: no output, no exception).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: add `os`/`sys`; public `app_dir()` (frozen via `getattr(sys,"frozen",False)` → `dirname(abspath(sys.executable))`, else `dirname(abspath(__file__))`) and `resolve_model_path(path)` (`isabs` → unchanged, else join with `app_dir()`). Call it at `listener.py:203` (assign `self.model_path = resolve_model_path(model_path)`) **and** `controller.py:359` (`Model(resolve_model_path(model_path))`). Leave `settings.load()`/`Settings.model_path` as stored.
- New `self_test.py`: `run_self_test(settings_path=None, report_path=None) -> int`; checks imports, `settings.load` (given path only), model via the resolver, `KaldiRecognizer` with `<active phrases> + ["[unk]"]`, `sd.query_devices()` (no stream), withdrawn `customtkinter.CTk` (`winfo_ismapped()` 0, then `destroy()` + `gc.collect()` — L33), `pystray` icon from `tray.icon_image` (never `run()`); one `OK <name>` / `FAIL <name>: <err>` line each, final `RESULT: ok|failed`, report written to the file even on failure, `print` guarded by `sys.stdout is not None`, exit 1 on any failure.
- `app.py`: `main(..., self_test=False, settings_path=None, report_path=None)` with the branch **above** `app.py:42` (`InstanceLock`), `--self-test/--settings/--report` in `_parse_args`; import `self_test` lazily inside the branch (avoid the `app`↔`self_test` cycle). PyInstaller options to cite in `build_exe.py`: `--onedir`, `--windowed`, `--name`, `--collect-all`, `--exclude-module`, `--distpath/--workpath/--specpath` (all `https://pyinstaller.org/en/stable/usage.html#cmdoption-*`), `sys.frozen`/`sys.executable` (`https://pyinstaller.org/en/stable/runtime-information.html`), docs note that onedir content lives in `_internal/` in 6.x.
- `build_exe.py` (new): `subprocess.run([sys.executable, "-m", "PyInstaller", …])` (`--noconfirm --clean --onedir --windowed --name VoiceCommands --collect-all vosk` + the measured `--exclude-module` list + `--dist`/`--work` overrides for the tmp build), then `shutil.copytree` the model into `dist/VoiceCommands/` (copy only). `.gitignore` += `build/`, `dist/`; `pytest.ini` registers `slow`.
- REGRESSION: `tests/test_model_path.py::test_listener_model_path_is_the_app_folder_REG` — `monkeypatch.chdir(tmp_path)`; `Listener(model_path=MODEL_PATH).model_path == str(REPO_ROOT/MODEL_PATH)` (pre-fix returns the relative string → plain assertion failure, no model load, worktree-safe). Functional proof of "finds it": `tests/test_self_test.py::test_cli_self_test_runs_from_a_foreign_cwd` (`sys.executable app.py --self-test --settings <tmp> --report <tmp>`, `cwd=tmp_path`, `env APPDATA=<tmp>` → exit 0, no `FAIL`, model check OK, no `VoiceCommands` dir under the tmp APPDATA). Lock ordering: `test_self_test_runs_before_the_lock` — both orders with `unique_lock_name` (free, then held): `assert "self_test" in inspect.signature(app.main).parameters` first, then `app.main(self_test=True, lock_name=…, settings_path=…, report_path=…)` → 0, report exists, no "already running". `test_frozen_self_test` marked `slow` + `skipif(os.environ.get("VCV_BUILD_TEST")!="1")`, plain `skip` pre-fix. Run: `py -3 -m pytest -q` (builder also once with `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`).
- Must stay green: `tests/test_model_path.py tests/test_listener.py tests/test_controller.py tests/test_commands_editor.py` (patches `controller.Model`, asserts call COUNT only), `tests/test_app.py tests/test_lock.py tests/test_settings.py`, then the full 152.

ALTERNATIVES CONSIDERED
- Resolve once in `settings.load()`: rejected — the editor's Save (`window.py:724`) round-trips `state["model_path"]`, so settings.json would gain an absolute path (exe folder frozen into the user's file, and the source checkout and the exe would fight over it).
- Resolve only at the Model() call sites, leaving `Listener.model_path` raw: rejected — the only fail-before-safe proof would be a real model load, and the runner's worktree has no model (the test would skip ⇒ vacuous).
- Ship the model with `--add-data "vosk-model-small-en-us-0.15;vosk-model-small-en-us-0.15"`: rejected by measurement — it lands in `_internal/`, not beside the .exe (`dist4/Probe4/_internal/marker.txt`).

RISK / BLAST RADIUS
`Listener.model_path` becomes absolute (only `run()` reads it; the controller's cache keys on `config.model_path`, unaffected). `app.main`/`_parse_args` gain defaulted kwargs/flags only — `test_app.py`/`test_lock.py` call sites stay valid. Settings must keep the relative `model_path` on disk. New `pytest.ini` changes nothing in default collection (the slow test is env-gated). Must NOT change: recognition (grammar/confidence/cooldown/cooldown-per-command), `vosk-model-small-en-us-0.15/` (copy only), the mutex name, Start.bat/the VBS (out of scope), one-file mode.

QUESTION FOR ARCHITECT
Ship the trimmed build (measured 179 MB total, frozen probe ALL OK) or the plain one (measured 335 MB, same behaviour)? My recommendation: trimmed, because the builder's slow build test re-verifies the frozen exe end-to-end; if any check fails there, drop the exclusion list.

## LESSONS PROPOSED
- PyInstaller 6 onedir: `--add-data "src;."` lands in `_internal/`, never beside the .exe (measured `dist4/Probe4/_internal/marker.txt`) — the Vosk model needs a post-build `copytree`.
- `--collect-all vosk` alone gives 267 MB because `vosk/__init__.py` imports `tqdm`, whose `std` imports pandas (graph edge `tqdm.std -> pandas`), dragging scipy/matplotlib/fsspec/pydantic; excluding pandas/numpy/scipy/matplotlib → 112 MB and the frozen probe still loads the model, builds the grammar, lists devices, creates a withdrawn CTk root and a pystray image.
- No flags are needed for sounddevice/customtkinter/pystray: pyinstaller-hooks-contrib ships `hook-sounddevice.py` (collects `_sounddevice_data/portaudio-binaries`, 2.0 MB frozen), `hook-customtkinter.py`, `hook-pystray.py` (measured paths).
- vosk's native DLLs work frozen because `open_dll()` loads from `dirname(vosk.__file__)` (vosk/__init__.py:22-31) and `--collect-all vosk` puts `libvosk.dll` + libstdc++/libgcc/libwinpthread in `_internal/vosk/`.
- A `--windowed` exe has `sys.stdout = None` and `print()` is a silent no-op there (measured): the self-test's only real evidence is its `--report` file.
- `[runner]` A new test file that imports a NEW product module fails collection (a load error) in the fail-before worktree; assert `inspect.signature`/`getattr` inside the test body instead, so the pre-fix failure stays an assertion.

## Item

ITEM: v1-02 exe — a PyInstaller one-folder build of the tray app (`VoiceCommands.exe`, no console) with the Vosk model beside it, a build script, and a `--self-test` that proves the frozen app loads every part without opening the mic or showing a window
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.2 + Design intake I8 ("also do the exe you have approval"), I9 ("everything moves to the exe"), I10 (model bundled, per-user app layout, "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only through Python (`Start.bat` → `pyw -3 app.py`) and needs Python + 6 pip packages on the PC. The user
approved an .exe build (roadmap v1.2, one-folder).

FACTS (measured by the Architect, 2026-12-05):
- PyInstaller 6.22.3 is installed --user: run it as `py -3 -m PyInstaller` (its Scripts folder is not on PATH).
- vosk ships native DLLs in its package folder: `libvosk.dll`, `libgcc_s_seh-1.dll`, `libstdc++-6.dll`,
  `libwinpthread-1.dll` (`%APPDATA%\Python\Python312\site-packages\vosk\`), loaded through `vosk_cffi.py`.
- sounddevice loads PortAudio from `site-packages\_sounddevice_data\`.
- customtkinter needs its theme/asset data files at runtime.
- The model folder `vosk-model-small-en-us-0.15/` is 68 MB, gitignored, and protected (never modified).
- `MODEL_PATH = "vosk-model-small-en-us-0.15"` is RELATIVE to the current working directory (listener.py, settings.py);
  Start.bat `cd`s to the repo, but an .exe started from a shortcut or autostart may have another cwd.

SCOPE:
1. Model path base: a relative `model_path` resolves against the APP folder — the folder of the .exe when frozen
   (`sys.frozen` / `sys.executable`), else the folder of the source files — never the cwd. One small public helper
   (e.g. `listener.app_dir()` / `resolve_model_path(path)`); absolute paths are used as they are. Behaviour from
   source with Start.bat stays identical.
2. `app.py --self-test [--settings <path>]`: imports every module, loads settings (from the given path, else the
   default; never writes the real APPDATA file when a path is given), loads the Vosk model through the resolver,
   builds a KaldiRecognizer with the command grammar, lists input devices with `sounddevice.query_devices()` (opens NO
   stream), creates and destroys a WITHDRAWN CustomTkinter root (nothing appears on screen), imports pystray and builds
   an icon image (no `run()`), then exits 0 and writes a short report (each check OK/FAIL + error) to stdout AND to a
   file given by `--report <path>` (a windowed .exe has no console). It runs BEFORE the single-instance lock, so it
   works while the user's tray app holds the lock. Any failure → exit 1.
3. Build: `build_exe.py` (or a `.spec` file + a tiny `build_exe.bat`) that runs PyInstaller one-folder, windowed (no
   console), name `VoiceCommands`, collecting the vosk DLLs, `_sounddevice_data`, customtkinter data, and copying the
   model folder next to the .exe in `dist/VoiceCommands/` (copy, never move or modify the source model). Cite the
   PyInstaller docs for every option used (`--onedir`, `--windowed`/`--noconsole`, `--collect-all` / `--add-binary` /
   `--add-data`, `--name`).
4. `.gitignore`: `build/`, `dist/`, `*.spec` only if the spec is generated (a hand-written spec is committed).
5. README section in `BUILD.md` (new file): how to build, where the output is, size, how to run the self-test.

TESTS (fast suite stays fast):
- model path resolver: relative path from source → repo folder; frozen (monkeypatch `sys.frozen` + a fake
  `sys.executable` path in tmp_path) → that folder; absolute path unchanged; cwd elsewhere (monkeypatch.chdir to
  tmp_path) still finds the repo model from source;
- `py -3 app.py --self-test --settings <tmp> --report <tmp>` from source → exit 0, every check OK, no window shown,
  no real APPDATA write, works while another process holds the lock (take the lock in the test with a unique name or
  rely on the user's running app — do not assume either: test both orders with a test-unique lock name if the lock
  name is injectable, else state why);
- a slow BUILD test, marked `@pytest.mark.slow` and skipped by default (`-m "not slow"` default via pytest.ini, or an
  env switch `VCV_BUILD_TEST=1`): runs the build into a tmp dist folder, then runs the built
  `VoiceCommands.exe --self-test --settings <tmp> --report <tmp>` → exit 0, all checks OK. The builder RUNS this slow
  test once and pastes its output + build size + time into the result;
- REGRESSION: the "cwd elsewhere still finds the model" test (pre-fix resolves against the cwd).

OUT OF SCOPE: switching the autostart VBS or Start.bat to the .exe (the user decides later), an installer, code
signing, one-file mode, icons beyond the generated tray image, recognition changes, `vosk-model-small-en-us-0.15/`
(protected: copy only).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (PyInstaller is
installed).

RULES (L27–L30): never show a window or dialog on the user's desktop (the self-test root stays withdrawn; never start
the built .exe without `--self-test`); never open the real mic or send real keys; never touch the real APPDATA
settings; the user's tray app runs and holds the lock — never start app.py or the .exe in normal mode; delete every
tmp build folder the tests create; the repo's `dist/` and `build/` may exist only if gitignored.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-02-exe/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
