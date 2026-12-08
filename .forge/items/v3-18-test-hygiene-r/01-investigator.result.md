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
