# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (df82a2cbc68419b9c14a26f8bb5801b8c50aa0e9..c6a7e81ec7483814befc50e2d5b550867e9f1e93)

```
diff --git a/model_locator.py b/model_locator.py
new file mode 100644
index 0000000..500cec9
--- /dev/null
+++ b/model_locator.py
@@ -0,0 +1,57 @@
+"""Locate the Vosk model folder from any checkout of this repo (test support).
+
+`vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
+(for example the forge runner's fail-before tree) has no model of its own. From
+any linked worktree, `git rev-parse --git-common-dir` prints the MAIN checkout's
+.git directory (see https://git-scm.com/docs/git-rev-parse#Documentation/git-rev-parse.txt---git-common-dir),
+whose parent folder is the main repo root: the model can be loaded from there.
+
+Only the tests import this module; listener.py and settings.py do not.
+"""
+
+import subprocess
+from pathlib import Path
+
+REPO_ROOT = Path(__file__).resolve().parent
+GIT_TIMEOUT_SEC = 15
+
+
+def git_common_dir(root):
+    """The main checkout's .git folder for `root`, or None when git cannot say."""
+    try:
+        done = subprocess.run(
+            ["git", "-C", str(root), "rev-parse", "--git-common-dir"],
+            capture_output=True, text=True, timeout=GIT_TIMEOUT_SEC)
+    except (OSError, subprocess.SubprocessError):
+        return None
+    if done.returncode != 0 or not done.stdout.strip():
+        return None
+    common = Path(done.stdout.strip())
+    # The main checkout prints the relative `.git`; a linked worktree already
+    # prints the main checkout's absolute path.
+    if not common.is_absolute():
+        common = root / common
+    return common.resolve()
+
+
+def model_path(name, root=None):
+    """The `name` folder inside `root`, else inside this repo's main checkout.
+
+    `root` defaults to the folder holding this file (this checkout's repo root).
+    Raises FileNotFoundError naming every path that was tried.
+    """
+    root = (Path(root) if root is not None else REPO_ROOT).resolve()
+    local = root / name
+    tried = [local]
+    if local.is_dir():
+        return local
+    common = git_common_dir(root)
+    if common is not None:
+        fallback = common.parent / name
+        if fallback != local:
+            tried.append(fallback)
+            if fallback.is_dir():
+                return fallback
+    raise FileNotFoundError(
+        "Vosk model folder {!r} not found; tried {}".format(
+            name, ", ".join(str(path) for path in tried)))
diff --git a/tests/conftest.py b/tests/conftest.py
index 668eff7..448574c 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -11,6 +11,7 @@ here too, so it protects every test module, not just the one that defined it.
 import keyboard
 import pytest
 import sounddevice as sd
+from model_locator import model_path
 from vosk import Model
 
 import settings
@@ -44,5 +45,9 @@ def no_real_appdata(monkeypatch):
 
 @pytest.fixture(scope="session")
 def model():
-    """The real Vosk model, loaded once (~0.5 s) for the whole session."""
-    return Model(MODEL_PATH)
+    """The real Vosk model, loaded once (~0.5 s) for the whole session.
+
+    model_locator finds it in a git worktree too (the model folder is
+    gitignored, so a worktree has none of its own: the main checkout is used).
+    """
+    return Model(str(model_path(MODEL_PATH)))
diff --git a/tests/test_model_path.py b/tests/test_model_path.py
new file mode 100644
index 0000000..45152de
--- /dev/null
+++ b/tests/test_model_path.py
@@ -0,0 +1,70 @@
+"""Tests for model_locator: the Vosk model must be found from any checkout.
+
+`vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
+(the forge runner's fail-before tree) has no model folder of its own. The
+resolver falls back to the MAIN checkout, which `git rev-parse --git-common-dir`
+names from any linked worktree.
+
+Real git, real temporary repos: nothing here is mocked, and the model folder is
+always a dummy empty directory (the real 40 MB model is never copied).
+"""
+
+import subprocess
+
+import pytest
+
+from model_locator import model_path
+
+
+def git(repo, *args):
+    """Run git in `repo` and fail the test when it rejects the command."""
+    return subprocess.run(["git", "-C", str(repo), *args],
+                          capture_output=True, text=True, check=True)
+
+
+def make_repo(path):
+    """An empty-but-committed repo: `git worktree add` needs a commit."""
+    path.mkdir(parents=True)
+    git(path, "init", "-q")
+    (path / "README.md").write_text("test repo\n", encoding="utf-8")
+    git(path, "add", "README.md")
+    git(path, "commit", "-q", "-m", "init")
+    return path.resolve()
+
+
+def make_worktree(main, worktree):
+    """A detached linked worktree of `main` (what fail-before runs in)."""
+    git(main, "worktree", "add", "--detach", "-q", str(worktree), "HEAD")
+    return worktree.resolve()
+
+
+def test_model_path_ROOT_uses_this_checkout(tmp_path):
+    repo = make_repo(tmp_path / "repo")
+    model = repo / "vosk-model-small-en-us-0.15"
+    model.mkdir()
+
+    assert model_path("vosk-model-small-en-us-0.15", root=repo) == model
+
+
+def test_model_path_ROOT_worktree_falls_back_to_main_checkout_REG(tmp_path):
+    main = make_repo(tmp_path / "main")
+    model = main / "vosk-model-small-en-us-0.15"
+    model.mkdir()
+    worktree = make_worktree(main, tmp_path / "wt")
+
+    assert not (worktree / "vosk-model-small-en-us-0.15").exists()
+    assert model_path("vosk-model-small-en-us-0.15", root=worktree) == model
+
+
+def test_model_path_ROOT_missing_names_both_paths(tmp_path):
+    main = make_repo(tmp_path / "main")
+    worktree = make_worktree(main, tmp_path / "wt")
+    local = worktree / "vosk-model-small-en-us-0.15"
+    fallback = main / "vosk-model-small-en-us-0.15"
+
+    with pytest.raises(FileNotFoundError) as failure:
+        model_path("vosk-model-small-en-us-0.15", root=worktree)
+
+    message = str(failure.value)
+    assert str(local) in message
+    assert str(fallback) in message
```

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `03-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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