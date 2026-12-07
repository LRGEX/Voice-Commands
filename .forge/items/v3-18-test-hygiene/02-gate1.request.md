# Gate 1 request — item v3-18-test-hygiene (2026-12-07T22:36:15.927Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Measured everything I need. Final report:

```
ITEM / TIER
v3-18 Test hygiene — cutting suite wall time (Tier 1, TEST-ONLY, code)

SYMPTOM            MEASURED, reproduced: `py -3 -m pytest -q --durations=30 -rf`
                   → "483 passed, 2 skipped, 1 warning in 476.44s" (wall 480 s, exit 0).
                   Top-30 durations sum to only ~114 s of 476 s → no small hotspot set.
                   Per-file probes (same command per file) e.g. test_window 27 s/20 tests,
                   test_commands_editor 46 s/16, test_commands_cards 26 s/10, test_mic_picker
                   26 s/32; test_settings.py 46 tests in 0.99 s → the autouse guard fixtures
                   cost ~0.02 s/test and are NOT the problem.

ROOT CAUSE         MEASURED: the suite is dominated by PER-TEST app lifecycle, repeated 169×
                   (I counted 169 of 392 `def test_*` that build a StatusWindow; 483 cases = 392
                   functions + parametrization).
                   * StatusWindow build = 0.61–0.65 s/test (probe on the real class, 6 rounds:
                     build 0.947/0.860/0.638/0.614/0.614/0.653 s). cProfile of one build:
                     window.py:436 __init__ → window.py:816 _build 0.749 s, 12185 Tcl `call`s
                     0.604 s, i.e. CTk drawing inside product code, not fixture overhead.
                   * app_helpers.discard_window() = 0.108–0.381 s/test (gc.collect 10–35 ms).
                   * controller.exit() = 0.250–0.263 s EVERY time (probe, 6/6) — exactly
                     controller.py:41 `POLL_TIMEOUT = 0.25` idled out at controller.py:829-834
                     `self.events.get(timeout=POLL_TIMEOUT)` before `_done` is seen.
                     Putting ONE `{"type":"level"}` on controller.events first → 0.000 s (6/6);
                     `_dispatch`'s level branch (controller.py:884) neither notifies nor renders.
                   * 162 direct `.exit()` call sites; 18 modules each create their own CTk root
                     (15 session + 3 module-scoped recorder roots) = 14 redundant 0.30 s roots.
                   HYPOTHESIS (derived, components measured): 169 window tests × ~1.0 s lifecycle
                   = ~170 s ≈ 36 % of the suite; the rest is real Tk interaction per assertion.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS (all under tests/**, no product code)
                   1. tests/conftest.py: one session `shared_root` + delete the 15 per-module
                      `*_root` copies (test_commands_recorder / test_hotkey_recorder_keys /
                      test_pause_hotkey_recorder keep their own MODULE-mapped 1x1 root — L56/L27).
                      MEASURED saving ≈ 4 s + fewer Tcl interpreters (retry_tcl_init flake).
                   2. app_helpers.close_controller(controller): put one level event, then exit();
                      replace all 162 `.exit()` sites. MEASURED: 0.259 → 0.000 s per idle exit;
                      whole-file A/B on test_window 34.65 → 31.53 s, test_commands_cards
                      25.91 → 23.27 s → ≈ 20–25 s suite-wide.
                   3. Fold same-setup window tests so ONE window serves several assertions
                      (fixture/`windows(...)` hoisted), keeping every assertion verbatim; target
                      the big files: test_window(20), test_window_responsiveness(17),
                      test_commands_editor(16), test_mic_picker(15), test_activity(14),
                      test_logo_mark(13), test_settings_tab(10), test_commands_cards(10),
                      test_app_filter_ui(8), test_actions_ui(8), test_ui_shell(7),
                      test_pause_hotkey_recorder(7). Lowest-risk first target:
                      test_actions_ui's parametrized per-type save test (6.36 s) builds one
                      window per case. MEASURED saving ≈ 1.0 s per folded lifecycle ⇒ 169 → ~85
                      windows ≈ 85 s.
                   4. Never delete a REGRESSION case; any other deletion needs the F117
                      throwaway-worktree mutation proof (mutation + the test that still catches it).
                   5. Report before/after serial wall time, total case count and test lines changed.
                   Estimated result: 476 − (4 + 22 + 85) ≈ 365 s < 390 s (repeat runs of the same
                   file varied ±5 %, so keep ≥20 s margin).
                   REGRESSION: `test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root`
                   in NEW `tests/test_suite_hygiene.py`; asserts (a) only the 3 mapped-recorder
                   modules and tests/conftest.py create a Tk root (currently 18 do) and (b) zero
                   direct `.exit()` call sites remain in tests/** (currently 162). Both are
                   pre-existing observables, so the pre-fix run fails by assertion, not by a
                   missing attribute (L62/L18). Run: `py -3 -m pytest -q tests/test_suite_hygiene.py`.
                   Must stay green: full `py -3 -m pytest -q` (483 passed / 2 skipped before;
                   the count drops with folding — every fold must be listed in the result) and
                   the recorder modules specifically (mapped root, /KeyPress).

ALTERNATIVES CONSIDERED  (1) pytest-xdist — rejected: out of scope (dropped in I30) and Tk/global
                   state per worker. (2) Lower POLL_TIMEOUT / join budgets / reuse one window
                   built by product code — rejected: product files are out of scope. (3) Replace
                   window builds with data-level assertions — rejected: it is exactly the proof
                   (real CTk widgets) these tests exist for.

RISK / BLAST RADIUS  Folding can hide state carried between assertions — each folded assertion
                   must still pass in the new order and must not depend on a foreign test. The
                   level-event wake must only be sent right before exit() (it is a no-notify
                   event); tests that assert queue content after exit would see it. test_*_recorder
                   modules must keep their own mapped root and must not join the shared session
                   root (a mapped root breaks the withdrawn-root assumption, L27). Nothing in
                   product behaviour may change: `git diff --name-status -M` must show only
                   tests/** paths (A/M).

QUESTION FOR ARCHITECT   Folding 169 window tests to ~85 rewrites ~12 test files and drops the
                   collected case count from 483 to ~400 (every assertion kept, no test deleted).
                   Is that fold-in-place strategy acceptable for this item, or should the item
                   instead report the measured unit costs and let the user raise
                   `testHygiene.maxSuiteSec` (476 s is ~60 % product-side CTk drawing per test)?

## LESSONS PROPOSED
- A Tk/window test costs ~1.0 s of pure lifecycle even on a session-scoped root: StatusWindow
  build 0.62 s + discard 0.12 s + AppController.exit 0.26 s (measured, 6 rounds). Folding window
  tests is the only test-only lever; per-assertion Tk work is small.
- `AppController.exit()` always idles out controller.py:41 POLL_TIMEOUT (0.25 s) unless an event
  wakes `_dispatch`; one ignored `{"type":"level"}` first makes it 0.000 s (measured 6/6).
```

## Item

ITEM: v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08: "Let's do the test hygiene. Let's run it fast." (triggered by `test hygiene due: suite 468 s > 390 s` after v3-17).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. **Measure ONCE (keep budget tight — max ONE full `--durations=25` run per role):**
   - Run `py -3 -m pytest -q --durations=25` once to identify the top 15–20 slowest tests and setup/teardown hotspots (especially in test files added since `v3-02b`: `test_logo_mark.py`, `test_window_polish.py`, `test_window_switch_ring.py`, `test_app_filter.py`, `test_app_filter_ui.py`, `test_pause_hotkey.py`, `test_pause_hotkey_ui.py`, `test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_actions_core.py`, `test_actions_ui.py`, `test_hotkey_recorder_keys.py`, plus existing slow tests).
2. **Speed up the top slowest tests WITHOUT weakening any proof:**
   - Reuse session-scoped Tk roots (`app_helpers.tk_root()` / shared fixture) where tests unnecessarily spin up fresh `CTk()` roots or `AppController` model loads.
   - Replace fixed `time.sleep(...)` waits or slow poll intervals with Event barriers / faster `wait_until` polls where safe (L55).
   - Fold duplicate test cases into `@pytest.mark.parametrize` where the same setup is repeated unnecessarily.
   - Remove a test case ONLY with a mutation proof in a throwaway `git worktree` under OS temp (`git worktree add --detach <dir> HEAD`, removed via `git worktree remove --force <dir>` + `git worktree prune`, F117), printing the mutation and the remaining test that catches it. NEVER remove a `REGRESSION` test without that proof.
3. **Report before/after suite wall time** (serial `py -3 -m pytest -q`) and total test count + test lines changed.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-18-test-hygiene/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
