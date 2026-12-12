APPROVE — reuse `5ee2d3b`, add the mic-error voice-test pin, and verify once with the full suite.

Notes for builder and auditor:

1. **Answer to Question for Architect — require the mic-error test:**
   - Yes, add `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` in `tests/test_v37_voice_test.py` rather than accepting `5ee2d3b` with EXPECTED 3 / parent Gate 1 note 3 unpinned on a `risk: high` Tier 2 item.
   - Check `controller._handle`'s `"error"` branch when transitioning an active `"listening"` voice-test session to `"no-listening"`: also clear the active listener's hold (`end_voice_test()`) if a listener reference is still attached, so no stale hold can linger on a synthetic/in-flight error.
   - In the new test, start a voice test while Listening is ON, enqueue a recoverable `"error"` event, pump the window, and assert `snapshot()["voice_test"]["phase"] == "no-listening"`, panel heading is `VOICE_TEST_TURN_ON`, action link is `"Start listening"`, the gauge is hidden, the pulse job is cancelled, and no listener hold remains.

2. **Cherry-pick hygiene & strict `SCOPE` check:**
   - Cherry-pick ONLY `5ee2d3b` onto the branch (`3f294f3` is already on `dev`; never touch `.forge/**`).
   - Confirm `git diff --name-only dev` stays strictly inside `item.md` `SCOPE`: `listener.py`, `controller.py`, `window.py`, `ui_icons.py`, `README.md` (point 5 only), `tests/test_v37_voice_test.py`, and existing tests only where they pin the old `"Test"` button. Do NOT touch `tests/app_helpers.py`, `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, or `.forge/**` (put any doc updates in `DOCS FOR ARCHITECT`).

3. **Inherited binding notes (judged fresh by both auditors):**
   - All binding notes from `.forge/items/v3-37-voice-test/02-gate1.decision.md` and `.forge/items/v3-37-voice-test-r/02-gate1.decision.md` still apply: disabled-command panel, unused `TEST_BUTTON` deleted, `phase != "listening"` guard on both `"voice-test"` and `"voice-test-timeout"`, listener hold clear-on-match / expire-after-`_accept` / monotonic token / real-Vosk cooldown-unspent proof, single pulse timer, clamped gauge, 3 s `Run action` countdown + Esc/tab cancel, `shared_root` alias (no new mapped root), and README point 5 only.

4. **Test execution:**
   - Run `py -3 -m pytest -q tests/test_v37_voice_test.py` first to verify the new test quickly, then run the full suite `py -3 -m pytest -q` ONCE after the final edit and report the clean result (including `tests/test_logo_mark.py`, `tests/test_suite_hygiene.py`, `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, `tests/test_v36_undo_duplicate.py`, and all listener/refire/cooldown tests).
