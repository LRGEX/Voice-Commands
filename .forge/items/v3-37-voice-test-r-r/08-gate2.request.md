# Gate 2 request — item v3-37-voice-test-r-r (2026-12-12T22:42:01.404Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v3-37-voice-test-r-r (adversarial, fresh)

### Q1 — Does it fix the item? PASS

**Root cause, verified in code (not the message):** `listener._accept` had exactly two exits before this work — act (`_run_action` + cooldown + `triggered` history) or `_ignore` (low confidence, apps, cooldown) — so no path could surface a confidence without pressing; the card's old *Test* (`window.test_command_clicked` → `controller.test_command`) ran the action immediately. The fix:

- Hold reports and returns **before** action/sound/cooldown/history: listener.py:571-578; the hold's phrase set is primary+aliases (controller.py:1806-1808, 497-521).
- The 5 s clock is audio blocks (`VOICE_TEST_BLOCKS = 50`, listener.py:90) decremented **after** `_accept` (listener.py:512-524), never a wall clock.
- Session/token lifecycle, `phase=="listening"` guard on both result kinds (controller.py:1670-1688), error → `no-listening` + hold dropped (controller.py:1636-1648), pending test armed only when a run starts (controller.py:497, 501-521), cleared on stop/apply/run-end (controller.py:563-566, 1190, 1433-1439).
- UI: two focusable card actions with drawn icons (window.py:2524-2539), inline panel/gauge/marker/verdict/link (window.py:2586-2664, 3626-3720), countdown + Sent + Esc/tab/editor/close cancel (window.py:3436-3560, 4655-4668).
- README: point 5 rewritten and both SHA-256 claims conditioned (README.md:25-26, 46-49, 110-112) — no other README change.
- Recognition frozen: the only `_accept` change is a hold-conditional early report; grammar/`[unk]`/exact match/confidence/cooldown/refire untouched. `git diff --name-only dev...HEAD` is exactly the SCOPE list; `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, `tests/app_helpers.py` untouched.

**Tests I ran myself**
- `py -3 -m pytest -q tests/test_v37_voice_test.py` → **20 passed** (29.7 s)
- `… test_actions_ui.py test_v36_copy_icons.py test_v36_undo_duplicate.py test_listener.py test_silence_refire.py test_suite_hygiene.py test_packaging.py` → **35 passed**
- `… test_actions_core.py test_multi_command.py test_command_aliases.py test_controller.py` → **67 passed**
- `… test_window.py test_ui_shell.py test_v36_layout.py test_v36_contrast.py test_commands_cards.py test_activity.py test_v34_polish.py test_v33_polish.py test_commands_v33_ui.py` → **90 passed** (182 s)
- `… test_v36_editor_keyboard.py test_v36_state_cues.py test_commands_editor.py test_settings_tab.py test_mic_auto_reconnect.py` → **69 passed** (166 s)
- `tests/test_logo_mark.py` alone → **22 passed**. Full suite not run here (RL8); the runner's TEST-CMD is authoritative.

**My own mutations (temp `git worktree` at HEAD, removed + pruned):**
1. Delete the listener report block → 4 listener regressions fail (REG/cooldown/below-threshold/alias).
2. Delete the controller `phase != "listening"` guard **and** the error-branch `end_voice_test()` → `test_a_late_result_never_rewrites_a_finished_test` and `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` both fail.
3. `VOICE_TEST_BLOCKS = 5000` → the 5 s-timeout test fails.
4. Spend the cooldown inside the hold (`last_fire[...] = time.time()` before the report) → `test_the_hold_spends_no_cooldown_the_next_utterance_fires` fails (so that claim is genuinely pinned, despite the 5.37 s fixture: the second utterance still lands <3 s after the first recognition).

### Test-quality note
`04-failbefore.result.md` proves only **absence of the feature** for the one new mic-error test (fails at the `require_...` guard at `ba9fe49`), not that it targets the error-branch defect; my mutations above supply that proof. No `## NEW-TESTS-CMD run` section, so the other 19 new tests have no saved before-mode — acceptable for a whole-feature record reuse: pre-fix they fail at the event/guard level, as mutations 1–4 show. Fakes (recording key sender, idle audio source, action-runner recorder) model the real contract without accepting anything silently; the listener regression is level A on real Vosk fixtures, UI tests are level B on `shared_root`.

### Q2 — Findings

**Minor**
1. `_reconnect_loop` → `_start_locked` (controller.py:1549, 497) also arms a pending `no-listening` test on an **automatic** mic reconnect, contradicting the docstring's "the USER's own click started this run" (controller.py:498-500). Benign (the test doesn't open the mic; reconnect would anyway) but the comment is wrong.
2. `_paint_voice_tests` keys the panel by `command.phrase` (window.py:3634-3643); two commands sharing a phrase would paint the session on both cards. No user path creates duplicates today.
3. A non-recoverable startup error (missing model / no enabled command) also lands in the `no-listening` panel (controller.py:1637-1639), offering "Start listening" that cannot help. Cosmetic.
4. `_adopt_action_test_sent` consumes `action_test_sent` even when no matching card is rendered (window.py:3557-3570) — the crafted "Sent …" line is then lost. Cosmetic.

No scope creep, no weakened/deleted tests or docs, no dependency/protection/law violation, no destructive/git or Windows-specific pitfall introduced.

## LESSONS PROPOSED
- A "reports instead of acts" hold must be armed by the *user's* action only: `_start_locked` runs for auto-reconnect and apply too, so a pending test silently arms itself on a reconnect (controller.py:497, 1549). Pin who armed it, not just that it armed.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Audit — v3-37-voice-test-r-r

### Q1 — Does it fix the item? PASS

**Root cause (verified at file:line, not from the message):** `listener._accept` had only two exits before the change — act (`_run_action`, cooldown, `triggered` history) or `_ignore` (low confidence). There was no path that reports a confidence without acting (listener.py:563-600). The card's old "Test" (`window.test_command_clicked` → `controller.test_command`) ran the action immediately.

The fix is present on every path:
- Hold REPORTS and returns before action/sound/cooldown/history: listener.py:566-576; phrase+alias set only, `_voice_test = None` on match.
- 5 s measured in audio blocks (`VOICE_TEST_BLOCKS = 50`), decremented **after** `_accept`: listener.py:453-457, 514-522.
- Session, token + `phase=="listening"` guard, late results dropped, error → `no-listening` + hold cleared, pending arm on user's own start: controller.py:1660-1680, 1634-1648, 499-520.
- Two card actions, gauge/marker/verdict/link, 3 s countdown, Esc/tab/editor cancel, mic-error panel: window.py:2524-2545, 3440-3570, 3572-3780, 4655-4670.
- README point 5 + both SHA claims: README.md:22-26, 43-49, 108-112.
- Recognition frozen: no change to grammar/`[unk]`/exact match/cooldown/refire (only an early report-return inside `_accept`). `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, `.forge/**`, `tests/app_helpers.py` untouched. Commit diff vs `dev` is exactly the SCOPE list.

**Test commands / results**
- `py -3 -m pytest -q tests/test_v37_voice_test.py` → **20 passed** (27 s)
- `py -3 -m pytest -q tests/test_actions_ui.py tests/test_v36_copy_icons.py tests/test_v36_undo_duplicate.py tests/test_listener.py tests/test_silence_refire.py tests/test_suite_hygiene.py tests/test_packaging.py` → **35 passed**
- `tests/test_v36_editor_keyboard.py test_v36_layout.py test_v36_state_cues.py test_v36_contrast.py test_logo_mark.py` → 53 passed, 1 failed (`test_logo_mark.py::test_a_minimised_window_has_no_timer`, `_tkinter`). **Not this item:** the same combination fails identically in a throwaway worktree at base `ba9fe49`; the file passes alone (22/22). Pre-existing cross-file interaction of that arbitrary subset.
- Full suite not re-run here (builder: 661 passed; runner's TEST-CMD is the authoritative run — RL8).

**Mutation checks (my own temp worktrees, removed; `git worktree prune` done):**
- Remove the whole error-branch block → the new mic-error test fails at the panel pump (real assertion).
- Remove only `listener.end_voice_test()` in that branch → fails at `controller._listener._voice_test is None` (test_v37:464). Both halves are pinned.
- Remove the listener report block → 4 listener regressions fail; the timeout test still passes (correct — it pins the timer, not the report). Not a tautology.

**Test-quality note:** the fail-before record (`04-failbefore.result.md`) runs only `-k microphone_error_turns`, and at `ba9fe49` it fails with the "not built yet" guard, i.e. it proves the feature is absent, not that the test targets the mic-error defect — I supplied that proof by mutation above. No `## NEW-TESTS-CMD run` section means the other 19 new tests have no saved pre-fix mode (expected for whole-feature record reuse, and acceptable: the listener/UI regressions are non-vacuous as shown). Fakes are legitimate (recording key sender, idle audio source, action-runner recorder); tests are level A for the listener, level B for the UI.

### Q2 — Findings

**Minor**
1. EXPECTED 3's mic-error case is only pinned in-flight: a *real* recoverable PortAudio error ends the run, and `_note_end` clears the session (controller.py:1437) right after `_handle`'s `no-listening` transition, so the "Turn on Listening" panel is transient and then closes. The new test cannot see this because its idle source never ends the run. User impact is small (re-clicking Test voice re-offers Listening); closing is not a violation of the item text, which names only new-test/tab/Esc/editor as closers. Evidence to settle strict intent: a test whose source lets the run end (or raises `PortAudioError`) after the error event would show the panel disappearing.
2. `_paint_voice_tests` keys the panel by `command.phrase`; two commands sharing a phrase would paint the panel on both cards. Edge case, no user path adds duplicate phrases today.
3. `_adopt_action_test_sent` consumes `action_test_sent` even when the matching card is not rendered (broader tab/`editor_state` combinations) — the crafted "Sent" line is then lost; cosmetic.

No scope creep, no weakened/deleted tests or docs, no dependency/protection/law violations, no Windows-specific pitfall introduced.

## LESSONS PROPOSED
- A mic-error voice-test pin that enqueues a synthetic `error` proves only the in-flight transition: a real `PortAudioError` also ends the run, and `_note_end` clears the session first (controller.py:1419-1438). Pin the post-run-end state too.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 36a996c

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 1108284 ms)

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
The runner writes .forge/items/v3-37-voice-test-r-r/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
