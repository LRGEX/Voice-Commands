**What changed** (1 commit, `40e90b5`)

| file | why |
|---|---|
| `app.py` | `watch_show()` no longer `return`s after one signal — it keeps waiting on the auto-reset event until `stop_watching`, so **every** second start becomes one main-thread `window.request("open")`. `watch_quit()` (one-shot by design) and the 100 ms cadence are unchanged. |
| `tests/test_window_loop_resilience.py` | `VC330G_REG` (new): real `app.main()` + recording window/tray; a poke thread signals the show event **twice**, waiting for each "open" to be handled → `shown_from == ["MainThread", "MainThread"]`, no `vcv-show-watch` left. `VC330A` now installs `error_log` at a tmp path and asserts the raising pass's traceback and `"drain"` are in the file (the wiring pin). `VC330H` (new): a raising `on_exit` is logged as `"drain shutdown"` and `root.quit()` is called. `VC330F` drops the `request_show(EVENT_NAME)` case. |

**Test radius** (`py -3 -m pytest -q`, exit 0)
- item TEST-CMD, all 10 files → **101 passed, 1 skipped** (pre-existing env-gated `test_self_test.py:126`), 314.8 s
- new/changed tests (`-k "VC330G_REG or VC330A_REG or VC330H or VC330F"`) → 4 passed, 9.8 s
- `REGRESSION-CMD` alone → 1 passed (7 deselected), 4.7 s
- Fail-before not re-run by hand (runner owns it); at `20b36ae` `VC330G` fails by assertion because the one-shot watcher delivers one open only.

**Per-finding replies (correction round)**
1. major one-shot show watcher → **fixed**: `watch_show` loops (app.py:109-120); `VC330G_REG` pokes twice and fails on the round base.
2. major drain→log wiring unpinned → **fixed**: `VC330A` asserts the raising pass's exception and `"drain"` reach the log file, so deleting `error_log.log_exception("drain")` (window.py:822) now fails that test (it is a wiring pin, not the REG, so it legitimately passes at the base).
3. major `VC330F` could signal the live show event → **fixed**: that case is gone (`request_show` = `_open` + `SetEvent`; the `_open` case covers it and never signals); create/derived-name canaries kept, docstring states the rule.
4. minor repeat-tally never flushed before a kill → **not fixed**: dedup is item-allowed; flushing per repeat would defeat it, and a kill loses a count line, never the cause.
5. minor `_shutdown`+`root.quit` double failure unpinned → **pinned** by `VC330H` for the reachable case (log + quit); the residual double failure means a broken Tcl interpreter, where logging is the only safe act (now documented in the test).
6. informational other re-arm shapes (`check_model`, `anim_tick`) → **not changed** (outside this item's blast radius).

## LESSONS PROPOSED
- A watcher that fulfils a repeated user action must not `return` after the first signal: proof is two pokes (2 pokes → 1 "open", watcher thread gone).
- Pin the LOGGING wiring, not only the log module: with `window.error_log.log_exception` no-opped, the drain tests stayed green.

REGRESSION: test_every_second_start_asks_the_window_to_show_VC330G_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py -k VC330G_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py
DONE 40e90b5
