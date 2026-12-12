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
