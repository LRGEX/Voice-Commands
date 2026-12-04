# Gate 2 request — item v0-03-multi-command (2026-12-04T21:18:40.205Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v0-03-multi-command @ 8cd5190

**Q1 — fixes the item: PASS**

Root cause verified at the pre-fix code, not the message: `git show 0b6530f:listener.py` — single-phrase grammar at :92, single-phrase equality at :111, one `last_fire = 0.0` at :94, `_ignore` hardcoding `self.phrase` at :131; wrapper pinned to `config.commands[0]` at `discord_clip_voice.py:27,41`. Grep of the pre-fix tree finds no other path with that logic. Fix: grammar built from all active phrases in settings order (`listener.py:120-122`), `by_phrase` exact-text lookup (`:146`), per-command `last_fire[phrase]`/`cooldown_sec`/`min_confidence` (`:152-160`), per-command `hotkey` on both events (`:159`, `:184-187`), vocabulary filter with one warning per rejected phrase (`:166-182`), error+return when nothing is left (`:112-116`), wrapper passes all commands and prints post-check list + warnings (`discord_clip_voice.py:28-31,49-55`). Settings-order, strict equality and the `[unk]` trick are preserved (measured below). Duplicate phrases are rejected by `settings.load` (`settings.py:148-152`), so the phrase-keyed dicts cannot silently drop a configured command.

**Commands run** (`py -3 -m pytest`): full suite `-q` → **53 passed**; `tests/test_multi_command.py` → **9 passed** (3 consecutive runs, no flake); `tests/test_listener.py tests/test_settings.py` → **44 passed**.
New fixtures measured on the real model: `phrase_b.wav` → "play some music" (all conf 1.0); `phrase_then_b.wav` → "discord clip that" then "play some music" (1.0); `other.wav` under A+"play some music" grammar → "that [unk]"/"[unk]" (so the unrelated-sentence test is meaningful); `vosk_model_find_word` at installed `vosk/__init__.py:62` returns 121593 for "discord", -1 for "zorbnic"/"lorem"/"ipsum" (note "dolor" *is* known — the test does not depend on it, it asserts "zorbnic" in the message; the phrase still has unknowns).

**Fail-before (04) is VACUOUS — I did not trust it.** The saved before-run died in the session `model` fixture (`Exception: Failed to create a model`, `tests/conftest.py:48`) because `vosk-model-*/` is gitignored and absent from the worktree; it never reached an assertion, yet was recorded "fail-before ok". I measured by hand per L18 on a `git archive 0b6530f` copy in `%TEMP%` with the model copied in: the REG test **fails for THIS defect** — `AssertionError: assert [('discord clip that', None)] == [('discord clip that','alt+c'), ('the weather…','ctrl+f1')]` (only A fires, no hotkey key). On the pre-fix tree 8 of 9 new tests fail; the 9th (`test_unrelated_sentence…`) is an `[unk]` guard, not a discriminator, and cannot fail pre-fix by construction.

**Test quality:** real Vosk + real TTS WAVs; the only fake is the injected key sender, which records the exact hotkey strings (the real seam's contract) — no catch-all mocks. The per-command cooldown test genuinely discriminates: a single global `last_fire` would ignore B. The confidence test uses 1.01 > measured 1.0 (L1). Guards really live in `tests/conftest.py` (both autouse) and are reached by every module.

**Q2 — nothing introduced (no blockers, no majors)**
- Forbidden/protected paths untouched (`git diff --stat`: no `CLAUDE.md`, `.forge/**`, `Start.bat`, startup bats, model dir); no new deps; `settings.Command`/`default_commands` still exist as re-exports; no assertion weakened (the wrapper test is now stricter — dataclass equality covers all four fields; the listener test change is constructor-only).
- **minor** `listener.py:112-116`: with `commands=[]` the error says "every phrase has a word this model does not know" — misleading; unreachable via `settings.load` (substitutes the default).
- **minor** `test_command_b_right_after_a_inside_as_cooldown_both_fire` docstring says "B fires 2.7 s after A"; cooldown uses wall clock and the WAV is fed faster than realtime, so the real gap is milliseconds. The test still pins per-command cooldown (`last_fire[B]` starts at 0.0); only the wording is inaccurate.
- **minor** `tests/test_listener.py:19` now imports `Command` from `listener` (a symbol added in this diff), so that file cannot be collected on a pre-fix tree; harmless for this item's before-run (it named only `test_multi_command.py`) but breaks the L18 property for any full-suite before-run — importing from `settings` (as `test_multi_command.py` deliberately does) would keep it collectable.
- **minor** programmatic duplicate phrases (bypassing `settings.load`) silently keep the last one in `by_phrase`/`last_fire`.

## LESSONS PROPOSED
- Model-dependent fail-before is vacuous here: `MODEL_PATH` is relative and `vosk-model-small-en-us-0.15/` is gitignored, so a worktree before-run dies in the session `model` fixture (`Failed to create a model`) without reaching an assertion — junction/copy the model into the worktree (or resolve it absolutely) before trusting fail-before. (v0-03, 04-failbefore)
- [runner] A before-run that fails in fixture SETUP (not in an assertion) was recorded "fail-before ok"; grade the before output's failure MODE, not only exit≠0. (v0-03, 04-failbefore)
- The listener's cooldown is wall-clock while WAV fixtures are fed faster than realtime: pin cooldown semantics with events ("B fires", "A twice → one ignored(cooldown)"), never a claimed real-time gap. (v0-03 test docstring)

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 8cd5190

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 4485 ms)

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
The runner writes .forge/items/v0-03-multi-command/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
