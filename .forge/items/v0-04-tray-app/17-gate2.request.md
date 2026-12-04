# Gate 2 request — item v0-04-tray-app (2026-12-04T22:58:55.081Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

## Q1 — Does it fix the item completely?

**Claim: after a listener ends on its own (WAV EOF / `run()` returning), the controller's state moved to `paused` but no subscriber was ever notified, so the tray kept a green "listening" icon and tooltip forever. No test asserted tray/controller agreement.**

Root cause verified at file:line:
- `controller.py:210-221` — `_note_end()` wrote `state = STATE_PAUSED`, `message = "listener ended"`, `listening = False` and returned.
- `controller.py:250-257` — `_dispatch`'s `"stopped"` branch deliberately changes nothing, and `_notify()` after `_handle` (:239) fires while the state is still `"listening"` (the listener puts `stopped` in its `finally` *before* `_note_end` runs — `listener.py:150`).
- So the only path carrying the pause to the UI was missing. Nothing else in the file writes `state` without a notify: `:147-155` (listening) is followed by the dispatcher notify; `:163-168` (stop) is followed by the run's `stopped` event; `:194-205` (exit) tears the dispatcher down anyway.

**Fix:** `controller.py:222-226` — `_notify()` at the end of `_note_end`, outside `_run_lock` (so a subscriber may re-enter). It runs on the listener thread; `tray.refresh` is the only subscriber, and the guard `if self.state == STATE_LISTENING` (:219) keeps Gate-note-1 semantics (an earlier `error` survives). PASS.

## Test commands + results
- `py -3 -m pytest -q` (full suite): **83 passed**, 1 warning, 11.10 s.
- New tests, 10 consecutive runs (`test_listener_ending_alone_pauses_but_keeps_an_error`, `test_tray_follows_a_listener_that_ends_on_its_own`, `test_paused_mode_brings_up_a_tray_with_no_listener`): **3 passed** every run — not flaky.
- Runner fail-before (`13-failbefore.result.md`) exercises only `-k ITEM04` (1 test), i.e. **not** these tests, so I measured them myself on a read-only `git archive` copy of HEAD in `%TEMP%` (model copied in; copy removed afterwards) with the four-line `self._notify()` block deleted: **both fail, 5/5 runs, for the intended reason** — `AssertionError: the pause was never shown to a subscriber` and `the tray still shows 'Voice Commands — listening …'`. They would catch a re-introduction.
- Guard pins from the earlier audit rounds re-checked by mutation on the same copy (each guard removed → target test fails): exit self-join guard **CAUGHT**, `_note_end` error-preserve **CAUGHT**, `stop_listener` error-preserve **CAUGHT**, missed-join keeps the run **CAUGHT**, refusal notify **CAUGHT**.
- Live: `py -3 app.py --paused` ran 5 s with no traceback and no output; a second real start printed `Voice Commands: already running` and exited 0. I killed only the two processes I started (verified by command line); the user's `discord_clip_voice.py` processes (40412/51088) were untouched.

**Test-quality note:** the new tests use real pystray `Icon`/`Pillow` images and a real `Listener` on WAV chunks; `run_detached()` is never called, as the item requires. `tests/test_app.py` swaps `TrayIcon` for `RecordingTray`, which is a stand-in for the app's *own* component (the real pystray loop is only covered by the builder's manual check) — acceptable, since it pins the `--paused`/lock/exit wiring, not the icon.

## Q2 — findings
**Minor**
1. `stop_listener` (`controller.py:150-199`) changes `state`/`listening` with no notify of its own; the repaint depends on the run's `stopped` event. If a run outlives `JOIN_TIMEOUT` (the "stuck" path), the tray keeps the old tooltip until the next click (the refusal notify, :115-120). No real listener hits this (`Listener.run` polls the stop event at 0.25 s), but the gap is the same shape as the fixed one.
2. `_note_end` now notifies from the *listener* thread while the dispatcher also notifies; `tray.refresh` reads `tooltip` then writes `icon.title`/`icon.icon` with no lock. A stale write needs a preemption inside that ~2-bytecode window — not observed in 10 runs, theoretical only.
3. `tray.py` docstring cites `_base.py:191-194` for "must be called from the main thread"; the sentence is at `:195`. Other citations (`_win32.py:130-134`, `_base.py:127-153`/`:249`, `_util/win32.py:160` szTip `WCHAR*128`) match.
4. Observation for the user, not a code fault: the console listener running right now was started before this diff, so it holds **no** mutex — the tray app will not refuse while that old process is alive. Restart it (or use the tray app only) after install, or two listeners could double-press Alt+C.

No scope creep (diff touches only `controller.py` + 3 test files), no test/doc weakening, no protected path (`CLAUDE.md`, `.forge/`, model, `Start.bat`) touched in the item.

## LESSONS PROPOSED
- [project] A state change made inside the app's own `finally` must notify its subscribers itself: the Listener's `stopped` event is dispatched *before* that change, so it can never carry it (controller.py:219-226 vs :239).
- [runner] The fail-before selector runs a subset, not the diff: `-k ITEM04` copied all three new test files but executed one test, so the two notification regressions had no fail-before evidence until the auditor measured them by hand. Check the selector against every test the diff adds.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 8dff9fa

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 12327 ms)

## Item

ITEM: v0-04 tray app — app.py + tray.py: the listener on a worker thread, a tray icon with status colour + tooltip, a Listening on/off toggle, Exit, and a single-instance lock shared with the console wrapper
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" and "Architecture" (user "approved") + Roadmap v0.4 + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only as a console script. The user wants a tray app (v0) with a status window next (v0-05). This item
adds the tray and the thread structure the window will plug into.

DESIGN (binding, from the approved architecture):
- Threads: the MAIN thread is reserved for Tk (v0-05 puts the CustomTkinter window there). So the tray must NOT own
  the main thread: use pystray's detached mode or its own thread — the investigator MEASURES in the installed pystray
  0.19.5 source (`%APPDATA%\Python\Python312\site-packages\pystray\_win32.py` + `_base.py`) which calls are safe from
  which thread on Windows (run / run_detached / icon.icon / icon.title / icon.menu / update_menu / stop) and cites the
  lines. In this item the main thread runs a small loop (or `threading.Event.wait`) that v0-05 replaces with Tk.
- One `AppController` (in `app.py` or `controller.py`) owns the state: listening on/off, last status, the listener
  thread, the events queue. Only the controller starts/stops the listener. UI parts (tray now, window later) call
  controller methods and read its state; they never touch the listener or its thread directly.
- Events flow: Listener → its `queue.Queue` → ONE dispatcher thread in the controller → state update → notify
  subscribers (the tray). No other thread reads the listener queue.
- Toggle OFF = set the listener's stop event and join it (≤ 2 s); the mic stream is closed. Toggle ON = a NEW Listener
  on a new thread with the current settings (settings.load). Toggling twice quickly must never leave two listener
  threads (two listeners = double hotkeys).
- Exit = stop the listener (join ≤ 2 s), stop the dispatcher, stop the tray icon, release the lock, process ends.
- Status → icon: green = listening, grey = paused (off), red = error (listener error event or no command left), plus
  a short tooltip ("Voice Commands — listening (2 commands)" / "paused" / "error: <message>"). Icons are drawn with
  Pillow in code (no image files needed). Last trigger shown in the tooltip ("last: discord clip that 1.00").
- Menu: a disabled status line, "Listening" (checked item = toggle), "Exit". ("Open window" comes in v0-05.)
- Single instance: a Windows named mutex via ctypes (`CreateMutexW` + `GetLastError() == ERROR_ALREADY_EXISTS`;
  cite the Microsoft docs) named e.g. `Local\VoiceCommands.Listener`. BOTH `app.py` and `discord_clip_voice.py`
  take it, so the tray app and the console wrapper can never run together. A second start prints / shows
  "already running" and exits with code 0 without starting a listener. The mutex is released at exit (and by the OS
  on a crash).
- Settings errors and listener warnings (unknown words) appear in the tooltip/status line, never as a crash.

SCOPE: `app.py` (entry: `py -3 app.py`), `tray.py`, the controller module, the lock helper, the lock call in
`discord_clip_voice.py`, tests. `listener.py` / `settings.py` only if a seam is missing, and then no behaviour
change (state each line changed).

TESTS (real pystray/Pillow objects, real Listener on WAV sources with an injected sender, real Windows mutex; lessons
L1–L15):
- controller: toggle on → listening event → state "listening"; toggle off → listener thread dead within 2 s and state
  "paused"; on/off/on/off fast (10 cycles) → never more than ONE live listener thread (count threads);
- dispatcher: a triggered event from a WAV fixture updates "last trigger"; an error event → state "error";
- exit: every thread the app started is dead within 3 s;
- tray: the icon image per state is created (size, colour of the centre pixel differs per state); the menu has the
  3 entries and the checked state follows the controller. Do NOT call `icon.run()` in tests (no real tray icon).
- single instance: first acquire OK, a second acquire with the same (test-unique) name reports "already running",
  release then re-acquire OK; `discord_clip_voice.main` exits 0 without a listener when the lock is held;
- REGRESSION: the 10-cycle toggle test (no second listener thread).

MANUAL CHECK (builder, once, write the result): start `py -3 app.py` for ~10 s with a fake/WAV audio source or with
the listener OFF (do NOT open the real mic, do NOT send real keys — the user's own listener may be running), confirm
the tray icon appears and Exit ends the process; then confirm no python process from this check is left.

OUT OF SCOPE: the window (v0-05), pythonw/startup (v0-06), settings editing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (pystray, Pillow ImageDraw, ctypes CreateMutexW/GetLastError/ReleaseMutex/CloseHandle); test-only helpers
live under `tests/` (L15); never open the real mic or send real keys.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-04-tray-app/17-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 17)
