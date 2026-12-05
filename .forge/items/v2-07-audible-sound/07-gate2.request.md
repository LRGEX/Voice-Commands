# Gate 2 request — item v2-07-audible-sound (2026-12-05T23:40:37.025Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

Claim: the inaudible cue was a 30 ms clip; the fix makes it 150 ms, generated in memory, played by the same blocking path.

- Root cause verified at file:line: pre-fix `sounds.py:29` `CLICK_SECONDS = 0.03` → 480 frames (recomputed: 30.0 ms, rms −13.2 dBFS — matches the docstring's measurement). Fix: `sounds.py:41` `CUE_NOTES = ((660.0, 0.075), (990.0, 0.075))` → 2400 frames = **150.0 ms**, measured rms **−9.4 dBFS** (the heard reference tone was −9.0 dBFS), peak 0.500, first/last 1 ms **2.86 % / 4.20 %** FS (both < 5 %), note join samples 0/0, max sample-to-sample delta 6329 sits at ordinary 990 Hz wave peaks (not at the fade boundary) → no pop.
- Every path sharing the faulty logic: `click_wav()` is the only generator and `SoundPlayer.play_click()` the only player (`grep -rn "click_wav\|PlaySound\|CLICK_\|DECAY"` — no sibling, no stale constant refs). Fire path `controller.py:675` and Test path `controller.py:731` both start `SOUND_THREAD` ("vcv-sound") running the blocking SND_MEMORY call (`sounds.py:85-88`); gating unchanged (`controller.py:669-675` reads `sound_on_trigger` only in the `triggered` branch); Test reads no setting.
- Threading (L22): `_notify()` from the sound thread only does `requests.put` (`window.py:406`), all Tk writes in `drain()` (`window.py:418`, documented Tk-free subscriber contract `controller.py:184-192`); `_on_sound_test` asserts main thread (`window.py:2787`).
- Kept: settings key/switch untouched (`settings.py` not in diff), fire-only rule, once-logged fire error (`controller.py:715-720`); Test failure goes to the row's notice (`window.py:2775-2778`, rendered `sound_notice_label`).
- Fail-before (`04-failbefore.result.md`): before exit 1, `AssertionError: the cue is only 30.0 ms / assert 30.0 >= 120.0`; after exit 0. Fails for THIS defect (length), not import/mock. Other new tests also fail pre-fix for their own reason: button tests at `require_settings` (no `sound_test_button`, L18 plain assertion), edge test at `head 49.5 %` (I recomputed the old cue: head 49.5 %, tail 15.5 %, peak 0.495 — so the peak-only bound is vacuous pre-fix, which the test correctly asserts edges first for).

## Test commands + results
- `py -3 -m pytest -q -rf tests/test_sound.py tests/test_settings_tab.py` → **18 passed** (19.75 s)
- `py -3 -m pytest -q -rf` (TEST-CMD, 289 collected) → **287 passed, 2 skipped**, 260 s, no `-rf` failures
- Frozen build: `dist\VoiceCommands\VoiceCommands.exe --self-test --report <temp>` → exit 0, `RESULT: ok`; the built `PYZ-00.pyz` `sounds` module really holds `((660.0, 0.075), (990.0, 0.075))`, `CUE_PEAK 0.5`, `FADE_SECONDS 0.005` (not a stale build).

## Test-quality note
Good: real controller/listener, injected player only (L27), failure pin is a plain assertion, edge bound is the one that bites. Two nits (minor): the button tests call `window._on_sound_test()` directly, so the widget→handler wiring (`window.py:906`) is not pinned — a wrong `command=` would still pass; and the thread check asserts thread *names* with a redundant `main_thread().name not in` next to the exact-name equality.

## Q2 findings
- **minor** — stale user/reader-facing wording: `window.py:200` `SOUND_SUBTITLE = "A short click when a command fires"` still says "click" for a two-note blip; `controller.py:395` docstring "Play the trigger click"; `tests/test_sound.py:1` header still "plays one click".
- **minor** — `tests/test_settings_tab.py` lost a blank line before `def require_settings` (one blank line at module level now).
- **minor** — `sound_test_error` is a plain attribute the window clears; a Test press landing before the previous failure was rendered discards that message (`test_sound()` sets it to `None`). Gate-1 approved ("single assignment, no lock"); worst case is one lost line.
- Observation, not a finding: the window now *writes* `controller.sound_test_error`, departing from CLAUDE.md's "the window only reads snapshots" invariant — approved design at Gate 1; one CLAUDE.md line would keep the docs true.
- No scope creep: 5 files, all inside SCOPE; stdlib only (`math`/`array`/`io`/`wave`); `CLAUDE.md`, `.forge/`, `vosk-model-…/`, installer untouched; no test deleted; no behaviour change outside the cue/Test path.
- Residual, unprovable by unit test: nothing shows 150 ms clears the sound engine's drop threshold; the evidence is indirect (5× the silent cue, rms now equal to the heard reference). Settled only by the Architect's by-ear play, which the item already schedules.

## LESSONS PROPOSED
- Audibility can't be unit-tested: gate a cue on measurables (length ≥ 5× the known-silent clip, RMS vs a known-HEARD reference tone) and pin the envelope (first/last 1 ms < 5 % FS) separately; the peak alone passes on the old 30 ms defect (peak 0.495) and proves nothing.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE da91786

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 279231 ms; retried once after exit 1)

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
The runner writes .forge/items/v2-07-audible-sound/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
