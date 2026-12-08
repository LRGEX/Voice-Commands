# Gate 2 request — item v3-20-silence-refire-core (2026-12-08T01:44:10.682Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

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

## Input 3

### Builder

last line: DONE 9cb0498

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 604539 ms)

## Item

ITEM: v3-20 Per-command "Fire again after silence" core (frame-counted silence refire on 0.1 s RMS stream)
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked): per-command optional `refire_on_silence: bool = False` and `silence_delay_sec: float = 2.0` (0.5–10.0 s). When enabled on a command, after the command fires by voice, once the microphone RMS stays below a quiet threshold for `silence_delay_sec`, Voice Commands automatically fires that command's action ONE more time (e.g. stopping dictation without repeating the trigger phrase) and disarms. Cancelled if the user speaks the phrase/alias again manually before the timer expires, or if the listener stops/pauses.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
For toggle workflows like dictation ("listen now"), the user must say the trigger phrase both at the start AND at the end (which leaks the trigger phrase into the dictated text). There is no per-command automatic re-fire after a period of silence.

WANTED:
1. `listener.py`:
   - Constants: `DEFAULT_SILENCE_DELAY_SEC = 2.0`, `MIN_SILENCE_DELAY_SEC = 0.5`, `MAX_SILENCE_DELAY_SEC = 10.0`, `SILENCE_RMS_THRESHOLD = 0.02` (tunable via optional `silence_threshold=SILENCE_RMS_THRESHOLD` on `Listener.__init__` so tests stay deterministic).
   - Extend `Command` with `refire_on_silence: bool = False` and `silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC` (defaults preserve all existing callers).
   - **Frame-counted silence state machine inside `Listener.run()`** (count `0.1 s` `LEVEL_BYTES` blocks — NEVER wall-clock `time.time()` — so WAV fixtures running 46× faster than real time are 100% deterministic, L49!):
     - When a command with `command.refire_on_silence is True` fires normally in `_accept(...)`:
       - If the SAME command ALREADY had a pending silence re-fire armed (user manually spoke the phrase/alias again before the silence timer expired): **cancel** the pending silence re-fire (do NOT re-arm it, so manual toggle-off never double-toggles back ON!).
       - Otherwise: arm a single-shot pending silence re-fire for `command`, recording `quiet_blocks = 0` and `target_blocks = max(1, round(command.silence_delay_sec / 0.1))`.
     - On each `0.1 s` `LEVEL_BYTES` block in `Listener.run()` (right after `rms = input_level(block)`):
       - If a silence re-fire is armed:
         - If `rms < self._silence_threshold`: increment `quiet_blocks += 1`.
         - Else (speech/audio above threshold): reset `quiet_blocks = 0`.
         - Once `quiet_blocks >= target_blocks`: disarm FIRST (single-shot — never loops!), run `self._run_action(armed_cmd)` (with the same try/except warning handling as `_accept`, and checking `armed_cmd.apps` if needed — wait: for stopping dictation/toggles, fire the action even if user clicked another window? Actually check: firing the action unconditionally once armed ensures dictation always stops cleanly even if you switched windows; note that clearly in code/docstring!), update `last_fire[armed_cmd.phrase] = time.time()`, and emit `{"type": "triggered", "phrase": armed_cmd.phrase, "hotkey": armed_cmd.hotkey, "action_type": armed_cmd.action_type, "action_label": actions.action_summary(armed_cmd), "confidence": 1.0, "auto_refire": True}`.
     - On `stop_event` or `END_OF_AUDIO` (run ends / user pauses / exits): clear/discard any pending silence re-fire without firing!
2. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"refire_on_silence"` / `"silence_delay_sec"` load cleanly as `False` / `2.0` (update the 3 `ONE_COMMAND` exact-JSON pins per L63!).
   - Validation in `_parse_command`, `validate_command`, and reusable `validate_silence_refire(refire_on_silence, silence_delay_sec)`:
     - `refire_on_silence` must be a `bool` (reject ints/strings).
     - `silence_delay_sec` must be a finite number (`int | float`, not `bool`) in `[0.5, 10.0]`.
3. `controller.py`:
   - Include `"refire_on_silence": command.refire_on_silence` and `"silence_delay_sec": command.silence_delay_sec` in `_command_rows(commands)`.
   - In `_remember` / history for `"triggered"` events: carry `"auto_refire": bool(event.get("auto_refire", False))` (so `v3-21` or Activity can distinguish it if needed, while existing history tests stay green).
   - Note for `v3-21-commands-v33-ui` in `DOCS FOR ARCHITECT`: `window.py` `_form_command` and `_update_form` `by_field` will wire `refire_on_silence`/`silence_delay_sec` in `v3-21` (L67).

SCOPE: `listener.py`, `settings.py`, `controller.py`, tests (incl. `ONE_COMMAND` JSON pins). No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + synthetic PCM audio blocks: phrase WAV + loud sine blocks + silent zero blocks; no mic, no real keys, no visible window; use `close_controller` per L68):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with `refire_on_silence=True, silence_delay_sec=1.0` fed `[phrase WAV] + [0.5 s loud speech] + [1.2 s silence] + [1.0 s more silence]` fires the action TWICE (once on phrase, once after 1.0 s of silence with `auto_refire=True`), and does NOT fire a third time (single-shot) (fails pre-fix: `settings.load` drops `refire_on_silence`/`silence_delay_sec`).
- Speech resets the quiet counter: `[phrase WAV] + [0.6 s silence] + [0.3 s loud speech] + [0.6 s silence]` with `silence_delay_sec=1.0` fires ONLY ONCE (never reaches 1.0 s consecutive silence).
- Manual repeat cancels pending re-fire: `[phrase WAV] + [0.3 s silence] + [phrase WAV (cooldown=0)] + [2.0 s silence]` fires TWICE (the two manual utterances) and does NOT fire a 3rd time on silence.
- Stop/pause before delay expires cancels pending re-fire without firing a second time.
- `refire_on_silence=False` (default) fires only once even with 3 s of trailing silence.
- `settings.py` validation: rejects non-bool `refire_on_silence`, rejects `silence_delay_sec` `< 0.5`, `> 10.0`, `NaN`/`inf`, bool, or string; legacy JSON loads as `False` / `2.0`.
- `controller.py`: `_command_rows` carries `refire_on_silence` and `silence_delay_sec`.

OUT OF SCOPE: `v3-21` Commands UI (`window.py`), `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; use `close_controller` for teardown (L68); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-20-silence-refire-core/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
