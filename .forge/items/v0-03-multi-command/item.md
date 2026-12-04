ITEM: v0-03 multi-command — grammar = all command phrases + "[unk]"; each phrase presses its own hotkey with its own confidence + cooldown; vocabulary check against the model
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.3 + Design intake I4 (user: "add other phrases and hotkeys … make it a general app"; the user approved this one change to the recognition logic) + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`settings.json` already holds a list of commands (v0-02), but `Listener` recognises one phrase only and the console
wrapper passes `commands[0]`. Commands 2..N are ignored.

SCOPE (this item only):
1. `Listener` takes the list of `settings.Command` (phrase, hotkey, min_confidence, cooldown_sec):
   - grammar = `json.dumps([*phrases, "[unk]"])` in the settings order. This keeps the accuracy trick: any speech that is
     not a command phrase becomes "[unk]".
   - a result fires a command only when `result["text"]` EQUALS one command phrase exactly (today's strict match; a text
     holding two phrases or extra words fires nothing, as today).
   - confidence = min per-word `conf` (today's rule), compared with THAT command's min_confidence.
   - cooldown is PER COMMAND (`now - last_fire[phrase] > cooldown_sec`): command B may fire right after command A.
   - events gain the hotkey: triggered {phrase, hotkey, confidence}; ignored {phrase, hotkey, confidence, reason}.
     Existing event keys keep their names and meaning.
2. Vocabulary check at start, with the REAL model: Vosk silently drops grammar words it does not know, so a phrase with
   an unknown word can never match. Check every word of every phrase with the vosk vocabulary lookup
   (candidate: `Model.vosk_model_find_word` in the installed `vosk/__init__.py:62` — the investigator MEASURES its
   return values for a known and an unknown word before the plan relies on it). A command with an unknown word is left
   OUT of the grammar and emits one {"type": "warning", "phrase", "message"} event naming the unknown word(s). If no
   command is left → one error event, then stopped (no recognizer with an empty grammar).
3. The single-command behaviour is UNCHANGED: with today's one default command every existing listener test passes
   with only constructor-call changes in the tests (no assertion weakened). State in the result each test line changed.
4. `discord_clip_voice.py` passes all commands; its startup print lists every active command ("phrase" → hotkey) and
   prints each warning.
5. Move the suite-wide guards (no real `%APPDATA%\VoiceCommands`, no real keys, no mic) into `tests/conftest.py`
   (lesson L8) so every test module is protected.

TESTS (real Vosk model, Zira TTS fixtures made by extending `tests/fixtures/make_fixtures.ps1`; lessons L1, L4):
- two commands, e.g. "discord clip that" → alt+c and a second 3-word phrase of ordinary English words → another
  hotkey: each phrase fires only its own hotkey (injected sender records the calls);
- per-command cooldown: A then B inside A's cooldown → both fire; A twice inside A's cooldown → one fire + one
  ignored(cooldown);
- per-command confidence: B's threshold above 1.0 (L1) → B ignored(low-confidence) while A still fires;
- unknown word: a phrase with a made-up word → warning event, the other commands still fire; all commands unknown →
  error + stopped;
- an unrelated sentence → no fire (the [unk] trick with 2+ phrases);
- REGRESSION: the two-command fire test (it cannot pass on the pre-fix single-phrase Listener).

OUT OF SCOPE: tray, window, settings UI, new settings fields, any change to settings validation rules,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files, actions other than hotkeys.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT".

RULES (ledger Standing rules + lessons L1–L9):
- Tests import the REAL libraries; no catch-all mocks.
- Cite the docs or the installed source path for each NEW external API call (the vosk vocabulary lookup).
- Never run the real mic listener or send real keys during tests.
