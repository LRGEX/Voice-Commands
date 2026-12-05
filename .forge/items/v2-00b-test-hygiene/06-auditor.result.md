All checks done. Compiling the audit.

## Q1 — Does it fix the item completely? **PASS**

**Defect 1 (flaky tooltip) — root cause confirmed at file:line.**
`Listener` emits the `warning` event before the `listening` event. In `controller._handle`, `warning` only appends (`controller.py:602-604`) and changes nothing else, while `listening` narrows `command_count` from the RAW count (`controller.start_listener` sets `command_count = len(config.commands)` ≈ `controller.py:286`) to the filtered list (`controller.py:580-581`). The old test waited only on `warnings != []` (`tests/test_controller.py:117` pre-fix) then asserted `command_count == 1`, so it could observe the transient raw `2`. The fix (`tests/test_controller.py:118-124`) folds both asserted values into the `wait_until` predicate — `warnings != [] and state == "listening" and command_count == 1` — then asserts the tooltip. No assertion is removed or weakened; the two former asserts are now guaranteed-true conditions of the wait. Fix path is the single flaky assertion; grep confirms this is the only test using that race pattern.

**Defect 2 (production quit event) — confirmed and closed on every call site.**
`app.main` defaults `quit_event_name=None` → `quit_request.create(EVENT_NAME)` (`app.py:73-74`). All `app.main()` calls in tests now pass `quit_event_name=unique_quit_event_name`: `tests/test_app.py:74,158,232`, `tests/test_lock.py:74,95`, `tests/test_self_test.py:101,114`; `tests/test_quit.py:144` already used its own `event_name`. `tests/test_installer.py:265` already uses a test-unique event. The new root `conftest.py` autouse guard refuses the production name (`quit_request.EVENT_NAME`) for both `CreateEventW` and `OpenEventW` before the Win32 call, so an omitted arg would now raise — a real rail, not a comment.

**Test commands + results**
- `py -3 -m pytest -q tests/test_quit.py -k VC200B_REG` → **1 passed, 2 deselected**
- `py -3 -m pytest -q tests/test_controller.py -k tooltip` → **2 passed**
- Tooltip test 30× in a shell loop → **PASS=30 FAIL=0**
- Full suite 3× → **181 passed, 2 skipped** each (68s/69s/68s), exit 0 each
- Fail-before (`05-failbefore.result.md`): before `85f840c` the canary failed (`refused(quit_request.create)` returned False → "a test may create the user's real quit event"); after `87e804c` it passed. Legitimate — the defect is the absent guard, and re-deleting it fails the test. Not a mock of the thing under test.

**Test-quality note.** The canary is well-built: it exercises both `create` and `_open(production)`, asserts the guard's message, closes any handle a regressed guard would leak (no signal, no removal — L42), and adds a positive control that a test-unique name is still allowed. Both sides differ, so it is not vacuous.

## Q2 — Does it introduce anything?

No product code touched (`git diff --name-only`: `conftest.py` + the five test files only). No deps, renames, or unrelated edits. The self-test tests now pass `quit_event_name` harmlessly (the `self_test` branch returns before create). Full suite green 3×.

Findings:
- **minor** — The guard is in-process only: a test that spawns `app.py --quit` *without* `--quit-event` in a subprocess would bypass it. No such test exists today and the existing APPDATA/Run-key guards share this boundary, so no impact; worth a note if subprocess quit tests are ever added.
- **minor** — `self_test` call sites pass `quit_event_name` that the branch never reads (clarity, zero behaviour).

## LESSONS PROPOSED
- A flaky "wait on the symptom, assert the consequence" test is best fixed by folding every asserted field into the single `wait_until` predicate; keep the fields listed so the wait still proves each one.
- A test-only guard should carry a positive control (the unique name still works) beside the refusal, otherwise a guard that refuses everything passes.

VERDICT: ACCEPT
