# Spot check — v1-02-exe (runner-picked, 2026-12-05, after v2-01 accept)

Order followed: symptom → actual diff (listener.py/app.py/self_test.py/build_exe.py, 469 lines) → own mutation → packets.

- Root cause (verified): pre-fix `MODEL_PATH = "vosk-model-small-en-us-0.15"` resolved against the cwd; a shortcut or
  autostart can start the exe elsewhere. Fix: `listener.app_dir()` = exe folder when `sys.frozen`, else the source
  folder (cites the PyInstaller runtime-information page); `resolve_model_path` joins relative paths to it.
- Regression (own mutation, temp worktree at 75d2585): `app_dir()` → `os.getcwd()` makes
  `test_listener_model_path_is_the_app_folder_REG` FAIL. First attempt silently did not apply (CRLF in the worktree,
  my byte match was LF) — redone with a CRLF-safe regex; lesson L29 already says "patch by bytes (CRLF)".
- Frozen side (own run, earlier today): built exe `--self-test` from `%TEMP%` → `OK model -- <exe folder>\vosk-model…`,
  RESULT ok; again from the install folder after v1-03.
- Scope: build/self-test/model-path only; inside the item.
- Packets vs diff: the builder's numbers (177 MB, ~30 s, self-test 7 checks) match my build (177 MB, 26 s, 7 checks).
- Leaks: none. Process note: a mutation must PRINT that it applied before the test result is read.
