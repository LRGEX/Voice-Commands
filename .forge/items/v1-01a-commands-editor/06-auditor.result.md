## Q1 — does it fix the item?

**Editor: PASS.** The feature is real and complete: `CTkTabview` with Status/Commands (`window.py:225`), inline form with Save/Cancel (`window.py:296-388`), live validation via variable traces (`window.py:380-388`, `_update_form` :494), one public `settings.validate_command` built from `_phrase_problem/_hotkey_problem/_confidence_problem/_cooldown_problem/_duplicate_problem` (`settings.py:123-145`) with `load()` unchanged (the duplicate message is byte-identical, `settings.py:180`), one public `unknown_words` used by both listener and editor (`listener.py:67`, `listener.py:185`, `window.py:63,489`), atomic save + stop/start under one `_toggle_lock` on `vcv-apply` (`controller.py:376-414`), refused stop → `RESTART_MESSAGE`, paused → save only, `_closed` refused, Save disabled while applying, `self.commands` updated after every apply. A real click on the segmented button does reach `_on_tab_changed` (verified by running the real widget: `tabs._segmented_button.set("Commands", from_button_callback=True)` → tab switched, `ensure_editor_ready` called, 1 row rendered; the CTk source and the `tabs.set()` docstring claim both hold).

**Thread budget: FAIL.** The binding design says "the main thread must never block > 100 ms on a model load". `_start_locked` loads the model itself via `_load_model` (`controller.py:188`) and never sets `_model_thread`; `_start_model_load` guards only on `_model_thread` and then takes `_model_lock` unconditionally (`controller.py:330-334`), while `_load_model` holds that lock across `Model(...)` (`controller.py:358-367`). The window calls `ensure_editor_ready()` on the Tk thread (`window.py:403`), so opening the Commands tab while the first start is loading the model blocks Tk and **also constructs a second Model** (the unconditional reset at `controller.py:335-339` makes the background thread load again; the listener keeps M1, the editor gets M2 — contradicting "ONE model shared").

Measured (real model, scratch scripts in OS temp, fake listener so no mic):
- clean, warm: **0.94 ms**; clean, cold (keyboard init): 149 ms
- start's load in flight when the tab opens: **421–517 ms** blocked on the caller thread (the Tk thread), and `Model(...)` constructed **2×**, `listener.model is controller.model` → **False**.

Repro is a 0.5 s window at startup (`--show`, or tray→Open→Commands fast) — narrow but real, and it is exactly the path the builder's own docstring (`controller.py:322-329`, "a caller must never WAIT") claims is impossible.

## Tests run
- `py -3 -m pytest -q` → **120 passed** (repeat runs; earlier two runs failed on an unchanged test, see below).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **12 passed**.
- `py -3 -m pytest -q tests/test_settings.py tests/test_window.py` → **53 passed** (v0-02 rules and the `NO_COMMANDS`/v0-05 pins unchanged).
- Pre-fix tree (`git worktree` at 47eceec, removed): `pytest -q` → **108 passed**.
- Fail-before file: the REG test fails pre-fix as a plain assertion ("the commands editor is not built yet") and passes after; it targets the item (real window, real file, real listener, asserts file contents and B's hotkey fires). All 12 new tests reach `require_editor`, so each has the same pre-fix mode — no vacuous pass.

Flake to watch (not blocking): 2 of 7 full-suite runs failed `tests/test_tray.py::test_tray_follows_a_listener_that_ends_on_its_own` (unchanged test, 5 s wall clock for a 2.76 s WAV; pre-fix suite green, not reproducible now — likely CPU load while the new module's ~20 s of extra decoding runs). Thin timeouts, not a logic break.

## Test-quality note
Tests drive real widgets/vars, the real model, real WAVs, real settings files; fakes are seams that model their contract (stuck run, sender, disk-error on `json.dump`). Gaps: no test covers the new `vcv-start` thread in `app.py` (both `test_app.py` cases use `start_listening=False`), and nothing pins the main-thread budget, which is why the race above slipped through. `show_commands_tab()` bypasses the real segmented-button callback (verified equivalent by hand, but not pinned). Tray/status agreement after a **listening** apply is only `window.status_text == controller.status_text`, no tray-title/chip assertion (L19).

## Q2 findings
- **major** — model-load race above: Tk blocked 421–517 ms (design: never >100 ms), second `Model` built, editor and listener use different model objects (`controller.py:188`, `330-339`, `358-367`; `window.py:403`).
- **minor** — `check_model` never cancels an existing `_poll_job` (`window.py:668-678`), and with a broken settings file no load ever starts (`controller.py:305-308`), so `model is None and model_error is None` forever: every Commands-tab select adds another 200 ms timer chain.
- **minor** — `editor_notice_label` can stay stale after Cancel following a failed apply: the notice is built after the early return at `window.py:417`, and `form_cancel_clicked` clears `apply_message` without resetting `_editor_key`.
- **minor** — a model-load failure is cached forever (`_model_loaded = True` in `finally`, `controller.py:372`); a later `Listener.run()` retry (model=None, `controller.py:189-194`) can succeed while the editor keeps "the model could not be loaded" and Save disabled until restart.
- **minor** — after a refused stop, a retry Save sees `listening is False` (set by `_stop_locked`) and reports success while the old run keeps firing the old commands.
- **minor** — `controller.py` docstring "no code takes [_model_lock] while holding another lock" is false (`_start_locked` holds `_toggle_lock` in `_load_model`); no deadlock (no cycle), doc only.
- Scope/deps: only the 8 declared files, no weakened tests, no CLAUDE.md/.forge edits, no new deps.

## LESSONS PROPOSED
- A lazy "load once" helper must register its in-flight work on EVERY entry path: `_start_model_load` keyed on `_model_thread`, but `_start_locked` loaded via `_load_model`, so the Tk thread waited 421 ms on `_model_lock` and a second `Model` was built. Pin a Tk-thread budget with the load already in flight, not only the idle path.
- [runner] Fail-before covered only `-k EDITOR_REG`; verify per test that a sibling test cannot pass pre-fix (here all 12 share `require_editor`, so it holds).

VERDICT: REJECT: major — model-load race blocks the Tk thread 421+ ms (design cap 100 ms) and builds a second Vosk Model, so editor and listener do not share the one model.
