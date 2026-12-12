# Gate 2 request — item v3-30-window-loop-resilience (2026-12-12T01:35:59.475Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — does it fix the item completely?

**Root cause (verified from code, not messages).** `StatusWindow.drain()` is still the only consumer of the request queue (`window.py:767`, `get_nowait` at `:786`; producers `request()` `:749`). The single 100 ms re-arm is now **outside** the guarded pass: `window.py:843-844` `elif self._running: self.root.after(self.drain_ms, self.drain)`, the one-job rule is unchanged (`:770-774`) and `finally: self._draining = False` is intact (`:845-846`). The pass body is wrapped in `try/except Exception: error_log.log_exception("drain")` (`:779-828`); items are popped before handling (`:786`), so a raising item is dropped and later requests run next pass. Crucially the exit check sits **outside** the guard (`:829-840`), so a raising `on_exit` is logged and followed by best-effort `root.quit()`, letting `app.py`'s idempotent `finally` end the loop. **PASS.**

- Error log (`error_log.py:76/107` install/reset, `:156-160` timestamp+traceback, `:153` dedup, `:41-42,164-179` 256 KB→64 KB bound, `:159-168` never raises, `:55-64` call-time `settings.default_path`, L67). **PASS.**
- Second start (`app.py:76` on the already-running path; `watch_show` `:109-124` only queues `"open"` and, after the round-2 correction, **never returns**; event created `:135`, closed `:196`). `--quit`/`--self-test` untouched. **PASS.**
- Registration: `self_test.py:66`, `tests/test_packaging.py:24,29`. **PASS.**
- Scope: `d94b8de..40e90b5` = 8 files, all in SCOPE (no listener/controller/settings/actions/updater/installer/CLAUDE.md/.forge; no new deps).

**Commands I ran**
- `TEST-CMD` (10 files): **100 passed, 1 skipped, 1 failed** (456 s) — the failure is the *pre-existing* `tests/test_quit.py::test_quit_with_no_running_instance_exits_0_at_once` (2.28 s vs a hard 2.0 s budget). It passes standalone and on a re-run of `tests/test_quit.py` (**3 passed**). Measured `app.py --quit` startup is not slower after the fix (post 1.02–1.34 s, pre `d94b8de` 1.03–1.67 s, 6 interleaved runs each), and `test_quit.py` is unmodified → load flake, not a regression.
- `tests/test_window_loop_resilience.py` ×2: **8 passed** (15.8 s / 13.9 s).
- Independent mutations at `40e90b5` in a temp `git archive` copy (removed; model junction removed, real model intact, APPDATA has no `error.log`, `git worktree list` clean): removing `error_log.log_exception("drain")` → **VC330A fails**; removing the `_shutdown()` try/except → **VC330H fails**. Both pins are real, not tautologies.
- `11-failbefore.result.md`: before `['MainThread']` vs `['MainThread','MainThread']` (exit 1), after pass; `NEW-TESTS-CMD` at `20b36aec`: 1 failed (only G) / 7 passed — the correction test's before-mode fits its purpose. `07-failbefore` shows A–F failing at the true pre-fix `d94b8de`.

**Test-quality note.** Fakes are recording subclasses of our own `StatusWindow`/`TrayIcon` (`show()` overridden → nothing mapped); the Win32 calls run for real against test-unique names (real contract). The new file has level-C tests (`app.main()` with a real `mainloop`) but **no `E2E because` line** — rationale is only in the module docstring.

## Q2 — findings

- **minor (report to Architect — deviates from the Gate 1 note):** the note asked `VC330F_REG` to canary `request_show()` on `EVENT_NAME`; the builder **removed** that probe. The reason is sound and L42-shaped (a regressed guard would `SetEvent` the user's live event and pop their window; the quit analogue never probes `request_quit`), but "`request_show` must not swallow the guard's `AssertionError`" is now unpinned — closable safely by patching `show_request._open` to raise and asserting propagation.
- **minor:** no `E2E because <reason>` line for the level-C tests.
- **minor (edge, untested):** `app.py:135` creates the show event *after* `lock.acquire()` (`:70`), so a second start landing in that sub-millisecond window finds no event → `request_show` False → exits 0 showing nothing (the symptom, transiently); `app.py:135` could move before the lock or the path re-check.
- **minor:** no suite-wide autouse `error_log.reset` (unlike `no_real_appdata`); a future test that installs and forgets leaks `threading.excepthook` process-wide.
- **minor:** `reset(root=X)` with X ≠ the installed root leaves the old hook on it, and `install(root=B)` after A drops A's saved reporter (no current caller).
- **minor:** `error_log._write` dedups on the traceback body only, ignoring `where` (`:153`) — the same exception from a Tk callback and drain is recorded once under the first origin; `_truncate`'s "whole line" claim also fails when the 64 KB tail has no newline (not pinned).
- **minor (siblings of the same class, outside the defect's blast radius):** `check_model` (`window.py:3748-3769`) and `anim_tick` (`:4244-4260`) still re-arm only at the end of a non-raising pass; a stall there is cosmetic (Commands-tab poll / mark animation), not the request queue, and untested.
- **minor (out of SCOPE, dev-only):** `discord_clip_voice.py:45` prints "already running" with no show request; the installed exe entry is `app.py` (`build_exe.py:72`), so the user's path is covered.
- No scope creep, no weakened tests/docs, no protection violations, no new dependencies (`error_log`/`show_request` are stdlib-only).

## LESSONS PROPOSED
- A guard canary must never perform the guarded real side effect: `request_show(EVENT_NAME)` would `SetEvent` the user's live event if the guard regressed (tests/test_window_loop_resilience.py:489-517); pin propagation by patching `_open`, not by calling it.
- Second-start wiring needs the event to exist before a racing start can ask: `app.py:135` creates it after acquiring the lock, so a simultaneous second start can still be a silent no-op (no test covers that window).

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — does it fix the item completely?

**Root cause (verified at file:line, not from messages).** `StatusWindow.drain()` is still the only consumer of the queue (`window.py:786` `self.requests.get_nowait()`, producers at 751/755/3716/3915/5144/5152) and its single re-arm now sits **outside** the guarded pass: `window.py:843-844` `elif self._running: self.root.after(self.drain_ms, self.drain)`, with the one-job rule unchanged at `window.py:770-774` and `finally: self._draining = False` at `845-846`. The pass body (`window.py:779-828`) is wrapped in `try/except Exception: error_log.log_exception("drain")`, and items are popped *before* handling, so a raising item is dropped, remaining/`later` items are handled next pass. The exit check (`window.py:829-840`) is deliberately **outside** that guard, so a repeated render failure can no longer block `--quit`/Exit — and a raising `on_exit` is logged and followed by a best-effort `root.quit()`, so `app.main()`'s idempotent `finally` still ends `mainloop()` (pre-fix that pass set `_running=False` and stranded the loop, `_shutdown` at `5239-5252`).

**Expectation 2.** `error_log.py`: `install`/`reset` (`76`, `107`) hook `threading.excepthook` + `root.report_callback_exception`; `default_path()` resolves `settings.default_path()` *inside* the body (`55-64`, L67) so `no_real_appdata` is heard — I confirmed no `%APPDATA%\VoiceCommands\error.log` was created by the suite run; dedup by traceback body with a `repeated N more times` line (`140-168`); bound `MAX_BYTES 256 KB → KEEP_BYTES 64 KB` at whole-line boundary (`41-42`, `170-179`); every write is `except Exception: pass`.

**Expectation 3.** `app.py:76` signals the derived show event on the `already running` path and returns 0; `watch_show` (`app.py:109-119`) only `window.request("open")`, and (the round-2 correction) **never returns** after one signal, so every second start reaches a waiter. `--quit`/`--self-test` untouched (`app.py:52-56`, `222-231`). **Expectation 4**: test-unique names via `unique_quit_event_name`→`name_for()`; guards at root `conftest.py:99-124`; registration in `self_test.py:66` and both `PRODUCT_MODULES`/`LOCAL_MODULES` (`tests/test_packaging.py:16-27`) — meaningful, they're read by the AST/import tests.

**Test commands I ran**
- `TEST-CMD` (all 10 files): **101 passed, 1 skipped** (343.69 s).
- `pytest -q tests/test_window_loop_resilience.py`: **8 passed** (14.73 s).
- `11-failbefore.result.md`: verdict `fail-before ok`; before `['MainThread']` vs `['MainThread','MainThread']` (exit 1), after pass; `NEW-TESTS-CMD` before = 1 failed / 7 passed, i.e. only the new correction test fails on the round-1 base — its before-mode fits its purpose.
- Independent mutations in a temp `git worktree` at `40e90b5` (removed with `git worktree remove --force` + `prune`; repo left clean): `window.py` from `d94b8de` → VC330A/B/H **fail** (3 failed); `error_log.log_exception("drain")` replaced by `pass` → VC330A **fails** (the wiring is pinned, as claimed); `return` re-added in `watch_show` → VC330G **fails**; `window.py`+`app.py` from `d94b8de` → **6 failed, 2 passed**.

**Test-quality note.** Fakes are recording subclasses of our own `StatusWindow`/`TrayIcon` (`show()` overridden → nothing mapped on the user's screen), the Win32 calls run for real against test-unique names (real contract, not accept-anything), and the fail-before failure is an assertion on a pre-existing observable. Two gaps: the new file has level-C tests (`app.main()` with a real `mainloop`) but **no `E2E because` line** (the level rationale is in the module docstring instead), and no pin that `request_show()` propagates the conftest `AssertionError` (see Q2).

## Q2 — findings

- **minor (report to Architect — deviates from Gate 1 note):** the note asked for the `VC330F_REG` canary to cover `request_show()` on `show_request.EVENT_NAME`; the builder *removed* that probe (`tests/test_window_loop_resilience.py:498-517`). The stated reason is sound and L42-shaped (a regressed guard would `SetEvent` the user's live event and pop their window; the quit-event canary has the same shape and never probes `request_quit`), but it leaves "request_show must not swallow the guard" unpinned — closable safely by patching `show_request._open` to raise and asserting propagation, no real handle involved.
- **minor:** missing `E2E because <reason>` line for the level-C tests in the new file.
- **minor:** no suite-wide autouse reset for `error_log` (unlike `no_real_appdata`); a future test that installs and forgets leaks `threading.excepthook` process-wide. Current tests all reset.
- **minor:** `error_log.install(root=B)` when `_root` is already `A` re-saves the reporter for B and forgets A, which `reset()` then never restores (no caller does this today).
- **minor (out of SCOPE, dev-only):** `discord_clip_voice.py:45` prints "already running" without asking for a show — same lock, but stdout is visible there, so it is not the reported symptom.
- **minor (out of item's blast radius):** the mark animation chain still re-arms only on a non-raising pass (`window.py:4200/4218/4244/4260`) — cosmetic only, not the request queue; candidate follow-up.
- **DOCS FOR ARCHITECT:** `CLAUDE.md:24`'s module map does not name `error_log.py`/`show_request.py` (architect-owned path, builder may not edit it).
- No scope creep: `git diff --stat d94b8de..40e90b5` = 8 files, all in SCOPE; no changes to listener/controller/settings/actions/updater/installer/CLAUDE.md/.forge; no new dependencies (`error_log`/`show_request` are stdlib-only, `requirements.txt` unchanged); no destructive ops.

## LESSONS PROPOSED
- A "resilient loop" fix must also move the *exit* check outside the guarded pass: window.py:829-840 is what still lets `--quit` land while a pass keeps raising, and no test would catch its relocation into the guarded block.
- When a watcher loop's shape is the defect (one-shot vs continuous), pin the SECOND signal, not just the first: the fail-before run of VC330G_REG was `['MainThread']` vs `['MainThread','MainThread']` — one poke, one use, green test.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 40e90b5

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py` — PASS (exit 0, 230022 ms)

## Input 5

### User answer

Architect answer (2026-12-12): done as asked. `item.md` now carries the rectified `TEST-CMD` (adds tests/test_window_responsiveness.py, tests/test_lock.py, tests/test_logo_mark.py, tests/test_commands_editor.py) and `SCOPE` (adds root `conftest.py`, show-event guard only, like its quit-event guard). No product decision was needed; proceed with the revised investigator plan.

## Item

ITEM: v3-30-window-loop-resilience — one exception in the window's drain loop must never stop the app from opening its window (or exiting); errors are logged; a second start shows the running window
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12: "window doesnt open anymore … even closing the app from task manager and opening it again" + "fix this problem period to not show again".
SYMPTOM (measured by the Architect, 2026-12-12, installed 2.4.1):
1. The installed app (PID 42848, started 2026-12-08 23:51) ran 3+ days, listening, but its window never opened again.
   `py-spy dump`: MainThread idle in `Misc.mainloop` (app.py:137), tray thread in pystray `_mainloop`, listener and
   dispatcher idle — nothing stuck. `VoiceCommands.exe --quit` was ignored (process still alive after 8 s).
2. Root mechanism: `StatusWindow.drain()` (window.py:766-823) is the ONLY consumer of `self.requests` (tray "open",
   "exit", `--quit`, refresh, worker results). It re-arms its 100 ms timer only at the END of a pass that did not raise
   (window.py:821-822, inside `try`; the `finally` only clears `_draining`). Any exception in one pass (in `_render`,
   `show`, `_finish_*`, `_render_level`, …) ends the chain forever: mainloop keeps running with no timer, so every
   later request is queued and never handled.
3. The exception is lost: the frozen exe is windowed (no stderr), Tk's `report_callback_exception` prints to stderr,
   and the app has no error log. The original exception of this incident is unknown.
4. A new start while the stuck instance runs prints "already running" and exits 0 (app.py:66-69): it does not ask the
   running instance to show its window, so the user sees nothing at all.
EXPECTED:
1. `drain()` ALWAYS re-arms its timer while `_running` and no exit was requested, even when a pass raises. The raising
   pass is logged (point 2); the queue item that raised is not retried forever; later requests ("open", "exit") are
   still handled. The one-re-arm-per-drain rule (the `_draining` guard) and the 100 ms cadence stay.
2. An error log at `%APPDATA%\VoiceCommands\error.log` (the settings folder; path injectable for tests): Tk callback
   exceptions (`report_callback_exception`), drain-pass exceptions, and uncaught thread exceptions (`threading.excepthook`)
   are appended with a timestamp and the traceback. Bounded (e.g. rotate or truncate above ~256 KB). A failure to write
   the log never raises into the app. The same traceback repeated every 100 ms must not flood the file (rate-limit or
   de-duplicate).
3. A second start while an instance holds the lock asks the running instance to SHOW its window (a named event like
   `quit_request.py`, e.g. `Local\VoiceCommands.Show`, test-only names injectable like `quit_event_name`), then exits 0.
   The running instance's watcher only queues `window.request("open")` (never Tk off the main thread). `--quit` and
   `--self-test` keep their current behaviour.
4. Tests run with no real mic, no real keys, no settings write outside tmp, and test-only event/lock names (L46).
   New modules must be registered in `self_test.py` and `tests/test_packaging.py` (L63).
SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if
  any), conftest.py (show-event guard only, like its quit-event guard), self_test.py + tests/test_packaging.py
  (registration only), tests/test_window_loop_resilience.py (new).
  Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py,
  actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-30-window-loop-resilience/15-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 15)
