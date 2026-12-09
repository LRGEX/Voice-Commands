APPROVE — plan is well-measured, stays strictly in scope, and includes a good race-hardening fix.

Notes for the builder:
- Confirm `test_an_injected_model_still_answers_every_path` passes the real session `model` fixture to `controller.use_model(...)` rather than a `SimpleNamespace`, so no fake model object remains in `tests/test_model_path_reuse.py`.
- Include the `assert load.started[PATH_A].wait(5.0)` hardening before `assert load.calls == [PATH_A]` in `test_the_same_path_in_flight_is_still_shared`, and ensure `load.release_all()` is safe if `PATH_A` was not yet in `released` (or always runs in `finally`).
- Report the measured wall time of `py -3 -m pytest -q tests/test_model_path_reuse.py` (target `<= 10 s`), confirm `tests/test_commands_editor.py`, `tests/test_model_path.py`, and `tests/test_suite_hygiene.py` stay green, and end with `REGRESSION: none (test-only fix)`.
