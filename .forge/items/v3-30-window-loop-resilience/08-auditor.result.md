## Q1 — Does it fix the item completely? FAIL (one expectation only half-delivered)

**Expectation 1 (drain chain) — PASS.** Pre-fix root cause confirmed at `git show d94b8de:window.py:821-824`: the re-arm (`elif self._running: self.root.after(...)`) was the last statement *inside* the outer `try`; the `finally` only cleared `_draining`. Post-fix (window.py:825-845) the whole pass is guarded by `try/except Exception → error_log.log_exception("drain")` and the single re-arm sits **outside** that guard, under `if self._exit_requested: … elif self._running:`; `finally: self._draining = False` and the 100 ms `drain_ms` are unchanged. The raising item is consumed by `get_nowait()` before it is handled, so it is not retried; the remaining queue items are untouched and read by the next pass. The guarded `_shutdown()` + best-effort `root.quit()` matches the Gate-1 note (window.py:831-843). No sibling shares the faulty shape — the only other `after` chains are `check_model` (window.py:3769) and `anim_tick` (4200-4260), which are self-contained tick timers, not queue consumers.

**Expectation 2 (error log) — PASS as built.** `error_log.py` resolves `settings.default_path()` inside `default_path()` (L67-safe), `install()` catches `Exception` from resolution, double-install never re-saves the original hook, all I/O + dedup behind one `_lock`, 256 KB → 64 KB `_truncate` on whole lines, dedup by traceback text with a flush counter, every write wrapped in `except Exception`. Verified by `VC330C_REG` (200 identical → 1 block, `repeated 199 more times`, 300 distinct 2 KB bodies → size ≤ `MAX_BYTES`, unwritable path raises nothing and does not clobber the earlier file).

**Expectation 3 (second start shows) — PARTIAL, and this is the rejection.** The wiring is right (`show_request.py`, `app.py:71-77` asks under the lock-fail path and exits 0; `watch_show` only queues `window.request("open")`). But `watch_show` **returns after the first signal** (app.py:113-116), so the running instance honours exactly **one** show request for its whole (multi-day) lifetime; every later second start still reports success (`request_show` → `True`) and nothing happens. Measured myself, temp script, unique lock/quit names, no real Tk:

```
poke -> True   open queued at 0.3   # 1st second start: shown
poke -> True                        # 2nd: silently nothing
poke -> True                        # 3rd: silently nothing
exit 0 opens handled by the running instance: 1
```

This matters because the close button hides to tray (`window.hide()`, window.py:878-885, bound at :709), so "double-click the .exe to get the window back" is the everyday path — it works once, then the user is back to "I clicked it and nothing at all happened", the very symptom in USER-SPEC. `quit_request`'s `return` is correct (the app exits); here it is not. Fix is trivial: `continue` instead of `return` (or keep waiting), and a second poke in `VC330E_REG` would pin it — currently the test pokes once, so the gap is invisible.

## Tests I ran
- `py -3 -m pytest -q tests/test_window_loop_resilience.py` → **6 passed**, 8.5 s.
- Full `TEST-CMD` (`… tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py`) → **99 passed, 1 skipped**, 252.9 s.
- Fail-before (`07-failbefore.result.md`): `-k VC330A_REG` fails pre-fix at `assert raised == []` (the raise unwinds out of `drain()`) — the *right* defect, not a tautology (no mock of the drain loop; a real `StatusWindow` on the shared root and real Tk `after` job list). `NEW-TESTS-CMD` covers all 6 new tests; C/D/E/F fail pre-fix with the documented `… .py is not built yet` (L18-safe, evidence-only), B fails for the proper reason.
- Repo untouched by me (`git status` shows only the Architect's `.forge` edits); temp probe removed.

## Test-quality note
Level A (`error_log`) + level B (real `StatusWindow`/`app.main` with recording tray/window stubs) — no level-C run and none needed, no `E2E because` required. Fakes are recording stubs of *our own* classes, not accept-anything fakes of an external contract; the Win32 calls run for real against test-unique names, and `VC330F_REG` canaries `create`/`_open`/`request_show` on both the production and derived names. Gate-note items honoured: no window mapped (`show()` overridden/called with `show=False`), hooks restored asserted, event names derived from `unique_quit_event_name`. Only gap: **no second poke** (see Expectation 3) and no pin that a drain raise lands in the log.

## Q2 — Findings by severity
- **major** — `watch_show` dies after the first signal (app.py:113-116), so repeated second starts are silent no-ops while `request_show` reports True; unpinned by `VC330E_REG`. Evidence above.
- **minor** — nothing pins "the raising pass is logged" (EXPECTED 1 second sentence). `VC330A_REG` installs no log path and asserts only "no raise" + one job; deleting `error_log.log_exception("drain")` (window.py:829-830) leaves every test green, which re-opens the "the cause is unrecoverable" half of the incident.
- **minor** — `show_request.create()` (app.py:132) runs *before* `error_log.install()` (app.py:137), so a startup `CreateEventW` failure is still invisible in a `--windowed` build.
- **minor** — `_thread_hook` replaces `threading.excepthook` without chaining the saved original, so a console run now loses the stderr traceback (item-consistent, but a behaviour change worth naming).
- **minor** — `conftest.py`'s new `_normalised()` duplicates logic `_is_production_quit_event` still inlines.
Scope/protection audit clean: only the 8 in-SCOPE files (`window.py`, `app.py`, `error_log.py`, `show_request.py`, root `conftest.py`, `self_test.py`, `tests/test_packaging.py`, the new test file) plus the second, docs-only commit `20b36ae` (error_log docstring URL); L63 registration done in all three lists; `--quit`/`--self-test` paths untouched; no new deps, no destructive git/file ops, no real-system probe, no outside-repo writes.

## LESSONS PROPOSED
- A one-signal watcher thread that `return`s after the first poke makes a repeated user request succeed silently: loop and let `drain()` coalesce (app.py:113-116 vs window.py `hide()`), or the "ask the running instance" feature works exactly once per process lifetime.
- Pin the *diagnostic* half of a resilience item: a `log_exception()` call site with no test is deletable in silence and the next incident is unrecoverable again (VC330A_REG asserts no raise only).

VERDICT: REJECT: major — the running instance honours only the first second-start show signal (app.py:113-116 `return`), later starts are silent no-ops and untested.
