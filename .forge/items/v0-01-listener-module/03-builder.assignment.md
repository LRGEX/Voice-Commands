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

ITEM: v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py (queue events, injectable key sender) + equivalence test on real Vosk
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: ledger Roadmap v0.1 + Decisions 2026-12-04 "Architecture" (user "approved") + Design intake I5 (user "Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The whole app is one script, `discord_clip_voice.py`: `main()` opens the mic, runs the Vosk loop and calls
`keyboard.press_and_release` directly. The UI (tray + window, later items) needs the loop as a module that runs in a
worker thread, reports what happens as events, and can be stopped. There are no tests at all yet.

SCOPE (this item only):
1. New `listener.py` holding the recognition loop MOVED AS-IS: same model path, same grammar
   `json.dumps([PHRASE, "[unk]"])`, `SetWords(True)`, 16000 Hz, int16 mono, blocksize 8000, same confidence rule
   (min of the per-word `conf` >= MIN_CONFIDENCE), same cooldown rule (`now - last_fire > COOLDOWN_SEC`). The
   recognition behaviour must not change by one decision. Settings stay the current constants (settings.json is v0.2).
2. Seams the UI needs, nothing more:
   - the key sender is injected (default = `keyboard.press_and_release`); tests NEVER send real keystrokes;
   - the audio source is injectable (default = the `sounddevice.RawInputStream` mic as today; tests feed WAV bytes);
   - events go to a `queue.Queue` as plain data: listening, triggered (phrase, confidence), ignored (phrase,
     confidence, reason: low-confidence | cooldown), stopped, error (message);
   - a stop mechanism (e.g. `threading.Event`) so a thread can end the loop cleanly; `run()` can be called on a
     `threading.Thread`.
3. `discord_clip_voice.py` keeps working from `Start.bat` exactly as today (console prints unchanged in meaning,
   Ctrl+C quits): it becomes a thin wrapper over `listener.py`. Do not touch `Start.bat` or the startup `.bat` files.
4. pytest scaffold: `tests/` folder, `requirements-dev.txt` (pytest), and `pytest.ini` or `pyproject.toml` only if
   needed. TEST-CMD runs from the repo root with `py -3` (Python 3.12, vosk/sounddevice/keyboard already installed).
5. Equivalence tests on the REAL Vosk model in `vosk-model-small-en-us-0.15/` (no fake recognizer):
   - fixture WAVs (16 kHz, mono, int16) generated ONCE with Windows TTS (System.Speech, voice "Microsoft Zira
     Desktop") and committed under `tests/fixtures/`, plus the small generator script used to make them:
     (a) "discord clip that" → exactly one triggered event, the injected sender called once with "alt+c";
     (b) an unrelated English sentence → no trigger;
     (c) the phrase twice inside the cooldown → one trigger + one ignored(cooldown);
     (d) MIN_CONFIDENCE raised above the measured confidence → ignored(low-confidence), sender not called.
   - measure and write in the result the confidence Vosk gives the TTS phrase; if TTS cannot reach 0.90, say so
     with the number — do NOT lower MIN_CONFIDENCE in product code (test (a) may set the threshold for the test run).
   - a stop test: the loop ends within 2 s after the stop event, and emits `stopped`.

OUT OF SCOPE: settings.json, multiple phrases, tray, window, pythonw, any change to the grammar, threshold or
cooldown values, any change to `vosk-model-small-en-us-0.15/` (protected).

RULES (ledger Standing rules, anti-hallucination):
- Tests import the REAL vosk; no catch-all mocks. A fake audio source is a plain bytes iterator.
- Cite the docs (URL or installed package path) for each NEW external API call (e.g. System.Speech for the
  fixture generator, any vosk method not already used in `discord_clip_voice.py`).
- Never run the real mic listener or send real keys during tests; a running user listener may be active on this PC.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)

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

Repo untouched (only runner-owned files). Here is the gate packet.

```
ITEM / TIER
v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py · TIER 1 (code, new code)

SYMPTOM
Needed refactor, not a defect — confirmed by reading the tree: the whole app is `discord_clip_voice.py`
(65 lines: constants 27–31, loop 43–68) and there is no `tests/`, no `listener.py`, no dev requirements
(`ls` + `git ls-files` = 7 files). Current TEST-CMD state: `py -3 -m pytest -q` in an empty dir → exit 5
(no tests). Nothing to reproduce.

ROOT CAUSE
Not a bug; the blocking audio read is the one thing that makes the requested stop seam impossible AS-IS.
MEASURED, `discord_clip_voice.py:54`: `if not rec.AcceptWaveform(audio.get()):` — `Queue.get()` with no
timeout. Repro (temp, same loop shape): stop Event set after 0.1 s → `thread alive after 2s: True | loop
exited: False`. So "ends within 2 s after the stop event" requires a timed read; that is the only
behavioural edit the loop needs (a timeout never drops a chunk: `Empty` → loop again).
MEASURED fixture facts on the REAL model (temp dir, absolute MODEL_PATH, exact grammar/SetWords/blocksize):
 Zira "discord clip that" → one Result only: {"conf":1.0,"word":"discord"},{"conf":1.0,"word":"clip"},
 {"conf":1.0,"word":"that"}, text='discord clip that', min conf 1.0 (NOT below 0.90 → no threshold change;
 test (d) must set a threshold >1.0, e.g. 1.01 — 0.95/0.99 would pass and the test would fail)
 unrelated "the weather is nice today" → Result text='that [unk]' (final '[unk]'): the grammar emits a
 partial phrase, so the strict `text != PHRASE` check at :58 is load-bearing, not cosmetic.
 phrase+wav+silence+wav → exactly 2 Results, each text='discord clip that' min conf 1.0 → test (c) is sound.
 Zira output is 16 kHz/mono/int16 (wave: ch1 sr16000 sw2, 32160 frames), 46-byte header.
 Model load 0.49 s per instance → session-scoped fixture keeps the suite ~3 s.
 Scaffold mechanics MEASURED in a repo-shaped temp copy (`-m pytest` puts the repo root on sys.path):
 `import listener` from `tests/test_*.py` works with no conftest, exit 0; pytest leaves `.pytest_cache/`
 at rootdir, which is NOT in .gitignore (only `.forge/runner.local.json`, the model, `__pycache__/`).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. `listener.py`, new: constants moved verbatim from :27–31 (same names/values, relative MODEL_PATH);
   `class Listener` with ctor seams, defaults = today: `send_key=keyboard.press_and_release`,
   `audio_source=None` (default = private mic source: `sd.RawInputStream(16000, blocksize=8000, int16,
   channels=1, device=MIC_DEVICE, callback=on_audio)` + queue, bytes exactly as `on_audio`), `events=queue.Queue()`,
   `stop_event=threading.Event()`, plus `min_confidence/cooldown_sec/phrase/hotkey` defaulting to the constants
   (test (d) needs the raised threshold; v0.2 needs the same seam).
2. `run()` keeps: grammar `json.dumps([PHRASE,"[unk]"])`, `SetWords(True)`, `Result()` ONLY when
   `AcceptWaveform` is True (no FinalResult — it would add a second decision), skip when `text != PHRASE or
   not words`, `conf = min(w["conf"])`; then split :62 into equivalent guards — `conf < MIN` → ignored("low-confidence"),
   `now - last_fire <= COOLDOWN_SEC` → ignored("cooldown"), else `send_key(HOTKEY)`, `last_fire = now`, triggered.
   Read with a timeout (e.g. `queue.get(timeout=0.25)`) and emit `stopped` in `finally`; injected source
   exhaustion = same path. Emit `listening` after the source is open, `error(message)` on exception.
3. `discord_clip_voice.py` → thin wrapper: Listener in a Thread with all defaults, main thread drains `events`
   and prints today's three lines unchanged in meaning, Ctrl+C sets the stop event + join. No thread at import.
4. `tests/fixtures/make_fixtures.ps1` (System.Speech, Zira, 16k/mono/int16) + committed `phrase.wav`,
   `other.wav`, `phrase_twice.wav` (phrase + silence + phrase). Docs cited by the builder: System.Speech
   (learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer.setoutputtowavefile) and the
   installed vosk package `vosk/__init__.py` (Result/FinalResult — already used in the current script).
5. `.gitignore` += `.pytest_cache/`; `requirements-dev.txt` = `pytest`; update CLAUDE.md "Files"/"Settings"
   lines (2 lines) so the handoff doc doesn't point at a loop that moved.
REGRESSION (KIND: code) `tests/test_listener.py`: `test_trigger_on_tts_phrase` (exactly 1 triggered, sender
called once with "alt+c"), `test_unrelated_sentence_no_trigger`, `test_second_phrase_within_cooldown_ignored`
(1 triggered + 1 ignored/cooldown), `test_low_confidence_ignored` (min_confidence=1.01 → ignored/low-confidence,
sender not called), `test_stop_ends_loop_and_emits_stopped` (infinite silence source, stop set, finished <2 s,
`stopped` last). Run from repo root: `py -3 -m pytest -q`. Pre-fix these fail at `import listener`
(ModuleNotFoundError — a new module, and the runner config lists that pattern as a load error), so no
assertion-level pre-fix failure exists; see QUESTION. Existing suites to keep green: none (this is the repo's
first test suite). Non-test checks: `py -3 -c "import discord_clip_voice"` must not start a thread or open the mic.

ALTERNATIVES CONSIDERED
- Keep `main()` in `discord_clip_voice.py` and import it from the UI. Rejected: no stop/events seam, and the UI
  would import a script-named entry point; the item's architecture puts the loop in `listener.py`.
- Keep the blocking `queue.get()` and stop by closing/aborting the sounddevice stream or by pushing a sentinel
  chunk. Rejected: MEASURED that the blocked get never returns (thread alive after 2 s); closing the stream from
  another thread doesn't unblock it, and a sentinel couples every caller to the audio queue.
- Drive `FinalResult()`/partials to get results without endpoints (lower latency). Rejected: extra decisions =
  behaviour change; AS-IS means Result-on-endpoint only.

RISK / BLAST RADIUS
Only caller today: `discord_clip_voice.py` (grep over *.py/*.bat/*.md — no other references). Must NOT change:
grammar list, SetWords, 16000/8000/int16/mono/device, min-of-conf, strict `> COOLDOWN_SEC`, model path.
Splitting the combined branch is logically equivalent, but it makes the ignored *reason* order a choice
(confidence first is natural: today both cases print the same line). Default `send_key` presses a REAL key: a
test that forgets to inject would fire Alt+C on the desktop while the user's own listener may be running — the
tests must always inject. `keyboard`/`sounddevice` import at listener import time is safe (no hook, no stream).
".pytest_cache/" untracked at rootdir is a tree-dirt hazard for the runner if not ignored. Error handling turns a
sender exception into an event instead of a crash — the one deliberate behaviour change (required by the error seam).

QUESTION FOR ARCHITECT
The item's generic rule "REGRESSION fails on current code by assertion (not a load/import error)" cannot hold
for a NEW module: before the fix `import listener` raises ModuleNotFoundError (the runner config's
`loadErrorPatterns` accepts it). Accept that named pre-fix failure, or require the L18 guard
(try/except ImportError → `AssertionError("listener.py missing")`) so fail-before reports an assertion instead?

## LESSONS PROPOSED
- Zira TTS against the real small model gives conf exactly 1.0 for "discord clip that" (all 3 words), so a
  threshold-raised test must use >1.0 (1.01); 0.95–0.99 would pass and prove nothing. Unrelated speech yields
  `that [unk]`, so the strict full-text equality check stays.
- The as-is loop's blocking `queue.get()` cannot honour a stop Event (thread still alive after 2 s): the audio
  read needs a timeout, and the 2 s stop test is what pins it.
- `py -3 -m pytest` from the repo root leaves `.pytest_cache/` (not gitignored) untracked; `-m` is also what puts
  the repo root on sys.path, so `import listener` works with no conftest. [runner] The untracked cache dir can
  dirty the runner's before/after tree comparison.
```

## Gate 1 decision (Architect)

APPROVE — plan accepted with the binding notes below; no re-scope.

Notes (binding on the builder):
1. **Pre-fix failure question.** Accept `ModuleNotFoundError: listener` as the named pre-fix failure. Do not add the ImportError guard that turns it into an AssertionError (the request calls it the "L18 guard"). The module is new, so an import failure is the honest pre-fix state.
2. **The stop test must run the timed read.** An infinite silence iterator never blocks, so it does not prove the timed `get` works. Use one read path for the mic and for the test sources: the loop calls `get(timeout=…)` on a queue, and each source puts chunks into that queue. In the stop test, use a source that sends no chunks. Then assert that the loop ends within 2 s and that `stopped` is the last event. A source with no more chunks must end the loop through the same `stopped` path.
3. **Model seam.** The session-scoped model fixture needs a `model` constructor parameter: `None` means `Model(MODEL_PATH)`, loaded inside `run()`. Keep `MODEL_PATH` relative, as today.
4. **Trailing silence.** Each fixture WAV must end with enough silence for Vosk to detect the end of speech. Only then does `AcceptWaveform` return True and give a `Result()`. Do not use `FinalResult()`.
5. **Error path.** After an `error` event, end the loop and emit `stopped`. Do not continue listening. Today the script also stops on an exception. The wrapper exits after `stopped`.
6. **Order of the ignore checks.** Check confidence first, then cooldown. Keep the cooldown rule strict (`>`). The wrapper prints the same "Heard it but ignored" line for both reasons.
7. **Guard against real keys and the real mic.** Add an autouse fixture in `tests/conftest.py`. It replaces `keyboard.press_and_release` and `sounddevice.RawInputStream` with functions that raise AssertionError. Then a test that forgets to inject a fake fails and cannot press Alt+C or open the mic. Use the real libraries everywhere else.
8. **Allowed extras.** These are allowed as housekeeping, not as a re-scope:
   - add `.pytest_cache/` to `.gitignore`;
   - create `requirements-dev.txt`;
   - update the 2 lines in the `CLAUDE.md` "Files" section.

   Do not touch any `.bat` file or the model folder.
9. **Doc citations.** Cite the docs for each new external API call: the System.Speech URL and the installed path of `vosk/__init__.py`.
10. **Lessons.** Accept the 3 proposed lessons. Reword lesson 2: the stop test pins the timed read only if it follows note 2.

Recommendation: Run the builder with notes 2 and 7 as hard requirements. Have the auditor check both.