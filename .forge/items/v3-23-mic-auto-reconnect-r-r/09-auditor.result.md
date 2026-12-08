## Q1 — Does it fix the item?

**Claim: a recovering run that is still winding down keeps auto-reconnect armed. PARTIAL — the fix is incomplete for the realistic interleaving, so the item-defect remains on one path.**

- The two covered interleavings work: `apply_settings` when the run is blocked *before* returning (`controller.py:838-841`, `:907-918`) and a refused "Try again" (`:326-342`). The poll is re-armed and reconnects.
- **But** if the run **ends during** `apply_settings` (after the entry cancel at `:846` clears the flags, before the final block), `self._listener` is already `None`, so the identity guard at `:913` (`was_recoverable and self._listener is current`) is False and `_recoverable_error` is never restored. The `elif` at `:921-929` sets `_allow_reconnect` and `rearm` but not `_recoverable_error` (only when `was_reconnecting`, which is False in this window), so `:940-942` re-arms nothing. This is the *same* defect class the 06-auditor rejected; the new fix only covers the case where the run outlives the apply, not the case where it dies inside it (which is the more likely ordering, since the apply's `settings.save` takes longer than the wind-down).
- Deterministic probe (`/tmp/probe_winddown.py`, repo untouched): listener emits `{"error", "recoverable": True}` then blocks; `settings.save` is patched to release it and wait for the listener thread to exit, then the real save runs. Result:
  `apply -> (True, None) state=error reconnecting=False listening=False reinit=0`, and after `present.set()`, still `restarted=False reconnecting=False reinit=0 starts=1` — stuck forever, exactly the item symptom.

Test commands I ran:
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 9 passed (twice: 5.63 s, 5.54 s).
- `… tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 36 passed.
- `… tests/test_controller.py tests/test_tray.py tests/test_mic_picker.py` → 53 passed.
- Throwaway worktree at `938ce6a` with the current test file copied: the two new `wind_down_window` tests both FAIL (`2 failed`) → they do target the previous commit's defect, not a tautology. Worktree removed (`git worktree prune` ran).

Test-quality note: no real mic/real `reinitialize_audio`, `Event`/`wait_until` barriers, module-scoped `StatusWindow`. But the new wind-down tests only model "run still blocked when apply returns"; neither covers "run ends inside the apply", which is why the hole above is untested.

Fail-before (`08-failbefore.result.md`) is against the base where auto-reconnect does not exist, so the new tests' pre-fix mode is feature absence; the meaningful check is the `938ce6a` run above.

## Q2 — Findings

- **major** `controller.py:907-929` — a recoverable error dispatched before `_note_end` plus an `apply_settings` whose `settings.save` lets the run end inside the call leaves `state=error, reconnecting=False`, no poll, forever (probe above). Violates AC2 ("a run ends after a recoverable error while not paused → reconnect") and the item symptom.
- **minor** (test-coverage, same root) `tests/test_mic_auto_reconnect.py` wind-down tests never let the run end *during* the apply, so this interleaving is unguarded against re-introduction.
- No scope creep: the delta from `644a968f` touches only `controller.py` and the test file; no deps, no weakened/deleted tests, no protection violations. The earlier apply/refresh/save-failure re-arm paths are present and pass their tests.

## LESSONS PROPOSED
- Restoring a policy flag keyed on listener identity misses the run that ENDS inside the cancel→final-block window (`self._listener` becomes None). Restore the recoverable flag whenever the cancelled run had reported a recoverable error and no replacement run was started (`controller.py:907-929`; deterministic probe).

VERDICT: REJECT: major — a recoverable run that ends during `apply_settings` (not merely after it) still leaves auto-reconnect disarmed forever, reproduced deterministically
