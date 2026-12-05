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
