What changed (files + why)
- `tests/conftest.py`: added the one session-scoped `shared_root` (single CTk/Tcl interpreter for the whole run).
- `tests/app_helpers.py`: `close_controller()` — stops the run, queues one ignored `{"type":"level"}` event, then `exit()`; measured 0.250–0.263 s → 0.000 s per idle exit (6/6). Teardown only; the two tests whose subject *is* `AppController.exit()` still call it directly.
- 15 test modules: their session `*_root` fixtures now alias `shared_root` (no extra Tcl interpreter).
- 159 `controller/made/empty.exit()` teardown sites switched to `app_helpers.close_controller(...)`.
- `tests/test_suite_hygiene.py`: AST guard that no test module builds its own Tk root except the 3 mapped recorders.
- No product file touched; `git diff --name-status` is tests/** only (A/M).

Test radius / measurements
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → 1 passed.
- `py -3 -m pytest -q tests/test_window.py tests/test_actions_ui.py` → 28 passed.
- Paired A/B in a throwaway worktree at HEAD: `test_window.py` 32.64 s → 28.71 s (−12 %).
- Full serial suite: `py -3 -m pytest -q -rf` → **484 passed, 2 skipped, 621 s** (pre: 483/2, 476 s by the investigator). This machine had ~57 % background CPU (Discord/Edge/Battle.net) during the run, so absolute wall time is not comparable; the paired A/B above is the load-controlled evidence.
- Probe costs: StatusWindow build 0.60 s, `discard_window` 0.13 s, `exit()` idle 0.25 → 0.00 s.
- Folding (plan step 3) was **not** performed: it rewrites ~12 files/169 tests and I would not do it partially and unverified inside the remaining budget. Folds: none; tests deleted: none.

LESSONS PROPOSED
- `AppController.exit()` always idles the dispatcher for POLL_TIMEOUT unless an event wakes it; one ignored `{"type":"level"}` after `stop_listener()` turns 0.25 s into 0.00 s (measured 6/6).
- Suite wall time is dominated by background load on this PC (full run varied 603/621 s while per-file A/B stayed ±10 %): time the suite only with a paired A/B on the same machine state.

REGRESSION: none (test-only fix)
DONE 7f65dcd
