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
