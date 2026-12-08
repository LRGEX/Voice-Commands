APPROVE — clean, frame-counted single-shot silence re-fire verified by both auditors (including mutation checks), fail-before, and full suite (510 passed).

Notes for the Architect:
- **v3-21 handoff (from builder DOCS FOR ARCHITECT)**: Wire `refire_on_silence` and `silence_delay_sec` (alongside `enabled` and `aliases`) in `window.py` `_form_command()` and `_update_form` `by_field`, so saving a command in the UI no longer resets JSON-configured silence refire settings.
- **Minor follow-ups (non-blocking)**:
  - `settings.validate_silence_refire`: a crafted JSON integer > `1e308` raises `OverflowError` in `math.isfinite` instead of returning a validation error (checking range or catching `OverflowError` handles it cleanly if touched later).
  - `listener.py:398-399`: the mid-chunk `stop_event` guard before `_refire()` is verified by inspection, though `test_stop_event_discards_the_pending_refire` sets `stop_event` during `_accept` (hitting the outer loop check first).
  - Auditor 2's cooldown-order note is actually desired toggle parity: a repeat suppressed by `cooldown_sec` did not toggle the action off, so keeping the pending silence re-fire armed avoids leaving dictation stuck on.
- **Suite time**: Full suite ran in 605 s (above `testHygiene.maxSuiteSec: 560`; new `test_silence_refire.py` itself is only 1.9 s). Per I55, raise `maxSuiteSec` if `forge status` flags hygiene due rather than scheduling a low-ROI hygiene item.
