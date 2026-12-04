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

ITEM: v0-01-listener-module-r (re-run of v0-01-listener-module) — v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py (queue events, injectable key sender) + equivalence test on real Vosk
Architect: no PRE-FIX — escalation class "builder diff touches forbidden path: CLAUDE.md" does not prove the code wrong; add PRE-FIX: escalated/v0-01-listener-module by hand if the record code is the true pre-fix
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

FORBIDDEN PATHS (runner-enforced; the first run escalated on this): the builder must NOT edit `CLAUDE.md` or anything
under `.forge/`. Gate 1 note 8's third bullet ("update the 2 lines in the CLAUDE.md Files section") of the first run is
VOID. Put the proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT"; the Architect applies it after accept.
`.gitignore` (add `.pytest_cache/`) and `requirements-dev.txt` stay allowed.

RULES (ledger Standing rules, anti-hallucination):
- Tests import the REAL vosk; no catch-all mocks. A fake audio source is a plain bytes iterator.
- Cite the docs (URL or installed package path) for each NEW external API call (e.g. System.Speech for the
  fixture generator, any vosk method not already used in `discord_clip_voice.py`).
- Never run the real mic listener or send real keys during tests; a running user listener may be active on this PC.

RE-RUN (created by `run.ts rerun`): re-run of v0-01-listener-module, escalated — builder diff touches forbidden path: CLAUDE.md
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v0-01-listener-module/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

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

```
ITEM / TIER
v0-01-listener-module-r (re-run of v0-01-listener-module) · TIER 1 · KIND code · NEW-CODE true

SYMPTOM
not reproduced as a code defect: the escalation class is "builder diff touches forbidden path: CLAUDE.md".
MEASURED on a `git archive escalated/v0-01-listener-module` copy in %TEMP%:
  py -3 -m pytest -q   ->  "6 passed, 1 warning in 1.45s"  EXIT=0
  record diff vs dev (excluding .forge) = 11 paths, only CLAUDE.md is forbidden:
    M .gitignore  M CLAUDE.md  M discord_clip_voice.py  A listener.py  A requirements-dev.txt
    A tests/conftest.py  A tests/test_listener.py  A tests/fixtures/{make_fixtures.ps1,other,phrase,phrase_twice}.wav
Equivalence check, MEASURED: I ran the ORIGINAL `dev:discord_clip_voice.py` `main()` (fake RawInputStream replaying the
same WAVs) and the record `Listener` on all three fixtures — identical decisions:
  phrase.wav      old: "Clipped! (confidence 1.00)" keys=['alt+c'] | new: listening, triggered(1.0), stopped  keys=['alt+c']
  other.wav       old: no print, keys=[]                        | new: listening, stopped                    (text='that [unk]')
  phrase_twice    old: 1 Clipped + 1 "Heard it but ignored"      | new: triggered(1.0), ignored(reason='cooldown')
Vosk confidence for the TTS phrase = 1.0 (min per-word conf, text 'discord clip that') — well above 0.90, no threshold change needed.

ROOT CAUSE
Process violation, not a code fault (MEASURED). The record builder edited `CLAUDE.md` (record CLAUDE.md:11-12, the two
"Files" lines of gate-1 note 8 bullet 3, which the re-run item declares VOID), and nothing else is wrong.
Recognition decisions are preserved exactly, line for line:
  dev discord_clip_voice.py:46 vs listener.py:87  `KaldiRecognizer(model, 16000, json.dumps([PHRASE, "[unk]"]))` + SetWords(True):88
  dev :62 `conf >= MIN_CONFIDENCE and now - last_fire > COOLDOWN_SEC` == listener.py:109 `conf < min_confidence` -> ignore
        low-confidence, then :113 `now - last_fire <= cooldown_sec` -> ignore cooldown (same strictness, same order, confidence first)
  mic stream identical: dev :50 blocksize=8000 == listener.py:131 MIC_BLOCKSIZE=8000, 16000 Hz, int16, mono, device=MIC_DEVICE
Only new decision is the timed read `audio.get(timeout=READ_TIMEOUT=0.25)` (listener.py:97) — gate-1 note 2 required it.
  MEASURED: cannot drop audio (fires only when the queue is empty); stop latency 0.29 s, `alive=False`, events ['listening','stopped'].
Fixtures provenance MEASURED: rerunning the committed `tests/fixtures/make_fixtures.ps1` in the temp copy reproduced all three
WAVs BYTE-IDENTICAL (cmp clean), headers 16000 Hz / 1 ch / 2 bytes, 2.76 s / 2.86 s / 5.37 s.
PRE-FIX, MEASURED: dev HEAD 3e78a61 + the new tests -> "ImportError while loading conftest ... ModuleNotFoundError: No module
named 'listener'", EXIT=4, 0 tests collected (exactly what gate-1 note 1 accepted). The record branch cannot be the pre-fix: it is green.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- Re-apply ONLY the 11 non-`.forge` paths from 597ccd2 onto current dev; drop the CLAUDE.md hunk; do NOT merge or
  `git checkout` the escalated branch — `git diff dev escalated/v0-01-listener-module` also reports 15 `D .forge/...`
  paths (it was cut from 13c8d43), so a wholesale apply would delete the current item folders and dirty `.forge/`.
- Files: `listener.py` (new, the loop as measured), `discord_clip_voice.py` (thin wrapper: thread + event prints +
  Ctrl+C -> stop_event/join), `tests/conftest.py` (autouse guard: keyboard.press_and_release + sd.RawInputStream raise
  AssertionError; session `Model` fixture), `tests/test_listener.py`, `tests/fixtures/*`, `requirements-dev.txt`, `.gitignore`.
- REGRESSION: `test_ITEM01_REG_trigger_on_tts_phrase` in `tests/test_listener.py` (phrase -> exactly one triggered, sender
  called once with "alt+c"); RADIUS: the other 5 pins in the same file (unrelated, cooldown, low-confidence at 1.01,
  stop <2 s + `stopped` last, wrapper import starts no thread). Run: `py -3 -m pytest -q` from repo root.
- Must stay green: this is the ONLY suite (dev has no tests); pre-fix mode is the conftest ModuleNotFoundError above.
- Leave the proposed CLAUDE.md wording (record CLAUDE.md:11-12) in the result under "DOCS FOR ARCHITECT" — not in the commit.

ALTERNATIVES CONSIDERED
1. Keep the loop in `discord_clip_voice.py` and let the UI import that module. Rejected: the ledger "Architecture (user
   approved)" names `listener.py`/`app.py` as the app's modules, and the script's `main()` still opens the mic directly.
2. Callback/observer API instead of a `queue.Queue`. Rejected: the same decision says "queue only, no cross-thread calls"
   (Tk main thread), and a queue is the one seam the tray and window both need.
3. Keep the old script and parse its stdout from the UI. Rejected: no clean stop, no injectable sender, text parsing.

RISK / BLAST RADIUS
- `Start.bat` and the startup `.bat`/`.vbs` stay untouched and keep launching `discord_clip_voice.py`; nothing else in the
  repo calls `keyboard`/`sd` (git grep: only the old script). A user listener already running is unaffected until restart.
- Behaviour change accepted by gate-1 note 5: an exception inside the loop now prints "Error: ..." and exits 0, where the old
  script dumped a traceback with a non-zero exit. Everything else (prints, thresholds, grammar, model path, 8000-frame blocks) is identical.
- MUST NOT change: the recognition decisions, the grammar string, MIN_CONFIDENCE/COOLDOWN values, MODEL_PATH, the `.bat` files,
  `vosk-model-small-en-us-0.15/`. The injected-source path adds a daemon feeder thread; unused with the real mic (callback path).

QUESTION FOR ARCHITECT
Confirm PRE-FIX = dev HEAD `3e78a61` (the record branch cannot be the pre-fix: 6 tests pass there, measured) — i.e. do not
hand-set PRE-FIX to `escalated/v0-01-listener-module`?

## LESSONS PROPOSED
- [runner] An item escalated ONLY for a forbidden path has no code defect: measure the escalated branch's suite (here 6 passed) and that
  green result IS the answer that the re-run's PRE-FIX stays at the base branch.
- An escalated branch cut from an older dev commit makes `git diff dev <branch>` list the newer `.forge/...` files as `D` (15 here):
  re-apply the non-`.forge` paths only; a merge/checkout deletes the live item folders.
- `tests/fixtures/make_fixtures.ps1` reproduces the committed WAVs byte-for-byte (system TTS is deterministic) — fixtures can be
  re-derived and audited, not just trusted.
```

## Gate 1 decision (Architect)

APPROVE — PRE-FIX stays at dev HEAD 3e78a61; no re-scope.

Notes (binding on the builder):
1. **PRE-FIX answer.** Yes. The PRE-FIX is dev HEAD `3e78a61`, where the conftest import fails with `ModuleNotFoundError: listener` (EXIT=4). Do not set PRE-FIX to `escalated/v0-01-listener-module`. That branch is green, so it cannot show the failure.
2. **How to apply.** Copy only the 11 non-`.forge` paths from 597ccd2 onto dev. Do not merge, check out or wholesale-apply the escalated branch. Before you commit, run `git status`. It must show no change to `CLAUDE.md` and no deleted or changed file under `.forge/`.
3. **First gate-1 notes still apply.** Notes 1, 2, 3, 4, 5, 6, 7, 9 and 10 of `.forge/items/v0-01-listener-module/02-gate1.decision.md` stay binding. In note 8, only the `.gitignore` and `requirements-dev.txt` bullets stay. The `CLAUDE.md` bullet is VOID.
4. **Single read path.** The mic callback and the test feeder thread must both put chunks into the same queue. The loop must read only through `get(timeout=READ_TIMEOUT)`. The auditor checks this against note 2.
5. **Docs.** Put the proposed `CLAUDE.md` "Files" wording in the result under "DOCS FOR ARCHITECT". The Architect applies it after accept.
6. **Lessons.** Accept all 3 proposed lessons. Lesson 1 is tagged `[runner]` and goes to the runner lessons.

Recommendation: Run the builder now. Have the auditor check the `git status` from note 2 and the single read path from note 4.