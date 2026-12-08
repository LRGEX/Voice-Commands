## Q1 — Does it fix the item completely? **PASS**

Verified the diff `1f798bc..6f86e14` (the escalated work plus this round's additions; `dev` is HEAD).

- **Recoverable detection** — `listener.py:428-436` catches `sd.PortAudioError` and adds `"recoverable": True` only when `stop_event` is unset; every other exception stays plain (`:437`). Mid-run device loss is detected on `queue.Empty` via `_stream_dead()` (`:441-455`) using the real `RawInputStream.finished_callback` (`:585`) and `.active` (`sounddevice.py:1022-1035`, installed 0.5.6 `RawInputStream.__init__` accepts `finished_callback`). Permanent paths (missing model/no command/no phrase) never raise `PortAudioError`, so they remain non-recoverable. `stopped` is still emitted in `finally`.
- **Reconnect loop** — seams on `__init__` default to the real functions and resolve at call time (`controller.py:1098-1115`); exactly one `vcv-reconnect` daemon (`_arm_reconnect_locked`, `:1117-1132`); cancel-event wait (`:1134+`); PortAudio is re-inited only after `prior`/`_listener_thread` is dead; device gate distinguishes string vs `None`/int (`_device_present`, `:1102`); seam exceptions swallowed; `reconnecting` exposed in `snapshot()` (`:1378`).
- **Cancellation/re-arm** — `stop_listener` (`:429-440`), `toggle()` (`:475-484`), `exit()` (`:507-516`), `apply_settings` (`:835-955`, incl. save-`OSError` early path and the final `was_reconnecting/was_recoverable` re-arm), `refresh_input_devices` (`:987-1055`, incl. raising seam) all set the cancel event, clear `reconnecting`, and join bounded. The two new commits correctly preserve `was_recoverable` in the "Try again refused during wind-down" and "run ends inside the save" windows (`controller.py:321-337`, `:904-930`).
- **UI/tray** — banner/subtitle use `reconnecting` (`window.py:3704`, `:4029`); tray tooltip inherits `status_text` → `RECONNECT_MESSAGE` (`controller.py:225-226`, `tray.py:237`). Permanent errors do not arm.
- Test file has no remaining bare `len(listener_threads()) == 1` after `listening is True`; all such checks are inside `wait_until` (`:293, :607, :669, :707`); the module-scoped `reconnect_ui` uses `shared_root` (L68).

**Tests run**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` ×10 → **10 passed** each run (10/10 green).
- `tests/test_mic_auto_reconnect.py test_smooth_meter.py test_controller.py test_tray.py test_window.py test_mic_picker.py` → **110 passed** in 73 s.
- Full suite `py -3 -m pytest -q` → **545 passed, 2 skipped** in 543 s.

**Fail-before** (`12-failbefore.result.md`): before `1f798bc` all 10 `V323_REG` tests fail (absence of `reconnecting`/no poll), after HEAD 10 pass — failures are assertions about the defect, not load errors. Test-quality: `FakeStream` models the real `active`/context contract, `FinishedStream` models `finished_callback` and the test *drives* it, `make_reconnect_controller` degrades via `TypeError` for the before-tree; no real microphone or real `reinitialize_audio` is reached.

## Q2 — Introduces anything?

No blockers or majors. Scope is exactly `listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, and the allow-list kwarg in `tests/test_smooth_meter.py`; no `settings.py`/`actions.py`/`app.py`/CLAUDE/.forge product edits, no new deps.

- **minor** — `test_V323_REG_reinit_waits_for_the_listener_thread_to_exit` first asserts `seams.reinitialize_calls == 0 or not any(...)`; the `or` branch is slightly permissive, though the post-release `not any(...)` assertion still catches a re-init under a live thread.
- **minor** — `tray.py` itself is unchanged; the requirement is met through `AppController.status_text`/`tooltip` rather than a tray-local check.

## LESSONS PROPOSED
- Re-run audit: when a follow-up change keeps a policy flag alive for a "winding-down" run, test BOTH orders (error→end and end-inside-save), because a single flag-restore site silently misses the other (v3-23-r-r commits `b989242`/`6f86e14` each fixed one order).

VERDICT: ACCEPT
