Plan checked against the item, the ledger and `design/ui-v2.html:269-277` / `:506-512`. The design mic row has a select and a refresh icon only, with no Apply button. The item already says "Apply on change". Dropping the button therefore matches the locked spec (I13). The worker-thread blocking `SND_MEMORY` call is within the item's "or an equally non-blocking stdlib call" clause, so the scope does not change.

APPROVE — the mic pick applies on change through `mic_apply_clicked()`, and the Apply button is removed per design/ui-v2.html.
Notes for the builder:
- Mic select: a pick of the device already in use does nothing (no apply, no listener restart). A pick of the "(not connected)" entry does nothing. A pick while paused keeps the app paused. Move the 5 v1-01b tests and the `MIC_COLUMNS`/`mic_apply_button` pins to drive the dropdown pick. Keep each assertion; do not weaken any.
- Sound: one daemon `vcv-sound` thread per FIRED event only. A player exception is caught, logged once, and never reaches vcv-dispatch. Test that a 2 s sleeping player does not delay the next recognition result (measure).
- Cite the CPython winsound doc lines (SND_MEMORY note) and the `os.startfile` doc in the result.
- `ensure_settings_ready()` never loads the model, never reads the real `%APPDATA%` in tests, and never touches the Run value. Assert all three in a test.
- The Settings meter uses its own `level:settings` key. The Activity meter's keys, attributes and ≤10/s cap stay byte-identical in behaviour. Poll count is 0 while the Settings tab is hidden.
- The About model label comes from `basename(resolve_model_path())`. The path label is ellipsized with `.measure` and shows no tooltip (CTk 6.0.0 has none).
- Tray: list each changed line in `tests/test_tray.py` in the result.
- Accept the 3 proposed lessons for the ledger after gate 2.

Recommendation: let the builder start now, and check the dropdown-apply no-op cases and the sound-thread isolation first at gate 2.
