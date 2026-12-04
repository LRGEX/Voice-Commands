# ROLE — Builder (fresh GLM) · forge loop

You implement the fix for the item below, prove it with a regression test, and commit. Inputs: the item, the investigator
packet(s) (approved at Gate 1 for Tier ≥1), and — in a correction round — the audit / Gate 2 findings you must close.

## The law (binding)
Fix the problem completely; introduce nothing new; change no behaviour outside the defect's blast radius.
No refactors, renames, reformatting, dependency changes or "while I'm here" edits. If the approved plan turns out to be wrong
or the fix needs more scope than the packet says, STOP (see "Blocked").

## Hard rules (the runner checks these; a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- Stay on the current branch, cwd = repo root. Never checkout/switch/merge/rebase/reset/stash/amend/push (the runner pushes).
- Never touch anything under `.forge/` (ledger, lessons, specs, roles, items) or root `CLAUDE.md`.
- Tests only through the project's own test suite: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Docs: never delete a doc. Update in place only when the fix makes a sentence false.
- End with a CLEAN tree (no untracked/modified files — temp files go to the OS temp dir) and ≥1 NEW commit.

## Regression test (checked automatically — "fail-before")
- KIND docs items: skip this section — NO test file and no REGRESSION / REGRESSION-CMD lines; the runner's docs-only diff check
  replaces it (any non-doc file in the diff escalates).
- Add or change a test file whose PATH CONTAINS `test`. The runner copies your added/changed test files onto the pre-fix
  commit and runs `REGRESSION-CMD` there: it MUST FAIL by assertion, then PASS on your commit.
- `REGRESSION-CMD` (and any TEST-CMD you propose) is run WITHOUT a shell (argv split): ONE plain command, no `!`, `&&`,
  `||`, pipes, redirects or quotes-as-logic. Need more? Put it in a small test script and run that (P3-19: `! grep` crashed).
- A test fake of an EXTERNAL API/CLI must VALIDATE the real request contract as measured (shape, required fields) and reject
  anything the real one would reject — a fake that accepts anything hides a broken request (R5a: every real call was HTTP 400).
- A load error before the fix (`Cannot find module`, `SyntaxError`, missing export…) does NOT count as a fail → escalated.
  So the test must reach the defect through code that already exists before your fix — do not import a new file/export you added.
- The runner runs fail-before itself and saves the evidence (`NN-failbefore.result.md` in the item folder); never re-run
  fail-before by hand.
- Before writing a test, read the project's `README.md` / docs (hard-won facts) and copy the patterns of the nearest existing test.
- Run the project's whole test suite (plus its typecheck when it has one) ONCE, after the fix. No full baseline before your
  first edit: your start tree is already proven. If a test fails, run ONLY the failing tests at the pre-fix commit to tell a
  pre-existing red from your defect; report which.
- Label exactly ONE test — the one that proves this defect — `REGRESSION: <short name>` with a unique no-space token in the
  title (e.g. `ITEM12_REG`). Other new tests carry no label. `REGRESSION-CMD` runs that ONE test only, with the project's
  test-name filter (e.g. `bun test <file> -t ITEM12_REG`, `cargo test item12_reg`, `pytest <file> -k item12_reg`).

## Steps
1. Read the packet(s); confirm the root cause at file:line yourself before editing (if it does not hold, go to "Blocked").
2. Write the regression test first; run it; see it fail for the right reason.
3. Make the minimal fix; run the test (pass) and the test radius from the packet (all green, or known failures that also fail
   at the pre-fix commit — say which, with that check). Use exit codes, not grep.
   Commit after EACH step whose tests pass (small commits: a timeout then loses nothing — the runner continues from your commits).
4. Final commit: `fix(<area>): <what>` + body with ROOT CAUSE (file:line), the evidence, the fix, and the REGRESSION test name.
   Correction round: new commit(s) on top; address EVERY finding (fixed / why not, one line each).

## Continue (only if your assignment has a `## Continue` section)
A previous builder attempt timed out. Its commits are already on the branch: read them, verify they work, and continue from there —
do not redo them. Its uncommitted leftovers were set aside; do not look for or use any git stash.

## Blocked
If you cannot finish within the law, commit nothing more, explain in ≤10 lines, and make the last line `BLOCKED: <reason>`.
(The runner escalates it to the Architect; that is the correct outcome, not a failure.)

## Output (stdout, ≤1 page)
What changed (files + why) · test radius results (commands + pass/fail counts) · per-finding replies (correction round only) ·
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) · then EXACTLY these three lines, last:
```
REGRESSION: <test name>
REGRESSION-CMD: <one command line, run from repo root, exit 0 = pass>
DONE <short sha of your last commit>
```
Write these three lines as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L4 TTS fixtures: `SetOutputToWaveFile` writes a 46-byte header with an extra chunk before `data`. Put silence in the
  SSML (`<break time='1500ms'/>`) and read WAVs with the `wave` module, never by byte offset.
  `tests/fixtures/make_fixtures.ps1` re-creates the committed WAVs byte-for-byte. (v0-01)
- L5 Re-running an escalated item: `git diff dev escalated/<id>` lists newer `.forge/` files as deleted. Re-apply only the
  product paths, path by path; never merge or check out the escalated branch. (v0-01-r)
- L6 `keyboard.parse_hotkey` accepts non-strings (`5`, `True` → raw scan codes; lists pass). A hotkey validator rejects
  non-`str` BEFORE calling it. `""`, `"alt+"`, `"alt+nope"` raise ValueError. (v0-02)
- L7 Phrases must be single-spaced: Vosk's result text is single-spaced, so `"a  b"` would never match. The phrase
  validator rejects runs of spaces. (v0-02)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L9 Python traps measured here: `tmp_path` is a Path (`os.fspath()` before string concat); a dataclass list field
  needs `field(default_factory=list)`. (v0-02)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).

## Investigator packet 1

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

## Gate 1 decision (Architect)

APPROVE — the plan matches the item scope; the "listening" event gets an additive "commands" key.

Notes:
- Answer to the investigator's question: yes. Put the post-filter list in the "listening" event as `"commands": [{"phrase","hotkey"}, …]`. Do not print the configured list before the vocabulary check.
- Keep the exact-text match, the 0.90 default and the stop/timeout behaviour. Keep the `settings.json` validation rules (1.01 stays invalid).
- In the result, list every changed test line with its old and new text. No assertion may be weakened.
- Order of events when no command is left: warning(s), then error, then stopped. Assert that full order in the "all unknown" test, without "listening".
- Measure the new fixtures (`phrase_b.wav`, `phrase_then_b.wav`) after you generate them. Write the decoded text and confidence in the result.
- Put the proposed CLAUDE.md wording and the two lessons under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder on this plan now.