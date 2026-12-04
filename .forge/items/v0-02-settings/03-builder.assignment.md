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

ITEM: v0-02 settings — settings.py + settings.json holding a LIST of voice commands; today's command is entry 1; the console wrapper reads it
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: ledger Roadmap v0.2 + Design intake I4 ("add other phrases and hotkeys … make it a general app") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The phrase, hotkey, confidence, cooldown and mic live as constants at the top of `listener.py`. The general app
(several commands, a settings UI later) needs them in a settings file that the app loads and saves.

SCOPE (this item only):
1. New `settings.py`:
   - data model: `Command(phrase: str, hotkey: str, min_confidence: float, cooldown_sec: float)` and
     `Settings(version: int = 1, commands: list[Command], mic_device: int | None, model_path: str)`.
   - defaults = today's constants from `listener.py`: one command "discord clip that" → "alt+c", 0.90, 3 s;
     mic_device None; model_path "vosk-model-small-en-us-0.15". Read the values FROM `listener.py`'s constants, do not
     copy the numbers.
   - file location: `%APPDATA%\VoiceCommands\settings.json` by default; every function takes an optional path so tests
     use `tmp_path` and NEVER touch the real APPDATA file.
   - `load(path=None) -> (Settings, list[str] errors)`:
     missing file → defaults, no errors, and the defaults are written to the file;
     invalid JSON or an invalid entry → the result stays usable: an invalid command entry is dropped with an error
     line naming its index and reason; a broken file → defaults + one error. A broken user file is NEVER overwritten
     by load; it is left as it is.
   - `save(settings, path=None)`: atomic (write a temp file in the same folder, then `os.replace`), UTF-8, indented.
   - validation, one rule each, each with an error message: phrase = lowercase letters, spaces and apostrophes only,
     2+ words, stripped; hotkey accepted by the REAL `keyboard.parse_hotkey` (cite its docs/source); min_confidence in
     [0, 1]; cooldown_sec >= 0; duplicate phrases → the later one is dropped; commands list may not end empty (empty →
     defaults' command + an error).
   - unknown keys are ignored (forward compatibility), and `version` is kept.
2. `discord_clip_voice.py` loads the settings and runs the `Listener` with commands[0] (phrase, hotkey, confidence,
   cooldown), mic_device and model_path; it prints each load error once at start. One command only in this item;
   several phrases are v0-03.
3. `Listener` gains NO new behaviour. If it needs the mic_device / model_path as constructor arguments, add only those
   parameters with today's values as defaults.

TESTS (real `keyboard.parse_hotkey`, real files under `tmp_path`, no APPDATA access, no real keys, no mic):
- missing file → defaults equal listener.py's constants, file created;
- round trip save → load gives equal settings;
- each validation rule has one test (bad phrase, bad hotkey, confidence 1.5, cooldown -1, duplicate phrase, empty
  list, broken JSON) with the expected error text and the broken file unchanged on disk;
- atomic save: a failure during write leaves the old file intact (simulate by making the temp write fail);
- a guard test that fails if any test resolves the real `%APPDATA%\VoiceCommands` path.

OUT OF SCOPE: several phrases in the recognizer (v0-03), tray, window, any change to recognition behaviour,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT".

RULES (ledger Standing rules + lessons L1–L5):
- Tests import the REAL libraries; no catch-all mocks.
- Cite the docs (URL or installed package path) for each NEW external API call (`keyboard.parse_hotkey`, `os.replace`).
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

Everything measured; repo untouched (HEAD `4aa24cb`, `git status` identical to baseline).

```
ITEM / TIER
v0-02 settings (NEW-CODE, no defect) · TIER 1 · KIND code

SYMPTOM
Not a defect — the config surface does not exist. MEASURED on HEAD 4aa24cb:
  py -3 -c "importlib.util.find_spec('settings')"            -> None
  py -3 -m pytest -q                                          -> "6 passed, 1 warning in 1.46s" EXIT=0 (baseline green)
  Listener(mic_device=0) / Listener(model_path="x")           -> TypeError: unexpected keyword argument (both)
  listener.Model patched to record its argument, listener.MODEL_PATH="C:\no-such-model-dir",
    Listener(audio_source=iter([b""])).run()                  -> Model() called with: C:\no-such-model-dir
  sd.RawInputStream patched to record kwargs, listener.MIC_DEVICE=123, _open_source(...)
                                                              -> device=123, samplerate=16000
  discord_clip_voice.PHRASE is listener.PHRASE                -> True
  %APPDATA%\VoiceCommands                                     -> does not exist (ls fails)

ROOT CAUSE
The whole configuration is compile-time module state, read through module globals, so neither the console
wrapper nor a future window can vary it per run. MEASURED (grep + the probes above):
  listener.py:35-40  PHRASE/HOTKEY/MIN_CONFIDENCE/COOLDOWN_SEC/MODEL_PATH/MIC_DEVICE module constants
  listener.py:68-69  constructor takes phrase/hotkey/confidence/cooldown as defaults, but not model_path/mic_device
  listener.py:85     `model = ... else Model(MODEL_PATH)`          <- global, proven by the recorded call above
  listener.py:132    `dtype="int16", channels=1, device=MIC_DEVICE` <- global, proven (device=123)
  discord_clip_voice.py:21 `from listener import PHRASE`, :25 `Listener()` (no arguments), :36 prints that global
Only tests pass per-run values (tests/test_listener.py:58, :129). No settings.json anywhere; APPDATA dir absent.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- New `settings.py`: dataclass `Command` (frozen) + `Settings`; defaults built FROM listener's constants
  (`from listener import PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC, MODEL_PATH, MIC_DEVICE`) so the numbers
  exist once. `default_path()` = `os.path.join(os.environ["APPDATA"], "VoiceCommands", "settings.json")` and is the
  ONLY place that touches APPDATA; `load(path=None)`/`save(settings, path=None)` call it only when path is None.
- Field order must deviate from the item's literal signature: `version: int = 1` before a required `commands` is a
  dataclass error — MEASURED `TypeError: non-default argument 'commands' follows default argument` (and a plain
  `= []` gives `ValueError: mutable default ... use default_factory`). Use `commands: list[Command] =
  field(default_factory=default_commands)` after `version`, or `@dataclass(kw_only=True)`.
- Two measured traps to build in: (a) `path` arrives as `pathlib.Path` from tmp_path, `path + ".tmp"` raises
  `TypeError: unsupported operand type(s) for +: 'WindowsPath' and 'str'` (4 of my probe tests died on it) — use
  `os.fspath(path)`; (b) `keyboard.parse_hotkey` accepts non-strings, so validate `isinstance(str)` FIRST —
  MEASURED `parse_hotkey(5) -> (((5,),),)`, `True -> (((True,),),)`, `["alt","c"] -> ok`; `""`, `"alt+"`,
  `"alt+nope"` -> ValueError. Cite `C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\keyboard\__init__.py:328`
  (`def parse_hotkey`) and `:298 key_to_scan_codes` (raises the ValueError), package 0.13.5.
- `save`: temp file in the same folder (`os.fspath(path) + ".tmp"`), `json.dump(..., indent=2)` UTF-8, flush+fsync,
  `os.replace(temp, path)`, `finally` removes a leftover temp. `os.replace` semantics:
  https://docs.python.org/3/library/os.html#os.replace — MEASURED: failed `os.replace("missing.tmp","target.json")`
  -> FileNotFoundError and target still `{"old":1}`; successful replace -> new content, temp gone.
- Error text format to pin: `"commands[{i}]: <reason>"` (phrase / hotkey / min_confidence / cooldown / duplicate,
  duplicate names the first index). When EVERY entry is dropped, the per-entry line is followed by the empty-fallback
  line (MEASURED on a prototype: 2 lines, commands fall back to the default command, user file byte-identical).
  Broken JSON -> exactly 1 line naming the path; the file is never rewritten (only the missing-file branch writes).
- `listener.py`: add ONLY `mic_device=MIC_DEVICE, model_path=MODEL_PATH` to `__init__`, then `Model(self.model_path)`
  at :85 and `device=self.mic_device` at :132. Recognition code untouched; conftest's `MODEL_PATH` import still works.
- `discord_clip_voice.py`: `main()` calls `load()`, prints each error once, builds the Listener from `commands[0]` +
  `mic_device`/`model_path`. Add a pure `build_listener(settings)` mapper (assertable with a real Settings, no mock)
  and `main(settings_path=None)` so a test can point at tmp_path.
- REGRESSION: `test_settings_REG_defaults_written_when_missing` in `tests/test_settings.py` — missing file -> defaults
  equal listener.py's constants + file created; run `py -3 -m pytest -q` from repo root. PRE-FIX MODE (MEASURED on a
  `git archive HEAD` copy in %TEMP% with a probe test): collection `ImportError ... ModuleNotFoundError: No module
  named 'settings'`, EXIT=2 — the same "NEW-CODE: before did not build" verdict v0-01 got
  (v0-01…-r/04-failbefore.result.md). Other pins: round trip, each rule, atomic-failure leaves the old bytes and no
  `*.tmp` in tmp_path, unknown keys ignored + version kept, autouse `no_appdata` fixture monkeypatching
  `settings.default_path` (prototype run left `%APPDATA%\VoiceCommands` absent after 11 tests).
- Must stay green: the 6 existing tests in `tests/test_listener.py` (conftest autouse guard included). This is the
  only suite. Working prototype for reference: `%TEMP%\preV02\settings.py` (11 probe tests, 10 green; the 1 red was a
  wrong probe expectation, the design emits 2 error lines as above).

ALTERNATIVES CONSIDERED
1. Move the constants into `settings.py` and have `listener.py` import them (one home for defaults). Rejected: the
   item fixes the direction ("read FROM listener.py's constants") and it would make the frozen recognition module
   depend on the settings layer; also measured: `import listener` costs 0.59 s (vosk+sounddevice), which `settings`
   now pays once at startup either way.
2. Keep `Listener()` globals and write the file without new constructor args (assign attributes after construction).
   Rejected: instance attributes are the public seam the tray/window will use; assigning globals after construction
   is untestable without monkeypatching module state.
3. Flat single `Command` now, list in v0-03. Rejected: roadmap v0.2/I4 fix the list format; a later migration would
   rewrite the file format and these tests.

RISK / BLAST RADIUS
- Only `Listener.__init__` + the two global reads change; the grammar string, confidence/cooldown comparisons, the
  8000-frame 16 kHz int16 mono stream and the model directory are untouched. `Start.bat`/startup files untouched.
- First real run creates `%APPDATA%\VoiceCommands\settings.json` (outside the repo) — intended by the item; a write
  failure on that branch should return defaults + one error, never raise, so the app still starts.
- `settings.py` importing `listener` means importing the settings layer loads vosk+sounddevice (0.59 s measured, no
  threads, no model). If a later UI must be light, that import is the cost to revisit.
- MUST NOT change: recognition decisions, `vosk-model-small-en-us-0.15/`, the `.bat` files, `.forge/**`, `CLAUDE.md`.

QUESTION FOR ARCHITECT
Approve the dataclass signature deviation `Settings(commands: list[Command] = <defaults>, version: int = 1,
mic_device: int | None = None, model_path: str = MODEL_PATH)` (or `kw_only=True`) — the item's literal order
(`version: int = 1` before a required `commands`) cannot compile, measured `TypeError: non-default argument
'commands' follows default argument`?

## LESSONS PROPOSED
- `keyboard.parse_hotkey` accepts non-strings: `5`/`True` become raw scan codes and a list is accepted (measured), so a
  hotkey validator must reject non-`str` BEFORE calling it; `""`,`"alt+"`,`"alt+nope"` do raise ValueError. (v0-02)
- pytest `tmp_path` is a `pathlib.Path`: `path + ".tmp"` raises TypeError (measured, 4 probe tests); `os.fspath()` first. (v0-02)
- A dataclass field with a default may not precede a required one (`TypeError: non-default argument ... follows default
  argument`), and `= []` gives `ValueError: mutable default ... use default_factory` (measured). (v0-02)
- NEW-CODE items: pre-fix is a collection `ModuleNotFoundError` for the new module (measured EXIT=2 on a `git archive`
  copy) and the runner already grades that "fail-before ok (NEW-CODE: before did not build)" — v0-01 precedent.
```

## Gate 1 decision (Architect)

APPROVE — signature deviation accepted: `commands: list[Command] = field(default_factory=default_commands)` after `version`, or `@dataclass(kw_only=True)`. Either form is fine. This is not a re-scope.

Notes for the builder:
- **APPDATA guard.** The autouse `no_appdata` fixture must make `settings.default_path` raise, so the test fails. It must not redirect silently. That turns it into the guard test the item asks for. Also pin that `main(settings_path=None)` stays covered by the guard.
- **Phrase rule.** After the strip check, reject runs of more than one space. Vosk returns single-spaced text, so a phrase like `"a  b"` can never match.
- **Number rules.** Reject `bool` for `min_confidence` and `cooldown_sec`, because `True` is an `int` in Python. NaN fails the range check already; keep it that way.
- **Top-level shape.** A JSON top level that is not an object, or a `commands` value that is not a list, counts as a broken file. The result is defaults plus one error, and the file stays unchanged.
- **Wrong-type `mic_device` or `model_path`.** Use the default for that field and add one error line. Do not raise, and do not rewrite the file.
- **Atomic-save test.** Make the real temp write fail, for example by patching `json.dump` in `settings` to raise. Then assert the old bytes are on disk and no `*.tmp` file is left.
- **`build_listener` test.** Build a real `Listener` and assert its attributes. Construction must not load the model or open the mic (`Model` is loaded in `run()`).
- **Lessons.** The 4 proposed lessons are fine for the Architect to file. The builder must not edit `.forge/**` or `CLAUDE.md`; put docs under "DOCS FOR ARCHITECT".

Recommendation: let the builder start now and follow the notes above.