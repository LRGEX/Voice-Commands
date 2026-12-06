## Builder report — v3-00 test hygiene (TEST-ONLY)

**What changed (tests only, 11 files)**
- `tests/app_helpers.py`: `wait_until` default 2 → 5 s (failure path only); new `returns_while_blocked()` barrier helper with a 10 s watchdog; shared `write_settings` + `windows_on()` fixture body.
- Barrier rewrites (worker blocked on a test-owned Event; Tk call must return while it is still blocked, plus a positive control): `test_commands_editor` (model load), `test_mic_picker` (Refresh re-init), `test_window` (listening switch, autostart write), `test_settings_tab` (sound Test), `test_sound` (blocked player vs next recognition).
- `test_activity`: level work is now a same-run ratio to `AcceptWaveform` + a 50 ms sanity bound (replaces the 1 ms absolute bound).
- Kept bounds (`test_listener` stop, `test_quit`, mic cold read, window exit, smooth meter) keep their intent; docstrings now carry the measured idle + hog margins.
- No product code changed (`git diff -- . ':!tests'` = 0 lines).

**Test radius (commands + counts)**
- `py -3 -m pytest -q -rf`: **287 passed, 2 skipped** (289 cases, unchanged) on every run; after runs 182.6 / 208.8 / 208.0 / 200.5 s.
- Rewritten timing tests 20× under 31 CPU hogs (cores−1), per module: activity 20/20, editor 20/20, mic 20/20, settings 20/20, sound 20/20, window pair 20/20; smooth meter 20/20. Hogs always stopped (alive []).
- Barriered tests vs Tk-thread mutations: **6/6 caught**, each mutation printed, each product file restored byte-for-byte (editor join, Refresh-инline, switch inline, autostart inline, player inline on Test, player inline in dispatch).

**Timing proofs**
- OLD level bound under 31 hogs: max **1.154 ms** > 1 ms → FAILED. NEW under same hogs: median 0.866 ms vs 12.32 ms = **7.0 %**, worst 0.91 ms → PASSED. Idle: 0.566 vs 8.05 ms = 7.0 %, worst 0.59 ms.
- Kept-bound margins (idle / hog): listener stop 0.210/0.238 s vs 2 s; `--quit` 0.98/1.03 s vs 2 s; cold read 0.2/0.1 ms vs 100 ms; exit 1.507/0.562 s vs 3 s; meter median 3.829/1.952 ms, worst 6.910/2.890 ms vs 10/50 ms.
- No test removed; 289 cases and 247 test functions unchanged. Renames only: `..._under_a_millisecond_per_chunk` → `..._costs_a_small_fraction_of_the_recognizer_chunk`; `a_sleeping_player...` → `a_blocked_player...`.

**Before / after**
- Suite: before median **223.6 s** (212.8 / 223.6 / 315.4) → after median **208.0 s** (three steady runs) = **−7.0 %**.
- Test lines: 9,119 → 9,238 (+1.3 %; measured margins/docstrings added, 8 fixture bodies folded).
- The −25 % goal is **not reachable inside `tests/**`**: 33 % of the suite is real `StatusWindow` construction (113 cases × ~0.64 s), and the investigator found no duplicate behaviours; xdist was excluded by Gate 1. Smaller wins were rejected by Gate notes (ten→three saves failed its mutation proof 10/10; smooth worst-case kept 20/20).

**Gate 1 notes**: (1) xdist out · (2) window:509 + smooth:418 handled · (3) worst-case kept, 20/20 · (4) ten cycles kept · (5) 6/6 Tk mutations, product diff 0 · (6) margins documented · (7) ratio printed + old/new hog proof · (8) helper move done, 289 cases · (9) this report.

**DOCS FOR ARCHITECT**
- Remove the `--deselect tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk` from `.github/workflows/release.yml` (line 46); that test id no longer exists.
- Replacement id: `tests/test_activity.py::test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk`.

### LESSONS PROPOSED
- A test timing budget must be a same-run RATIO, not an absolute wall clock: the 1 ms level bound failed at 1.154 ms under 31 hogs while the ratio stayed 7.0 % (idle and hog) — the work never got worse.
- Prefer a worker-held Event barrier + positive control over any millisecond bound for "Tk never waits"; it fails deterministically when the work is moved onto Tk (6/6 mutations) and never flakes on a loaded PC.
- Keep a stress cycle count when the mutation is not caught: the second-click-applies mutation passed 10/10 at three cycles, so cutting ten saves removed the stress without proof.

REGRESSION: none (test-only fix)
DONE 00ad5d5
