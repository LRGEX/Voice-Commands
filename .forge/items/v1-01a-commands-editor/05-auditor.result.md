## Q1 — does it fix the item?

**PASS — editor/validation/delete/form** (window.py:220-227 two-tab `CTkTabview`, :261-372 widgets, :490-521 per-field problems + Save disabled, :523-536 live trace, :556-604 inline form, :606-631 in-tab confirm + last-row disabled; controller.py:375-405 save→stop→start). `settings.validate_command` (settings.py:123-143) is built from the four existing rules plus one duplicate rule; `load()` uses the same `_duplicate_problem` (settings.py:99-104, 181-182) and its exact duplicate message is unchanged (tests/test_settings.py:164 passes). `listener.unknown_words` (listener.py:67-75) is used by `_known_commands` (listener.py:185); warning text unchanged.

**PASS — save/restart invariants** (controller.py:384-405: save first, `_stop_locked` then `_start_locked` in one `_toggle_lock`; `_start_locked`:171-178 refuses while a run is registered; paused path saves + updates `self.commands` under `_run_lock`; `_notify()` after the lock).

**FAIL — "the controller loads the model ONCE; the main thread must never block > 100 ms on a model load"**. `_start_model_load` (controller.py:322-344) only skips a load it started (`_model_thread`) and then takes `_model_lock` unconditionally, while `_start_locked` loads the model on the `vcv-start`/`vcv-toggle` thread (controller.py:188 → `_load_model`:352-373, lock held ~0.5 s). Measured (scratch, real model, fake listener so no mic):
- Tk-thread `ensure_editor_ready()` during a start-thread load: **569 ms cold / 347 ms warm** (limits: 100 ms).
- `Model()` constructions: **(‘vcv-start’, 0.50 s), (‘vcv-model’, 0.53 s)** — the item's "load it ONCE" is broken on this path; the listener runs model #1, the editor checks model #2 (same path, so vocabularies agree).
- Reachable: `app.py:72-73` starts the listener on `vcv-start`, `window.start(show=show)`/tray "Open window" at `:76` makes the Commands tab clickable within that 0.5 s; same for "Listening on then open Commands" from paused.
- Not covered by any test: `make_controller` calls `use_model` (tests/app_helpers.py:154-157), so `_start_locked` never loads in the editor tests.

**PASS — `load()` unchanged** (settings tests pass unchanged, incl. exact duplicate string).

## Test commands + results
- `py -3 -m pytest -q tests/test_commands_editor.py` → **12 passed** (11.44 s).
- `py -3 -m pytest -q` → **120 passed** (39.16 s).
- Fail-before (`04-failbefore.result.md`): pre-fix exit 1 "the commands editor is not built yet", post-fix exit 0. I judge it targets THIS defect (the pre-fix window has no editor API) and it is not a tautology: post-fix it asserts the file bytes, `controller.commands`, and that the restarted run fires B then A through the injected sender — a removed/broken editor or a save that does not restart fails it.
- Tab wiring verified by me directly (`tabs._segmented_button.set("Commands", from_button_callback=True)`, the real click path): settings load + rows built, 152 ms cold / 22 ms warm.

**Test-quality note:** no accept-anything fake of the thing under test; the only patch is `json.dump` for the disk-full case (real OSError form), plus `StuckListener` for the stop refusal. Real widgets are driven through their variables, real Vosk model/WAV fixtures, real `settings.json` under tmp. Gaps: (a) the `CTkTabview(command=…)` click wiring is bypassed by `show_commands_tab()` — a dropped `command=` would leave every editor test green while a real click shows an empty editor (and Save would write `model_path: null`); (b) the concurrent-load race above is untested; (c) `app.py`'s new `START_THREAD` path is untested (app tests use `start_listening=False`).

## Q2 findings
- **major** — controller.py:322-344: Tk thread blocks 347–569 ms on a model load already running on another thread, and starts a second 121 MB load (measured above). The code's own docstring (:323-328) states the invariant it fails to enforce for the `_start_locked` loader. Fix: do not take `_model_lock` on the caller's thread (non-blocking acquire or record the running load and return early, and re-check `_model_loaded` after acquiring). Without this the item's explicit >100 ms rule and "ONCE" are not met.
- **minor** — `ensure_editor_ready` docstring (:295) says "a few ms, measured: 1 ms"; the first `settings.load` on an existing file costs 107–133 ms in a paused session (first `keyboard.parse_hotkey`, verified standalone), so the first cold Commands click is ~150 ms. Not the model load, but the stated number is wrong and Gate 1 asked for it.
- **minor** — `check_model` (:664-676) never cancels the previous `_poll_job` before scheduling a new one; each Add/Edit while the model loads adds another 200 ms chain (they stop when the model resolves). No behaviour impact.
- **minor** — with zero loaded commands the hidden tab shows `DELETE_LAST_REASON` for an empty list; a stored `min_confidence` < 0.5 (allowed by `load`) shows the correct caption but the slider thumb clamps to 0.50 (no value change unless dragged).
- No scope creep otherwise: `app.py`'s worker start is justified (otherwise the first model load would run on the Tk thread before `mainloop`); no new deps; no protected paths; no tests/CLAUDE.md/docs edited; `git status` clean apart from the runner's `.forge/` files.

## LESSONS PROPOSED
- A "never block the Tk thread" guard must cover every thread that can hold the lock, not only the loader your window started: controller.py:322-344 checks only `_model_thread`, so a load on `vcv-start` (controller.py:188) freezes the Tk thread 347–569 ms and constructs `Model()` twice.
- Measure the first call, not the steady state: the first `keyboard.parse_hotkey` is ~110 ms, so `settings.load` on the main thread is ~107–133 ms once — a lazy settings read is not "a few ms".

VERDICT: REJECT: controller.py:322-344 blocks the Tk thread 347-569 ms on a model load already running on vcv-start and loads the model twice (item requires <=100 ms and ONE model); no test covers it
