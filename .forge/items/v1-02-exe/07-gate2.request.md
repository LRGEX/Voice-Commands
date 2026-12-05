# Gate 2 request — item v1-02-exe (2026-12-05T04:47:20.434Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v1-02 exe (build f34b773, range cd2df08..f34b773)

### Q1 — Does it fix the item completely? PASS

Root cause confirmed at the pre-fix code: `listener.py` kept `model_path` verbatim and opened `Model(self.model_path)` (pre-fix `listener.py:203/210`), and `controller.py:359` did the same for the tray app's shared load; both resolved against the cwd. The fix removes it on **every** production construction site:

- `listener.py:71-88` `app_dir()` (frozen → `dirname(sys.executable)`, else `dirname(__file__)`) and `resolve_model_path()` (absolute kept, relative joined); applied at `listener.py:225` (`self.model_path = resolve_model_path(...)`), which `listener.py:232` then passes to `Model()`.
- `controller.py:33/360` applies the same helper on the tray/frozen path (`Model(resolve_model_path(model_path))`).
- `self_test.py:66-77` resolves the model the same way; `app.py:50-58` handles `--self-test/--settings/--report` **above** `InstanceLock`, so it works while the tray app holds the lock; flags wired at `app.py:114-128`.
- `build_exe.py:84-95` builds one-folder/windowed, collects `vosk`, copies the model beside the exe with `copytree`; `BUILD.md` documents build/output/size/self-test; `.gitignore` adds `build/`, `dist/`.
- No other `Model(` construction remains except `listener.py:232` (uses the resolved attribute) and `self_test.py:74` (resolved folder). Full grep of `.model_path` consumers shows no caller relying on the raw string.

Verified frozen build myself (temp dist, deleted after): `VoiceCommands.exe --self-test` → exit 0, report `OK imports/settings/model/grammar/devices/tk/tray`, `RESULT: ok`, model loaded from `<dist>\VoiceCommands\vosk-model-small-en-us-0.15`; total **177 MB** (matches BUILD.md; `du -sm` 179). A broken settings file → `FAIL settings`, `RESULT: failed`, **exit 1**. (The frozen run without `--settings` only *read* the real APPDATA settings — no write.)

### Tests I ran

- `py -3 -m pytest -q tests/test_model_path.py tests/test_settings.py tests/test_startup_bats.py` → **52 passed** (1.6 s)
- `py -3 -m pytest -q tests/test_self_test.py` → **2 passed, 1 skipped** (slow build skipped by `VCV_BUILD_TEST` gate)
- `py -3 -m pytest -q` → **158 passed, 1 skipped** (56.8 s) — matches the builder's claim
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow -rs` → **1 passed, 158 deselected** (29.8 s build+run, tmp folders removed)

**Fail-before (`04-failbefore.result.md`): valid.** The before run fails at the REG test assertion with the raw relative string `'vosk-model-small-en-us-0.15'` vs the app-folder path — exactly this defect, no mock of the resolver. The held-lock test is not vacuous: if the self-test branch moved below `lock.acquire()`, the held unique name would suppress the report and `held_report.read_text()` would fail.

**Test quality:** no accept-anything fakes; the slow test uses real PyInstaller/the real model, and the cwd test fails if resolution regressed to the cwd. Two coverage gaps below.

### Q2 findings

**Minor**
1. `controller.py:360` (the tray/exe path's actual model load) is not pinned by a test: `tests/test_controller.py` injects the model (`app_helpers.make_controller` → `use_model`, which sets `_ANY_MODEL`), so removing `resolve_model_path` there would still leave the suite green. The frozen self-test exercises `self_test.py`'s own resolver call, not this site. Recommended follow-up: a fake-`Model` test of `_load_model_in_background` asserting the path (like `test_run_uses_instance_model_path_not_the_global` does for `Listener.run`).
2. No test pins the self-test's failure contract (exit 1 + `RESULT: failed`); I verified it manually with a broken settings file.
3. Doc wording: `build_exe.py` docstring says the trimmed folder is "112 MB" vs `BUILD.md` "177 MB"/267 MB untrimmed (112 = app without the ~65 MB model), and BUILD.md's "list below" points at `build_exe.py`, not BUILD.md — ambiguous, not wrong.
4. Doc claim "a `--windowed` build has `sys.stdout = None`" is imprecise: launched from a console, a windowed exe inherited the console handles and printed the report; the report file remains the real contract, so harmless.
5. On an earlier failure the dependent checks (model/grammar) are skipped silently rather than listed as skipped; `RESULT: failed` and exit 1 are still correct.

No scope creep, no weakened/deleted tests, no protection violations, model only copied, temp build folders from the tests cleaned up (`git status` shows only `.forge` bookkeeping; no `build/`, `dist/`).

## LESSONS PROPOSED
- A fix applied at a second production call site is not covered when tests inject the already-loaded object (`use_model`/`_ANY_MODEL`): add a fake-`Model` test that drives the fallback loader (`controller._load_model_in_background`) and asserts the resolved path (v1-02).
- A self-test's `exit != 0` contract needs a test with a deliberately broken settings/model input; success-only tests cannot regress it (v1-02).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE f34b773

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 58403 ms)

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
The runner writes .forge/items/v1-02-exe/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
