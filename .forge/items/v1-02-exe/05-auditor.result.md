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
