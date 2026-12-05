Done.

**What changed**
- `sounds.py` — `CLICK_SECONDS`/`DECAY` replaced by `CUE_NOTES = ((660.0, 0.075), (990.0, 0.075))`, `CUE_PEAK = 0.5`, `FADE_SECONDS = 0.005` and a `_fade()` raised-cosine envelope (`0.5 - 0.5*cos(pi*i/fade)`, never a linear `i/fade`). `click_wav()`/`play_click()` names, the blocking SND_MEMORY call and the `vcv-sound` thread unchanged. Measured with `wave`: 2400 frames = **150.0 ms**, peak 0.500, edges 2.9 % / 4.2 % FS, rms −9.4 dBFS (the level of the 400 ms tone the user heard; the old cue was 30.0 ms, −13.2 dBFS). 150 ms = 5× the length reported silent, 2.7× under the reference tone.
- `controller.py` — new `test_sound()` (same player, own `vcv-sound` daemon thread, resets `sound_test_error`), `_play_click(report=False)` with one flag: `report` sets `self.sound_test_error = f"sound: {exc}"` then `_notify()`; the fire path keeps its once-logged `errors` line untouched.
- `window.py` — `self.sound_test_button` ("Test", mic-refresh styling) in the existing sound row's new column 2; `_on_sound_test()` only asserts the main thread, clears the notice and calls `controller.test_sound()`. `_render_sound` reads+clears `controller.sound_test_error` and shows it via the row's existing notice label (no new poll, no lock).
- `tests/test_sound.py` — the 20–60 ms pin replaced by the regression; new edges-first/peak test. `tests/test_settings_tab.py` — 3 Test-button tests (one call on `vcv-sound` with the switch **off**, a raising player → notice `sound: no sound device` then cleared, 1 s player → press returns < 0.25 s), `sound_test_button` added to `SETTINGS_API`.

**Test radius**
- `py -3 -m pytest -q tests/test_sound.py -k V2_07_SOUND_REG -rf` before the cue fix: 1 failed — `AssertionError: the cue is only 30.0 ms` (`assert 30.0 >= 120.0`), right reason.
- `py -3 -m pytest -q tests/test_sound.py -rf`: 8 passed.
- `py -3 -m pytest -q tests/test_settings_tab.py -rf`: 10 passed.
- `py -3 -m pytest -q tests/test_sound.py tests/test_controller.py tests/test_window.py tests/test_self_test.py tests/test_packaging.py -rf`: 44 passed, 1 skipped.
- `py -3 -m pytest -q -rf` (whole suite, after the fix): **287 passed, 2 skipped, 0 failed**.

**AFTER-BUILD**: `py -3 build_exe.py` → 177 MB, 35 s. `VoiceCommands.exe --self-test --report` exit 0:
```
OK imports -- 13 modules / OK settings / OK model / OK grammar -- 1 phrase(s) + [unk]
OK devices -- 39 / OK tk / OK tray / OK autostart
RESULT: ok
```
Tree clean (only the runner's own untracked `.forge/` files, untouched).

**DOCS FOR ARCHITECT** (CLAUDE.md is forbidden to me): in the `window.py` bullet, change "Sound on trigger = settings `sound_on_trigger`, a ~30 ms click played on a `vcv-sound` thread" → "Sound on trigger = settings `sound_on_trigger`, a 150 ms two-note cue (660/990 Hz, raised-cosine fades) played on a `vcv-sound` thread, plus a **Test** button beside the switch that plays it once through the same player (failure goes to the row's notice, never saved)".

## LESSONS PROPOSED
- A cue's audibility here is duration-bound, not level-bound: 30 ms at −13.2 dBFS RMS was reported silent while 400 ms at −9.0 dBFS was heard on the same endpoint (4.2 dB apart). Pin new cues at ≥120 ms.
- `winsound.PlaySound(SND_MEMORY)` returns cleanly for a cue the user cannot hear: silence is not an error path, so only `wave`-parsing the buffer (or an ear) can see a bad cue.
- The edge spec "first/last 1 ms < 5% FS" rejects a 5 ms LINEAR fade at peak 0.5 (measured 6.4% FS); a 5 ms raised-cosine fade passes (2.9%): fade shape, not fade length, decides it.

REGRESSION: test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms
REGRESSION-CMD: py -3 -m pytest -q tests/test_sound.py -k V2_07_SOUND_REG
DONE da91786
