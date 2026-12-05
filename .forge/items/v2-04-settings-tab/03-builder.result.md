## What changed (files + why)

- `sounds.py` (new, stdlib): `click_wav()` = ~30 ms mono 16-bit WAV via `wave`+`array` (no numpy, L49); `SoundPlayer.play_click()` = blocking `winsound.PlaySound(..., SND_MEMORY | SND_NODEFAULT)`. Cited docs: CPython `library/winsound.html` SND_MEMORY note — *"does not support playing from a memory image asynchronously, so a combination of this flag and SND_ASYNC will raise RuntimeError"* (`SND_MEMORY == 4`, `SND_ASYNC == 1`, measured), so the call must own a thread; `wave.open` and `winsound.PlaySound` doc links in the module docstring.
- `settings.py`: `sound_on_trigger: bool` (default false; old file → false; non-boolean → false + ONE up-front error, file never rewritten), written by `_as_dict`.
- `controller.py`: `use_sound_player()` seam; the flag set in `_start_locked`/`apply_settings`; a daemon `vcv-sound` thread per FIRED event only (exception caught, logged once, never reaches `vcv-dispatch`); `ensure_settings_ready()` (file only, no model) and `settings_file` (explicit path wins, so tests never resolve `%APPDATA%`); `editor_state()` carries the field.
- `window.py`: `_build_settings` → the design's three cards. MICROPHONE: option menu + ↻ refresh + its own meter pair + help; a dropdown pick applies through the kept `mic_apply_clicked()` (device already in use, or the "(not connected)" label → no write, no restart; paused stays paused). GENERAL: Start with Windows / Sound on trigger / Appearance as title+subtitle rows with the control right; the sound switch saves through the one serialised apply and reverts with a reason exactly like the theme. ABOUT: Version (`version.VERSION`), `basename(resolve_model_path(...))` + " · offline", the real settings path ellipsized with `CTkFont.measure` (no tooltip: CTk 6.0.0 has none) and Open → injected opener, default `os.startfile(folder)` (https://docs.python.org/3/library/os.html#os.startfile). One `_build_meter` for both meters; Settings uses cache key `level:settings`, polled only while visible (Activity's key/attributes/cap unchanged).
- `tray.py`: status, `SEPARATOR`, Open window (default), Listening, Start with Windows, `SEPARATOR`, Exit (`pystray.Menu.SEPARATOR`; citation in the docstring).
- `self_test.py` + `tests/test_packaging.py`: `sounds` added; `BUILD.md` sample report now says 13 modules.

## Test radius (commands + counts)

- `py -3 -m pytest -q` (full, committed tree): **261 passed, 2 skipped** (2×, 180 s).
- `py -3 -m pytest -q tests/test_sound.py tests/test_settings.py tests/test_settings_tab.py tests/test_tray.py`: 69 passed.
- `py -3 -m pytest -q tests/test_ui_shell.py tests/test_window.py tests/test_mic_picker.py`: 60 passed.
- `py -3 -m pytest -q tests/test_tray.py tests/test_packaging.py`: 11 passed.
- REGRESSION-CMD (exact): 1 passed, 6 deselected.
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB; `VoiceCommands.exe --self-test` → **RESULT: ok** (13 modules, model/grammar/devices/tk/tray/autostart all OK, exit 0).
- No pre-existing red.

## Gate 1 replies
- Mic pick no-ops (device in use / "(not connected)") and "paused stays paused": pinned in `test_a_pick_of_the_device_in_use_starts_no_apply`, `test_a_pick_while_paused_saves_the_file_and_keeps_it_paused`, and the rewritten "(not connected)" test.
- Sound: one `vcv-sound` daemon per fired event; a 2 s sleeping player delayed the next result by **0.06 s** (asserted < 0.5 s); a raising player → one `sound:` error and the next event still dispatched.
- `ensure_settings_ready()` isolation: one test patches `autostart.is_enabled/reason/read_value/enable/disable` and `settings.default_path`, then asserts `model is None`, no `vcv-model` thread, zero Run-key calls, zero `%APPDATA%` resolves.
- Settings meter key `level:settings`, 0 polls while hidden; About model from `basename(resolve_model_path())`; path ellipsized by `.measure` (long path → prefix + "…", ≤ 240 design px).
- `tests/test_tray.py` changed lines: `test_menu_has_status_listening_autostart_open_and_exit` (expected list now includes the two `- - - -` rows, separator indexes `[1, 5]`, enabled/default lists) and `test_checked_follows_the_controller` (items looked up by text instead of index). Also `tests/test_window.py:365` and `tests/test_ui_shell.py:208` find "Listening" by text; `tests/test_ui_shell.py:338` (ACCENT_2 pin) moved to `window.add_button`; `tests/test_mic_picker.py` `MIC_COLUMNS` drops `mic_apply_button` and the 5 v1-01b tests drive the real dropdown pick — no assertion weakened.

## DOCS FOR ARCHITECT (CLAUDE.md wording)
- `window.py`: "Settings tab (v2-04): MICROPHONE card (device dropdown that applies on pick, ↻ refresh, its own level meter on cache key `level:settings`, polled only while visible), GENERAL card (Start with Windows, Sound on trigger saved through the one apply path, Appearance), ABOUT card (version, `basename(resolve_model_path())` · offline, settings path ellipsized by pixel width + Open via an injected opener; CTk has no tooltip)."
- `sounds.py` (new): "`SoundPlayer.play_click()` is a blocking `SND_MEMORY` call (SND_ASYNC + SND_MEMORY raises RuntimeError); `controller._handle("triggered")` plays it on a daemon `vcv-sound` thread when `sound_on_trigger` is on. Tests inject a recording player via `use_sound_player()`."
- `settings.py`: "`sound_on_trigger: bool` (default false; invalid → false + one error; old files load false)."
- `controller.py`: "`ensure_settings_ready()` loads settings.json for the Settings tab and never starts the model load; `settings_file` is the path About shows."
- `tray.py`: "Menu order: status, separator, Open window (default), Listening, Start with Windows, separator, Exit."

## LESSONS PROPOSED
- `this PC's Vosk decode runs the two `phrase_twice.wav` results 0.06 s apart, so a "the sound must not block recognition" budget of < 0.5 s is safe while a 2 s player sleep is unmistakable.` (v2-04)
- `A CTkLabel's `cget("font")` returns the CTkFont itself (ctk_label.py:291-292), so `font.measure` gives Tk's real pixel width and scales with the widget; the design's `.kv` value column is ~240 design px (480 − paddings − 110 key − 64 Open), and `%APPDATA%\VoiceCommands\settings.json` measures 236 px at FONT_SUB.` (v2-04)

REGRESSION: test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once
REGRESSION-CMD: py -3 -m pytest -q tests/test_sound.py -k V2_04_SOUND_REG
DONE eb4e7b6
