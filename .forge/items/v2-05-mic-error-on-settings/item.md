ITEM: v2-05 A failed microphone save shows its error on the Settings tab and the picker reverts to the saved device
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings` (user I13: locked UI spec) + ledger HANDOFF step 3 (user 2026-12-05: "the minor backlog item")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, found by the v2-04 auditor, `.forge/items/v2-04-settings-tab/06-auditor.result.md` minor 1):
A microphone pick on the Settings tab saves through the ONE apply path (`window.py` `_on_mic_selected` ->
`mic_apply_clicked` -> `_start_apply(..., closes_form=False)`). When that save FAILS (e.g. `settings.save` raises
OSError), `_finish_apply` (~1935) puts the error only in `apply_message`, which is painted only on the Commands tab
(`_render_editor` ~1165, form label ~1559). On the Settings tab:
- `mic_message` stays "" -> the user sees no error;
- `_render_microphone` (~2015) early-returns on the unchanged `_mic_key` (the saved mic did not change), so the
  option menu keeps showing the UNSAVED device: the screen claims a device the file does not hold.
Repro from the auditor: monkeypatch `settings.save` -> OSError, pick "Microsoft Sound Mapper - Input" -> menu shows it,
file still `mic_device: null`, `mic_message == ""`.
The same gap applies to any other save started from the Settings tab through `_start_apply` (check: the sound switch and
theme already have their own messages `SOUND_NOT_SAVED` / `THEME_NOT_SAVED` — confirm they do not use this path).

WANTED (binding):
1. A failed save started by the microphone picker shows its error in the Settings tab's microphone notice
   (`mic_notice_label`, via `mic_message`), with the same text the controller returned.
2. After the failure the picker shows the SAVED device again (force a rebuild, e.g. reset `_mic_key`), never the
   unsaved pick.
3. A failed save from the Commands form keeps its current behaviour (error on the Commands tab; the form stays open).
   Decide by the origin of the apply (the `closes_form` flag or a new explicit origin flag — say which and why).
4. A successful mic save keeps its current behaviour (notice cleared, menu shows the new device).
5. Whether the Commands tab should ALSO show a mic-save error: keep the current behaviour unless the investigator
   finds it misleading there; say what you chose.

SCOPE: `window.py` (apply finish / mic render only), tests (extend `tests/test_mic_picker.py` or the Settings-tab tests).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; failure injected by
monkeypatching the save to raise OSError; no real mic, keys, sound, Explorer or window; all lessons):
- REGRESSION: failed mic pick -> `mic_message` holds the error text, `mic_notice_label` shows it, `mic_menu.get()` ==
  the label of the SAVED device, settings file unchanged. Must fail before the fix.
- failed Commands-form save -> error still on the Commands tab, form still open, `mic_message` unchanged.
- successful mic pick -> notice cleared, menu shows the new device, file holds it (existing tests may cover it: name them).
- the listener state after a failed mic save is unchanged (paused stays paused, listening stays listening) — state what
  `apply_settings` does on a save failure and pin it.

OUT OF SCOPE: recognition, the listener block size / level meter (open user question), the installer, every other tab,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, open Explorer, show a window,
or touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.
