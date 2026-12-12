**What changed** (2 commits, `611af57` + `20b36ae`)

| file | why |
|---|---|
| `window.py` | `drain()`: the whole pass is wrapped in `try/except Exception` → `error_log.log_exception("drain")`; `_shutdown()` has its own guarded block (log + best-effort guarded `root.quit()`); the ONE re-arm moved OUTSIDE the guarded pass under `_running and not _exit_requested`. Cadence, the `_draining` guard, `_shutdown`'s contract unchanged. |
| `error_log.py` (new) | `%APPDATA%\VoiceCommands\error.log`; `install(path, root)` replaces `threading.excepthook` + `root.report_callback_exception` (path resolved in the body, L67; failure → writing disabled, never raises; double install never re-saves the original), dedups an identical traceback into `repeated N more times`, truncates to the last 64 KB above 256 KB, `reset()` restores both reporters and clears dedup state. |
| `show_request.py` (new) | auto-reset named event with its own `_kernel32`; `name_for(quit_name)` = `f"{quit_name}.Show"`; `create/wait/close/_open/request_show` — every handle closed, `False` when nothing runs, `AssertionError` never swallowed. |
| `app.py` | `error_log_path` seam; lock-failed branch signals `name_for(quit_event_name)` BEFORE "already running" (still `return 0`); `vcv-show-watch` daemon that only queues `window.request("open")`; `error_log.install(...)` right after `StatusWindow`; `finally` stops/joins both watchers, `error_log.reset` before `window.close`, closes the show event, `quit_event` LAST (L39). |
| `conftest.py` | root guard refuses the production show event (`EVENT_NAME` **and** the name derived from the production quit event) on `CreateEventW`/`OpenEventW`; no-op when the module is absent (fail-before loads). |
| `self_test.py`, `tests/test_packaging.py` | `error_log` + `show_request` registered in all three lists (L63). |
| `tests/test_window_loop_resilience.py` (new) | 6 tests, level A/B, imports only through `app_helpers.tray_module`; only `VC330A_REG` is labelled. |

**Test radius** (`py -3 -m pytest -q` from repo root, exit 0)
- `tests/test_window_loop_resilience.py` → 6 passed
- item TEST-CMD, all 10 files → **99 passed, 1 skipped** in 260 s (the skip is the env-gated `VCV_BUILD_TEST` PyInstaller test)
- `tests/test_suite_hygiene.py` → 1 passed (the shared-root rule my module follows)
- `-k VC330A_REG` on the fix → 1 passed. No full-suite baseline was run; the pre-fix run of the REG is the runner's.

**DOCS FOR ARCHITECT** — `CLAUDE.md:21` ("a second start prints 'already running' and exits 0") is now incomplete: it also signals `Local\VoiceCommands.Quit.Show` so the running instance opens its window; `CLAUDE.md:24`'s module note could name `error_log.py`/`show_request.py`. No product doc sentence became false, so nothing was edited (root `CLAUDE.md` is out of scope).

## LESSONS PROPOSED
- A periodic `after` chain dies silently on one raise: Tk only calls `report_callback_exception` and a `--windowed` build's `sys.stderr` is `None`. Pin such a chain by counting live `after info` jobs whose script names the tick, and keep the re-arm outside the guarded pass.
- A named kernel event must be guarded in the suite's conftest for EVERY name the app can produce: the production quit name plus its `.Show` derivative, not just the module constant, or the derived name slips past the guard.

REGRESSION: test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py -k VC330A_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py
DONE 20b36ae
