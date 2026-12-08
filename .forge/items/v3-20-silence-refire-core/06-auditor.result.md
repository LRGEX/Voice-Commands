## Q1 — Does it fix the item completely? PASS

Root cause confirmed: pre-fix `Command`/`settings` had no silence fields and `Listener.run()` had no arm/refire path (`git show 92a06de:listener.py`, `settings.py`), so toggle commands could only be re-fired by speaking the phrase again. The diff removes it on every path that shares the logic:

- Fields/`asdict` round-trip: `listener.py:171-175`; `settings.py:361-366` (`_parse_command`), `settings.py:404-405` (`validate_command`, so the Save path uses the same rule), `settings.py:176-192` (`validate_silence_refire`: bool-only flag, finite non-bool delay in [0.5,10.0], validated even when off). `save()` uses `dataclasses.asdict` (`settings.py:540`), so load→save keeps both fields.
- Frame-counted state machine: `listener.py:356-413` counts only `LEVEL_BYTES`/`LEVEL_SEC` blocks (no `time.time()` in the counter), disarms before firing (`:401-405`), checks `stop_event` before `_refire` (`:396-399`), run-local dict so stop/`END_OF_AUDIO` discards it (`:362`, `:370-378`).
- Arm/cancel: `listener.py:465-476` — same command cancels without re-arming; non-refire commands are gated out entirely (Gate note 2 obeyed).
- `_refire`: `listener.py:478-498` ignores `apps`/cooldown by design (documented), mirrors `_accept`'s warning path, writes `last_fire`, emits `confidence: 1.0, auto_refire: True`.
- `controller.py:79-80` rows carry both fields; `controller.py:894-898,1007-1015` history carries `auto_refire`.

Sibling/caller sweep: only `_accept` fires commands; only `_command_rows`/`_remember` expose command/history data; all three `ONE_COMMAND` exact-JSON pins updated (grep: no other `"aliases": []` pin).

**Commands run**
- `py -3 -m pytest -q tests/test_silence_refire.py -rf` → **12 passed** (1 warning).
- `py -3 -m pytest -q tests/test_listener.py tests/test_settings.py tests/test_controller.py tests/test_command_aliases.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_mic_picker.py -rf` → **137 passed** (~114 s).
- `py -3 -m pytest -q tests/test_activity.py tests/test_smooth_meter.py -rf` → **45 passed**.
- Fail-before (`04-failbefore.result.md`): before `assert 1 == 2` for the REG; after passes. The failure is the feature's absence (real `settings.load` + real Vosk Listener), not a tautology; a wall-clock implementation would also fail (fixture decodes 46× fast).

**Test-quality note.** Of 12 new tests, 5 pass pre-fix (`speech_resets`, `manual_repeat`, `end_of_audio`, `stop_event`, `disabled_by_default`) — legitimate guard tests; the REG is the only fail-before proof and it does target the defect. The manual-repeat test is only meaningful post-fix (2 manual fires pre-fix); with `silence_delay_sec=2.0` and 3.0 s trailing silence it *does* catch a re-arm regression (Gate note 1 met).

## Q2 findings

- **minor** — `load()` is documented "Never raises for a bad file" (`settings.py:513`), but a JSON-valid huge integer delay (`"silence_delay_sec": 1e400` written as an int) raises `OverflowError` out of `math.isfinite` (`settings.py:187`) and escapes `_parse_command`, crashing load instead of returning an error line. Proven with a temp settings file (`load(p)` → `OverflowError`). No realistic user value is affected, hence minor; a cheap fix is an int-range/`try` guard in `validate_silence_refire`.
- **minor** — the inner `if self.stop_event.is_set(): break` (`listener.py:396-398`, Gate note 3) is never reached by `test_stop_event_discards_the_pending_refire`: that test's action sets the stop while `_accept` is running, so the outer `while True` check fires first. The guard has no pin of its own (L40). A test that sets `stop_event` from an injected `audio_source` between the arm and the quiet blocks would cover it.
- **minor** — `_refire`'s documented "ignores `command.apps`" behaviour (`listener.py:483-486`) and its warning path (`:490-494`) are unasserted; a regression there would be silent.
- **minor** — no UI wiring, by scope: a Save from `window.py:2113 _form_command` builds a fresh `Command` and would drop a settings-file-configured `refire_on_silence`; already reported as the `v3-21` handoff (L67), matches SCOPE.
- Design limitation, not a builder defect: with `silence_delay_sec` below Vosk's ~1.3–1.5 s endpointing lag a manual repeat cannot cancel (recognizer result arrives after the countdown). This is inherent to the approved design; the gate accepted 2.0 s for the cancel test.
- No scope creep: diff touches only `listener.py`, `settings.py`, `controller.py`, tests; no deps, no docs/tests weakened, no protection violations. Working tree shows only the runner's `.forge` bookkeeping.

## LESSONS PROPOSED
- Guard the new field's *input domain*, not just its semantic range: `math.isfinite` on an int from JSON can raise `OverflowError` out of a loader documented never to raise (settings.py:187, 513). — evidence: crafted temp settings file raised at `settings.load`.
- [runner] An adversarial second auditor benefits from the fail-before `NEW-TESTS-CMD` section: the pre-fix pass/fail split names which new tests are guard-only (5/12 here) and leaves the rest as proof.

VERDICT: ACCEPT
