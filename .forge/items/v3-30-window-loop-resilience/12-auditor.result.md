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
