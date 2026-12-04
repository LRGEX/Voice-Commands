## Q1 — Does it fix the item completely?

**Claim (from the diff):** after a listener ends on its own, `_note_end` changes state to `paused` but no subscriber was notified, so the tray keeps a green "listening" icon/tooltip forever.

Root cause verified at file:line: `controller.py:210-221` (_pre-fix_ `_note_end`) wrote `_listener=None`, `listening=False`, `state=paused`, `message="listener ended"` and returned. The run's last event (`stopped`, `listener.py:150` finally) is dispatched by `_dispatch` at `controller.py:239`, whose `"stopped"` branch changes nothing — it usually fires **before** `_note_end` sets paused. Nothing else notified on that path. `_note_end` now calls `self._notify()` at `controller.py:226`, outside `_run_lock` (so a subscriber may re-enter), guarded by the identity check at `:213` and the `state == STATE_LISTENING` check at `:219` (Gate note 1: an earlier error survives). PASS for the reported defect.

Sibling check (adversarial): `stop_listener` (`controller.py:150-178`) **also** changes `state`/`listening` without notifying and depends on the run's `stopped` event; the new comment at `:255-259` claims "stop_listener / _note_end … notify the subscribers themselves", which is not true for `stop_listener`. See Minor 1.

## Test commands + results

- `py -3 -m pytest -q` → **83 passed**, 1 warning, ~11 s. Repeated **12×**: 83 passed every run.
- `py -3 -m pytest -q tests/test_tray.py tests/test_app.py tests/test_controller.py` → 21 passed, 8/8 clean, but **2 failures in 43 runs** total (one in two different batches) — see Minor 2 (a pre-existing race, not this diff).
- Fail-before (`13-failbefore.result.md`): `-k ITEM04` only — it exercised just `test_toggle_10_cycles_ITEM04_REG…`. The two tests this fix actually needs (`test_listener_ending_alone_pauses_but_keeps_an_error`, `test_tray_follows_a_listener_that_ends_on_its_own`) were **not** in the runner's fail-before.
- I measured those two on the current tree with `_note_end` replaced in-memory by its pre-fix body (no repo writes): subscriber saw paused **0/80**; tray title agreed **0/40**. So both tests fail reliably for *this* defect and would catch a re-introduction — not tautological, not a mock (real Listener on WAV, real pystray/Pillow object, real mutex in the other tests).

## Test-quality note

The new tests use the real `AppController`, real `Listener` with injected WAV/sender, real `TrayIcon`/`PIL` images; `run()`/`run_detached()` is never called. `RecordingTray` in `tests/test_app.py` stands in for the app's own component to test the `--paused`/lock/exit wiring — acceptable, but it means the real detached-loop + Exit path is only covered by the builder's manual check (I did not re-run it; that would put an icon in the user's tray). I wrote only under `%TEMP%`; `git status` shows no repo change from this audit.

## Q2 — findings

**Minor 1 — `stop_listener` still changes state without its own notify, and the new comment asserts otherwise.** `controller.py:165-166` sets `state=paused`, then relies on the `stopped` event. Deterministic repro (`_FakeRun` that puts `{"stopped"}` then parks): after a concurrent `stop_listener()`, `state == "paused"`, `listening=False`, but the last notification is still `listening` ("Voice Commands — listening (1 command)"). Reachability with the shipped listener: effectively none — the mic source never ends, an exception produces an `error` (state preserved and it stays red), and a user stop sets paused *before* `stop_event.set()`, so the event carries it. Same shape as the prior "stuck run" minor and will resurface if v0-05 changes what ends a run. Cheapest robust fix: `_notify()` at the end of `stop_listener` after releasing `_toggle_lock`, plus a test using the existing `_StuckListener`.

**Minor 2 — flaky test (pre-existing, not caused by this diff): `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip`.** `_start_listener` sets `command_count = len(config.commands)` = 2 (`controller.py:139`); the test waits only for `warnings != []` and then asserts `command_count == 1` before the `listening` event (which sets it to 1, `:235`) has been dispatched → `assert 2 == 1`. Confirmed with `git show 189ef76` (same test and same `_start_listener` code), so it predates the diff. Fix: `wait_until(lambda: controller.command_count == 1)`.

**Minor 3 — mild scope creep in the correction commit.** `630dc75` (the notify fix) also adds `test_paused_mode_brings_up_a_tray_with_no_listener` (46 lines), which does not exercise `_note_end` and passes on the pre-fix tree; it is extra coverage for Gate note 2, not a regression test, and the `-k ITEM04` fail-before never selects it. Also, if `on_exit` in its `RecordingTray` raised, the `threading.Timer` would leave `quit_event` unset and the test would hang rather than fail.

**Minor 4 — observation (test infra, pre-existing):** pystray registers a Win32 class named `"%s%dSystemTrayIcon" % (name, id(self))` (`_win32.py:373-385`); if an `Icon` is collected and a new one reuses its address, `RegisterClassEx` raises `WinError 1410: Class already exists`. I hit this in an ad-hoc loop creating icons back-to-back; the suite (one more real `TrayIcon` added here) passed 25+ runs, so it is latent, not current.

No protected path touched (`.forge/`, `CLAUDE.md`, model, `Start.bat`), no test weakened, no new dependency (pystray/pillow already in `requirements-dev.txt`), no recognition/settings behaviour change.

## LESSONS PROPOSED
- [project] `stop_listener` must notify its own state change; the comment at controller.py:255-259 claims it does but it never calls `_notify()` (deterministic fake repro: last notification "listening", state "paused").
- [project] Wait for the event that sets a value before asserting it: `test_unknown_word_warning…` reads `command_count` after waiting only for `warning`, racing the later `listening` event (2 failures / 43 subset runs).
- [runner] The fail-before selector `-k ITEM04` executed 1 of the 3 new tests; the two notification regressions had to be measured by hand. Check the selector against every test the diff adds.

VERDICT: ACCEPT
