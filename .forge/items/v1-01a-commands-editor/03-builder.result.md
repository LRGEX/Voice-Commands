Work is committed and the tree is clean. Final report:

## What changed
- **`settings.py`** — extracted `_duplicate_problem()`; new `validate_command(command, others) -> ["phrase: …", "hotkey: …", …]` built from the four existing rules + the duplicate rule. `load()`/`_parse_command` messages untouched.
- **`listener.py`** — new `unknown_words(model, phrase)`; `Listener._known_commands` calls it (grammar, warning text, event order unchanged).
- **`controller.py`** — ONE lazily loaded Vosk `Model` (`vcv-model`) shared by every run and the editor; `ensure_editor_ready()`, `editor_state()`, `use_model()` (test seam), `apply_settings()` = save → `_stop_locked` → `_start_locked` in **one** `_toggle_lock` section (refuses the apply when closed, on a save error changes nothing, on a refused join reports "could not restart, try again" and starts nothing); `self.commands`/`settings` follow the file after every apply; `_notify()` after the lock (L19). No settings file is read or created while the controller is built.
- **`window.py`** — `CTkTabview`: Status (v0-05 widgets, names and pins unchanged) + Commands (rows with Edit/Delete, inline form: phrase, hotkey, 0.50–1.00 slider with the value shown, cooldown; in-tab delete confirm; Delete disabled on the last row with its reason; live validation per field + the shared vocabulary check; Save disabled while a problem / an apply / an unloadable model or a broken file). Apply runs on `vcv-apply` and only queues `(REQUEST_APPLIED, ok, message)`; the model is re-checked by an `after` timer (`check_model`), never in `drain`. Geometry 460x700 (form fits).
- **`app.py`** — the first start runs on a `vcv-start` worker so the 0.5 s model load never holds the Tk thread.
- **`tests/`** — `test_commands_editor.py` (12 tests) + `editor_helpers.py`; `app_helpers.make_controller` shares the session model via `hasattr(controller, "use_model")` (fail-before-safe).

## Test radius
- `py -3 -m pytest -q tests/test_commands_editor.py` → **12 passed**
- `py -3 -m pytest -q` (TEST-CMD) → **120 passed** (108 pre-existing + 12 new)
- Fail mode sanity-check on a `git archive HEAD` copy in TEMP with only my test files copied → `1 failed`: `the commands editor is not built yet` (assertion, exit 1, no load-error text).
- One full run had `test_controller.py::test_unknown_word_warning_reaches_the_tooltip` fail once (1 of 6); not reproducible (10/10 in isolation, 5 further full runs green) and it is green at HEAD+v0 code — unexplained transient, not a pre-existing red I could name.

## Measured (this PC)
- `ensure_editor_ready()` on the Tk thread: **0 ms of model work**; first call 110–190 ms total, dominated by the once-per-process `keyboard.parse_hotkey` inside `settings.load` (0.5 ms on later calls).
- Model: **447–539 ms** and +121 MB, on `vcv-model`; a waiting Tk caller was 521 ms before I moved the wait out of the lock, now 0.
- Manual check: real `StatusWindow`, tmp settings, listening OFF → `%TEMP%\vcv-commands-tab.png` (PrintWindow, 575x875, Commands tab + open add form, Save enabled, tmp file unchanged).

## DOCS FOR ARCHITECT (proposed CLAUDE.md wording)
- window.py: "…CustomTkinter with a `CTkTabview`: **Status** (v0-05, unchanged) and **Commands** — rows with Edit/Delete and an inline form (phrase, hotkey, 0.50–1.00 confidence slider, cooldown), live validation from `settings.validate_command` + `listener.unknown_words` (the ONE shared model), in-tab delete confirm, Delete disabled on the last row. Save → `controller.apply_settings` on a `vcv-apply` worker."
- controller.py: "one lazily loaded Vosk `Model` shared by every run and the editor (`vcv-model`, `ensure_editor_ready`/`editor_state`); `apply_settings` = save + `_stop_locked` + `_start_locked` in one `_toggle_lock` section; `self.commands`/`self.settings` follow the saved file after every apply."
- settings.py: "`validate_command(command, others)` — the same rules `load()` applies; `load()` unchanged." listener.py: "`unknown_words(model, phrase)`, used by `_known_commands`."
- app.py: "the first start runs on a `vcv-start` worker (the model load is ~0.5 s)."

## LESSONS PROPOSED
- customtkinter 6.0.0: `CTkSlider.set()` does NOT run its command (only `_update_value`, ctk_slider.py:340 vs :382) and quantizes to `number_of_steps` (0.50–1.00/50 → 0.9/0.95/0.53); `CTkTabview.add(name)` returns the tab frame (ctk_tabview.py:384); `CTkTabview.set(name)` does NOT run the tabview's command — only a button click passes `from_button_callback` (ctk_segmented_button.py:378-400), so a test "click" must run the handler itself.
- `settings.save()` uses ONE fixed `.tmp` name (settings.py:181): two concurrent saves on one path raise `PermissionError [WinError 32]` (599/600). Serialise saves; never save from two threads.
- One Vosk `Model` = 0.51 s + 121 MB WS, and `vosk_model_find_word` is safe from the main thread while a recognizer decodes (200 calls 0.000 s). Share one instance; never load a second copy.
- `AppController._toggle_lock` is non-reentrant and start and stop both take it: nesting them deadlocks permanently (still blocked after 5 s). Use `_start_locked`/`_stop_locked`.
- The main thread must never WAIT on the model loader's lock either: a "start a load" call that acquires the lock the loader holds for its whole 0.5 s blocked the Tk thread 521 ms (measured). Check "already loading" before taking the lock.
- Two WAV fixtures played back to back merge into ONE utterance and neither phrase matches (measured with the one-phrase grammar); a 1 s silent block (10 x 16000 bytes) between fixtures separates them.
- [runner] Fail-before copies a changed `tests/*helpers.py` too: a helper that starts passing a NEW constructor kwarg kills the pre-fix run with a TypeError instead of an assertion. Guard new seams (`hasattr(controller, "use_model")`) so the before-tree still builds.

REGRESSION: test_add_a_second_command_through_the_form_EDITOR_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_commands_editor.py -k EDITOR_REG
DONE 34e568f
