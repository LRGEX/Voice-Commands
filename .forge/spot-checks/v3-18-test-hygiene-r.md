# Spot check: v3-18-test-hygiene-r (2026-12-08)

- **Trigger:** runner `spot check due: v3-18-test-hygiene-r` (5 accepted items since `v3-13-pause-hotkey-ui`).
- **Commit checked:** `5a523c3` (30 files, all under `tests/**`, `TEST-ONLY: true`).
- **Diff verified directly:** `tests/conftest.py` adds session-scoped `shared_root` (15 modules aliased); `tests/app_helpers.py` adds `close_controller()` with accurate "best case" docstring and stop-before-wake order; `tests/test_pause_hotkey.py:177` keeps direct `controller.exit()` where exit unregistration is the test subject; `tests/test_sound.py` replaces 4 fixed `time.sleep` calls with `wait_until(lambda: not controller.listening)`; `tests/test_suite_hygiene.py` AST guard pins no new per-module `tk_root()`/`CTk()` calls outside the 3 mapped recorder modules.
- **Scope & proofs:** Strictly `tests/**`, zero product code touched, zero tests removed or weakened; paired A/B reproduced `-10%` to `-12%` on `test_activity.py` / `test_window.py`; full suite `484 passed, 2 skipped`.
- **Comparison with audit:** Accurate; auditor caught both minors and verified non-vacuity of the AST guard against `a465bf4`.
- **Leaks:** None.
