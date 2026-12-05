## Report

**What changed**
- `window.py` (+17/−1): `_apply_mic` flag in `__init__`, set in `_start_apply` (`mic_device is not _KEEP_MIC`), read+cleared in `_finish_apply`. On a failed MIC apply: `mic_message = message`, `apply_message = ""`, `_mic_key = None` → the menu rebuilds from `state["mic_device"]`. Success path and every other origin untouched. `_render_microphone` docstring corrected ("a pick", no Apply button since v2-04).
- `tests/test_mic_picker.py`: `open_settings_tab()` helper, the REGRESSION test, and the listening variant (same thread object, state `listening`).
- `tests/test_commands_editor.py` (+1): guard `window.mic_message == ""` after a failed form save.

**Decisions (wanted 3/5)**: origin = `mic_device is not _KEEP_MIC`, not `closes_form` — the theme and sound switch also pass `closes_form=False` and have their own notices (window.py:2665, 2702); `_KEEP_MIC` is module-private so that flag is exactly "the picker". The Commands tab shows no mic error: nothing was saved there; a form failure keeps its current behaviour (error there, form open, `mic_message` unchanged). Theme/sound `apply_message` leak left to the backlog per Gate 1.

**Test radius**
- `py -3 -m pytest -q tests/test_mic_picker.py -k failed_mic_save -rf` pre-fix → **2 failed by assertion** (`'' == 'could not save the settings: disk full (injected)'`); post-fix → 2 passed.
- `... test_mic_picker.py test_settings_tab.py test_commands_editor.py test_window.py test_ui_shell.py test_sound.py -rf` → **94 passed**.
- `py -3 -m pytest -q -rf` (whole suite, twice) → **264 passed, 2 skipped** (baseline 262 + 2 new). No failing test in the final run.
- One flake, named: `test_window.py::test_the_switch_click_returns_at_once_and_follows_the_state` failed once in my first full-suite run and once isolated (its `wait_until(lambda: controller.listening)` default 2 s). It then passed **9/9 isolated at HEAD** and **9/9 in a pre-fix `git worktree` at fbabc99** (removed afterwards) → pre-existing load-induced timing flake; the switch path never touches `_finish_apply`/`_apply_mic`.

**DOCS FOR ARCHITECT** (CLAUDE.md, not edited): in the `window.py` bullet after the Settings-tab sentence, add: "A failed microphone pick reports in the Microphone card (`mic_message`) and reverts the picker to the saved device (`_mic_key = None`); the origin is the `_apply_mic` flag (`mic_device is not _KEEP_MIC`), never `closes_form` — the theme and sound switch also apply with `closes_form=False`."

## LESSONS PROPOSED
- A control that moved tabs must carry its ERROR sink with it: `apply_message` is the Commands form's channel and only that tab paints it, so a mic pick on Settings fails silently. (v2-05)
- A cache key on the SAVED value cannot repaint a REFUSED pick: the key did not change, so the option menu keeps the label CTk already wrote. Revert by clearing the key, never by remembering the old label. (v2-05)
- `closes_form=False` does not identify the microphone origin (theme and sound pass it too); use the argument that only one call site supplies. (v2-05)

REGRESSION: test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_picker.py -k MICERR_REG
DONE 2f55dda
