## Q1 — Does it fix the item?

**Claim: auto-reconnect stays armed across settings/refresh when the listener run has already finished winding down — FAIL.** The new wind-down hand-back only works while the old run is still alive.

- The two interleavings the diff adds work: `apply_settings` when the run is blocked *before* returning (`controller.py:912-918`, guarded by `self._listener is current`) and a refused "Try again" (`controller.py:330-341`).
- **The run can end *inside* `apply_settings`** (`settings.save` is disk I/O; `_note_end` may run in that window). The entry `_cancel_reconnect_locked()` clears both policy flags (`:841-843`, `:1103-1104`). The final block then takes the `elif ((was_listening or was_reconnecting) ...)` branch (`:919-929`) which restores `_allow_reconnect` but **not** `_recoverable_error` (only when `was_reconnecting`, false in this window); the `self.listening` branch's identity guard (`:913`) cannot fire because `_note_end` already set `_listener=None`/`listening=False`. Result: `state=error, reconnecting=False`, no poll, forever — the item symptom (AC2: "a listener run ends after a recoverable error while not paused").
- Deterministic probe (OS temp, repo untouched): `WindDownListener` emits `{"error","recoverable":True}` then blocks; patched `settings.save` releases it and joins the listener thread before the real save. Result: `apply -> (True, None)`, then `state=error reconnecting=False listening=False reinit=0 starts=1`; after `present.set()`, `restarted=False`. Exactly the failure.
- Tests I ran: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG -p no:cacheprovider` → **9 passed, 8 deselected**. Throwaway worktree at `938ce6a` with the current test file: both `wind_down_window` tests fail (`2 failed, 15 deselected`) — they do target the previous defect, but only the "run outlives the apply" ordering.
- `08-failbefore.result.md` records after-commit `644a968f`, not the current `b989242`, so it does not evidence these two new tests' pre-fix mode; my `938ce6a` worktree run above does.

Test-quality note: no real mic/real `reinitialize_audio`, `threading.Event`/`wait_until` barriers, module-scoped `StatusWindow`; the fakes model the measured `active`/`finished_callback` contract. But no test lets the run end *during* the apply, which is the uncovered path.

## Q2 — Findings

- **major** `controller.py:919-929` (with `:841-843`): a recoverable error followed by a run that ends during `apply_settings`'s save leaves `_recoverable_error=False`; `_note_end` cannot arm (`:1066`) and the final block only sets `_allow_reconnect`, so auto-reconnect is disarmed forever. Reproduced above; AC2 violated.
- **minor** (test coverage, same root) `tests/test_mic_auto_reconnect.py:709-786`: both wind-down tests require the listener to still be alive when `apply_settings` returns; the "run ends inside the apply" ordering is untested, which is why this hole survived two audit rounds.
- No scope creep (delta touches only `controller.py` + test file), no weakened/deleted tests, no new deps, no protection violations. `listener.py`'s recoverable/permanent split and the UI/tray status paths look sound.

## LESSONS PROPOSED
- The wind-down hand-back keyed on listener identity (`self._listener is current`) dies exactly when the run ends inside the caller's save: restore `_recoverable_error` whenever the cancelled run had reported one and no replacement started, regardless of identity (`controller.py:912-929`; probe result above).
- A regression test for a race must cover BOTH orderings of the competing threads (run survives the call / run ends inside the call); the one-sided version passed while the defect remained.

VERDICT: REJECT: major — a recoverable error whose listener run ends during `apply_settings` still leaves `state=error, reconnecting=False` with no poll forever, reproduced deterministically
