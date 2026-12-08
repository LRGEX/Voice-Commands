APPROVE — all acceptance criteria met, round-1 audit races fixed and verified, full suite green

- **Targets & round-1 audit fixes verified**:
  - `controller.py:859-865` restores `_allow_reconnect`/`_recoverable_error` for `was_reconnecting or was_recoverable` on the `apply_settings` save-`OSError` path, pinned by `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed`.
  - `tests/test_mic_auto_reconnect.py` pins all three permanent-error paths on the REAL `Listener` (no enabled command, bad `model_path`, unknown phrase) asserting `"recoverable" not in event` and trailing `stopped`, mutation-verified by the auditor.
  - Round-1 fixes from `05-auditor` (`controller.py:335-346` arming the poll inside `start_listener`'s restore critical section; `controller.py:1000-1057` restoring `was_recoverable` across all `refresh_input_devices` early-return paths; plus the two barrier-driven tests) are squarely within `item.md`'s scope and acceptance rules (fixing the item's own stuck `state=error, reconnecting=False` symptom), supersede the Gate 1 "two patches only" note, and have real assertion-mode fail-before evidence (`07-failbefore.result.md`: 2 failed on `00d4bd85` → 14 passed on `337d1215`).
- **Verification**:
  - `V323_REG`: 14 passed (7.1 s); new pair 5/5 flake-free; radius 114 passed; runner full-suite `py -3 -m pytest -q` PASS (exit 0).
  - Scoped files only (`listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py`); `tray.py` needs no edit (`tooltip` reads `status_text`); no `CLAUDE.md`, `.forge/**`, or real-mic/real-reinit touches.
- **Minor findings noted**:
  - Fake `_stop_locked` in `test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed` is acceptable (retains live thread state and exercises the exact refused-stop branch).
  - Architect follow-up after merge: record `v3-23` docs/summary in `CLAUDE.md`, run the planned spot check on `v3-23`, and note the 761 s full-suite wall time against `testHygiene.maxSuiteSec` (560 s; `v3-23` itself is fast at ~7 s for `V323_REG`).
