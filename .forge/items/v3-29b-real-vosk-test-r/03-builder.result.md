## Report

**Changed** — `tests/test_model_path_reuse.py` only (M; no product file, no `app_helpers` change, nothing under `.forge/` or `CLAUDE.md`). Commit `be71426`.

- `RealModelLoad` wraps the **real** `vosk.Model` (captured before monkeypatch), records every path, may hold a load on a `threading.Event` (no sleeps), and keeps the object it really built.
- `PATH_A` = absolute model folder, `PATH_B` = same string + `os.sep` (both really load; `listener.resolve_model_path` keeps the string, so the recorded path tells them apart). Both cost one real load each: file time **4.38–4.76 s** (budget 10 s), measured `time` 6.5 s wall incl. interpreter start.
- `_ANY_MODEL` test now adopts the **real session `model` fixture** (Gate 1 note 1): no `SimpleNamespace` left in the file.
- Hardening (Gate 1 note 2): `assert load.started[PATH_A].wait(5.0)` added before `assert load.calls == [PATH_A]` in `test_the_same_path_in_flight_is_still_shared`; `release_all()` only touches events already created, and `finally` still calls it (note 3).
- Every "stored model is for path X" pin is an identity check against `load.loaded[i]` — the object the real load for that path returned. `V329REG` stays on exactly one test, unchanged.

**Sensitivity proof (fresh, this run)** — mutated `controller.py:1064` success branch to `self._model = type('Fake', (), {'tag': model_path})()` (a fabricated stand-in instead of the loaded model), ran, then restored `controller.py` (copy from `%TEMP%`; `git status` on it is clean):
- this file → **4 failed / 1 passed in 4.99 s** (V329REG, failed-load, `_load_model`, same-path),
- pre-fix file (`git show HEAD:…`, run from a throwaway name removed straight after) → **5 passed in 0.42 s** = blind.

**Test radius** (all exit 0):
- `py -3 -m pytest -q tests/test_model_path_reuse.py` → 5 passed, 4.4–4.8 s (target ≤10 s ✔)
- `py -3 -m pytest -q tests/test_commands_editor.py tests/test_model_path.py tests/test_suite_hygiene.py` → 24 passed in 59.6 s
- full suite `py -3 -m pytest -q` → **595 passed, 2 skipped, 1 failed** in 698.9 s. The failure is `tests/test_activity.py::test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk` — a same-run timing **ratio** whose own docstring documents the spike under load (L59): it passes in isolation (`1 passed in 1.02 s`) and with its whole file (`tests/test_activity.py` → 26 passed in 18.4 s) on this commit; it shares no code path with my diff. Pre-existing load-sensitive flake, not this item. Side note for the Architect: suite cost is now 699 s > `testHygiene.maxSuiteSec` 560.

## LESSONS PROPOSED
- A fake `controller.Model` cannot see the controller fabricate a stand-in: mutated to store `type('Fake', (), {'tag': model_path})()` → pre-fix test file 5 passed (0.42 s), real-model wrapper 4 failed (4.99 s). Prefer real loads behind a recording wrapper; a tagged fake proves only bookkeeping.
- Watch the suite time budget when a test file starts loading the real model: this file is +4 s of a 699 s suite (budget 560 s), and its timing-ratio sibling test spikes in a full run while passing alone.

REGRESSION: none (test-only fix)
DONE be71426
