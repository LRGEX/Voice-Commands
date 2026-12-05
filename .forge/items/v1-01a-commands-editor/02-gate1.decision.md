I checked the plan against `controller.py`, `settings.py:115-194` and `tests/test_app.py`. The plan is sound, and the deadlock and save-race findings are correct. One step breaks a pinned rule:

- **Eager settings load breaks a pin.** If the settings load when the controller is built, `settings.load()` creates `settings.json` when the file is missing (`settings.py:120-126`). That breaks `tests/test_app.py:79` ("--paused must not even load the settings"). It also breaks the v0-05 gate-1 rule, which keeps `--paused` from loading or creating the file. The packet calls this harmless, but it is not.
- **A broken file can be overwritten.** When the file is broken, `load()` returns the defaults. A Save from the editor would then replace the user's broken file with those defaults. That breaks the rule "a broken file is never overwritten."

APPROVE — corrections 1–3 change how the settings and the model load; the item scope stays the same.

1. Load the settings and the model lazily. Do not load or create `settings.json` while the controller is built.
   - Add `ensure_editor_ready()`. It runs `settings.load` and then gets the model on a `vcv-model` worker thread.
   - The window calls it the first time the user selects the Commands tab.
   - `_start_listener` gets its model from the same once-only loader, which a lock guards. The listener and the editor then share one `Model`.
   - `tests/test_app.py:71-79` stays unchanged and must pass.
   - Measure how long the main thread blocks, and write the number in the result.
2. When `load()` reports errors, show those errors in the Commands tab. Disable Add, Edit, Delete and Save, and show this reason: "fix settings.json by hand, then restart." Never save over a file that loaded with errors. Add a test that shows the broken file's bytes do not change.
3. Answer to the question: choose option (a). Keep Save disabled and show "the model could not be loaded: <reason>". The vocabulary check is a binding part of the design, and an unchecked phrase would be dropped without a message.
4. Run `apply_settings` exactly as planned:
   - Save, then stop with `_stop_locked`, then start with `_start_locked`, in ONE acquisition of `_toggle_lock`, on a `vcv-apply` thread.
   - If the save fails, return and change nothing.
   - If the stop is refused, report "could not restart, try again" and do not start a second listener.
   - Refuse the apply when `_closed` is set.
   - Disable Save while an apply runs.
5. After every apply (paused or listening), write the saved commands into `self.commands` under `_run_lock`. The Status tab then agrees with the file (L19).
   - The never-started `NO_COMMANDS` pin (`tests/test_window.py:128-136`) stays green.
   - Add a test: Save while paused, then the Status tab rows show the new commands.
6. The model is keyed by `model_path`. The editor never changes `model_path` or `mic_device`, and it keeps every other field of `Settings` as loaded.
7. Write the four lessons in the result as proposed. The Architect adds them to the ledger.

Recommendation: let the builder start, with corrections 1 and 2 as the most important. Without them, `test_app.py:79` fails and a broken `settings.json` can be lost.
