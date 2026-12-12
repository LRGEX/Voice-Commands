# Gate 1 request — item v3-37-voice-test-r-r (2026-12-12T21:43:00.720Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-37-voice-test-r-r (re-run 3 of v3-37-voice-test) · TIER 2 · risk: high

SYMPTOM
The escalation class is "builder did not finish after 3 continues" (stall), not a reported defect. MEASURED the stall mechanism: `py -3 -m pytest -q` on a `git archive` copy of `escalated/v3-37-voice-test-r` (5ee2d3b + config 3f294f3) in `/tmp/rec_v337` (model copied in) → **660 passed, 2 skipped, 0 failed in 1186.18 s** (`/tmp/rec_v337_full.log`). 1186 s > the then-live 900 s idle watchdog; the runner's own A4 note (ledger, 2026-12-13) says the same. The 2 skips are the `VCV_BUILD_TEST`-gated build tests (`tests/test_installer.py:311`, `tests/test_self_test.py:126`), not this item.
The item's own tests on that record code: `py -3 -m pytest -q tests/test_v37_voice_test.py` → **19 passed, 1 warning in 27.68 s**.

ROOT CAUSE
1. **The escalation is the watchdog, not the code** — MEASURED: the silent full suite takes 1186 s on this machine (above the old 900 s idle limit, below the new 1800 s, A4 3f294f3). Nothing in the record code needs a "pre-fix": the record tree is green.
2. **Record code implements EXPECTED 1-5** (MEASURED by reading `escalated/v3-37-voice-test-r`):
   - `VOICE_TEST_BUTTON`/`RUN_ACTION_BUTTON`, mic/play drawn in `ui_icons.NAMES`/`SHAPES` (`ui_icons.py:38,82-88`), Test voice ACCENT_TEXT, both Tab-reachable with the ring (`focus_rings.register_tree(self.editor_list)`, pinned by `test_both_card_actions_are_tab_reachable_with_the_focus_ring`).
   - One running listener only: `listener.begin_voice_test` (`listener.py:364`) sets a 50-block (5 s audio clock) hold; `_accept` REPORTS `{"type":"voice-test", token, phrase, spoken, confidence}` and returns before action/sound/cooldown/history, clearing the hold (`listener.py` `_accept` hold branch); timeout `{"type":"voice-test-timeout"}` (`VOICE_TEST_BLOCKS = 50`, `listener.py:90`). Controller owns the session + token/phase guard (`controller.py:1754-1812`, `1654-1672`).
   - Panel copy, gauge 0-100 %, clamped marker at the threshold, verdicts, "Lower the threshold" → editor with More options, timeout/off/disabled panels (`window.py:254-269`, `3572-3720`); ONE pulse job re-armed outside the pass (`window.py` `_pulse_tick`).
   - Run action: 3 s countdown in the button text, then the old `controller.test_command`, `Sent ...` for 2 s, Esc/tab/editor/rebuild cancel (`window.py:3459-3520`, `_on_window_escape` at `:4657`).
   - README point 5 rewritten and BOTH SHA-256 claims qualified (`README.md:25-26,46-50,110-113`) against `updater.py:209` (`if expected is not None`).
3. **One uncovered acceptance edge (not a defect):** Gate 1 note 3 requires a mic error during a test to move the panel to "Turn on Listening"; the code does it (`controller.py:1639`) and `_dispatch` notifies, but NO test pins it — `grep "error|no-listening"` in `tests/test_v37_voice_test.py` finds only the Listening-OFF case (line 400). HYPOTHESIS: the panel repaints correctly (the transition is inside `_handle`, and `_dispatch` notifies for any non-`level` event); not measured on a widget.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- Cherry-pick 5ee2d3b (and the 3f294f3 config commit already on dev) — do not rewrite: the record code is complete and green.
- Add ONE test in `tests/test_v37_voice_test.py`: `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` — start a test, put `{"type":"error","recoverable":True,"message":...}`, pump, assert `snapshot()["voice_test"]["phase"] == "no-listening"`, `vt_head == VOICE_TEST_TURN_ON`, `vt_link == "Start listening"`, gauge hidden, no `listener._voice_test` hold. (Level B, fakes as in the file.)
- Keep 5ee2d3b's V337 regressions: `test_V337_VOICE_TEST_REG_reports_confidence_without_acting` (level A, real Vosk + WAV) and `test_V337_VTUI_REG_test_voice_reports_the_confidence_and_presses_nothing` (level B). Run: `py -3 -m pytest -q tests/test_v37_voice_test.py` (no E2E: the listener path is level A on the real model, the UI the real Tk root).
- Full suite ONCE after the change: `py -3 -m pytest -q` (L71: window.py radius = 41/49 test files). Must stay green: `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, `tests/test_v36_undo_duplicate.py`, `tests/test_suite_hygiene.py` (no new mapped root — the file aliases `shared_root`), `tests/test_logo_mark.py`, plus every listener/refire/cooldown suite (frozen recognition).
- No new dependencies; do not touch `tests/app_helpers.py`, `icons.py`, `ui_theme.py`, `.forge/**`.

ALTERNATIVES CONSIDERED
- Treat it as a code defect and rebuild the feature from scratch — rejected: the record tree passes the full suite and all 19 item tests; rewriting would re-touch the frozen `_accept` path for no measured gain.
- Split README point 5 into a separate docs item — rejected: EXPECTED 5 is part of the same behaviour and the 14-line README diff is already verified against `updater.py:209`.

RISK / BLAST RADIUS
- `window.py` is the high-radius file (every test that builds the window); the actions_row column renumbering, `test_error` row 6→7 and the new `editor_rows` keys are the fragile parts — the full suite is the proof.
- `listener._accept` is on the hot path: with `_voice_test is None` it must behave byte-identically (frozen recognition); the level-A test's "other command fires, `ignored == []`" pins half of it, the existing listener/refire suites the rest.
- Must NOT change: grammar/exact-match/cooldown/vocabulary, icons.py's mark/tray and V→bars animation, `settings` format, `global_hotkey`, one-listener rule, or any v3-31..v3-36 behaviour.
- Verified I wrote nothing in the repo: `git status --porcelain` before/after is identical (only the runner's own `.forge/` untracked files), HEAD `ba9fe49` unchanged; all scratch work in `/tmp/rec_v337`.

QUESTION FOR ARCHITECT
Is the one uncovered acceptance edge (mic error during a test, Gate 1 note 3 — code present, no test) enough to require that single new test before acceptance, or may the builder accept 5ee2d3b as-is with the full-suite proof?

## LESSONS PROPOSED
- `escalated/<item>` code can be validated read-only by `git archive` into an OS-temp dir plus a copy of the UNTRACKED `vosk-model-small-en-us-0.15` (68 MB, not in git): the record full suite then runs unchanged (660 passed). Saves a whole builder round.
- The full suite on this machine is now 1186 s serial (~20 min), so any role that runs it must budget past the old 900 s assumption; per-file `py -3 -m pytest -q tests/test_v37_voice_test.py` is 28 s.

## Item

ITEM: v3-37-voice-test-r-r (re-run of v3-37-voice-test-r) — v3-37-voice-test-r (re-run of v3-37-voice-test) — v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test-r by hand if the record code is the true pre-fix
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test by hand if the record code is the true pre-fix
TIER: 2
ARCHITECT NOTE: v3-37 and v3-37-r escalated on watchdog stalls, not on the code: the builder's silent full-suite run (TEST-CMD, ~15-19 min) outlived the 900 s idle watchdog. Fixed: watchdog.idleSec 1800 (A4). Record code: escalated/v3-37-voice-test-r (5ee2d3b = the whole feature + README point 5; earlier escalated/v3-37-voice-test 4 commits). Reuse 5ee2d3b, run the full suite ONCE, fix what fails, finish any missing EXPECTED point; judge it fresh. No PRE-FIX.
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

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test-r, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T21-02-09-592Z_01a26c10-2eb8-7051-90ba-a0a3acf426c4.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test-r/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-37-voice-test-r-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
