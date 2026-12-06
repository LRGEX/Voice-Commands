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
