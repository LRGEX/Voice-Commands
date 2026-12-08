Q1 — does it fix the item?

Core reconnect classification: PASS. `listener.py:429-437` marks only `sd.PortAudioError` recoverable, and only while `stop_event` is unset; permanent paths (missing model / no enabled command / no known phrase) stay plain. `listener.py:376-384` + `_stream_dead` (`:451-467`) cover the unexpected stream end; `finished_callback` is wired at `:585-589`. Root cause is removed on both open-failure and mid-run paths.

Re-arm after `apply_settings`/`refresh_input_devices`: FAIL on the failure branches.
- `controller.py:826` clears `_allow_reconnect`/`_recoverable_error` via `_cancel_reconnect_locked()`; `apply_settings`'s `settings.save()` `OSError` early return (`:833-838`) sets only `rearm = was_reconnecting` and never restores those two flags, so the finally re-check at `:905-907` is false and no poll is armed. The controller is left `state=error, reconnecting=False` with no poll — exactly the escalated symptom — and `Gate 1 note 3` explicitly requires this path not to leave it disarmed.
- `refresh_input_devices()` has the same shape: `_reinitialize_audio_seam()` / `_input_device_names_seam()` at `:969-970` sit before the re-arm block (`:973-975`), so a raising seam leaves the poll cancelled and disarmed (`:981` never passes).
- AC2's thread invariant is also racy: `_note_end` clears `_listener_thread` at `:1001` while the thread is still running `_note_end` (it then calls `_notify()`), so `_reconnect_loop`'s busy check at `:1099-1101` can see "no listener" and call `reinitialize_audio` (`:1106`) with the previous `vcv-listener` thread still alive. AC2 says "ONLY after confirming the previous listener thread has exited".

Commands / results (all on `72f9cb1`):
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 4 passed (×3); in a longer sample of ~30 isolated runs it failed once (`test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels`) — the mechanism is the race above; a slow-subscriber probe in a temp worktree made it deterministic.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 31 passed.
- Temp worktree at `72f9cb1` (own probes): save `OSError` while reconnecting → `reconnecting=False, state=error`, mic return never restarts (FAIL); `refresh_input_devices` with a raising re-init seam → same permanent disarm (FAIL); slow `_notify` subscriber → `listener_alive_at_reinit == [True]` (FAIL).
- Temp worktree at `73d2da6` with this test file copied: `-k V323_REG` → 3 failed (all parametrized apply/refresh cases), 1 passed — so the new test does target the `was_reconnecting` fix for the right reason. (The runner's `04-failbefore` used base `a39e763`, where the whole feature is absent; it only proves the feature, not this fix.)

Test quality: fakes model the installed sounddevice contract (`active`, `finished_callback`, documented paths) and no real mic is opened; barriers are Events. Gap: no test covers the `settings.save` `OSError` early return or a raising refresh seam — the two paths that violate AC2/Gate 1 note 3. The shipped `listener_alive_at_reinit` assertion is load-sensitive (confirmed), so the suite is not fully deterministic.

Q2 findings
- **major** `controller.py:833-838` — `apply_settings` save failure disarms auto-reconnect permanently (AC2; Gate 1 note 3). Reproduced.
- **major** `controller.py:969-981` — `refresh_input_devices` raising seam disarms auto-reconnect permanently. Reproduced.
- **major** `controller.py:1001` vs `:1099-1106` — re-init can run while the previous listener thread is alive; the delivered regression is flaky because of it (AC2's "previous thread has exited" invariant).
- **minor** no test for either early-return path; `tray.py` untouched (behavior comes correctly from `status_text`, so no gap).
- No scope creep: only `controller.py`, `listener.py`, `window.py`, the new test, and the one allow-list/assert edit in `test_smooth_meter.py`.

## LESSONS PROPOSED
- Cancel-then-rearm helpers must restore the policy flags on EVERY exit (early `return`/exception included), not just the success path: `_cancel_reconnect_locked` cleared `_allow_reconnect`/`_recoverable_error`, and the `OSError`/seam-exception returns never restored them (`controller.py:826,837,969,905`).
- `_note_end` nulls `_listener_thread` before the thread is dead (it still calls `_notify`), so "previous listener has exited" cannot be inferred from that handle; a reconnect poll must join the thread it was armed for (`controller.py:1001,1099`) — the slow-subscriber probe makes the live-thread re-init deterministic.

VERDICT: REJECT: apply_settings save-OSError and refresh_input_devices seam-exception permanently disarm auto-reconnect (AC2/Gate 1 note 3), and reinitialize_audio can run while the previous listener thread is still alive (flaky regression).
