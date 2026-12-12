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
