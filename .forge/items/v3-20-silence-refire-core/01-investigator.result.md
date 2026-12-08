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
