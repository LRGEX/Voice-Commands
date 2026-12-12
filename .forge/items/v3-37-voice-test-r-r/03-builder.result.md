**What changed**
- `e96ab1c` — cherry-picked the record commit `5ee2d3b` (the whole v3-37 feature + README point 5), no rewrite.
- `36a996c` — `controller.py`: the `"error"` branch (controller.py:1637) that moves an active voice-test session to `no-listening` now also calls the live listener's `end_voice_test()`, so no stale 5 s hold can linger on a synthetic/in-flight error (Gate 1 note 1). `tests/test_v37_voice_test.py`: new `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` (level B: shared Tk root + real `AppController`, idle audio, no mic/keys).
- Diff vs `dev` stays inside SCOPE: `README.md`, `controller.py`, `listener.py`, `ui_icons.py`, `window.py`, `tests/test_v37_voice_test.py`, plus the three existing tests that pinned the old "Test" button (`test_actions_ui.py`, `test_v36_copy_icons.py`, `test_v36_undo_duplicate.py`). No change to `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, `.forge/**`.

**Test radius**
- `py -3 -m pytest -q tests/test_v37_voice_test.py -k microphone_error_turns` → 1 passed.
- `py -3 -m pytest -q tests/test_v37_voice_test.py` → 20 passed (incl. both V337 regressions).
- `py -3 -m pytest -q` (full suite, ONCE) → 661 passed, 2 skipped, 0 failed in 1147.89 s (2 skips = `VCV_BUILD_TEST` build tests).
- Pre-fix mode of the new test at this round's base `e96ab1c`: the `_voice_test` hold assertion (`is None`) fails — the base leaves the hold armed.

## LESSONS PROPOSED
- A full suite run must be launched with a >1200 s budget in mind (measured 1148 s here); a per-file run (`tests/test_v37_voice_test.py`, ~30 s) proves an item test change long before it.

REGRESSION: test_a_microphone_error_turns_the_panel_back_to_turn_on_listening
REGRESSION-CMD: py -3 -m pytest -q tests/test_v37_voice_test.py -k microphone_error_turns
DONE 36a996c
