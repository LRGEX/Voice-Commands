**Q1 — Does it fix the item completely? · PASS**

Root cause confirmed at file:line, not from the commit message:
- Pre-fix `build_installer.py:124` (a072f03): `setup_dir = os.path.dirname(exe)` where `exe` is `dist\VoiceCommands\VoiceCommands.exe` (`build_exe.py:110` returns exactly `os.path.join(dist, NAME, NAME + ".exe")` with `dist` made absolute at `build_exe.py:66`), so `output_dir` was the app folder — the folder ISCC packs (`installer\VoiceCommands.iss` `Source: "{#SourceDir}\*"; ... recursesubdirs`), i.e. the sweep risk is real.
- Fix `build_installer.py:124-128`: `app_dir = dirname(exe)`; default `setup_dir = dirname(app_dir)`. For the default build that is `REPO\dist`; for `--dist X` it is `X` (absolute, since `build()` abspaths its `dist`). `source_dir=app_dir` is unchanged.
- Every path sharing the faulty logic: `grep` for `dirname(exe)` / `output_dir` / `setup_dir` finds only `build_installer.py:99` (`build_installer()`'s *source_dir* default — correct, not output), `iscc_args`/`setup_path` defaults (`REPO/dist`, already correct), and `main()`. No sibling or caller repeats the wrong default. The `.iss` fallback `#define OutputDir "..\dist"` (`VoiceCommands.iss:88-90`) now agrees with the code default and with `build_installer.py:2,11` + `BUILD.md:106-108`.

**Tests (run by me)**

- `py -3 -m pytest -q -rf tests/test_installer.py` → **3 passed, 1 skipped** (slow build test skipped without `VCV_BUILD_TEST=1`), 1.74 s.
- New regression alone (`-k V204B_REG`) is included in that pass; the runner's `03-failbefore.result.md` shows before = `1 failed` at `assert default["output_dir"] == str(tmp_path / "dist")` (`got …\dist\VoiceCommands`), after = `1 passed` — the failure is the exact defect (output dir), not a load/side effect.
- I did not run the whole suite (read-only role, RL8); the runner's TEST-CMD rerun is the proof.

**Test-quality note** — the fake models the real contract, not an accept-anything stub: `build_exe.build` is replaced only because a real call runs PyInstaller (~30 s + writes `dist/`), its fake reproduces the real return shape (`<dist>/VoiceCommands/VoiceCommands.exe`, `dist` honoured), the real `find_iscc` lookup is still covered by the neighbouring `test_one_version_in_version_py_the_iscc_call_and_the_report`, and the fake setup file is written only because `main()` calls `os.path.getsize`. The test pins both directions that can differ: default → parent of the app folder, explicit `--dist` → that folder, plus `--setup-dir` still winning with `source_dir` unchanged (a positive control for the explicit branch). Would a re-introduction be caught? Yes — reverting to `dirname(exe)` fails the first assertion.

**Q2 — Anything introduced?**
- No blocker/major. Diff is 6 lines in `build_installer.py` + one test; no refactor, no dependency, no doc removal, no test weakened, no writer outside `tmp_path` in the new test, no real system touch (`--setting`/real AppId/Run value untouched; the slow test still uses test-unique ids).
- Minor: the fake `fake_installer` mirrors `build_installer()`'s kwargs, so a future *rename* of `output_dir` in the real signature would pass here and break only in `main()`; a signature-level check (or keyword call through the real function) would close that. No behaviour impact today.
- Minor: the slow test still passes `output_dir`/`source_dir` explicitly (`tests/test_installer.py:347-349`), so the default location is proven only by the fast wiring test; acceptable (the slow test must stay inside `tmp_path`, and a default-path slow build would write `dist/` in the repo). It does not weaken the fast pin.
- Observation, not a defect: `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` still sits in the tree from the pre-fix run (gitignored build output). The next `py -3 build_installer.py` removes it anyway — PyInstaller `--noconfirm` replaces the output folder — so no action needed, and no cleanup was performed here (read-only).

## LESSONS PROPOSED
- A default that is only exercised through an explicitly-passed argument is untested: assert the *default* branch of `main()` with the heavy step faked, beside the explicit one (this item: the slow test always passed `output_dir`, so the wrong default survived).
- When a default is derived from a produced path, derive it from the *known* component (`dirname(dirname(exe))` = the dist folder) and assert both levels, so the source folder and the output folder can never collapse into one.

VERDICT: ACCEPT
