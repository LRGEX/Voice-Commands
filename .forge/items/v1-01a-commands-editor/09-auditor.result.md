## Q1 — does it fix the item?

**Claim: the model-load race (both prior REJECTs) · PASS.**

- One registration for every path: `controller.py:331` (`_start_model_load`) and `controller.py:378` (`_load_model`) both go through `_request_model` (`controller.py:333-353`), which returns the in-flight `vcv-model` thread or `None` when loaded — it never builds on the caller and holds `_model_lock` for microseconds only. `_load_model` (`:371-382`) only `join`s, when called from a start on `vcv-start`/`vcv-apply` (`:190`), never from Tk.
- Measured myself (real model, real controller, load in flight behind a 0.5 s wrapper): `ensure_editor_ready()` on the Tk thread **0.3–0.5 ms**, `Model()` constructed **1×**, `controller.model` is the listener's model (shared `True`). Pre-fix commit 34e568f in a temp worktree: **501 ms** blocked.
- Sibling paths: `grep` shows one `Model(...)` build site in the controller (`:359`) plus the listener's failure fallback (`listener.py:122`); `use_model` is the test seam. Hence "remove it on every path" holds.
- Other prior findings fixed and pinned: retry after a refused stop now stops the stale run (`:405-417`, `stale`); `check_model` cancels the job it replaces and arms none after a load error (`window.py:673-699`); a failed load is retried (`:364-368`, `_model_loaded = False`); `_clear` finalizes Tk fonts on the main thread (`window.py:786-801`, citation verified: `C:\Program Files\Python312\Lib\tkinter\font.py:121`).

## Tests I ran

- `py -3 -m pytest -q` → **124 passed** (43.3 s; 120 + the 4 new).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **16 passed**, 3 consecutive runs (17 s each) — stable.
- `py -3 -m pytest -q tests/test_settings.py tests/test_window.py tests/test_app.py tests/test_controller.py` → **68 passed** (`load()` and the `NO_COMMANDS` pins unchanged).
- Fail-before for THIS round (the runner's `08` file is the item's first commit, 47eceec): I copied the three changed test files onto a **temp worktree at 34e568f** (removed) and ran the 5 touched tests → **5 failed / 11 deselected**, each for the right defect: `assert '' == 'could not restart, try again'` (stale run reported success), `the Tk thread waited 501 ms…`, `assert 'after#5' is None` (stacked timer), retry never happens (`wait_until` timeout), `the destroyed labels' fonts were never finalized`. No load-error text, no fixture accident.

**Test-quality note.** Real widgets/vars, real model/WAV/settings files; the seams wrap the real objects (`SlowModel`/`FlakyModel` return the session's real `Model` and count constructions) and the new assertions pin the measured contract (ms budget, construction count, one pending `after` id). Gap: `SlowModel.__call__` ignores `model_path` and only its call count is asserted, so a swapped path would pass here (covered elsewhere by the broken-model test). `test_a_repaint_finalizes_tk_fonts_on_the_main_thread` is gc-timing dependent but failed pre-fix and passed 3/3 post-fix.

## Q2 — findings

- **minor** — `window.py:786-801`: a full `gc.collect()` per repaint. Measured: `_clear` of 20 rows costs 43 ms (destroy only) → 55 ms (+12 ms), max 67 ms; under the 100 ms cap, and it is the L22 guard for `font.__del__` on a worker. No behaviour change.
- **minor** — `controller.py:333-353` + `:378-382`: `_request_model` returns an in-flight thread for *any* path and `_load_model` then returns `self._model` without re-checking `_model_path`, so a start asking for a different `model_path` than a load in flight would receive the other model. Only reachable by hand-editing `model_path` in `settings.json` mid-load (the editor never changes it); the string in the error mixes paths.
- **minor** — `controller.py:386-417` + `listener.py:122`: after a failed load the start's fallback builds its own Model; if the editor then retries (`:293-310`) and succeeds, two 121 MB models exist (failure path only, same path/vocabulary, no behaviour break).
- **minor** — `controller.py:295-297` docstring still claims `ensure_editor_ready` takes "a few ms, measured: 1 ms"; the first call measured **105 ms** (`settings.load`, cold `keyboard.parse_hotkey`; 0.5 ms after). One-time hitch on the first Commands click, pre-existing and untouched by this diff.
- **minor** — no tray-title assertion after a *listening* apply (only `window.status_text == controller.status_text`); L19 coverage gap carried from round 1.
- Scope: `controller.py`, `window.py`, `tests/app_helpers.py`, `tests/test_commands_editor.py` only; no CLAUDE.md/`.forge` edits, no new deps, no protected paths, no weakened tests (the `discard_window` change is additive), no real mic/keys/GUI/APPDATA in my runs.

## LESSONS PROPOSED

- A "load once" helper must be the only entry point, and its pin must run with a load **already in flight** while timing the caller's thread and counting constructions — two rounds shipped the race because only the idle path was tested (v1-01a 05/06).
- Tk objects are touched by finalizers too: `tkinter.font.Font.__del__` issues a Tcl call on whichever thread collects the cycle, so every widget-destroy site needs a collect on the Tk thread (measured: `vcv-apply` stuck in `settings.save()`).
- [runner] A fix round's fail-before still runs at the item's FIRST commit, so tests added by the fix commit have no runner fail-before; run them against the fix's parent (here 5/5 failed for the right defect at 34e568f).

VERDICT: ACCEPT
