**Auditor 10 (adversarial) — v3-23-mic-auto-reconnect, diff 5cfcaa4..b340a1 (+ base 83de5df for the full item change)**

## Q1 — Does it fix the item?

**Main paths: PASS.** Root cause verified at file:line, not from messages.
- `listener.py:373-381` — a real PortAudio stream that dies mid-run (`finished_callback` set at `listener.py:580-586`, or `RawInputStream.active is False`) raises `sd.PortAudioError` on the next `queue.Empty` tick while `stop_event` is clear; `except sd.PortAudioError` at `listener.py:428-438` emits exactly one `{"type":"error", ..., "recoverable": True}` (only when the user did not stop) and `finally` still emits `stopped`. Permanent errors stay on the plain `except Exception` path.
- `controller.py:1151-1159` + `controller.py:948-967` arm the single `vcv-reconnect` poll; `_reconnect_loop` (`controller.py:1021-1080`) joins `prior` before `_reinitialize_audio_seam()`, holds `_toggle_lock` for re-init/`_start_locked`, re-checks `cancel/closed` before starting, and swallows seam exceptions. `_start_locked` (`controller.py:395-403`) resets the handle/flags so a fresh failing run re-arms. `toggle()` (`controller.py:463-474`), `stop_listener()` (`controller.py:418-436`) and `exit()` (`controller.py:496-511`) cancel under `_run_lock` before taking `_toggle_lock` and join after release; `_closed` is set under the lock before disarm.
- UI: `window.py:3704-3706` (subtitle) and `window.py:4027-4032` (banner, `retry: True` kept); tray tooltip follows `controller.status_text` (`controller.py:224-226`, `tray.py:116,132`). "Try again" → `start_listener()` cancels the poll first (`controller.py:323-331`).

**But AC2 is only partially closed — FAIL on one path.** `apply_settings()` disarms reconnect at entry (`controller.py:819`), and its final re-arm only runs `if self.listening` (`controller.py:866-872`). If the listener ends *during* the apply (the whole `_toggle_lock` body, incl. `settings.save`), `_handle` sets `_recoverable_error=True` while `_allow_reconnect` is False and the state goes `error`; `_note_end` then sees `_allow_reconnect` False and arms nothing; the final block sees `listening is False` and does not re-arm. Result: `state=error`, `reconnecting=False`, `_allow_reconnect=False`, `_recoverable_error=True` — exactly the old symptom (manual "Try again" needed), after a successful `apply_settings` return.

I confirmed this deterministically in a throwaway `git archive HEAD` copy under `%TEMP%` (removed): patched `controller.settings.save` to kill the stream and wait for the listener thread to exit, then a UI-only apply. Output:
`apply -> (True, None)` / `state error listening False reconnecting False allow False recoverable True started 1`; the wait for `snapshot()["reconnecting"]` failed after 3 s. Same window exists for a restart-field apply: the run dies during `save`, so `listening` reads False and no restart/new run is armed.

## Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **1 passed** (fail-before evidence in `08-failbefore.result.md`: fails at the first `snapshot()["reconnecting"]` assertion on 83de5df, passes after — a real assertion, not a load error; no tautology, the seam is not the thing under test).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py tests/test_listener.py` → **34 passed**.
- `py -3 -m pytest -q tests/test_controller.py tests/test_tray.py tests/test_activity.py` → **47 passed**.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → **8 passed**.

## Test-quality note
Fakes model the measured contract: `FakeStream.active` mirrors `sounddevice.py:1022-1035`; `FinishedStream` drives the real `finished_callback`; `OpenFailListener` raises the real `sd.PortAudioError` through the real `run()` classifier. `MicSeams` records listener liveness at re-init and the tests assert `not any(...)`. Barriers are `threading.Event`, teardown is `close_controller()`, UI uses one module-scoped `StatusWindow`/tray on `shared_root`. `NEW-TESTS-CMD` covers both copied test files; each new test fails pre-fix for its own reason (open failure, missing callback kwargs, missing re-arm). No coverage gap found here — the gap is product code, not tests.

## Q2 findings
- **major** — `apply_settings` still loses auto-reconnect when the run ends during the apply (`controller.py:819` + `controller.py:866-872`; probes above). Fix: in the final `_run_lock` block, when `not self.listening and self._recoverable_error and not self._closed`, re-arm (`_allow_reconnect = True` then `_arm_reconnect_locked()`) instead of silently clearing; add a barrier test for the disconnect-during-apply case.
- **minor** — `requirements.txt` leaves `sounddevice` unpinned; `finished_callback` is a 0.5.x API (installed 0.5.6, cited at `listener.py:578`). An older dev install raises `TypeError`, not `PortAudioError`, i.e. a permanent error and no listening. The frozen build is fine.
- **minor** — `tests/test_smooth_meter.py` is edited although not in the item's SCOPE list; needed for the new kwarg allow-list, test-only, no behaviour change.
- No protection violations, no destructive/git ops, no new deps, no edits to `CLAUDE.md`/`.forge/**`, no real-stream or paid calls in tests.

## LESSONS PROPOSED
- A settings apply cancels the reconnect poll first; re-arm must run even when the run ended during the apply, not only `if self.listening` (`controller.py:866-872`, reproduced: `reconnecting=False, recoverable=True` after a True/None apply).
- `finished_callback` requires sounddevice ≥ 0.5.x; an unpinned `requirements.txt` turns an old install into a permanent `TypeError` instead of a recoverable mic error.

VERDICT: REJECT: major — a mic disconnect during a settings apply leaves `state=error`, `reconnecting=False` forever (AC2 violated; reproduced in a temp copy)
