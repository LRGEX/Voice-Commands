## Q1 — Does it fix the item completely?

**Claim (normal apply/refresh re-arm): PASS.** The escalated defect is fixed on the main paths:
- `controller.py:819-826` captures `was_listening`/`was_reconnecting`, then cancels the pending poll.
- `controller.py:885-900` restores `_allow_reconnect` / `_recoverable_error` and sets `rearm` for a UI-only apply, a run that died during the apply, and a waiting poll.
- `controller.py:901-909` releases `_toggle_lock`, joins `pending`, re-checks under `_run_lock`, and only then arms the ONE replacement poll.
- `controller.py:952-985` does the same for `refresh_input_devices()`.
- The paused negative case stays disarmed (`elif` requires `was_listening or was_reconnecting`), matching AC2 and Gate 1 notes 2/4.

**Claim (early-return safety — Gate 1 note 3 / AC2): FAIL.**
`controller.py:833-838`: on `settings.save()` `OSError` the code only sets `rearm = was_reconnecting`, but `_cancel_reconnect_locked()` at `controller.py:826` already cleared `_allow_reconnect` and `_recoverable_error` and the OSError branch never restores them. The guard at `controller.py:903-904` (`self._allow_reconnect and self._recoverable_error`) is therefore always False on this path, so the waiting microphone is **permanently** disarmed (`state=error`, `reconnecting=False`, no poll) — exactly the escalated symptom. The inline comment "must still hand a waiting microphone back to the poll" is not what the code does.

Reproduced on this tree with injected seams (controller with a recoverable-error listener, `settings.save` raising `OSError("disk full")`):
```
reconnecting before apply: True
apply result: (False, 'could not save the settings: disk full')
reconnecting after OSError apply: False state: error
```
(scratch script in OS temp; no repo writes). This is a **major** finding: AC2 says `apply_settings()` while already reconnecting must re-arm unless it restarted listening cleanly, and Gate 1 note 3 names this exact path.

**Test commands**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 4 passed (repeated 6×, 4 passed each; single test 15×, 0 failures).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 31 passed.
- `py -3 -m pytest -q tests/test_controller.py` → 12 passed.
- `py -3 -m pytest -q tests/test_listener.py tests/test_tray.py tests/test_window.py tests/test_activity.py tests/test_mic_picker.py tests/test_pause_hotkey.py` → 130 passed.
- Fail-before (`04-failbefore.result.md`): 4 REG tests fail on assertion at `a39e7638`, pass at `72f9cb16`; the apply/refresh REG fails for the "no reconnecting state" precondition, which is the whole-feature mode Gate 1 note 1 explicitly approved — judged valid, not a tautology.

**Test-quality note.** The fakes model the real contract they replace (`FakeStream.active` per sounddevice.py:1022-1035, `finished_callback` per :936-948) and no test opens a microphone or calls real `reinitialize_audio`. One run of the REG failed while two pytest sessions were started concurrently; not reproduced in 15 isolated single-test runs or 6 suite loops, so it is attributed to that self-inflicted parallel load, not counted as a finding. **Gap:** no test covers `settings.save()` raising `OSError` while reconnecting, which is why the above defect passed.

## Q2 — Does it introduce anything?

No out-of-scope edits, no new deps, no weakened tests; window/tray affecting suites (130 tests) green. No protection or destructive-operation violations. Only the major in Q1.

## LESSONS PROPOSED
- A comment that claims a re-arm ("must still hand a waiting microphone back") is not the guard: test every early-return path (`OSError`) while reconnecting, and assert the flags the final guard reads were restored (controller.py:833-838 vs :903).
- The fail-before REG should exercise the re-arm fix against `73d2da6a` (per Gate 1 note 1); against `dev` it only proves the feature is absent — keep both, but state which commit proves which.

VERDICT: REJECT: major — apply_settings() with settings.save() OSError while reconnecting leaves the controller permanently disarmed (state=error, no vcv-reconnect), violating AC2/Gate 1 note 3; no test covers it.
