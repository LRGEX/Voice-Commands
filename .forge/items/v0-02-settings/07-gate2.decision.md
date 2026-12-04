The gate request points to gate rules in the root `CLAUDE.md`, but that file has no gate rules section. I applied the item scope, the ledger standing rules and lessons L1–L5 instead.

**Spot check:**
- **`settings.py`:** covers every rule in the item scope.
- **Defaults:** they come from `listener.py`'s constants. The numbers are not copied.
- **Hotkey check:** it uses the real `keyboard.parse_hotkey`.
- **`load`:** it never rewrites an existing file.
- **`save`:** it writes a temp file, then calls `os.replace`, and always removes the temp file.
- **`discord_clip_voice.py`:** maps `commands[0]`, `mic_device` and `model_path` to the listener, and prints each load error once.
- **Recognition:** no change.
- **Tests:** the auditor got 44 passed, and the runner's own re-run also passed (exit 0).

APPROVE — scope met, the auditor's 8 findings are all minor, and tests are green.

**Notes:**
- **Follow-up item:** move the APPDATA guard from `tests/test_settings.py:22-29` to `tests/conftest.py`. Do this before v0-03, because v0-03 adds new test modules that call `settings.load`.
- **Same follow-up item:** add a non-ASCII save round-trip test. Also add a test that `build_listener` loads no Vosk model.
- **Rule for the next items:** the builder moved a file in the user's `%APPDATA%` without asking. It said so, and a backup exists in `%TEMP%\vc_settings_backup_149113`. Items must forbid builder writes outside the repo and the OS temp folder.
- **Ledger:** add lesson L6. A NEW-CODE fail-before is always a collection error, so require at least one assertion that a wrong default breaks.
- **Gate rules:** the gate request says they are in the root `CLAUDE.md`, but that file has no gate rules section. Add them, or point the request to the correct file.

Recommendation: Accept fc21aa4, add the conftest and test follow-up to v0-03's scope, and add the gate rules to `CLAUDE.md` before the next gate.
