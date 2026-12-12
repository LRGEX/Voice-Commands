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
