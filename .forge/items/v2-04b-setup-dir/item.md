ITEM: v2-04b setup dir — `py -3 build_installer.py` with no options must write the setup to `dist\`, not into the app folder `dist\VoiceCommands\`
TIER: 0
KIND: code
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, at 680ad35):
`py -3 build_installer.py` printed `built: ...\dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe`. Spec (v2-00 item
DESIGN 3, `build_installer.py:2,11` docstring, `installer\VoiceCommands.iss:89` default OutputDir `..\dist`) says
`dist\VoiceCommandsSetup-<version>.exe`. Root cause: `build_installer.py` `main()`:
`setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir` — `exe` is
`dist\VoiceCommands\VoiceCommands.exe`, so its dirname is the APP folder; the `--setup-dir` help says "default: the
--dist folder". The slow test passes `--setup-dir`/`output_dir` explicitly, so the default path was never exercised.
Risk: a setup inside the folder ISCC packages (`Source: "{#SourceDir}\*"`) can be swept into a later setup.

SCOPE:
1. The default setup dir = the folder that CONTAINS the app folder (the `--dist` folder; `dist\` by default):
   `os.path.dirname(os.path.dirname(exe))`, or reuse build_exe's resolved dist dir — whichever is explicit and clear.
2. A fast test of `main()`'s argument wiring WITHOUT building: monkeypatch `build_exe.build` to return a fake exe path
   under tmp_path and `build_installer`/`find_iscc` to record their arguments; assert `output_dir` is the parent of the
   app folder and `source_dir` is the app folder, for both the default and an explicit `--dist`.
3. The slow test (if it can) also covers the default setup location; otherwise state why not.

REGRESSION: the main()-wiring test (pre-fix gives the app folder as output_dir).
OUT OF SCOPE: everything else. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install software, never run the
setup on the real system, never touch the user's running app. Run pytest with `-rf`; mutations print that they applied.
