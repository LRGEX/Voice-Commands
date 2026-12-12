APPROVE — all 8 findings (F1, F2, F3, F9, F10, F21, F35, F36) are implemented within scope, fail-before is verified on all 9 new tests, guards hold, and the runner's full-suite rerun passed (exit 0).

Notes:
- Diff stays strictly inside `window.py` and the scoped test files (`tests/test_v36_state_cues.py`, `tests/test_activity.py`, `tests/test_ui_shell.py`, `tests/test_app.py`); `icons.py`, the header V → bars animation, recognition logic, and all other product modules are untouched.
- Auditor found no blockers or majors; the four minor notes (including `_render_mic_help` keying on `snapshot["listening"]` vs `self._listening` and the dead `HEADER_PAUSED_HINT` constant) are non-blocking and can be cleaned up opportunistically in a later v3.6 UI pass if desired.
