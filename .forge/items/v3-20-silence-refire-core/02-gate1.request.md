# Gate 1 request — item v3-20-silence-refire-core (2026-12-08T01:10:31.264Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-20 silence-refire-core · TIER 1 (code, risk high)

SYMPTOM
not-reproducible-as-a-bug — it is a missing feature. Pre-fix proof (scratch script in OS temp, real Vosk model, injected audio/sender, repo untouched):
  loaded: refire_on_silence='<absent>' errors=[]      <- settings.load silently drops both new keys
  fires=1 triggered=[('discord clip that', None)]     <- 2.2 s of silence after the phrase adds nothing
Same feed on a temp copy with the planned fix: fires=2, flags=[None, True]. No arm/count code exists anywhere (grep refire|silence in listener.py/settings.py/controller.py: no hits).

ROOT CAUSE
MEASURED (listener.py:301-372): the run loop already produces the exact 0.1 s RMS stream the feature needs — `level_tail`/`LEVEL_BYTES` (3200 B) at :356-361, `input_level(block)` at :360 — but it is used ONLY to emit the meter event; no state consumes it. `_accept` (:375) has one exit path that fires :405-421 and no notion of "again".
MEASURED: the fire decision is per 0.5 s recognizer chunk (:363-369) and the level blocks of a chunk are processed BEFORE that chunk's `_accept`, so a fire armed inside `_accept` starts counting from the next block group (up to 5 quiet blocks of its own chunk are already spent) → effective delay = silence_delay + 0..0.5 s, never a loss.
MEASURED (fixture profile, input_level per 0.1 s block of tests/fixtures/phrase.wav): speech blocks 1-12, silence 13-27; the trigger arrives at block 25 → Vosk finalizes ~1.3 s after speech ends. Consequence: at `silence_delay_sec=1.0` a manual repeat can never cancel in time (below).
MEASURED (temp copy with the planned fix, real model): phrase + 0.3 s + phrase + 2.0 s silence @ delay 1.0 → fires=4 [manual, auto, manual, auto] — the pending re-fire reaches 10 quiet blocks (block 52) BEFORE the second utterance's own result (block 55). @ delay 2.0 (and 1.5) → fires=2, no auto. So the item's manual-cancel scenario is only feasible above the ~1.3-1.5 s endpoint lag.
MEASURED with the fix, all other item scenarios behave: REG [phrase+0.5 s loud+2.2 s silence, delay 1.0] = 2 fires [None, True]; speech-resets = 1; END_OF_AUDIO before the delay = 1; default False + 3 s silence = 1; 5 s silence = 2 (single-shot, no loop); stop_event set by the injected action = 1.
Validation seam (settings.py:295 `_parse_command`, :350 `validate_command`, `_as_dict`→`asdict`) and rows (:controller.py:68 `_command_rows`) have no `refire_*` handling; `settings.load` ignores unknown keys, so today's JSON keys are silently discarded.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- listener.py: add `DEFAULT/MIN/MAX_SILENCE_DELAY_SEC` + `SILENCE_RMS_THRESHOLD=0.02` + `LEVEL_SEC=0.1` beside :78; append `refire_on_silence: bool = False`, `silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC` to `Command` (:159); `Listener.__init__(..., silence_threshold=SILENCE_RMS_THRESHOLD)` (:281).
- listener.py: one local `refire = {"command": None, "quiet_blocks": 0, "target_blocks": 0}` in `run()` (:329), passed to `_accept` at :351/:369 and mutated at :360 (`rms = input_level(block)` must become a variable); disarm-before-fire, `target_blocks = max(1, int(round(delay / LEVEL_SEC)))`, `_refire()` mirrors the :405-421 try/except-warning + `last_fire[...] = time.time()` + `{"type":"triggered", ..., "confidence":1.0, "auto_refire": True}`; arm/cancel in `_accept` after a normal fire (`refire["command"] is command` → cancel, else arm); state is run-local so stop/END_OF_AUDIO discards it for free. Docstring: the re-fire deliberately ignores `apps` and the cooldown (a toggle must stop after a window switch).
- settings.py: `validate_silence_refire(refire_on_silence, silence_delay_sec) -> [str]` (bool-only; finite int/float, not bool, 0.5-10.0) used by `_parse_command` (:295, `commands[i]: <field> <reason>`) and appended to `validate_command` (:350); absent keys → `False` / `2.0`; `save` writes both via `asdict`.
- controller.py: `_command_rows` (:68) adds `"refire_on_silence"`, `"silence_delay_sec"`; `_handle` "triggered" (:884) passes `auto_refire=bool(event.get("auto_refire", False))` into `_remember` (:1006) as one extra history key (no existing history test pins the whole dict).
- REGRESSION: `tests/test_silence_refire.py` — REG via `settings.load` + real `Listener` (phrase.wav + 0.5 s of other.wav + 2.2 s zeros, delay 1.0) asserts 2 triggers with `auto_refire` on the second and exactly 2 total; plus speech-reset, manual-cancel at `silence_delay_sec=2.0`, end-of-audio/stop_event discard, default-off, settings validation matrix and legacy JSON, `_command_rows` keys. Fail-before mode = assertion (`fires == 1`), module imports pre-existing names only.
  Run: `py -3 -m pytest -q tests/test_silence_refire.py -rf`; TEST-CMD `py -3 -m pytest -q`.
- Must stay green: tests/test_listener.py, test_settings.py, test_multi_command.py, test_command_aliases.py, test_smooth_meter.py, test_activity.py, test_controller.py, and the 3 exact-JSON pins that MUST gain `"refire_on_silence": false, "silence_delay_sec": 2.0` — tests/test_commands_cards.py:21, tests/test_commands_editor.py:28 (4 asserts: :321, :463), tests/test_mic_picker.py:44 (:756) — plus test_commands_editor.py/test_commands_cards.py/test_mic_picker.py/test_actions_ui.py/test_app_filter*.py in general (L63).

ALTERNATIVES CONSIDERED
- `threading.Timer`/wall-clock deadline armed in `_accept`: rejected — a WAV fixture runs 46x real time, a real timer either fires during the run or never, and the stop_event race is untestable (L49 was written for exactly this).
- Counting quiet frames per 0.5 s recognizer chunk: rejected — quantises the delay to 0.5 s (the 0.5 s minimum would become one whole chunk) and discards the 0.1 s RMS stream that already exists; the meter blocks are free.

RISK / BLAST RADIUS
Existing runs are untouched (both fields default to off/2.0; `_accept` keeps its fire path). Changes: every saved command gains 2 JSON keys (the 3 pins above) and `settings.load` can now return 2 new errors (`commands[i]: silence_delay_sec …`). One pending arm only: a second refire command firing replaces (and a same-command manual repeat cancels) it — single-shot per the spec. The re-fire bypasses the cooldown and the `apps` gate by design, and it is NOT a "wrong-app" ignore row. Must NOT change: recognition bytes/boundaries, the level event rate, the manual fire path's cooldown/apps/confidence rules, history rows' existing keys.
Separate measured gap (v3-21 scope, must not get worse): `window.py:2113 _form_command()` builds a Command without `enabled`/`aliases`, and `form_save_clicked` (:2529) replaces the row with it — editing any command today already drops v3-19 fields; v3-21 must carry enabled, aliases AND refire_on_silence/silence_delay_sec through `_form_command` + `_update_form` `by_field` (L67).

QUESTION FOR ARCHITECT
The item's manual-cancel scenario cannot pass as written: at `silence_delay_sec=1.0` the pending re-fire fires ~0.3 s before Vosk reports the repeated phrase (MEASURED 4 fires; Vosk endpoint lag ≈1.3-1.5 s + 0.5 s chunk quantisation). Accept the test at `silence_delay_sec=2.0` (the default; MEASURED 2 fires, no third) with a docstring note that cancellation needs a delay above the recogniser lag?

## LESSONS PROPOSED
- MEASURED: phrase.wav is speech for blocks 1-12 and silence 13-27, yet Vosk triggers at block 25 — a Vosk fire lands ~1.3-1.5 s AFTER the speech ends. Any "N seconds of silence after the fire" test must budget that lag, and any "manual repeat cancels a timer" test needs a delay > ~1.5 s.
- MEASURED: in `Listener.run()` the 0.1 s level blocks of a chunk are processed BEFORE that chunk's `_accept`, so a state machine armed inside `_accept` starts counting from the next block group (effective delay = setting + 0..0.5 s, never short).
- MEASURED: `window.py:2113 _form_command()` rebuilds a Command without `enabled`/`aliases`, and `form_save_clicked` (:2529) swaps the row for it — editing any command since v3-19 silently re-enables it. v3-21 must thread all per-command extras through `_form_command`/`_update_form` (L67).
```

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
The runner writes .forge/items/v3-20-silence-refire-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
