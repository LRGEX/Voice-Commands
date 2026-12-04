## Report

**Changed**
- `settings.py` (new): frozen `Command` + `Settings` dataclasses whose defaults are read **from** `listener.py`'s constants; `load()` → `(Settings, errors)` (never raises, never rewrites an existing file), per-entry validation (`commands[i]: <field> <reason>`), duplicate/empty handling, unknown keys ignored, `version` kept; atomic `save()` (temp beside target → `os.replace`, temp removed in `finally`, UTF-8, indent 2). Hotkey checked by the real `keyboard.parse_hotkey` (0.13.5, `keyboard/__init__.py:328` → `:298`); `os.replace` per docs.
- `listener.py`: ctor gains only `mic_device=MIC_DEVICE`, `model_path=MODEL_PATH`, used at the two former global reads (`:85`, `:132`). Recognition untouched.
- `discord_clip_voice.py`: `main(settings_path=None)` loads settings, prints each error once, `build_listener()` maps `commands[0]` + mic/model. Docstring line that became false updated.
- `tests/test_settings.py` (new, 38 tests incl. the APPDATA guard).

**Test radius**
- `py -3 -m pytest -q` → **44 passed** (6 pre-existing + 38 new), exit 0.
- `py -3 -m pytest tests/test_settings.py -k ITEM02_REG` → **1 passed, 37 deselected**, exit 0.
- Pre-fix mode for the REGRESSION test: collection `ModuleNotFoundError: settings` on the before-tree (KIND code + NEW-CODE; v0-01 precedent) — not re-run by hand.

**Note (out of repo):** a `%APPDATA%\VoiceCommands\settings.json` appeared at 00:01 during the session in the *prototype* key order, not my `save()` order. I moved it aside, re-ran the full suite: the suite creates nothing there (guard holds); the directory is absent again as the investigator measured. Backup kept at `%TEMP%\vc_settings_backup_149113`.

## DOCS FOR ARCHITECT (CLAUDE.md, not edited)
- Files list: add `settings.py` — the voice commands (phrase → hotkey, confidence, cooldown, mic, model) live in `%APPDATA%\VoiceCommands\settings.json`; `listener.py`'s top constants are now only the *defaults*. A broken file is never overwritten; errors print at startup.

## LESSONS PROPOSED
- Gate 1 phrase rule "reject runs of more than one space" is load-bearing: `keyboard.parse_hotkey` accepts the extra space but Vosk's text is single-spaced, so `"a  b"` would silently never match. (v0-02)
- A settings file can appear from an earlier prototype run with a *different key order*; check a `%APPDATA%` artifact's format/mtime before blaming the new code, and prove the suite with the artifact deleted. (v0-02)
- pytest `-k` on a class of parametrized tests still deselects cleanly; put the `_REG` token in the function name (L3) and keep the pinned test free of parametrization so `-k` selects exactly one. (v0-02)

REGRESSION: test_settings_ITEM02_REG_defaults_written_when_missing
REGRESSION-CMD: py -3 -m pytest tests/test_settings.py -k ITEM02_REG
DONE fc21aa4
