APPROVE — root cause, fix plan, and full-suite test radius are sound; apply the binding notes below.

Notes for builder and auditor:

1. **Keep `tests/app_helpers.py` untouched (stay inside `item.md` SCOPE, no lingering sleep threads):**
   - Do NOT edit `tests/app_helpers.py`. Instead, define a small local `_idle_audio(stop_event)` generator inside `tests/test_v37_voice_test.py` for the UI fixture's listener factory:
     ```python
     def _idle_audio(stop_event):
         stop_event.wait()
         if False:
             yield b""
     ```
     `Listener.run()` emits `"listening"` immediately upon entering `_open_source(...)` before reading any chunk, loops cleanly on `queue.Empty` while `stop_event` is unset, never advances `hold["blocks_left"]` during UI assertions (immune to any host load), and exits its daemon feeder thread immediately on `stop_event.set()`.

2. **Answer to Question for Architect (`window.py:248 TEST_BUTTON = "Test"`):**
   - Delete the unused `TEST_BUTTON = "Test"` constant after verifying no code or test in the repo references it.

3. **`controller.py` phase guard (both `"voice-test"` and `"voice-test-timeout"`):**
   - In `controller.py` `_handle`, guard BOTH `"voice-test"` and `"voice-test-timeout"` with `session is None or event.get("token") != session["token"] or session.get("phase") != "listening"`, so neither a late timeout nor a late result can overwrite a finished (`"heard"` / `"timeout"`) or non-listening (`"no-listening"` / `"disabled"`) session.

4. **Test pins & verification:**
   - Add `test_a_late_result_never_rewrites_a_finished_test` (heard followed by a same-token `voice-test-timeout` leaves phase `"heard"` and verdict text unchanged), `test_esc_closes_the_voice_test_panel`, and pin `takefocus=1` + focus-ring registration for both `voice_test_button` and `test_button` in `tests/test_v37_voice_test.py`.
   - Keep `tests/test_v37_voice_test.py` aliasing `shared_root` (no new mapped root) and keep all fail-before assertions L18-safe against `dev`.
   - Confirm the full suite (`py -3 -m pytest -q`) passes cleanly with 0 failures (including `tests/test_logo_mark.py`, `tests/test_suite_hygiene.py`, `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, and `tests/test_v36_undo_duplicate.py`).

5. **Inherited binding notes & guards:**
   - All binding notes from the parent Gate 1 decision (`.forge/items/v3-37-voice-test/02-gate1.decision.md`) still apply to the reused record commits and will be judged fresh by the auditors (disabled-command panel, listener hold clear-on-match / expire-after-`_accept` / real-Vosk cooldown-unspent proof, controller lifecycle transitions, window gauge/pulse/countdown/Esc details, and README point 5 only).
   - Do NOT touch `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py` token values, `tests/app_helpers.py`, `CLAUDE.md`, or `.forge/**` (put any doc notes in `DOCS FOR ARCHITECT`).
