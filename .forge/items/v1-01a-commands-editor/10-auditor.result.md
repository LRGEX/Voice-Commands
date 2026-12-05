## Q1 — does it fix the item?

**Claim (round-2 REJECT: the Tk thread waited on an in-flight model load and a second 121 MB `Model` was built) · PASS.**

- One registration: `controller.py:333-353` `_request_model` returns the in-flight `vcv-model` thread or `None` when loaded, holds `_model_lock` only briefly, never builds on the caller. The Tk path `_start_model_load` (`:324-331`) only registers. `_load_model` (`:371-382`) joins and is only reached from `_start_locked` (`:190`) on `vcv-start`/`vcv-apply`.
- Measured myself (real model, 0.5 s load already in flight): `ensure_editor_ready()` on the caller thread **0.56 ms**, loader constructed **1×**. Pre-fix worktree at 34e568f: **501 ms, 2×** (see tests below). Sibling paths: the only other `Model(...)` is the listener's failed-load fallback (`listener.py:122`), unchanged.
- Gate-1 corrections re-checked: broken file never saved over (`window.py:497-521`, byte-equality test); retry stops the stale run (`controller.py:407-419`); poll cancels the job it replaces and arms none after a load error (`window.py:682-686`); a failed load is retried (`controller.py:362-368`); Tk fonts finalized on the main thread (`window.py:786-801`; `tkinter/font.py:118-123` verified — `__del__` does issue a Tcl call).

## Tests

- `py -3 -m pytest -q` → **124 passed** (52.2 s).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **16 passed ×3** (20.2/20.8/20.8 s) — stable.
- `test_window + test_app + test_controller + test_settings + test_listener` → **74 passed**.
- Independent pre-fix check (temp worktree at 34e568f, the 3 changed test files copied, removed afterwards): **5 failed / 11 deselected**, each for the right defect: `the Tk thread waited 501 ms…`, `'' == 'could not restart, try again'` (stale run reported success), stacked `after#`, retry timeout, `fonts were never finalized`. No load-error text, no fixture accident.

**Test-quality note.** Real widgets/vars, real model/WAV/settings files; the fakes wrap the real model and are non-vacuous (each new assertion flips pre-fix). Gaps below.

## Q2 — findings

- **minor (reproduced)** — `window.py:612-631`: the form keeps `editing_index` from when it opened and Save writes `commands[self.editing_index]` without re-bounding it. The delete-confirm and the form can be open at once, and a failed apply saves the shorter list, so the form survives with a stale index. My probe (stuck listener, delete B + edit B, confirm → "could not restart", then Save): **`IndexError: list assignment index out of range`** inside the Tk callback (invisible under `pyw`); delete-0 + edit-0 instead silently edits the wrong row. Would be major only if a path existed without the refused stop / external file edit; I found none.
- **minor** — first `ensure_editor_ready()` blocks the Tk thread **123–136 ms** (3 fresh processes, idle, model warm): `settings.load` + cold `keyboard.parse_hotkey`. `controller.py:295-297` claims "a few ms, measured: 1 ms". Gate 1 puts `settings.load` on the caller, so no violation, but the only >100 ms Tk block and its documented number are both wrong.
- **minor** — `window.py:801` `gc.collect()` per `_clear`: measured **78–84 ms** for a 20-row clear, of which **18–20 ms** is the collect (vs 12 ms reported earlier); a drain can clear three lists. Under the item cap and it closes a real cross-thread `Font.__del__`, but it is a new Tk-thread cost outside the model-load blast radius (one collect at the end of `drain` would be cheaper).
- **minor (coverage)** — production model sharing is unpinned: every suite controller injects a factory, so `_make_listener`'s `model=model` (`controller.py:197-200`) can be dropped and the suite still passes — a second 121 MB copy per start. Same for app.py's new `START_THREAD`: no test drives `app.main(start_listening=True)`.
- **minor (coverage)** — design's slider 0.50–1.00 / 0.01 step / value shown has no test (`window.py:354-366`), nor an assertion that Add/Edit open no `Toplevel`.
- **minor** — `SlowModel`/`FlakyModel` ignore `model_path`; only call counts are asserted.
- **minor** — `controller.py:20-23` claims `_model_lock` is never taken under another lock, but `_start_locked → _load_model → _request_model` takes it under `_toggle_lock` (no reverse order, so no deadlock).
- Scope/protection: only `controller.py`, `window.py`, `tests/app_helpers.py`, `tests/test_commands_editor.py`; no `CLAUDE.md`/`.forge` edits, no new deps, no weakened tests, no protected paths, no real mic/keys/GUI/APPDATA in my runs; temp worktree removed.

## LESSONS PROPOSED

- An editor's Save must re-check its target at click time: a failed apply (or a reloaded file) can shrink the list under an open form, and a stored index then raises or edits the wrong row (reproduced IndexError).
- Pin the production wiring, not just controller state: model sharing is asserted only through an injected listener factory, leaving `build_listener(model=…)` and app.py's start thread free to regress.
- Measure the first click in a fresh process: a cold `settings.load`/`keyboard.parse_hotkey` cost 123–136 ms on the Tk thread while the doc claimed 1 ms.
- [runner] Fail-before at the item's first commit never covers tests added by a fix round; those must be measured at the fix's parent (5/5 failed at 34e568f for the right defect).

VERDICT: ACCEPT
