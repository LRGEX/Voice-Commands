# Gate 1 request — item v2-07-audible-sound (2026-12-05T23:14:58.283Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v2-07 Sound on trigger is inaudible — replace the 30 ms click with an audible ~150 ms cue; add a "Test" button
TIER: 1
KIND: code
USER-SPEC: user 2026-12-05 "I enabled sound on trigger and it didn't sound anything when triggering" + Architect measurement below; Test button approved by the user (ledger I20)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, measured by the Architect 2026-12-05 on the user's PC, default output "Speakers (HyperX Cloud III S Wireless)"):
- settings.json holds `"sound_on_trigger": true`; a fired command plays nothing the user can hear.
- From source, `sounds.SoundPlayer().play_click()` returns with NO error (175 ms) but the user hears nothing.
- In the same run: `PlaySound('SystemAsterisk', SND_ALIAS)` -> heard; a 400 ms 1 kHz tone, peak 0.5, via SND_MEMORY ->
  heard; `play_click()` played right after that tone (device awake) -> NOT heard.
So the device path works and the headset is not asleep: the cue itself (`sounds.click_wav`, ~30 ms, 1 kHz, exponential
decay DECAY=40, peak 0.5, 16 kHz mono) is too short / too fast-decaying to be heard (or is dropped by the audio engine
as shorter than its buffer period — the investigator: cite evidence either way, do not guess).

WANTED:
1. A new cue in `sounds.py`: ~150 ms (state the exact length and why), clearly audible at normal volume, pleasant
   (e.g. a short two-note blip, ~5 ms fade-in and fade-out so there is no pop), generated in memory with stdlib only
   (`wave`/`array`/`math`; numpy is excluded from the build, L49), still played with the blocking SND_MEMORY call on the
   `vcv-sound` thread (unchanged threading; the listener never waits).
2. Settings tab, "Sound on trigger" row: a small "Test" button that plays the cue once through the SAME player on the
   `vcv-sound` thread (never on Tk's thread); a play error shows in the row's existing sound notice. Works whether the
   switch is on or off.
3. Keep: the settings key, the switch, the fire-only rule, the logged-once error.

SCOPE: `sounds.py`, `controller.py` (a `test_sound()` entry if needed), `window.py` (Test button only), tests.

TESTS (injected recording player — never play real sound in tests; real CustomTkinter on the main thread, root
withdrawn; all lessons):
- REGRESSION: the generated cue is a valid WAV (parse with `wave`) and lasts >= 120 ms; must fail before the change.
- the cue has no click at the edges: first and last 1 ms below 5% of full scale; peak between 0.4 and 0.8 of full scale.
- Test button: one press -> the injected player is called exactly once, on a thread other than the main thread; a
  player that raises -> the message shows in the sound notice; the Tk thread is not blocked by a player that sleeps 1 s.
- a fired command still calls the player once when on, never when off / ignored (existing tests stay green).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it).
The Architect then plays the new cue once for the user to confirm by ear (a role never plays real sound).

OUT OF SCOPE: recognition, the level meter (v2-06), the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player (the user's desktop: L27); cite docs or
installed source lines for every NEW external API call; only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a window, or touch the user's real app, settings, Run value or install
(L42, L46); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-07-audible-sound/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
