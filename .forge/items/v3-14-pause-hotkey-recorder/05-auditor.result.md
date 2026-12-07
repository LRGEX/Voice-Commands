Q1 — does it fix the item completely? **PASS**

Cue path (root cause: the hotkey callback was plain `toggle()`, so no state cue existed):
- `controller.py:411-429` `_on_global_hotkey()` reads `was`/`_closed` under `_run_lock`, calls `toggle()`, and only when `sound_on_trigger and not _closed and now != was` starts a `threading.Thread(..., name=SOUND_THREAD, daemon=True)` targeting `_play_resume` (now True) / `_play_pause` (now False). `SOUND_THREAD = "vcv-sound"` (`controller.py:45`).
- The registration site is the only one: `controller.py:480` passes `self._on_global_hotkey` to the factory; `toggle()` (`controller.py:401`) remains the silent path used by the header switch (`window.py:3608`) and tray (`tray.py:154`), so no cue outside the hotkey.
- `_play_resume`/`_play_pause` (`controller.py:907-919`) use the existing injectable `self._sound` and swallow every exception. Startup registers without firing; `exit()` sets `_closed` before stopping the hotkey and the post-`toggle()` `_closed` check suppresses an exit cue.
- `sounds.py:44-45,59-96` factor `tone_wav(notes)` out of the old `click_wav()`; `RESUME_NOTES=(520,780)`, `PAUSE_NOTES=(780,520)`, each 75 ms → 150 ms total, same raised-cosine envelope. `SoundPlayer._play` (`sounds.py:108-121`) caches per name and keeps the blocking `SND_MEMORY|SND_NODEFAULT` call; `play_click()` uses the same builder, and `tests/test_sound.py:286` pins the exact sha256 of `click_wav()`, so byte identity is proven, not assumed.

UI path:
- `window.py:1186-1233` builds `pause_recorder_field` (SURFACE_2/BORDER/RADIUS_S) with the placeholder/keycaps body, keeps `pause_hotkey_entry`, Save, Clear and `pause_hotkey_message_label`, and adds `pause_type_instead_button`; `_paint_pause_hotkey_mode` (`window.py:2482`) swaps modes via `grid_remove()`/`grid()` without row renumbering.
- `start_pause_recording` (`window.py:2356`) disarms the Commands recorder first; `start_recording` (`window.py:2198`) disarms the pause recorder first — mutual exclusion is two-way.
- `_on_pause_recorder_key` (`window.py:2405`) reuses `widgets.hotkey_from_event`, keeps waiting on modifier-only presses, cancels on Escape/Tab/ISO_Left_Tab, refuses a `None`/invalid combo through `_refuse_pause_recording` (`settings.validate_pause_hotkey` message in `ui_theme.BAD`, nothing saved), and on success calls the existing `_save_pause_hotkey` path (validate → `_start_apply(..., closes_form=False)`, no listener restart).
- Clean disarm on `<FocusOut>` (`window.py:2399`), tab switch (`window.py:1379`), `hide()` (`window.py:714`), and `destroy()` (`window.py:728`).

Test commands / results (run by me):
- `py -3 -m pytest -q -rf tests/test_pause_hotkey_cue.py tests/test_pause_hotkey_recorder.py tests/test_sound.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py` → **43 passed**.
- `py -3 -m pytest -q -rf` (full TEST-CMD) → **437 passed, 2 skipped** in 377 s.

Fail-before (`04-failbefore.result.md`): before-run fails the REG at `player.calls == ["pause"]` (empty), i.e. for this defect, not a load error, and the after-run passes. NEW-TESTS-CMD copied every test-holding file (`test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_sound.py`); the recorder/WAV tests fail pre-fix on missing v3-14 API/widgets, the sha256 refactor pin passes both sides by design (documented as a guard, not a REG) — acceptable.

Test-quality note: the fakes do not accept anything — `hotkey_factory` first calls the real `global_hotkey.parse_pause_hotkey`, and the WAV tests read the real bytes through `wave`/`array` and measure rising/falling pitch by zero crossings. The REG drives the actual callback handed to the factory and asserts the `vcv-sound` thread name, plus a negative `sound_on_trigger=False` case.

Q2 — introductions: no findings. Diff is confined to `sounds.py`, `controller.py`, `window.py`, `tests/` (36/48/199/577 lines); no new dependencies, no changes to `global_hotkey.py`/`settings.py`/`listener.py`/`tray.py`, no deleted/weakened tests, no real audio/RegisterHotKey/visible-window use in tests (off-screen 1x1 root is the documented existing pattern). Minor observations only: `pause_recorder_field` is fixed at 110 px, so a long combo (e.g. `ctrl+alt+shift+p`) could clip its keycaps; and its display follows `pause_hotkey_var` rather than the saved value, so an unsaved typed value shows as keycaps in record mode. Neither affects behaviour or the item's acceptance.

## LESSONS PROPOSED
- Gate 1 wording for the pause recorder should be pinned to the shared `TYPE_INSTEAD`/`RECORD_INSTEAD` constants in the test (`cget("text") == window.RECORD_INSTEAD`), not the literal string, so a future wording change cannot silently split the two recorders.

VERDICT: ACCEPT
