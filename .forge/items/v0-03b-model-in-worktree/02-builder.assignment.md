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

ITEM: v0-03b model in worktree — the test `model` fixture finds the gitignored Vosk model from any git worktree of this repo, so the runner's fail-before runs are real
TIER: 0
KIND: code
NEW-CODE: true
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured, v0-03 auditor + 04-failbefore.result.md):
`vosk-model-small-en-us-0.15/` is gitignored, and `tests/conftest.py:46-48` loads `Model(MODEL_PATH)` with the
relative path. The runner's fail-before runs the suite in a temporary `git worktree` at the pre-build commit; that
worktree has no model folder, so every model test dies in the fixture ("Failed to create a model"). Fail-before then
counts that as "the test fails before the fix", which proves nothing about the bug (lesson L13).

SCOPE:
1. A small resolver used ONLY by the tests (e.g. `tests/model_path.py` or a function in `tests/conftest.py`):
   - if `MODEL_PATH` (relative to the repo root of the current checkout) exists → use it (today's behaviour);
   - else find the MAIN checkout with `git rev-parse --git-common-dir` (its parent folder is the main repo root) and use
     `<main root>/vosk-model-small-en-us-0.15` when it exists;
   - else fail with a clear message naming both paths tried.
   Cite the git docs for `--git-common-dir`.
2. The `model` fixture uses the resolver. Product code (`listener.py`, `settings.py`) is NOT changed.
3. Tests of the resolver with REAL git in `tmp_path`: (a) a repo with the model folder → that path; (b) a `git worktree`
   of a repo whose MAIN checkout has a (dummy, empty-dir) model folder and the worktree does not → the main path;
   (c) neither → the clear error. Use a dummy directory for the model in these tests; do not copy the real model.
4. Prove it by hand once and write the result: create a temporary `git worktree` of THIS repo at HEAD outside the
   repo folder, run `py -3 -m pytest -q` in it → all tests pass using the main repo's model; then remove the worktree
   (`git worktree remove`) and confirm `git worktree list` shows only the main checkout.

OUT OF SCOPE: product code, the model folder itself (protected), runner config.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. Put proposed CLAUDE.md wording in
the result under "DOCS FOR ARCHITECT".

RULES: real git, no mocks of git; never run the real mic listener or send real keys; lessons L1–L13.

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
- L10 Vosk silently drops grammar words the model does not know (log: `Ignoring word missing in vocabulary`); the
  phrase then decodes as `[unk] …` and never fires. `Model.vosk_model_find_word(word)` returns -1 for an unknown word.
  (v0-03)
- L11 `settings.load` rejects min_confidence > 1, so a low-confidence test builds `Command(...)` in code (threshold
  1.01, L1); the JSON validator stays the only gate for user files. (v0-03)
- L12 Cooldown is wall-clock, but WAV fixtures are fed faster than real time: pin cooldown semantics with events
  ("B fires", "A twice → one ignored(cooldown)"), never with a claimed real-time gap. (v0-03 auditor)
- L13 Fail-before runs in a worktree WITHOUT the gitignored Vosk model: a model test there dies in the `model` fixture
  ("Failed to create a model"), which is NOT proof the test catches the bug. Fixed by v0-03b (model resolved from the
  main repo) + `failBefore.loadErrorPatterns`. (v0-03 auditor)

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

Repo untouched (`git status` identical to before I started). Packet:

```
ITEM / TIER
v0-03b model in worktree · TIER 0 · KIND code (NEW-CODE: true)

SYMPTOM            MEASURED. Pre-fix suite in a worktree at HEAD (df82a2c) with no model folder:
                   `py -3 -m pytest -q` -> "40 passed, 1 warning, 13 errors in 0.87s", exit 1,
                   13 errors = "Exception: Failed to create a model" (2 mention lines each, grep=26).
                   Ran twice: `git archive HEAD | tar -x` copy and a real `git worktree` of a local
                   clone (both in OS temp; project repo never written).

ROOT CAUSE         MEASURED:
                   1. tests/conftest.py:46-48 `return Model(MODEL_PATH)` with the CWD-relative
                      listener.py:44 `MODEL_PATH = "vosk-model-small-en-us-0.15"`, gitignored
                      (.gitignore:4). A runner before-worktree (os.tmpdir/forge-failbefore-*/w) has
                      no such folder -> every model-fixture test dies in the fixture.
                   2. The mechanism the fix must use, measured with git 2.55.0.windows.3 in a real
                      linked worktree: `git rev-parse --git-common-dir` -> absolute
                      `<main>/.git` (from the worktree root AND a subdir); in the MAIN checkout it
                      prints `.git` (relative) -> join to the start dir. Parent = main root.
                      Docs: https://git-scm.com/docs/git-rev-parse#Documentation/git-rev-parse.txt---git-common-dir
                      (`--path-format=absolute` needs git >= 2.31).
                   3. The item as literally scoped (resolver under tests/) CANNOT be fail-before-tested:
                      fail-before copies every ADDED/CHANGED copy-rule test path into the before
                      worktree (failbefore.ts:352-360 `--diff-filter=AM`, :254-258 copyFileSync; rule
                      :314-322 = test/tests/__tests__/spec segment or `test_*.py`). pytest's default
                      python_files is a subset of that rule, so every collectible test file is copied
                      -> the fix is present pre-fix. MEASURED: a naive w/tests/model_path.py resolver
                      copied into the before worktree gave "56 passed", exit 0 = the runner's
                      "test cannot fail (REGRESSION-CMD passed at the pre-fix commit)" escalation.
                   4. With the resolver OUTSIDE tests/ (uncopied), the same before-tree fails:
                      exit 4, "ImportError while loading conftest 'tests/conftest.py' … from
                      model_locator import model_path / E ModuleNotFoundError: No module named
                      'model_locator'" -> names the project pattern `ModuleNotFoundError`
                      (.forge/runner.config.json failBefore.loadErrorPatterns) -> NEW-CODE:
                      "before did not build". The positive side was measured too: that worktree,
                      with the resolver, ran "56 passed" (model loaded from the main checkout).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS 1. NEW `model_locator.py` at the REPO ROOT (test support; nothing in
                   listener.py/settings.py imports it): `model_path(name, root=REPO_ROOT)`:
                   local `root/name` first (today's behaviour) -> else `git -C root rev-parse
                   --git-common-dir` (subprocess, timeout, relative output joined to root) -> its
                   parent -> `<main>/<name>` if it is a dir -> else FileNotFoundError naming every
                   path tried (dedupe: in the main checkout the two coincide).
                   2. tests/conftest.py: replace `Model(MODEL_PATH)` with `Model(str(model_path(MODEL_PATH)))`
                   (name still comes from listener.MODEL_PATH). No other conftest change.
                   3. NEW tests/test_model_path.py: real `git init`/`commit`/`worktree add --detach`
                   in tmp_path, dummy empty model dirs (never the real model):
                   `test_model_path_ROOT_uses_this_checkout`,
                   `test_model_path_ROOT_worktree_falls_back_to_main_checkout`,
                   `test_model_path_ROOT_missing_names_both_paths`.
                   REGRESSION: test_model_path_ROOT_worktree_falls_back_to_main_checkout ·
                   tests/test_model_path.py · `py -3 -m pytest -q` (repo root).
                   KIND code. NOTE: its pre-fix failure is the NEW-CODE load error of 4), not an
                   assertion — unavoidable (3) — see QUESTION.
                   4. Hand proof (SCOPE 4, builder, in THIS repo): `git worktree add --detach
                   <temp>/dcw-wt HEAD`, `py -3 -m pytest -q` there -> 56 passed; `git worktree
                   remove`; `git worktree list` shows only the main checkout. Measured on a clone:
                   56 passed, so the model really resolves across checkouts.
                   Must stay green: all 53 existing tests — tests/test_listener.py (5 use the
                   `model` fixture), tests/test_multi_command.py (8), tests/test_settings.py (40 of
                   the 53 run without the fixture). No new dependency.

ALTERNATIVES CONSIDERED 1. Keep `tests/model_path.py` as the item literally says (everything under
                   tests/): rejected — MEASURED "56 passed" in the before worktree, i.e. the runner
                   reports "test cannot fail" and escalates; the item becomes unlandable.
                   2. Add `failBefore.testPaths` to runner config so `tests/conftest.py` is not
                   copied: rejected — runner config is OUT OF SCOPE, and it changes the copy rule for
                   every future item's fail-before; the before-run would still fail by ImportError.
                   3. `pytest.skip` in the fixture when the model is absent: rejected — a skipped
                   before-run is exit 0 ("test cannot fail") and a genuinely missing model in the
                   main repo would silently skip 13 real tests.

RISK / BLAST RADIUS The session-scoped `model` fixture may now load a model from the main checkout;
                   every model test's behaviour is unchanged once loaded (measured: same 53 tests,
                   green). A stale model inside a worktree still wins (today's behaviour). Must NOT
                   change: recognition logic, key sending, settings validation, the conftest IO/
                   APPDATA guards, and `Model(MODEL_PATH)` semantics for non-worktree checkouts.
                   `model_locator.py` must never be imported by product code.

QUESTION FOR ARCHITECT Do you approve the resolver at the repo root (`model_locator.py`) instead of
                   `tests/model_path.py`? That is the only shape that keeps fail-before honest
                   (measured: in-tests/ = "test cannot fail" escalation), but it contradicts the
                   item's letter, and it also means the REGRESSION test's pre-fix failure is a named
                   ModuleNotFoundError (NEW-CODE "before did not build"), never an assertion.

## LESSONS PROPOSED
- [runner] fail-before copies ADDED/CHANGED test paths into the before tree (failbefore.ts:352-360, 254-258; rule :314-322 = test-dir segments or `test_*.py`), which covers every pytest-collectible file — so a fix living entirely under `tests/` makes the before-run PASS ("test cannot fail"). Put the helper in a non-test path; the before-run then fails with a NAMED ModuleNotFoundError. Evidence: v0-03b, 56 passed vs exit 4 ModuleNotFoundError, both in a worktree at HEAD.
- `git rev-parse --git-common-dir` prints the MAIN checkout's `.git` (already absolute) from any linked worktree, but `.git` (relative) in the main checkout itself; its parent is the main root. Recommended over `--git-dir` (per-worktree). git 2.55 measured; `--path-format=absolute` needs git >= 2.31.
- The runner's before-worktree has no gitignored model: 13 model tests error "Failed to create a model" (40 passed, exit 1). The same worktree with the resolver runs 56 passed — that pair is the real proof for L13-style item.
```