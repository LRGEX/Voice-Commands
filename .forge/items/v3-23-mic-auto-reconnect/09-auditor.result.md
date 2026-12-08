## Audit (third, independent) — v3-23-mic-auto-reconnect, correction round

**Q1 — does the correction fix the item? PASS**

Claim: `apply_settings()` no longer disables auto-reconnect for a listener that survives a UI-only save. Verified at `controller.py:865-872`: after the restart decision, under `_run_lock`, `if self.listening: _allow_reconnect = True; _recoverable_error = False`. The defect was that `_cancel_reconnect_locked` (`controller.py:993-1005`) always sets `_allow_reconnect = False`, and only `_start_locked` (`controller.py:404`) re-armed it, so an apply that needed no restart left the flag false. The re-arm covers exactly the "subject survives" path (`listening` True, no restart); it is skipped when `listening` is False (reconnecting/paused) and when the restart failed (`_start_locked` already handles its own arm). No other caller of `_cancel_reconnect_locked` leaves a surviving listener un-armed (`start_listener`/`stop_listener`/`refresh_input_devices`/`exit` all restart, stop, or close). The `busy → continue` change (`controller.py:1057`) is a dead-end removal, not a behaviour change on a reachable path.

Regression is the same `V323_REG` as the gated round: the fail-before evidence (`08-failbefore.result.md`) fails on the *boolean* `snapshot_flag` before the feature, passes after — its later restart/pause assertions would also catch a re-introduction.

**Commands + results (my own runs):**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **1 passed** (1.77 s)
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → **8 passed** (6.08 s)
- `py -3 -m pytest -q tests/test_controller.py tests/test_listener.py tests/test_smooth_meter.py tests/test_activity.py tests/test_tray.py tests/test_mic_picker.py tests/test_pause_hotkey.py` → **141 passed** (82 s)
- Mutation proof (throwaway `git worktree` in `%TEMP%`, removed + `worktree prune` after): removing only the new `controller.py:865-872` block makes `test_a_ui_only_apply_keeps_auto_reconnect_armed` fail at its `snapshot_flag` wait (line 376) — the new test really guards this fix.

**Test-quality note:** fakes model the real contracts they claim (`FakeStream.active` per `sounddevice.py:1022-1035`; `FinishedStream` drives the real `finished_callback` wiring, so deleting the kwarg fails with `KeyError` at test line 337). The new `test_a_ui_only_apply...` fail-before *mode* in `08-failbefore.result.md` is the pre-feature absence of `reconnecting`, not the apply-disarm defect it was written for (the item's before-commit precedes the first fix); it is redundant evidence, not a tautology — the mutation above proves it targets the defect. The other new tests' pre-fix modes fit their purposes (open failure → `OpenFailListener`; `finished_callback` → no `_stream_dead`).

**Q2 — findings**
- **minor** — `apply_settings` re-arm is unconditional on `listening`; a future path that keeps `listening` True across a *permanent* listener error would re-arm retry. No such path exists today (permanent errors end the run → `_note_end` sets `listening=False`), no test.
- **minor** — `busy → continue` (`controller.py:1057`) would keep `reconnecting=True` (and skip the `finally` notify) if that branch were ever reached with a live listener; still unreachable in current ordering (arming happens only after `_note_end` clears `_listener`), so no behaviour change.
- **minor** — cross-run `_recoverable_error` tagging was not fixed (acknowledged by the builder; needs per-run identity, outside this defect's blast radius; not reproducible).
- **minor** — `tests/test_smooth_meter.py` remains outside the item's file list (minimal allow-list pin approved at gate 1, no assertion weakened).
- No scope creep, no new deps, no docs/tests weakened, no protected paths (`.forge/**`, `CLAUDE.md`, settings/actions/app) touched, no outside-repo state mutated (temp worktree only, removed).

## LESSONS PROPOSED
- In a correction round the runner's fail-before still uses the item's original before-commit, so a test guarding the *previous fix's* regression fails there for the missing feature: confirm the target with a throwaway worktree mutation (revert only the fix hunk) — v3-23 `apply_settings` test.
- A `return` in a poll loop that runs its own `finally` cleanup is not equivalent to `continue`: switching it keeps `reconnecting` True with no notify, which only becomes visible if a listener can go live behind the poll's back.

VERDICT: ACCEPT
