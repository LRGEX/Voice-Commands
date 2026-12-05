```
ITEM / TIER
v2-04b setup dir — `py -3 build_installer.py` (no options) must write the setup to `dist\`, not
`dist\VoiceCommands\`. TIER 0, KIND code.

SYMPTOM            REPRODUCED (scratch script in OS temp, monkeypatched build to avoid a real build):
  py -3 /tmp/v2-04b/repro.py  (rc=0)   [main([""]) → build_installer.main([])]
    argv=[]                              output_dir == app folder        -> True
                                         output_dir == parent of app dir -> False
    argv=['--dist', <tmp>\d]             output_dir == app folder        -> True
    argv=['--dist', ..., '--setup-dir', <tmp>\o]   output_dir honoured (explicit path works)
  Also on disk: `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` (65 330 542 B, 21:01) sits INSIDE the
  app folder while `dist\VoiceCommandsSetup-2.0.0.exe` (65 264 737 B, 14:44) is the correct earlier one.

ROOT CAUSE         MEASURED: `build_installer.py:135`
    setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir
  `exe` is `<dist>\VoiceCommands\VoiceCommands.exe` (`build_exe.py:101`), so `dirname(exe)` is the APP
  folder, not the `--dist` folder the help text (`build_installer.py:119`) and the docstring (`:2,11`)
  promise. Same value for an explicit `--dist` (repro, 2nd case) — the bug is in the derivation, not in
  `--dist`. `build_installer`/`iscc_args` are correct and untouched: `/DOutputDir` gets whatever main
  passes (`build_installer.py:139`); the .iss default `OutputDir "..\dist"` (`installer\VoiceCommands.iss:88-89`)
  is also right, main just overrides it. HYPOTHESIS (mechanism line only, not compiled): `iscc`'s
  `Source: "{#SourceDir}\*"; Flags: ... recursesubdirs` (`:126`) then packages that setup into the next one.
  Why never caught: no test calls `main()` at all (`grep "main(" tests/*.py` → no hit) and the slow test
  passes `output_dir=` explicitly (`tests/test_installer.py:285-288`).

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
  - `build_installer.py:135-136`: derive the app folder once, then the default setup dir from its parent:
    `app_dir = os.path.dirname(exe)` ; `setup_dir = os.path.dirname(app_dir) if options.setup_dir is None
    else options.setup_dir`; keep `source_dir=app_dir` (`:138`) so only the setup folder moves.
  - No doc change needed: `BUILD.md:94,108`, docstring `:2,11` and the `--setup-dir` help already say `dist\`.
  - REGRESSION `test_main_writes_the_setup_beside_the_app_folder` in `tests/test_installer.py` (fast):
    monkeypatch `build_exe.build` → `<tmp>/dist/VoiceCommands/VoiceCommands.exe` (`os.makedirs` it),
    `build_installer.build_installer` → records `source_dir`/`output_dir` and writes a stub file at
    `output_dir/<base>.exe` (main calls `os.path.getsize`), `build_installer.find_iscc` → "ISCC.exe";
    assert `output_dir == str(tmp/dist)` and `source_dir == str(tmp/dist/VoiceCommands)` for `main([])`
    AND `main(["--dist", <tmp>/other])`; a third case with `--setup-dir` pins the override.
    Pre-fix these assert the APP folder → fails by value assertion (proved by the repro above).
    Run: `py -3 -m pytest -q tests/test_installer.py -m "not slow" -rf`
  - Slow test: NOT extended. It must not write the repo's `dist\` (real setup lives there) and it already
    passes a test-unique `output_dir` + `OutputBaseFilename` to avoid touching real artifacts; the default
    wiring is fully covered by the fast test above.
  - Suites to stay green: `tests/test_installer.py` (baseline today: 2 passed, 1 deselected) + full
    `py -3 -m pytest -q` in the builder/runner.

ALTERNATIVES CONSIDERED
  1. Have `build_exe.build()` return the dist dir too (or read `options.dist`): the resolved dist lives
     inside build() (`build_exe.py:79`), so main would re-implement the `None → REPO/dist` +
     `abspath` defaulting — two sources of truth for one path. Rejected.
  2. Drop `/DOutputDir` from `iscc_args` and let the .iss default `..\dist` apply: no override for
     `--setup-dir` and the tests/break-glass path, and it couples the location to iscc's cwd. Rejected.

RISK / BLAST RADIUS
  Only the default value of one local in `main()`; `iscc_args`, `setup_path`, `build_installer` and the
  .iss are unchanged, so explicit `--setup-dir` callers (the slow test) behave identically. Must NOT
  change: `source_dir` (must stay the app folder) and `/DOutputBaseFilename`.
  Note for the Architect (housekeeping, not this item): the stale 65 MB setup at
  `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` should be deleted, or the next build will sweep it in.
  Honesty note: my repro's fake installer created one 1-byte scratch file inside `dist\VoiceCommands\`;
  I deleted it — `git status --porcelain` is identical to before the run (.forge entries only).

QUESTION FOR ARCHITECT   none
```

## LESSONS PROPOSED
- `build_exe.build()` returns only the exe path; the resolved `--dist` is internal (`build_exe.py:79,101`), so any caller needing "the dist folder" must derive `dirname(dirname(exe))` — that derivation is what broke (v2-04b).
- A CLI default that no test exercises is invisible: `grep "main(" tests/` had no hit, so `build_installer.main()`'s wiring was unpinned while every test passed; pin `main()` with monkeypatched `build*` (stub the output file, since `main()` calls `os.path.getsize`).
- A monkeypatched `main()` repro must point its fake output dir away from the repo: the first draft wrote into the real `dist\VoiceCommands` (gitignored, so `git status` never showed it).
