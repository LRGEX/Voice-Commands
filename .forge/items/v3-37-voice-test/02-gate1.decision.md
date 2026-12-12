APPROVE — plan and full-suite test radius are sound; apply the binding notes below.

Notes for builder and auditor:

1. **Disabled command (`not command.enabled`) — answer to Question for Architect:**
   Keep the `"Test voice"` button enabled (same pattern as Listening OFF in requirement 3, no extra clutter on disabled cards). In `controller.begin_voice_test(command)`, check `not command.enabled` first: do NOT arm a listener hold; store `phase="disabled"` for that command's phrase and show the inline panel with `"Turn this command on to test it."` (`MUTED`, no pulsing dot, no gauge, no `"Start listening"` link). Never let a disabled command fall through to the misleading `"Nothing heard. Check the microphone or speak closer."` message.

2. **`listener.py` voice-test hold — clear on match, expire AFTER `_accept`, and add a session `token`:**
   - **Clear immediately on match:** When `_accept` matches the active hold, emit `{"type": "voice-test", "token": hold["token"], "phrase": spoken, "confidence": conf}` and clear `self._voice_test = None` (only if `self._voice_test is hold`) before returning. Do NOT keep the hold alive with `heard=True` until `blocks_left == 0`: once heard, the test is finished (`Test finished`) and normal recognition must resume immediately instead of swallowing subsequent speech.
   - **Proving unspent cooldown in the REGRESSION test:** Because the hold clears on the first match without touching `last_fire`, running `phrase_twice.wav` under a voice test intercepts the first `"discord clip that"` (emits `voice-test`, no fire, no `triggered`/`ignored`) and lets the SECOND `"discord clip that"` (~1.5 s later, inside the 3 s cooldown) **fire** `alt+c` — which directly proves the voice test consumed no cooldown. Also pin the single-utterance `phrase.wav` + `other.wav` case (0 fires for the tested command, `ctrl+f1` fires for the other command, `history == []`, `last_trigger is None`), an alias match, a `min_confidence=1.01` below-threshold report, and a 50-block timeout (`voice-test-timeout`).
   - **Expire `blocks_left` AFTER the `chunk_tail` / `_accept` loop:** Count the `LEVEL_BYTES` blocks processed in the iteration, run `chunk_tail` → `_accept`, and only THEN decrement `hold["blocks_left"]` and (if `<= 0` and `self._voice_test is hold`) clear `self._voice_test = None` and emit `{"type": "voice-test-timeout", "token": hold["token"]}`. That prevents a phrase spoken in the final 0.5 s chunk of the 5 s window from timing out before `_accept` sees it and firing accidentally.
   - **Monotonic session `token`:** Pass a monotonic integer `token` from `controller` into `listener.begin_voice_test(phrases, token=token)` and echo it on both `voice-test` and `voice-test-timeout`. `controller._handle` ignores any event whose `token` does not match the active session, preventing a queued timeout/result from a prior or cancelled test from corrupting a new one.

3. **`controller.py` lifecycle transitions (resolving the `_start_locked` wording):**
   - `_stop_locked`, `_note_end`, and `apply_settings`: clear any active voice-test session (and call `end_voice_test()` on a live listener).
   - `_handle` for `"error"`: if an active voice-test session is in `phase == "listening"`, transition it to `phase == "no-listening"` (or clear it) so the panel never hangs on `"Say … now"` after a microphone error.
   - `_start_locked`: under `_run_lock` BEFORE `thread.start()`, if there is a pending `phase == "no-listening"` voice-test session AND that command is still present and `enabled` in `config.commands`, assign a fresh `token`, transition it to `phase == "listening"`, and arm `listener.begin_voice_test(phrases, token=token)` on the new listener; otherwise clear the voice-test session.

4. **`window.py` details (`Run action` countdown, labels, gauge, pulse, Esc):**
   - Use `"+".join(widgets.hotkey_label(command.hotkey))` for hotkey `"Sent ..."` labels (`widgets.hotkey_label` returns a `list[str]`, not a `str`), and `actions.action_summary(command)` for non-hotkey actions.
   - Expose `RUN_ACTION_STEP_MS = 1000` (default 1 s) as an instance attribute/constant so `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, and `tests/test_v37_voice_test.py` can run without 3-second real sleeps or flakes.
   - Enforce at most one active countdown at a time; cancel without firing on Esc, tab change, editor open, rebuild, or `close()`; clicking `"Run action"` clears `action_test_message` immediately (preserving existing error-clear tests); only paint `"Sent …"` on success (a failure restores `"Run action"` + play icon and shows the v3-35 card-local error).
   - Clamp gauge bar fill and threshold marker position to `[0.0, 1.0]` so test commands with `min_confidence > 1.0` (e.g., `1.01`) render cleanly inside the track, while comparing raw `confidence >= threshold` for the verdict.
   - Use curly quotes `\u201c...\u201d` consistently with `window.py` (`UNDO_DELETED`, card phrases) and `design/ui-v3-refine.html`, and report the actual `spoken` phrase (primary or alias) in `Heard “{spoken}” at …`.
   - Keep at most ONE live pulse `after` job, re-armed outside the guarded pass only while `phase == "listening"`, and cancel it on phase exit / panel close / `close()`.
   - Remember `confirm_row` `columnspan` in `actions_row` must cover all action columns once `"Test voice"` + spacer are added.

5. **Scope & guards check:**
   - Do NOT touch `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py` token values, `CLAUDE.md`, or `.forge/**`.
   - Update `README.md` for point 5 only (the `"Press **Test**"` step and both SHA-256 claims in `## Update` and `## Privacy` to qualify `"when the release lists one"`).
   - Keep `tests/test_v37_voice_test.py` aliasing `shared_root` (if it ever maps its own root, add it to `MAPPED_ROOT_MODULES` in `tests/test_suite_hygiene.py`).
