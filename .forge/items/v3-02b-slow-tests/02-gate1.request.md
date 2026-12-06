# Gate 1 request — item v3-02b-slow-tests (2026-12-06T16:13:52.438Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER   v3-02b Test hygiene — speed up the ~10 slowest tests · TIER 1 · TEST-ONLY

SYMPTOM        NOT REPRODUCED as stated: the item's per-test numbers are xdist-load artifacts.
               MEASURED `py -3 -m pytest -q -p no:cacheprovider --durations=25` -> "305 passed,
               2 skipped in 273.91s". Slowest CALL: ten_fast_saves 9.40, refused-stop 7.10,
               save_while_paused 3.77, CONSTRUCT 3.67, switch_refused 3.52, add_second 3.26,
               slider 2.62, every_tab 2.51, theme 2.15, small_wheel 1.90.
               The item's 56/28/23/21/16/15 s figures are 3-6x inflated. Sum of the item's 8
               tests = 32.6 s (12 % of the run); top-10 = 41.5 s (15 %).

ROOT CAUSE     All numbers MEASURED per test with an in-memory timing plugin (no repo write):
               • refused-stop 7.10 s: 4.00 s = two REAL 2.0 s `thread.join(timeout=JOIN_TIMEOUT)`
                 (controller.py:38,361) — save_form is called twice (test_commands_editor.py:374,
                 385) and the StuckListener only ends when the test sets its Event.
               • switch_refused 3.52 / retry 2.31 / controller-join 2.89 s: the same 1-2 × 2 s
                 join (test_window.py:404, test_window_responsiveness.py:854, test_controller.py:282).
               • ten_fast_saves 9.40 s: apply_settings only 0.38 s (stop .29, start .16, save .12);
                 the rest is Tk — `_render_editor` 4.11 s/55 calls (22 real rebuilds), of which
                 `_clear`'s `gc.collect()` (window.py:2705-2720) = 2.19 s/34 calls (~64 ms each),
                 card builds 2.16 s, plus 3.36 s of wait_for_apply drain loops (drain .91→91 ms).
               • CONSTRUCT 3.67 s: 2.72 s = FOUR `StatusWindow.__init__` builds (0.68 s each) from
                 the 2-mode × 2-root cross product (test_window_responsiveness.py:177-196).
               • every_tab 2.51: build .68 + `_render_editor` .57 (3 rebuilds) + drain .24.
               • add_second 3.26: build .54 + wait_until 1.45 (real WAV decode/status) + render
                 .91 + drain 1.11.  • theme 2.15: build .51 + wait .61 + drain .66.
               • slider 1.86-2.62: build .49 + `_render_editor` .34 + card .14.
               Common cause: a real 0.49-0.69 s window build per test (app_helpers.py:56,75) —
               111 window builds in the suite ≈ 55-77 s — and ~60 ms `gc.collect()` per editor
               rebuild (window.py:2720). HYPOTHESIS: that per-test build + repaint, not any one
               test, is the bulk of the 274 s.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
               1. tests/test_commands_editor.py:359, test_window.py:385,
                  test_window_responsiveness.py:843, test_controller.py:268 — monkeypatch
                  controller.JOIN_TIMEOUT to 0.25 s for the test. The stuck run blocks on a
                  TEST-held Event, so any budget is deterministic (L55 pattern). MEASURED: all 4
                  still pass; 7.10→4.19, 3.52→1.73, 2.31→0.55, 2.89→1.05 s (−8.3 s).
               2. test_window_responsiveness.py:177 — 2 builds instead of the 2×2 cross product
                  ((dark, own_root=True) + (light, own_root=False)); both themes and both root
                  paths are still asserted. −1.4 s.
               3. ten_fast_saves: keep 10 cycles, change NOTHING (a test-only change cannot remove
                  its product repaint/gc cost; a cycle cut is forbidden by v3-00).
               4. every_tab / add_second / theme / slider: no safe change; cost is build + repaint
                  + real WAV decode.
               REGRESSION: the four patched tests themselves. Run:
                  py -3 -m pytest -q tests/test_commands_editor.py tests/test_window.py \
                      tests/test_window_responsiveness.py tests/test_controller.py
               Builder proof per test: mutation "`_stop_locked` returns True for a still-alive
               thread" makes each assert fail (they pin `stop_listener()/apply_settings() is False`),
               print "mutation applied", revert. CONSTRUCT keeps V3_01_CONSTRUCT_REG ('normal' at
               iconbitmap). Expected total: 274 → ~264 s (TEST-CMD rerun gives the 2nd number).
               Suites to stay green: the four files above + full suite once.

ALTERNATIVES   • Module-scope StatusWindow shared by a file (~111 builds, 55-77 s): rejected for
                 this item — tests mutate window/controller state, reset semantics are undefined,
                 a fixture redesign (risk high), and not "the slowest 10 tests".
               • Drop `gc.collect()` from `_clear` / cache CTkFonts (~60 ms/rebuild, ~30-35 s):
                 rejected — product code, TEST-ONLY forbids it.

RISK / BLAST RADIUS  Lowering JOIN_TIMEOUT changes the stop budget under test; only the four
               stuck-run tests, and the run cannot end before the test sets its Event, so the
               budget value is not what they prove. Must NOT change: the 10-cycle stress, the
               21-history/6-command fixtures, any assertion, any product file.

QUESTION FOR ARCHITECT  The safe test-only plan saves ~9.7 s of 274 s (3.5 %). Accept that, or
               re-scope to the real cost (111 real window builds + `gc.collect()` in `_clear`)
               as a tier-2 test-infra/product item?

## LESSONS PROPOSED
- Per-test timing claims must come from a SERIAL run: xdist -n8 inflated these tests 3-6x (56 s vs 9.4 s serial).
- `_clear()`'s `gc.collect()` (window.py:2720) costs ~60-65 ms on every editor rebuild and is 2.19 s of the 10-save test: UI-heavy test cost is product repaint, not test logic.
- A stuck-listener test burns a real 2 s JOIN_TIMEOUT per refused stop; patching the module constant to 0.25 s keeps the proof because the run is blocked on a test-held Event (measured: 4 tests still pass, −8.3 s).
```

## Item

ITEM: v3-02b Test hygiene — make the ~10 slowest tests faster without losing what they prove
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-06 I30 ("A approved": instead of parallel tests, speed up the slowest tests) + I19 (the suite must not keep getting slower)
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — the suite takes ~180-200 s serially (305 pass + 2 skipped) and runs ~5x per item. Parallel
runs gave only ~11 % (v3-02, Architect measurement: `-n 4` 175 s, `-n 8` 176 s; logs in
`.forge/items/v3-02-parallel-tests/architect-xdist-n4.log`, `architect-xdist-n8.log`), because a few long tests
dominate. Slowest under 8 workers (inflated by load; the serial numbers are the investigator's to measure):
`test_commands_editor.py::test_ten_fast_saves_never_leave_two_listeners` 56 s,
`test_window_responsiveness.py::test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` 28 s,
`test_window_responsiveness.py::test_every_tab_wheel_step_is_os_like` 23 s,
`test_commands_editor.py::test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing` 21 s,
`test_commands_editor.py::test_add_a_second_command_through_the_form_EDITOR_REG` 16 s,
`test_ui_shell.py::test_the_theme_is_dark_by_default_and_light_is_applied_and_saved` 15 s,
`test_commands_cards.py::test_the_slider_and_stepper_hold_the_designs_bounds` 15 s,
`test_window_responsiveness.py::test_a_small_wheel_delta_is_not_dropped` 15 s.

MEASURE BUDGET (binding — v3-02 escalated because its measure plan exceeded the 1750 s role limit):
- Investigator: ONE serial full run `py -3 -m pytest -q -p no:cacheprovider --durations=25` (~200 s), then only
  targeted runs of single tests/files. No repeated full-suite runs, no `-n` runs. Write the packet as soon as the
  top ~10 causes are known.
- Builder: per changed test, run that test/file; ONE full suite run at the end (the runner reruns TEST-CMD anyway).

WANTED:
1. For each of the ~10 slowest tests (serial): measure WHERE its time goes (setup/fixture vs call; model load, window
   build, sleeps, `wait_until` polls that run to timeout, listener start/stop waits, real thread joins). Cite file:line.
2. Make each faster while it still proves the same thing: e.g. share an expensive fixture at module scope when the
   tests do not mutate it; replace a fixed `time.sleep` with an event/`wait_until` on the real condition; avoid
   building a second window/controller when the session root suffices; stop waiting for a timeout on a path that is
   expected to succeed. Keep the cycle count of `test_ten_fast_saves_never_leave_two_listeners` at 10 (v3-00: 3 cycles
   lost the catch) — make each cycle faster instead, if possible.
3. No test removed, no product code changed (TEST-ONLY). Every changed test keeps its failure mode: for each one,
   show ONE mutation of product code that it caught before and still catches after (temp `git worktree` under the OS
   temp dir, removed after; print "mutation applied").
4. Report: serial suite wall time before/after (one run each is enough: the runner's TEST-CMD rerun gives a second
   number), and per changed test before/after seconds.

SCOPE: `tests/**` only.

OUT OF SCOPE: product code, `.github/**`, parallel runs / pytest-xdist config, `CLAUDE.md`, `.forge/**`,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; never open the real mic, send real keys, play real sound, show a visible
window, or touch the user's real app, settings, Run value or install (L42, L46, F117); the user's installed
VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; a mutation prints that
it applied (L48) and is always reverted; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-02b-slow-tests/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
