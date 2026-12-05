ITEM: v2-00b test hygiene — fix the flaky tooltip test (it asserts before the event that sets the value) and make every test that runs app.main() use test-only quit-event names
TIER: 0
KIND: code
TEST-ONLY: true
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, 3 full-suite runs at cdeba1c):
1. `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip` failed 1 run of 3
   (`tests\test_controller.py:121: AssertionError`). The test waits only for `controller.warnings != []`
   (test_controller.py:117) and then asserts `controller.state == "listening"` and `controller.command_count == 1`;
   the `warning` event arrives BEFORE the `listening` event that sets those (lesson L19: "wait for the event that sets a
   value before asserting it").
2. v2-00 auditor (06): `tests/test_app.py:73,156,228` call `app.main()` without `quit_event_name`, so test instances
   create and serve the PRODUCTION quit event `Local\VoiceCommands.Quit` while the user's app runs (lesson L46).

SCOPE (tests only; no product code):
1. The tooltip test waits for the values it asserts (`state == "listening"` AND `command_count == 1`, with the
   existing `app_helpers.wait_until`) before asserting them. No assertion is removed or weakened.
2. Every test call of `app.main()` passes a test-unique `quit_event_name` (and keeps its test-unique `lock_name`).
   Add a conftest guard that fails a test which opens or creates the production quit event name, the same way the
   existing guards block the real APPDATA/Run key (L8/L42 pattern), with a canary test that cannot harm the real event.
3. Prove the flake is gone: run the tooltip test 30 times in a row (`pytest --count` is NOT installed — use a loop in a
   shell or `-k` in a loop) and the full suite 3 times; paste the counts.

REGRESSION: the guard test (opening the production quit event from a test fails).
REGRESSION-CMD: py -3 -m pytest -q <the guard test file> -k <its REG token>

OUT OF SCOPE: product code, the installer, the UI. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install
software. RULES: never signal the user's REAL running app; never show a window; all lessons apply.
