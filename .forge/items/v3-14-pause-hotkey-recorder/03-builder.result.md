## What changed
- `sounds.py` — extracted the v2-07 synthesis into `tone_wav(notes)`; kept `click_wav()` byte-identical (4844 B / 2400 frames / sha256 `361fa8f2…ca0`); added `RESUME_NOTES` (rising), `PAUSE_NOTES` (falling), `resume_wav()`, `pause_wav()`, and lazy `SoundPlayer.play_resume()` / `play_pause()` using the same blocking `SND_MEMORY | SND_NODEFAULT` pattern.
- `controller.py` — added `_on_global_hotkey()` and handed it to the hotkey factory instead of `self.toggle`. It reads `was` under `_run_lock`, bails if `_closed`, toggles, and only when `sound_on_trigger` is true and the state changed spawns a `vcv-sound` daemon thread for `play_resume()`/`play_pause()` with errors swallowed. `toggle()` itself stays silent (header switch and tray untouched). No cue on startup or `exit()`.
- `window.py` — Settings → General Pause row now defaults to `pause_recorder_field` (`SURFACE_2`/`BORDER`/`RADIUS_S`, saved keycaps or "Click to record", "Press keys…" armed) with `pause_type_instead_button` using the shared `TYPE_INSTEAD`/`RECORD_INSTEAD` wording; type mode still uses the existing entry + Save. Recording reuses `widgets.hotkey_from_event`, validates via `settings.validate_pause_hotkey` (invalid → `ui_theme.BAD` message, no save), saves through `_save_pause_hotkey`. Escape/Tab/FocusOut/tab switch/`hide()`/`close()`/Clear/mode toggle/mutual Commands disarm all cancel.
- Tests: `tests/test_pause_hotkey_cue.py` (new), `tests/test_pause_hotkey_recorder.py` (new), `tests/test_sound.py` (sha256 pin).

## Test radius
- `py -3 -m pytest -q -rf` → **437 passed, 2 skipped** (full suite).
- `py -3 -m pytest -q -rf tests/test_sound.py tests/test_pause_hotkey_ui.py tests/test_pause_hotkey.py tests/test_settings_tab.py tests/test_commands_recorder.py tests/test_controller.py tests/test_packaging.py` → **83 passed**.
- New files alone: **19 passed** (`tests/test_pause_hotkey_cue.py tests/test_pause_hotkey_recorder.py tests/test_sound.py`).
- No failing tests. `click_wav` sha256 is pinned unchanged; pre-existing `ITEM12_REG` / `ITEM13_REG` / recorder tests stay green.
- Tree: only runner-owned `.forge/` entries remain (not touched); commit `a4c6fe6`.

## LESSONS PROPOSED
- The pause/resume cue belongs on the hotkey callback, never inside `controller.toggle()`: the window header switch (`window.py:3410`) and the tray Pause item (`tray.py:154`) share `toggle()`, so cueing there silently adds audio to GUI clicks the spec keeps silent.
- A Settings-row recorder must cache what it last drew: `_render_pause_hotkey` runs on every drain, so an unconditional `_clear` + keycaps rebuild churns Tk widgets ~10×/s; key the refresh on `(hotkey, mode, armed)`.
- A mapped off-screen root reused by several window tests can accumulate a dead `<KeyPress>` binding if a test ends with a recorder armed; tear both recorders down in the fixture before `discard_window` (measured: the next test's `root.bind("<KeyPress>")` assertion saw the stale script).

REGRESSION: test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue
REGRESSION-CMD: py -3 -m pytest -q tests/test_pause_hotkey_cue.py -k V3_14_PAUSE_CUE_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_pause_hotkey_cue.py tests/test_pause_hotkey_recorder.py tests/test_sound.py
DONE a4c6fe6
