## What changed (6 files, tests only; no product code)

| file | why |
|---|---|
| `conftest.py` (new, root) | autouse `no_real_quit_event` swaps `quit_request._kernel32` for a proxy that refuses the PRODUCTION event name (`normcase`d) in `CreateEventW`/`OpenEventW` **before** the Win32 call → covers `create()`, `_open()` and `request_quit()`; plus `unique_quit_event_name` fixture (`Local\VoiceCommands.Test.Quit.<uuid>`, same shape as `test_quit.py:37`). |
| `tests/test_quit.py` | REGRESSION `test_a_test_may_not_touch_the_production_quit_event_VC200B_REG`: asserts `create()` and `_open(SYNCHRONIZE, EVENT_NAME)` are refused and a test-unique name still works. L42-safe: never `SetEvent`/`request_quit` on the real name; a regressed guard's handle is closed at once. Fixture-free so it can fail by assertion on the pre-fix tree. |
| `tests/test_app.py`, `tests/test_lock.py`, `tests/test_self_test.py` | every `app.main()` call now passes `quit_event_name=` (4 sites reached the default; 3 more (`test_lock.py:73`, two `test_self_test.py`) for the greppable rule). `grep -A2 "app.main("` → 0 without it. |
| `tests/test_controller.py` | tooltip test's wait is now the conjunction `warnings != [] and state == "listening" and command_count == 1` — root cause A (`controller.py:286-288` sets the RAW count; only the later `listening` event narrows it at `:577-580`). No assertion removed/weakened. |

**Where the guard lives:** root `conftest.py`, not `tests/conftest.py` — the runner's fail-before copies changed paths under a `tests/` segment (F98 `isCopiedTestPath`), so a guard inside `tests/conftest.py` would be copied onto the pre-fix tree and the regression test would pass there vacuously (L18). At the root it is absent pre-fix → the test fails by assertion (verified by hand before adding the guard: `assert False is True`, `tests/test_quit.py:193`).

## Test radius (exit codes, no grep)
- `py -3 -m pytest -q tests/test_quit.py -k VC200B_REG` → **1 passed** (pre-guard: 1 failed, assertion).
- `py -3 -m pytest -q tests/test_app.py tests/test_lock.py` → guard alone: **4 failed, 6 passed** = exactly the packet's measured sites; after the call-site fix: **12 passed, 1 skipped** (incl. `test_self_test.py`).
- `py -3 -m pytest -q tests/test_controller.py -k unknown_word_warning` → **1 passed**; 30× loop → `pass=30 fail=0`.
- `py -3 -m pytest -q` (whole suite) ×3 → **181 passed, 2 skipped** each (66.66 s / 66.88 s / 66.43 s). Baseline was 180+2; +1 = the new guard test.
- `git diff --name-status -M 85f840c HEAD` → `A conftest.py`, `M` tests/{test_app,test_controller,test_lock,test_quit,test_self_test}.py — no product, doc, `CLAUDE.md` or `.forge/` file; tree clean. 3 commits on `dev`.

## LESSONS PROPOSED
- [runner] A guard that must be ABSENT before the fix cannot live in a path fail-before copies: F98 copies any changed path under a `tests/` segment, so a `tests/conftest.py` guard reaches the pre-fix tree and its regression test passes there (vacuous). A root-level `conftest.py` is not copied (no test dir segment, filename matches no test pattern) and is still loaded by pytest for `tests/**`. (v2-00b, measured: pre-guard run failed as a plain assertion)

REGRESSION: test_a_test_may_not_touch_the_production_quit_event_VC200B_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_quit.py -k VC200B_REG
DONE 87e804c
