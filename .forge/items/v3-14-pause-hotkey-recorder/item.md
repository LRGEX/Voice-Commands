ITEM: v3-14 Pause hotkey click-to-record in Settings + rising/falling pause/resume audio cue
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I50 + I51 (locked): (1) Settings → General Pause hotkey row uses click-to-record (reusing `widgets.hotkey_from_event`, window-only Tk `<KeyPress>`, no global hook) with a "Type it instead" fallback and Clear; (2) when `sound_on_trigger` is enabled, toggling listening via the global pause/resume hotkey plays a distinct 150 ms rising cue on resume and falling cue on pause on `vcv-sound` so the user knows the state in-game without alt-tabbing.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
1. In Settings → General, the Pause hotkey row (`v3-13`) only offers a plain text entry (`pause_hotkey_entry`) instead of the click-to-record experience the Commands tab has (`v2-03`).
2. When the user presses the global pause/resume hotkey in-game, there is no audio confirmation of whether listening just turned ON (resumed) or OFF (paused).

WANTED:
1. Pause/resume audio cues (`sounds.py` + `controller.py`):
   - `sounds.py`: generalize `click_wav()` via a shared `tone_wav(notes)` helper using the same 150 ms raised-cosine envelope (stdlib `array` + `wave`, no numpy). Add `RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))` (rising) and `PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))` (falling), `resume_wav()`, `pause_wav()`, and `SoundPlayer.play_resume()` / `SoundPlayer.play_pause()` (same blocking `SND_MEMORY | SND_NODEFAULT` pattern, lazily cached WAVs). Keep `CUE_NOTES`, `click_wav()`, and `play_click()` byte-identical.
   - `controller.py`: when the global pause hotkey fires (`_on_global_hotkey` / hotkey trigger callback) AND `sound_on_trigger` is True, play `play_pause()` when toggling from listening → paused and `play_resume()` when toggling from paused → listening (on a `vcv-sound` daemon thread, using the existing injectable `sound_player`, never blocking `vcv-hotkey` or the listener, and swallowing any sound error). Do NOT play pause/resume cues during initial startup or `exit()`.
2. Pause hotkey click-to-record UI (`window.py`):
   - Upgrade the Settings → General Pause hotkey row to default to a clickable recorder box (`self.pause_recorder_field`, same visual style as the Commands tab's `recorder_field`: `SURFACE_2`, `BORDER`, `RADIUS_S`, showing keycaps for the saved hotkey or `"Click to record"` when empty, `"Press keys…"` while armed), plus a `"Type it instead"` / `"Record instead"` toggle button (`self.pause_type_instead_button`) that swaps to the existing `self.pause_hotkey_entry` + `self.pause_hotkey_save_button`, and keep `self.pause_hotkey_clear_button` and `self.pause_hotkey_message_label`.
   - Clicking `pause_recorder_field` arms window-only Tk `<KeyPress>` capture (reusing `widgets.hotkey_from_event`; disarming the Commands recorder first if it was armed so two recorders are never armed at once; Escape cancels recording; Tab/focus-out or switching tabs cancels cleanly).
   - When a key combo is captured in record mode: validate via `settings.validate_pause_hotkey(combo)`. If invalid (e.g. bare `"p"`), show the validation error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and disarm without saving. If valid, immediately save through the existing `_save_pause_hotkey(combo)` path (which validates, applies via `_start_apply(..., closes_form=False)`, and updates the global hotkey without restarting the listener).
   - Keep `"Type it instead"` mode working identically to `v3-13` (edit `pause_hotkey_var`, click Save, Clear still works in both modes).

SCOPE: `sounds.py`, `controller.py`, `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `sounds.py` WAV generation + real `settings.validate_pause_hotkey`; injected `sound_player` and `hotkey_factory` — NEVER play real audio or call real `RegisterHotKey`):
- **REGRESSION**:
  - `sounds.resume_wav()` and `sounds.pause_wav()` produce valid 150 ms WAVs distinct from each other and from `click_wav()`, and firing the global pause hotkey on `AppController` with `sound_on_trigger=True` calls `sound_player.play_pause()` on listening → paused and `sound_player.play_resume()` on paused → listening (and calls neither when `sound_on_trigger=False`).
  - Clicking `pause_recorder_field` in Settings → General arms recording and pressing a valid combo (e.g. `Ctrl+Alt+P` or `F9`) saves `pause_hotkey` to `settings.json` without restarting the listener; pressing an invalid bare key (e.g. `p`) shows `ui_theme.BAD` error and leaves `settings.json` unchanged; `Escape` cancels recording.
- `"Type it instead"` switches to `pause_hotkey_entry` + Save and `"Record instead"` switches back; Clear works in both modes.
- Arming the pause recorder disarms the Commands recorder (and vice versa); switching tabs cancels pause recording cleanly.
- Existing `tests/test_pause_hotkey_ui.py`, `tests/test_settings_tab.py`, `tests/test_sound.py`, and `tests/test_commands_recorder.py` stay green.

OUT OF SCOPE: non-hotkey actions (`v3-15`/`v3-16`), `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER play real audio or call real `RegisterHotKey` in tests; never open the mic, send keys, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.
