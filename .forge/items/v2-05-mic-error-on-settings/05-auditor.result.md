## Audit — v2-05 (mic save error on Settings tab)

**Q1 — claim: a refused pick reports in the Settings tab's Microphone card and the menu reverts to the saved device → PASS**

- Origin flag: `window.py:1923-1926` sets `_apply_mic = mic_device is not _KEEP_MIC`; only `mic_apply_clicked` (`window.py:2108`) passes a choice, while the theme (`:2680`) and sound (`:2717`) applies — the other `closes_form=False` callers — pass none, so their failure path is untouched (their text still goes to `apply_message`; gate-deferred gap).
- Failure routing: `window.py:1944-1954` reads+clears the flag, clears `apply_message`, sets `mic_message = message or ""` and `_mic_key = None`.
- Repaint reaches the card: `_paint_editor` (`window.py:1089-1097`) → `_render_microphone` → `_set_mic_notice(self.mic_message)` (`:2038`, label built at `:857-862` in the Settings tab) and, with the key cleared, a real rebuild from `state["mic_device"]` (`:2048-2051`, menu `set(selected)`), so the menu shows the saved device, never the pick.
- Message source is the real controller: `controller.py:554-555` returns `"could not save the settings: …"` and returns **before** `self.settings = new_settings` (`:563`) and before any stop/start, so `editor_state()` (`controller.py:463-476`) still reports the saved mic and the listener is untouched (pinned by the second test). The success branch (`window.py:1956-1959`) and the Commands-form path are unchanged (the new `apply_message == ""` check in `tests/test_commands_editor.py:460` guards it).
- Sibling paths checked: `grep` shows no other `_start_apply` caller passes `mic_device`; no other code writes `mic_message` on a failure.

**Tests run (this session)**
- `py -3 -m pytest -q -rf tests/test_mic_picker.py tests/test_commands_editor.py` → **48 passed** (84 s), incl. `test_MICERR_REG_…` and `test_a_failed_mic_save_while_listening_does_not_restart_the_run`.
- `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_window.py tests/test_ui_shell.py` → **39 passed** (47 s).
- Full suite not run by me (RL8: read-only role); coverage argument: `grep -rn "apply_message|_finish_apply|mic_message|mic_menu|_apply_mic|_mic_key" tests/` hits only `test_mic_picker.py`, `test_commands_editor.py`, `test_settings_tab.py` (+ `editor_helpers.py`) — all three files ran. Existing success-path coverage: `test_apply_while_listening_restarts_one_listener_with_that_microphone` (`tests/test_mic_picker.py:420`) and the notice-cleared assertion at `:716`.

**Test-quality note** — Good. Real CTk on the main thread with a withdrawn root, real controller, real settings file under `tmp_path`; the only fake is `settings.save` raising `OSError`, and the asserted text is produced by the *real* handler (`controller.py:555`), not by the fake. The pick uses the real `_dropdown_callback` documented against customtkinter 6.0.0 (`ctk_optionmenu.py:365-395`), so the pre-fix menu really holds the unsaved name; the revert is asserted on `mic_menu.get()`, not on an internal. The tab switch uses the real click path (`ctk_segmented_button.py:181` → `set(v, from_button_callback=True)`, signature at `:378`). Fail-before (runner's `04-failbefore.result.md`): assertion `'' == 'could not save…'` — a measured value failure for THIS defect; removing either the `mic_message` assignment or the `_mic_key = None` reset re-fails it.

**Q2 — findings**
- minor: a picker-origin apply whose save *succeeds* but whose restart fails returns `RESTART_MESSAGE` (`controller.py:576`) and now lands in the mic notice instead of the Commands tab; the menu then correctly shows the newly saved device. Consistent with gate note 3, worth one line in the change notes.
- minor: the `_render_microphone` docstring wording change (`window.py:2035-2036`) is comment-only and was requested by gate note 9.
- No scope creep (3 files, 17 lines of product code), no protected path touched, no new deps, no test weakened, no Windows-specific risk (no mic/keys/APPDATA/window shown).

## LESSONS PROPOSED
- A widget rebuilt only when its *saved* key changes will keep showing an UNSAVED value after a failed save (key unchanged by the failure): clear the key on the failure so the rebuild reads the file/baseline (evidence: window.py:1954 + the pre-fix `mic_message == ''`/menu=unsaved repro).
- `closes_form=False` is shared by theme, sound and mic applies — never use it as an origin discriminator; detect the mic origin from the argument that only the picker passes (evidence: window.py:1926, callers 2108/2680/2717).

VERDICT: ACCEPT
