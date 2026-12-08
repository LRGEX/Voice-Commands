**Audit — v3-20 silence refire core (9cb0498 vs 92a06de)**

## Q1 — Does it fix the item completely?

**Claim: yes — PASS.** Root cause verified in code: pre-fix `listener.py` built the 0.1 s RMS stream (`LEVEL_BYTES`/`input_level`, old `:356-362`) only for the meter, and `_accept` had one fire path; `settings._parse_command` (`settings.py:340-357` pre-fix) ignored the two new keys, so `settings.load` dropped them. The fix:
- `listener.py:82-93` constants incl. `LEVEL_SEC = LEVEL_FRAMES/16000`; `Command` fields appended (`:174-177`, defaults keep every positional caller).
- Frame-counted, single-shot machine in `run()` (`listener.py:388-406`): counts `LEVEL_BYTES` blocks, resets on `rms >= threshold` (`:390-394`), **disarms before firing** (`:402-405`), checks `stop_event` before `_refire` (`:397-399`); `refire` is run-local so stop/`END_OF_AUDIO` (`:374-379`) discards it.
- `_accept` arm/cancel (`:463-477`) is inside `if command.refire_on_silence:` (gate note 2), cancels instead of re-arming on a same-command repeat (no double toggle), and never clears another command's arm.
- `_refire` (`:478-498`) mirrors `_accept`'s try/except warning path, deliberately ignores `apps`/cooldown (documented, matches the item's "fire unconditionally" decision), emits `auto_refire: True`, updates `last_fire`.
- `settings.py:174-192` `validate_silence_refire` (bool-only flag; finite non-bool int/float in [0.5,10.0], validated even when off) wired into `_parse_command` (`:360-367`) and `validate_command` (`:404-405`); absent keys → `False`/`2.0` (`:361-362`).
- `controller.py:79-80` rows carry both fields; `_remember` (`:1009-1016`) and the `triggered` handler (`:894-898`) carry `auto_refire` (default `False`, other `_remember` caller at `:918` unaffected).
All paths sharing the fire logic (manual fire, alias fire via `by_phrase`, exception path) were checked; no sibling path left unhandled. No `window.py`/`tray.py` changes.

**Tests run by me**
- `py -3 -m pytest -q tests/test_silence_refire.py -rf` → **12 passed** (1.9 s).
- `py -3 -m pytest -q tests/test_listener.py tests/test_settings.py tests/test_controller.py tests/test_multi_command.py tests/test_command_aliases.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_mic_picker.py tests/test_activity.py tests/test_smooth_meter.py -rf` → **191 passed** (2:32). No failures, no skips.
- Fail-before (`04-failbefore.result.md`): before `assert 1 == 2` (fires==1, this defect), after pass — correct mode, not a tautology (REG asserts on pre-existing observable `run_action`/`triggered` count, not a new attribute; `auto_refire` presence is a secondary assertion).
- Independent mutations in a throwaway temp worktree (removed; `git worktree prune` done): (a) drop the disarm → REG fails; (b) remove the cancel branch → `test_manual_repeat_cancels_the_pending_refire` fails (3 fires); (c) delete the speech reset → `test_speech_resets_the_quiet_counter` + manual-repeat fail. So the single-shot, cancel and counter-reset behaviours are genuinely pinned.

**Test-quality note**
- NEW-TESTS-CMD covers the only file holding new tests; its pre-fix run fails 7, passes 5. The 5 pre-fix passes are all "no extra fire" guards (`speech_reset`, `manual_repeat`, `end_of_audio`, `stop_event`, `disabled_by_default`) — inherently vacuous pre-fix; they are re-introduction pins, and my mutations show three of them bite. Acceptable, but only the REG is a positive-path pin.
- `test_stop_event_...` does **not** pin the gate-note-3 `stop_event` check: the action sets the event during the fire, so the outer-loop check would drop the refire anyway; removing `listener.py:397-399` leaves the suite green (by inspection). The race guard a real-stop-mid-chunk needs is unpinned (minor).
- Real Vosk model, injected bytes/sender/action, `close_controller` used; no mic/keys/window. No accept-anything fake.

## Q2 — Introduces anything?

- **minor** — `window.py:_form_command` (`:2113-2120`) still builds a `Command` without the two fields, so editing *any* command in today's Commands editor silently resets a JSON-enabled `refire_on_silence`/`silence_delay_sec` to the defaults. Explicitly out of scope and carried in the builder's DOCS FOR ARCHITECT note for v3-21 — report, don't reject.
- **minor** — A manual repeat inside the command's `cooldown_sec` window does not cancel a pending re-fire (the `cooldown` `_accept` return at `:455-458` precedes the arm/cancel block; the cancel test must use `cooldown_sec=0`). With the default 3 s cooldown and a 2 s delay, a repeat <3 s after the original fire is ignored and silence still re-fires. Narrow (dictation runs longer than the cooldown); evidence that would settle it: a test with `cooldown_sec=3`, repeat at ~1 s, then 3 s silence.
- No scope creep (7 files: 3 code + 3 pin updates + new test), no weakened/deleted tests, no protection violations, no git/destructive ops. Docstring updated for the optional event key; no wall clock in the state machine (L49 honoured).

## LESSONS PROPOSED
- When a feature's cancel path sits after a cooldown return, the cancel only works once the cooldown has expired; a test proving cancel must use `cooldown_sec=0` OR exercise the real default and say so (v3-20 `_accept` order).
- A race guard added for a concurrent stop is usually unpinned by an action-set stop event (the loop's own top check masks it); either pin it with a stop set between blocks or mark the test as behaviour-only.

VERDICT: ACCEPT
