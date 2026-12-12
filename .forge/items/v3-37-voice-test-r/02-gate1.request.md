# Gate 1 request — item v3-37-voice-test-r (2026-12-12T20:07:44.468Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v3-37-voice-test-r (re-run of v3-37-voice-test) — v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test by hand if the record code is the true pre-fix
TIER: 2
ARCHITECT NOTE: v3-37 escalated on provider stalls, not on the code: 3 builder sessions on opencode-go went idle 900 s (user switched the roles to openrouter-nitro 2026-12-12). The record branch escalated/v3-37-voice-test holds 4 builder commits (64ed845 listener hold, 98530a3 controller session, a975ea3 Test voice panel + Run action countdown, 1d621ff tests); reuse them, finish what is missing (README point 5, remaining EXPECTED points, full suite green), judge them fresh. Stashed leftovers 03-05 are evidence only, never applied. No PRE-FIX (escalation class proves nothing about the code).
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (direction "Voice test"; mockup design/ui-v3-refine.html scene 5 "Test voice"); README fixes recorded in the ledger HANDOFF (v3-35b review)
SYMPTOM (Impeccable critique 2026-12-12, F8 P2): the card's "Test" (window.py, controller.test_command, v3-15) runs the
  ACTION at once while Voice Commands has focus, so a game-scoped hotkey goes nowhere, and success gives no feedback.
  Gamers' real failure is RECOGNITION (low confidence), which the app gives no way to test. README.md (v3-35b) still says
  "Press **Test**" (~line 46) and claims the update "verifies its SHA-256 hash" without the condition (~lines 25-26, ~108;
  updater.py:209 verifies only `if expected is not None`).
EXPECTED (match the mockup):
1. Each command card's actions: "Test voice" (mic icon, ACCENT_TEXT) and "Run action" (play icon), both drawn icons with
   labels in the v3-35 style, keyboard-focusable with the v3-34 focus ring.
2. Test voice, while Listening is ON: an inline panel under that card says 'Say "<phrase>" now' with a pulsing record dot
   and "Listening for 5 s. Nothing is pressed during a test." For 5 s the RUNNING listener (never a second listener, never
   a second mic stream) reports that command's phrase (or one of its aliases) with its confidence and does NOT perform
   its action, play the trigger sound, consume cooldown, or add a Recent row for it. Other commands behave exactly as
   always during the test. Results: a gauge 0-100 % with a marker at the command's threshold and a verdict:
   - >= threshold: 'Heard "<phrase>" at 95%. It would fire.' (OK_TEXT)
   - < threshold: 'Heard "<phrase>" at 84%, below 90%. It would NOT fire.' (BAD_TEXT) + a link "Lower the threshold"
     that opens that command's editor with More options open.
   - nothing heard in 5 s: 'Nothing heard. Check the microphone or speak closer.' (MUTED)
   The panel closes on a new test, tab change, Esc, or editor open. Only one test at a time.
3. Test voice while Listening is OFF (or the mic is in error/reconnecting): the button stays enabled and the panel says
   "Turn on Listening to test your voice." with the "Start listening" action (same path as the header switch). It never
   opens the mic by itself.
4. Run action: the old test_command path, unchanged in effect, after a visible 3 s countdown in the button text
   ("Pressing in 3…", 2…, 1…) so the user can switch to the game; then "Sent Alt+C" (or the action summary) for ~2 s; a
   failure shows the v3-35 card-local message. Esc or a tab change cancels a running countdown (nothing is sent).
5. README.md: replace "Press **Test** to run the action once." with the Test voice / Run action behaviour; change both
   SHA-256 claims to say the setup is verified against its SHA-256 hash when the release lists one. No other README change.
GUARDS: recognition logic FROZEN (grammar = phrases + [unk], exact-match rule, per-command confidence/cooldown
  semantics, vocabulary check, silence re-fire) — the test only intercepts the ACTION of one command for 5 s; never two
  listeners; Tk thread never waits; no change to icons.py's mark/tray drawing or the V -> bars animation (user I66);
  v3-31..v3-36 behaviour unchanged; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74); tests use the
  REAL Vosk model with WAV fixtures (L69), never the real mic or real keys.
SCOPE: listener.py (a per-command test hold that reports instead of acting), controller.py (test session state, 5 s
  timeout, snapshot fields), window.py, the v3-35 icon module (mic + play icons), README.md (point 5 only),
  tests/test_v37_voice_test.py (new). Existing tests only where they pin the old "Test" button. Do NOT touch icons.py,
  settings.py (format), actions.py, global_hotkey.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T18-41-03-813Z_01a26b8f-0145-7094-8970-1e5816c8347c.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-37-voice-test-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
