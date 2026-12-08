# Gate 1 request — item v3-18-test-hygiene-r (2026-12-07T23:46:04.203Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-18-test-hygiene-r · Tier 1 · KIND code · TEST-ONLY: true (reuse of escalated 7f65dcd + 3 minors)

SYMPTOM
Not a failure symptom: this is a re-run whose RECORD CODE IS NOT ON `dev`. Measured: `git merge-base --is-ancestor 7f65dcd dev` → exit 1; `git diff --stat e4610c1 HEAD -- tests/` → empty (dev's tests/ is still the pre-item tree); `git diff --stat 7f65dcd HEAD -- tests/` → 30 files, +198/−284. So the re-run must re-apply the -12 % work.

ROOT CAUSE
- The escalated work (7f65dcd) lives only on `escalated/v3-18-test-hygiene`; the re-run branch starts at a465bf4 which has none of it. MEASURED: `git apply --check` of `git diff e4610c1 7f65dcd -- tests/` (1800 lines, 30 files, A/M only) → exit 0, i.e. the patch still applies byte-clean and reproduces 7f65dcd's tests/ exactly.
- Two costs it addresses, re-verified on this tree: (a) 18 test modules call `app_helpers.tk_root()`, which builds a NEW `customtkinter.CTk()` per call (`tests/app_helpers.py:46-53`) → 18 Tcl interpreters per run and the `init.tcl` flake; (b) `POLL_TIMEOUT = 0.25` (`controller.py:41`) is waited out in `events.get(timeout=POLL_TIMEOUT)` (`controller.py:834`) and `exit()` joins that dispatcher (`controller.py:444-455`) → 0.25 s per idle teardown (parent probe 0.251-0.263 → 0.000 s).
- Blast radius of the 3 minors, on the escalated code: `tests/test_pause_hotkey.py:177` is `controller.exit()` on dev (subject = exit-time unregistration) and the escalated hunk @@ -174,12 +174,12 switches it to `close_controller` → that hunk must NOT be applied (they are the only 2 lines of that test's body; the two `finally:` sites may keep `close_controller`). `close_controller` (added by the patch) already stops the listener before the wake but its docstring claims the 0.000 s as fact. `tests/test_sound.py` fixed sleeps (dev 104/121/139/157, unchanged by the patch: only `finally:` lines differ) were left in place.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. Apply `git diff e4610c1 7f65dcd -- tests/` onto dev HEAD (30 A/M files, no product file) — measured clean; skip the `test_pause_hotkey.py` in-test hunk.
2. `tests/test_pause_hotkey.py:177`: keep the direct `controller.exit()` (the test's subject); its cost is only 0.37 s in that one test (36 passed in 1.49 s measured with it restored).
3. `tests/app_helpers.py close_controller` docstring: call 0.000 s the BEST case and name the residual window (exit() then runs `_stop_hotkey()`/`stop_listener()`, so a dispatcher scheduled there can still idle 0.25 s); keep the stop-listener-then-wake order.
4. `tests/test_sound.py`: replace all four fixed sleeps with `assert app_helpers.wait_until(lambda: not controller.listening, timeout=10)` (the fixture WAVs end in EOF). MEASURED in a /tmp copy of this tree: 9 passed 5.62 s → 4.72/4.90 s, and the proofs still bite — 3 mutations of the temp copy's `controller.py` (click on switch-off, click on an `ignored` event, two clicks per fire) each FAILED exactly the test they must.
5. Nothing else: no folding, no deletion, guard file `tests/test_suite_hygiene.py` carried as-is (1 passed, 0.91 s in a /tmp patched copy).
REGRESSION: none (TEST-ONLY: true per item.md; close with `REGRESSION: none (test-only fix)`). Carried static guard `tests/test_suite_hygiene.py::test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root`.
Run: `py -3 -m pytest -q -rf` (full, once) · targeted `py -3 -m pytest -q -rf tests/test_suite_hygiene.py tests/test_sound.py tests/test_pause_hotkey.py` · A/B: `py -3 -m pytest -q tests/test_window.py` on HEAD (throwaway worktree) vs the branch.
Must stay green: tests/test_window.py, test_activity.py, test_actions_ui.py, test_mic_picker.py, test_commands_editor.py (shared root), test_controller.py, test_pause_hotkey_ui.py/cue.py, plus the 3 mapped recorders. Paired A/B, my runs on this host (temp copies): test_window.py 28.46 → 25.71 s and 28.84 → 26.78 s (−7…−10 %; parent measured −12 %), so the reuse still buys the approved delta.
Suite limit: `.forge/runner.config.json:36 "maxSuiteSec": 560` — MEASURED, no change needed.

ALTERNATIVES CONSIDERED
- Keep 18 per-module roots and ship only `close_controller` (the ~41 s teardown win): rejected — it leaves the per-module interpreter churn and the `init.tcl` flake, and removes only ~1 s from a 470 s suite.
- Make `AppController.exit()` wake its own dispatcher (the same 0.25 s, at one place, product-side): rejected — TEST-ONLY scope; exit() is user-facing behaviour and gate 1 note 3 keeps its production path under test.
- Reach <390 s by folding window tests: excluded by I54 and already falsified by 05-builder's ~422 s floor.

RISK / BLAST RADIUS
28 test files change. 15 module fixtures (session/module-scoped `shared_root`) start aliasing the ONE session root: a test that leaves a window or a `<KeyPress>` binding behind now leaks into the next module instead of dying with its own interpreter (L66) — the 3 mapped recorders must stay on their own module-scoped 1x1 roots. 161 teardown sites change `exit()` → `close_controller()`: same end state plus one `{"type":"level","rms":None}` event; on a listening controller the join dominates (parent: 0.855 → 0.676 s). test_sound's four negative pins now settle on run EOF, proven against 3 mutations. Must NOT change: any product file, any REG test name/assertion, the recorder isolation, the test count semantics (483 + the 1 guard test).

QUESTION FOR ARCHITECT
none
```

## Item

ITEM: v3-18-test-hygiene-r (re-run of v3-18-test-hygiene) — v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08 I54: keep the −12 % paired A/B speedup from `escalated/v3-18-test-hygiene` (`7f65dcd`: one shared session Tk root + `app_helpers.close_controller()` fast teardown + `test_suite_hygiene.py` guard), fix the 3 minor findings from `04-auditor`, and raise `testHygiene.maxSuiteSec` to `560` (already done in config). Do NOT require an absolute `< 390 s` suite wall time (proven unreachable test-only under host load in `05-builder.result.md`).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. Reuse `escalated/v3-18-test-hygiene` (`7f65dcd`: session-scoped `shared_root` in `tests/conftest.py`, `app_helpers.close_controller()` across teardown sites, `tests/test_suite_hygiene.py` AST guard).
2. Fix the 3 minor findings noted in `.forge/items/v3-18-test-hygiene/04-auditor.result.md` and `05-builder.result.md`:
   - `tests/test_pause_hotkey.py:177` (whose subject is `AppController.exit()`): revert to direct `controller.exit()` instead of `close_controller()`.
   - `tests/app_helpers.py` `close_controller()` docstring: state "best case" / stop listener before waking dispatcher.
   - `tests/test_sound.py`: replace fixed `time.sleep(...)` waits with `wait_until` / Event barriers where safe (L55).
3. **Acceptance criterion (I54):** All tests pass (`py -3 -m pytest -q -rf`), `tests/**`-only diff (`TEST-ONLY: true`), and paired A/B on `test_window.py` (or targeted module) confirms speedup without weakening any proof. No absolute `< 390 s` target (host load varies; `maxSuiteSec` is now `560`). No test folding or test deletion required.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-18-test-hygiene, escalated — builder contract: result's last line is not DONE <sha>
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-18-test-hygiene/04-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-18-test-hygiene/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-18-test-hygiene-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
