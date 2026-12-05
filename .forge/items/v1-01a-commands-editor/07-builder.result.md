Done. Tree is clean, suite green, one commit on top.

## What changed

**`controller.py`** — one model-load registration point
- `_request_model(model_path)`: starts/returns the single `vcv-model` thread (or `None` when loaded). Both the listener start (`_load_model` → `join`, on `vcv-start`/`vcv-apply`) and the editor (`_start_model_load`, on Tk) go through it, so an in-flight start load is visible to the editor and the Model is built once.
- `_load_model_in_background` builds the Model (outcome is state, never an exception); a failure leaves `_model_loaded=False` so a retry is possible instead of being cached forever.
- `apply_settings` also stops a run left registered by a *refused* stop (otherwise a retry reported success while the old hotkeys kept firing).
- Docstring lock-order statement corrected (a start holds `_toggle_lock` while it *waits* for a model thread).

**`window.py`**
- `check_model` cancels the job it replaces and arms only while a load can still finish (broken settings = no chain at all).
- Editor render key includes `apply_message` (Cancel after a failed apply no longer leaves a stale notice).
- Found while running the suite: discarded labels' `CTkFont` cycles were collected by a *worker* (`tkinter.font.Font.__del__` → Tcl, font.py:121). Measured with `pytest -o faulthandler_timeout=4`: `vcv-apply` stuck inside `settings.save()` for seconds, listener starved, unrelated tray test red 8/8. The window now drops its widget lists before destroying them and collects that Tk garbage on the main thread at the destroy site; `close()` collects too.

**`tests/app_helpers.py`** — `discard_window` destroys without keeping the last child alive and collects Tk garbage on the main thread.

**`tests/test_commands_editor.py`** — +4 tests: Tk-thread budget with a load in flight, poll-chain, failed-load retry, font finalization; the refused-stop test now also pins the retry and the Cancel notice.

## Test radius

| command | result |
|---|---|
| `py -3 -m pytest -q` | **124 passed**, 7 consecutive runs (8/8 red before the font fix) |
| `py -3 -m pytest -q tests/test_commands_editor.py` | **16 passed** |
| `py -3 -m pytest -q tests/test_commands_editor.py -k EDITOR_REG` | **1 passed** |
| `py -3 -m pytest -q` on a `git archive` copy of HEAD (34e568f) | 120 passed (reference for the flake) |

Measured Tk-thread block in `ensure_editor_ready` with a start's load in flight: **0.54–0.73 ms** (design cap 100 ms; pre-fix 500 ms and `Model(...)` built twice).

No manual screenshot this round: no UI layout changed (timers, GC, render key only) and the auditor already drove the real segmented-button path.

## Per-finding replies

- **major — model-load race (Tk 421–517 ms, 2 Models)** → fixed; pinned by `test_the_commands_tab_never_waits_for_a_model_load_in_flight` (0.5–0.7 ms, `Model` called once, editor model is the listener's).
- **minor — `check_model` stacks timers / chains forever on a broken file** → fixed; pinned by `test_the_model_poll_adds_no_second_timer`.
- **minor — stale `editor_notice_label` after Cancel** → fixed (render key includes `apply_message`); pinned in the refused-stop test.
- **minor — load failure cached forever** → fixed (not cached; next tab selection retries); pinned by `test_a_failed_model_load_is_retried_without_a_restart`.
- **minor — retry after a refused stop reported success** → fixed; pinned in the refused-stop test (second Save still reports `RESTART_MESSAGE`, one listener).
- **minor — false lock-order docstring** → fixed.
- **flake — tray test** → root cause found and fixed (worker-side Tk font finalization); pinned by `test_a_repaint_finalizes_tk_fonts_on_the_main_thread`.
- Auditor's remaining test-quality notes (no `vcv-start` test, `show_commands_tab` bypasses the segmented button, no tray-title pin after a listening apply) are unchanged: not findings, outside this correction.

## LESSONS PROPOSED
- Tk widget destruction on the main thread must also collect: `tkinter.font.Font.__del__` calls `font delete` (font.py:121) on whichever thread runs the cyclic GC; measured inside `vcv-apply`'s `settings.save()`, it blocked for seconds and starved the listener. Drop the widget list first, then `gc.collect()`.
- A lazy "load once" helper must register its in-flight thread on EVERY entry path: `_start_locked` loaded the model directly, so the Tk thread waited 500 ms on the lock and built a second Model. Pin the Tk budget with the load *already in flight*.
- `CTkSlider.set()` does not run its command (ctk_slider.py:340 vs :382) and quantizes to `number_of_steps` (0.5–1.0/50 → 0.01); `CTkTabview.add(name)` returns the tab frame (ctk_tabview.py:384).
- `settings.save()` uses one fixed `.tmp` name (599/600 `PermissionError` on two concurrent saves): saves must be serialised (they are now inside the single `_toggle_lock` section) (v1-01a).
- `AppController._toggle_lock` is non-reentrant and `_start_listener`/`stop_listener` both take it: nesting them deadlocks permanently; apply uses `_stop_locked`/`_start_locked` in one acquisition.
- [runner] `pytest -o faulthandler_timeout=4` prints the blocking thread's stack — that is how the font-finalizer stall was found; per-test timing alone cannot see it.

DOCS FOR ARCHITECT (CLAUDE.md, `controller.py`/`window.py` bullets): "The one Vosk `Model` is loaded on a `vcv-model` thread registered in `_request_model`; a listener start joins it, the editor just checks the state — the Tk thread never waits. Tk widget garbage is collected on the main thread (`_clear`) because `Font.__del__` makes a Tcl call on the collecting thread."

REGRESSION: test_add_a_second_command_through_the_form_EDITOR_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_commands_editor.py -k EDITOR_REG
DONE 5c2c50b
