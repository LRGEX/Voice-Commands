I checked the gate request against the code. The cue in `sounds.py:41` is two 75 ms notes, 150 ms in total, built with the stdlib only. `controller.py:723-732` plays the Test sound through the same player on the `vcv-sound` thread and does not read the setting. The fire path at `controller.py:670-676` still plays only when "Sound on trigger" is on. The button calls the right handler (`window.py:909` `command=self._on_sound_test`), so the audit's wiring nit is not a real defect. The fail-before evidence, the full test suite (287 passed, 2 skipped), the runner's rerun and the exe self-test all pass. The audit's three findings are all minor.

APPROVE — the defect is fixed in scope and the tests and frozen build are green. The by-ear check stays open: the Architect plays the new cue once for the user before the release.

Notes:
- Follow-up wording: change "click" to "cue" in `window.py:200` `SOUND_SUBTITLE`, in the `controller.py:395` docstring and in the `tests/test_sound.py:1` header. Restore the 2 blank lines before `def require_settings` in `tests/test_settings_tab.py`. Put these in the next item that touches these files.
- CLAUDE.md: add one line saying the window clears `controller.sound_test_error`. This is the only window write to the controller (approved at Gate 1). The line keeps the "the window only reads snapshots" invariant true.
- Lesson: accept the auditor's lesson. Unit tests cannot prove that a cue is audible. Gate a cue on its length against a known-silent cue, its RMS against a known-heard tone, and a separate edge-envelope bound. A peak-only bound proves nothing.
- Accepted risk: two quick Test presses run two blocking `PlaySound` calls, and the second call cuts off the first. This is harmless.

Recommendation: Merge v2-07. Play the cue once for the user by ear, then build the v2.1.0 release.
