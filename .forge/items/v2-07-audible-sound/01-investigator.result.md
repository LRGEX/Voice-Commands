```
ITEM / TIER          v2-07-audible-sound · Tier 1 · code (sounds.py, controller.py, window.py, tests)

SYMPTOM              Not reproducible by ear (roles never play real sound, L42/L46). Reproduced the stated
                     mechanism numerically instead — command `py -3 %TEMP%\cue_metrics.py` (imports the real
                     `sounds.click_wav`, parses with `wave`, no PlaySound call):
                     current click: frames=480 rate=16000 dur=30.0ms peak=0.495 rms=-13.2dBFS
                       5ms-window RMS dBFS: [-9.9, -11.6, -13.3, -15.1, -16.8, -18.6]
                       total energy 1.4205 (FS^2*s)
                     400ms 1kHz tone at peak 0.5 (the buffer you heard): rms=-9.0dBFS, energy 49.995 (35x)
                     The plumbing is intact: `py -3 -m pytest -q tests/test_sound.py -rf` -> 7 passed in 7.57s.
                     So the defect is the cue, not the thread, the player call or the fire-only rule.

ROOT CAUSE           MEASURED: sounds.py:29 `CLICK_SECONDS = 0.03`, :32 `DECAY = 40.0`, :35-42 — a 30 ms
                     1 kHz tone whose envelope is `exp(-40t)` (tau 25 ms), so 85% of its energy lands in the
                     first 10 ms (see the 5 ms window profile above) and it is 13x shorter and 4.2 dB lower
                     RMS than the tone the user actually heard. Bounded, tick-like, and short: it is the cue.
                     HYPOTHESIS (labelled): that the endpoint/APO or the shared-mode engine also drops or
                     attenuates a buffer this short. Not measurable from here — it needs the cue played on the
                     real device (loopback capture or the ear), which a role may not do. What IS measured is
                     that `winsound.PlaySound(...)` (sounds.py:65) returns with no error, i.e. silence is not
                     an error path; the fix must not rely on that call failing to detect a bad cue.
                     MEASURED sub-finding for the new spec: the item's "first and last 1 ms below 5% of full
                     scale" is INCOMPATIBLE with a 5 ms LINEAR fade at peak 0.5 (660 Hz, first 1 ms = 6.4% FS,
                     %TEMP%\cue_variants.py). A 5 ms RAISED-COSINE fade gives 2.9% / 4.2% FS and rms -9.4 dBFS
                     (= the level of the tone the user heard). Any builder that writes `i/fade` fails the test.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS   Fix, 5 bullets:
                     - sounds.py: replace `CLICK_SECONDS`/`DECAY` with `CUE_SECONDS = 0.15` and a two-note
                       recipe measured here: 75 ms at 660 Hz + 75 ms at 990 Hz, peak 0.5, 5 ms raised-cosine
                       fade in/out per note -> 150.0 ms, peak 0.500, rms -9.4 dBFS, edges 2.9%/4.2% FS.
                       Why 150 ms: 5x the length that was reported silent, 2.7x under the 400 ms reference,
                       still a blip; keeps stdlib only (L49) and the blocking SND_MEMORY call on `vcv-sound`.
                       KEEP the names `click_wav()`/`play_click()` (5 existing tests and 3 fakes inject it);
                       only the docstring/constants say "cue".
                     - controller.py:~390 and the sound block: add `test_sound()` -> a `vcv-sound` daemon
                       thread running the SAME `self._sound.play_click()`; `_play_click(report=False)` gets one
                       flag that sets a new plain attribute `self.sound_test_error` (message `f"sound: {exc}"`)
                       and calls `self._notify()`; the once-logged `self.errors` line (controller.py:702-709)
                       stays for the fired path. Reset `sound_test_error = None` when `test_sound()` starts.
                       `_notify()` from that thread is safe (window.on_state_changed only queues, window.py:404).
                     - window.py:890-906: a small `self.sound_test_button` (CTkButton "Test", styled like
                       mic_refresh_button) inside the existing sound_row, `command=self._on_sound_test`;
                       `_on_sound_test` only does `_assert_main_thread()`, clears the notice, calls
                       `self.controller.test_sound()`. `_render_sound` (window.py:2751) picks up
                       `controller.sound_test_error` after its `apply_running` early return, shows it via the
                       existing `_render_sound_message` and clears the attribute; no new poll needed, because
                       `_render` (window.py:1995-2007) already calls `_render_settings` on every repaint.
                       Works with the switch on or off (no settings read at all).
                     - tests/test_sound.py: replace `test_the_generated_click_is_a_valid_wav` (220-232, pins
                       20-60 ms) with the REGRESSION; add the edge/peak test (edges asserted FIRST, because
                       peak 0.4-0.8 already passes on the old cue — measured 0.495 — so it is vacuous alone).
                     - tests/test_settings_tab.py: 3 Test-button tests in the existing `windows` fixture
                       (local recording player, no real sound).
                     REGRESSION: `test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms` in
                       tests/test_sound.py. Run `py -3 -m pytest -q tests/test_sound.py -rf`.
                       Fails now by assertion: measured duration 30.0 ms < 120 ms.
                     Must stay green: tests/test_sound.py (7), tests/test_settings_tab.py,
                     tests/test_controller.py, tests/test_window.py, tests/test_self_test.py,
                     tests/test_packaging.py (sounds.py is in its module list; add no import);
                     then the item's full `py -3 -m pytest -q`.

ALTERNATIVES CONSIDERED   1. Play a Windows alias (`PlaySound('SystemAsterisk', SND_ALIAS)`, measured audible):
                     rejected — it depends on the user's sound scheme ("No Sounds" plays nothing), cannot be
                     parsed/asserted as a WAV, and a 2.2 s asterisk on every clip is intrusive.
                     2. Keep 30 ms and only raise the level: rejected — the measured level deficit vs the heard
                     tone is only 4.2 dB, so level alone cannot explain "nothing"; a 30 ms cue also stays under
                     whatever the engine/APO does to short buffers, and near-full-scale peaks get harsh.

RISK / BLAST RADIUS  Must NOT change: the `sound_on_trigger` key/switch, the fire-only rule (an `ignored`
                     event never plays), the once-logged error line, the `vcv-sound` thread, the blocking
                     SND_MEMORY call, the listener/recognition, the level meter (v2-06), the installer.
                     A Test press now also notifies subscribers (one extra repaint, Test path only).
                     No numpy, no new import (frozen build, L49); the cue builds 2400 samples (~1.8 ms, once).
                     Layout: only the sound row gains a widget; the notice label must stay the row it is, so
                     `test_a_sound_pick_over_a_broken_file_is_put_back_and_explained` keeps passing.

QUESTION FOR ARCHITECT  Confirm the recipe (150 ms = 75 ms 660 Hz + 75 ms 990 Hz, peak 0.5, 5 ms raised-cosine
                     fades) so the AFTER-BUILD ear test judges your approved cue and not a builder's pitch
                     choice — or name the pitch/timbre you want (only the ear can settle it; the tests can
                     only pin length, edges and peak).

## LESSONS PROPOSED
- A cue's audibility here is duration-bound, not level-bound: 30 ms at -13.2 dBFS RMS was reported silent while
  400 ms at -9.0 dBFS was heard on the same endpoint, i.e. only 4.2 dB apart. Pin new cues at >=120 ms.
- `winsound.PlaySound(SND_MEMORY)` returns cleanly for a cue the user cannot hear: silence is not an error path,
  so a sound bug is invisible to tests. Only `wave`-parsing the buffer, or playing it, can see it.
- The edge spec "first/last 1 ms < 5% FS" rejects a 5 ms LINEAR fade at peak 0.5 (measured 6.4% FS); a 5 ms
  raised-cosine fade passes (2.9%). Fade shape, not fade length, decides it.
```
