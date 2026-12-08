## Q1 — Does it fix the item completely? **PASS**

- **Target 1 restored**: `controller.py:859-865` — the `apply_settings` save-`OSError` early return now restores `_allow_reconnect`/`_recoverable_error` for `was_reconnecting or was_recoverable` (captured at `:996-999`), matching the successful-save sibling at `:1039-1045`. The 14-auditor reproducer (wind-down run + save `OSError` → `state=error, reconnecting=False` forever) is pinned by `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed`.
- **Target 2 restored**: `tests/test_mic_auto_reconnect.py:1050-1094` drives the REAL `Listener` for all three permanent paths (no enabled command, bad `model_path`, unknown phrase), asserts a non-empty error list, `"recoverable" not in event`, and a trailing `stopped`. Mutation check in a throwaway `git worktree` (removed afterwards, pruned): adding `"recoverable": True` to the no-enabled-command error at `listener.py:331-334` makes `test_V323_REG_real_listener_permanent_errors_are_not_recoverable` **fail** (1 failed). Pre-fix the same mutation passed all relevant suites.
- Recoverable classification unchanged and still correct: `listener.py:376-382,433-441` (`PortAudioError` recoverable only when `stop_event` clear; `.active`/`finished_callback` death detection), permanent paths `:331-342` + generic `except` remain plain.
- Extra fix in this commit is also sound: `controller.py:335-346` arms the poll inside the restore (`_arm_reconnect_locked(self._listener_thread)`) so a run exiting inside the refusal gap cannot lose the wakeup; `_reconnect_loop:1178-1184` still busy-waits on `_listener_thread`, so it never re-inits under a live stream. `controller.py:1010-1021,1031-1045` restores flags on the refused-stop/raising-seam/failed-restart paths for `was_recoverable` too; the `finally` at `:1049-1057` arms only when no listener is listed.

### Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **14 passed, 8 deselected** (7.1 s).
- New pair repeated 5×: `-k "refused_run_ends or refresh_refusal"` → **2 passed** every run (1.5–1.8 s), no flake.
- Radius (`test_mic_auto_reconnect`, `test_smooth_meter`, `test_controller`, `test_tray`, `test_window`, `test_mic_picker`) → **114 passed** (102 s).
- Read `07-failbefore.result.md`: on `00d4bd8` **2 failed / 12 passed**, both at the intended `snapshot_flag` assertions ("disarmed auto-reconnect for good"), after `337d121` **14 passed** — real assertion-mode fail-before, not a load error, and it discriminates the parent fix.

### Test-quality note
Both new tests are barrier-driven (no fixed sleeps), use injected `reinitialize_audio`/`input_device_names` seams and `close_controller` in `finally`; no real mic or real re-init is reached. The refusal-gap test's `_start_locked` wrapper releases the run after the refusal decision but before the restore — exactly the ordering hole. The `_stop_locked` fake in the refresh test sets `listening=False` and returns `False` but does not mirror the real method's re-registration of `_listener`/`_listener_thread`; it leaves them untouched, which is close enough to the real refused-stop state (live thread retained), so the test exercises the intended branch. No weak/vacuous assertions found.

## Q2 — Findings
- **minor** — this commit goes beyond the Gate 1 note "apply only the two planned patches": `controller.py:335-346` and the two refusal-gap tests address the 05-auditor findings. They fix the item's own `state=error` forever symptom, so this is not scope creep, but the Gate 1 notes are now stale and should be amended.
- **minor** — `test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed`'s fake `_stop_locked` omits the real method's `_listener`/`_listener_thread` re-registration and `stop_event.set()`; the path under test is still reached correctly, but the fake is not a full contract model.
- No weakened/deleted tests, no new deps, no out-of-scope product edits (`listener.py`/`window.py` from the record branch; `tray.py` needs none — `tooltip` reads `status_text`). No protection/law violations; tree changes outside `.forge/**` are exactly the scoped files.

## LESSONS PROPOSED
- A restore of reconnect policy flags must ARM the poll in the same critical section: a winding-down run's `_note_end` can run inside the refusal gap and silently lose the wakeup (controller.py:335-346 vs :1085-1092).
- Every early return in a cancel-on-entry path (`refresh_input_devices`, apply save-`OSError`) must restore the flags for BOTH `was_reconnecting` and `was_recoverable` (controller.py:859-865, :1010-1021).
- A permanent-error classifier needs a REAL-`Listener` mutation pin; a fake that merely omits `recoverable` pins the fake, not the classifier (mutation at listener.py:331 passes it).

VERDICT: ACCEPT
