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
