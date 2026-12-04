# Gate 1 request — item v0-03-multi-command (2026-12-04T21:12:31.577Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v0-03 multi-command · Tier 1 · KIND code

SYMPTOM   (needed, not a defect: commands 2..N are ignored)
MEASURED: `py -3 -c` drove today's code with a 2-command Settings and a temp Zira WAV that says
"discord clip that" <break 1500ms> "play some music":
  listen = discord_clip_voice.build_listener(cfg, events=…, send_key=calls.append, audio_source=chunks, model=model); listen.run()
  -> sender calls: ['alt+c']
  -> events: [('listening',None,None), ('triggered','discord clip that',None), ('stopped',None,None)]
Command B produced no event at all (not even `ignored`) because it is not in the grammar.
Grammar today is `json.dumps([self.phrase, "[unk]"])` — listener.py:92, one phrase.

ROOT CAUSE
MEASURED, single-phrase assumptions in four places (all one subsystem, listener.py + its only caller):
- listener.py:71-81 constructor takes phrase/hotkey/min_confidence/cooldown_sec, not a list.
- listener.py:92 grammar holds `self.phrase` only → a second phrase can never decode (hence no event).
- listener.py:111 `result.get("text") != self.phrase` — equality against THE phrase.
- listener.py:114/:118/:131 confidence, `last_fire` scalar cooldown and `_send_key(self.hotkey)` are per-listener.
- discord_clip_voice.py:26-33 `build_listener` collapses the config to `config.commands[0]`; :41 prints one phrase.
Model side facts I MEASURED for the plan (real `vosk-model-small-en-us-0.15`, all via installed API):
- Grammar `["discord clip that","play some music","[unk]"]` decodes the mixed WAV as TWO Results, both
  exactly equal to a phrase, min-per-word conf 1.0; B starts at 2.67 s vs A ~1.0 s → inside a 3 s global cooldown.
- Existing fixtures under a 2-phrase grammar: phrase.wav -> "discord clip that" (1.0);
  other.wav -> "that [unk]" (no match, the [unk] trick still holds); phrase_twice.wav -> two Results.
- `Model.vosk_model_find_word` (vosk/__init__.py:62) returns the word id, -1 when unknown:
  'discord'=121593 'play'=88628 'some'=74529 'music'=12121 'weather'=24911; 'zzzzq'='lorem'='zorbnic'=-1.
  TRAP: 'qwerty'=29585 (known!) — a made-up word must be measured, not assumed.
- The check is load-bearing: grammar `["zorbnic clip that",…]` logs
  `WARNING (VoskAPI:UpdateGrammarFst():recognizer.cc:308) Ignoring word missing in vocabulary: 'zorbnic'`
  and phrase.wav then decodes as "[unk] clip that" — never equal to the phrase. Vosk's log is muted by
  `SetLogLevel(-1)` (listener.py:43), so the app must check the vocabulary itself.
- `settings.load` rejects min_confidence 1.01 from JSON ("commands[1]: min_confidence must be a number
  between 0 and 1", command dropped) — the low-confidence test must build `Command(...)` in code (as v0-01 did).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. listener.py: move the `Command` dataclass here (frozen; phrase, hotkey, min_confidence, cooldown_sec) and
   `Listener(commands=None)` defaulting to `[Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]`; drop the
   four per-phrase kwargs. settings.py:33-40 imports it (`from listener import Command`) instead of redefining,
   so `settings.Command` / `default_commands()` keep working and there is no import cycle (settings already imports listener).
2. run(): after `model = …` (listener.py:89) filter `self.commands` with
   `[w for w in c.phrase.split(" ") if model.vosk_model_find_word(w) < 0]`; each rejected command emits one
   {"type":"warning","phrase","message"}; no command left → one {"type":"error","message"} then `return`
   (the existing `finally` still emits "stopped"). Then grammar = `json.dumps([*(c.phrase for c in active), "[unk]"])`
   in settings order, `by_phrase = {c.phrase: c}`, `last_fire = {c.phrase: 0.0}`, and "listening" carries
   `"commands": [{"phrase","hotkey"} …]` (additive key; existing keys unchanged).
3. Loop listener.py:109-122: `command = by_phrase.get(result.get("text"))`; keep `or not words` → continue;
   `conf = min(w["conf"] …) < command.min_confidence` → ignored; `now - last_fire[command.phrase] <= command.cooldown_sec`
   → ignored; else `self._send_key(command.hotkey)`. `_ignore(command, conf, reason)` adds `"hotkey"`;
   "triggered" adds `"hotkey"`. Exact-text equality is preserved (load-bearing, L1).
4. discord_clip_voice.py:26-33 passes `commands=config.commands`; main prints every active command on "listening"
   (`"a" → alt+c; "b" → ctrl+f1`), prints each "warning", and shows the phrase/hotkey on triggered/ignored.
5. tests/conftest.py: move tests/test_settings.py:22-31 `no_real_appdata` here as an autouse fixture (keep the
   message text "a test resolved the real APPDATA settings path; pass an explicit path" so the two guard tests stay green).
REGRESSION: `test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey` in `tests/test_multi_command.py`, driven through
`discord_clip_voice.build_listener(config, …)` (exists pre-fix, so it fails on the ASSERTION
`sender.calls == ["alt+c","ctrl+f1"]`, not on a TypeError — pre-fix I measured exactly ['alt+c']).
Run: `py -3 -m pytest -q` (`-k ITEM03_REG` for the single test).
New tests in tests/test_multi_command.py + fixtures: extend make_fixtures.ps1 with `phrase_b.wav` ("play some music")
and `phrase_then_b.wav` ("discord clip that"<break>…"play some music"), both measured to decode as two Results at conf 1.0.
Tests: per-command cooldown (phrase_twice.wav → 1 fire + ignored(cooldown) carrying phrase+hotkey; and B firing
right after A inside A's window), per-command confidence (B=1.01 → B ignored(low-confidence), A fires),
unknown word ('zorbnic' in B → warning naming it, A still fires, B's hotkey never pressed), all unknown
(no audio → kinds == ["error","stopped"], no listening, no calls), unrelated sentence (other.wav with 2 commands → no
triggered/ignored). Must stay green unchanged: tests/test_settings.py (44/44 measured today, 2.0 s), except the
constructor-call lines: tests/test_listener.py:108 `min_confidence=1.01` → `commands=[Command(PHRASE,HOTKEY,1.01,COOLDOWN_SEC)]`,
the `run_listener` helper, and tests/test_settings.py:282-297 (built.phrase/hotkey/… → `built.commands == config.commands`;
stronger, nothing weakened).

ALTERNATIVES CONSIDERED
- Keep one global cooldown, add only per-command confidence: rejected — the locked roadmap (I4) says B may fire right
  after A; I measured B at 2.67 s, inside A's 3 s window.
- Match the phrase by prefix/substring instead of exact equality: rejected — measured "that [unk]" (other.wav) and
  "discord clip that discord clip that" (two Results, 6 words) show substring matching would false-fire.
- Do the vocabulary check in `settings.load`: rejected — load() has no model, must stay model-free/fast, and the
  installed `keyboard`-style seam tests call it without one.
- Duplicate a private default Command dataclass in listener.py (duck-typed list, no import change): rejected — two
  same-shape types drift; the settings→listener import already exists so one type costs nothing.

RISK / BLAST RADIUS
Only listener.py, discord_clip_voice.py, tests/, tests/fixtures/. Must NOT change: settings validation rules
(1.01 stays invalid in JSON), the settings file format, `MUST` the exact-text equality and the 0.90 default,
the stop/timeout semantics (L2), Start.bat / the startup .bats, the protected model dir. One risk: `Command` moving
into listener.py changes the object's module path — tests never assert the type, only values (grep: no isinstance/type
check on Command). A user file with a command whose word is unknown now loses that command with a warning instead of
silently never matching — intended. `last_fire[phrase]` is keyed by phrase, which settings already keeps unique
(settings.py:158-165).

QUESTION FOR ARCHITECT
Item 4 wants the startup print to list the ACTIVE commands, but the vocabulary filter only runs inside `run()` after
the model loads — OK to add `"commands"` to the existing "listening" event (additive key, same keys/meaning) so the
wrapper prints the post-filter list, instead of printing the configured list before the check?

DOCS FOR ARCHITECT (proposed CLAUDE.md wording, not applied)
- "Recognition: grammar = every active phrase + `[unk]` (settings order); a result fires only when its text EQUALS a
  phrase exactly; confidence = min per-word, compared with that command's threshold; cooldown is per command.
  Each phrase presses its own hotkey."
- "Vocab check: at start every word of every phrase is checked with `Model.vosk_model_find_word` (installed
  `vosk/__init__.py:62`, -1 = unknown). A phrase with an unknown word is left out of the grammar and emits a
  `warning` event; no command left → `error` then `stopped`. `listener.py`'s top constants are the defaults."
- "Tests: suite-wide guards (no real APPDATA, no real keys, no mic) live in `tests/conftest.py`."

## LESSONS PROPOSED
- Vosk silently drops grammar words the model does not know: measured `Ignoring word missing in vocabulary: 'zorbnic'`
  (recognizer.cc:308) and the phrase then decodes as "[unk] clip that". `Model.vosk_model_find_word` returns -1 for
  unknown, a word id otherwise — but 'qwerty' is a KNOWN word (29585), so a made-up word for a test must be measured.
- `settings.load` drops a 1.01 min_confidence from JSON, so the low-confidence test must build `settings.Command` in
  code; the JSON validator stays the only gate for user files.
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-03-multi-command/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
