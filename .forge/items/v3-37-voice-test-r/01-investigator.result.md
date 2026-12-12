SUMMARY OF WHAT I MEASURED (record branch = `git archive escalated/v3-37-voice-test` extracted to OS temp; repo untouched, HEAD 3b703de, no tracked/untracked change):

```
ITEM / TIER
v3-37-voice-test-r (re-run of v3-37-voice-test) / TIER 2 — KIND code

SYMPTOM
not reproduced as a product defect: every EXPECTED point is implemented in the record code and its own file is
green alone — `py -3 -m pytest -q tests/test_v37_voice_test.py` in the temp archive => "16 passed ... in 25.86s".
The re-run's actual failure is the item's own "full suite green" gate. MEASURED, full suite on the record code
(OS temp, `py -3 -m pytest -q`): "3 failed, 654 passed, 2 skipped, 1 warning in 1147.81s (0:19:07)", all three in
the item's OWN new file:
  test_V337_VTUI_REG_test_voice_reports_the_confidence_and_presses_nothing
  test_a_below_threshold_verdict_offers_lowering_the_threshold
    AssertionError: assert 'Nothing hear...speak closer.' == 'Heard “discord clip that” at 84%, below 90%. It would NOT fire.'
  test_start_listening_arms_the_pending_test_on_the_new_run   (AssertionError: False / pump timeout 10 s)

ROOT CAUSE
Two defects under the same name — the card's test is raced by the RUNNING listener's own 5 s audio clock.
(1) MEASURED — the UI fixture feeds the audio clock at 10x real time. tests/test_v37_voice_test.py:227-229 builds
    the real Listener with `audio_source=app_helpers.never_ending_audio()`; app_helpers.py:163-166 yields 0.5 s of
    audio every `time.sleep(0.05)`. listener.py:90 `VOICE_TEST_BLOCKS = 50` (= 5 s = 50 x 0.1 s blocks) is spent
    at listener.py:518-522 (`hold["blocks_left"] -= hold_blocks` -> `voice-test-timeout`), so the hold expires in
    ~0.5 s WALL clock. Under the loaded suite a Tk assertion lands after that. Probe (level B, same fixtures):
      [probe] right after click: listening
      [probe] 1.0 s later: timeout | head: Test finished        <- "Nothing heard" with no user speech at all
(2) MEASURED — controller.py:1654-1667 accepts a result guarded ONLY by the token:
    `if session is None or event.get("token") != session["token"]: return` / `session["phase"] = "timeout"`.
    A late timeout therefore overwrites a FINISHED test. Probe:
      [probe] after heard: heard | Heard “discord clip that” at 84%, below 90%. It would NOT fire.
      [probe] 1.0 s later: timeout | Nothing heard. Check the microphone or speak closer.
    (HYPOTHESIS: not reachable through production's real listener, which clears the hold inside `_accept` before
    the decrement runs, listener.py:571-578 — but the state machine is not total and the new tests ride on it.)
Everything else the record holds matches EXPECTED, MEASURED: point 1 (both new buttons Tab-reachable with the
v3-34 ring: `target ... takefocus=1 registered=True` for voice_test_button and test_button, mic/play drawn in
ui_icons.py); point 2 gauge/marker/verdict/"Lower the threshold" (already pinned); point 3 no-listening path
(`controller._listener is None`, 0 listener threads); point 4 countdown + "Sent Alt+C"; point 5 README
(git diff shows the Test step and BOTH SHA-256 claims qualified, matching updater.py:209 `if expected is not None`);
Esc closes the panel (`[probe] esc returned: break | session after esc: None | panel:`). No PRE-FIX needed beyond
dev: on dev the new file fails as PLAIN assertions (`begin_voice_test is not None`, `require_voice_test`), L18-safe.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- controller.py (`_handle`, ~1654): add `or session.get("phase") != "listening"` to the drop guard, so a late
  `voice-test`/`voice-test-timeout` never rewrites a finished test.
- tests/app_helpers.py `never_ending_audio(interval=0.05)`: take the chunk interval as a parameter (default keeps
  the current behaviour; make_controller at :222 passes the function, unaffected).
- tests/test_v37_voice_test.py:228: the UI fixture passes `interval=5.0`, so no level block reaches the hold
  inside a UI test (the hold's audio clock cannot expire under an assertion).
- Pin the two gaps: new `test_a_late_result_never_rewrites_a_finished_test` (heard, then a same-token timeout ->
  phase stays "heard", verdict text unchanged — FAILS on the record code, measured) and
  `test_esc_closes_the_voice_test_panel`; optionally pin focus (`takefocus=1` + `focus_rings._targets`).
- Drop the now-unused `TEST_BUTTON = "Test"` (window.py:248) or state why it stays.
REGRESSION: tests/test_v37_voice_test.py (level B for the UI, level A for the listener hold) —
  `py -3 -m pytest -q tests/test_v37_voice_test.py` from repo root. Verified after my patch in the temp copy:
  v37 + test_actions_ui + test_v36_copy_icons + test_v36_undo_duplicate => "29 passed in 83.39s", and the probes
  flip to `1.0 s later: listening` / `1.0 s later: heard`.
Must stay green: the FULL suite (`py -3 -m pytest -q`, 654+ tests) — window.py's radius is the whole suite (L71);
MAPPED_ROOT_MODULES needs no entry because the file aliases shared_root (test_suite_hygiene passed in the run).

ALTERNATIVES CONSIDERED
- Test-only fix (slow audio fixture, no controller guard): rejected — probe shows a session can still sit in
  `timeout` while the panel is meant to be "Say … now", i.e. one late event silently changes a shown verdict.
- Guard-only fix: MEASURED insufficient — with the guard and the fast source, a UI assertion 1.0 s after the click
  still reads `timeout`, so the file stays load-flaky.
- A 5 s wall-clock hold instead of 50 audio blocks: rejected — the guards forbid a wall clock (a WAV fixture
  decodes ~46x real time, so the timeout test could not exist).

RISK / BLAST RADIUS
Touches: controller `_handle` (one condition), one test helper signature with a default, the new test's fixture.
Behaviour that must NOT change: recognition/grammar/cooldown/silence re-fire (guards, frozen); `never_ending_audio()`
default 0.05 s for the ~40 other callers; the listener's block-counted timeout and its emit order (after `_accept`);
`end_voice_test`/`_arm_pending_voice_test_locked` transitions; the v3-35 card-local error and the v3-36 row order;
README point 5 only. A stale-event drop is only observable when an event arrives after the test finished.

QUESTION FOR ARCHITECT
Should the builder delete the now-unused `window.py:248 TEST_BUTTON = "Test"` (no code or test reads it any more),
or keep it as a compatibility constant?

## LESSONS PROPOSED
- [runner] A re-run of a stalled-but-committed item can be green in isolation and red only in the full suite: judge
  the record branch by running its own new test file AND the full suite on a `git archive` copy in OS temp (19 min
  here) — "the builder did not finish" hid a real 3-test race.
- A UI test that keeps a REAL listener running must control its AUDIO clock: `never_ending_audio`'s 0.05 s/chunk
  makes 5 s of audio pass in ~0.5 s wall clock, so any assertion later than that races the listener's own timeout.
- A result handler guarded only by a session token is not total: check the phase too, or a late timeout silently
  rewrites a shown verdict ("Heard … 84%" -> "Nothing heard").
```
