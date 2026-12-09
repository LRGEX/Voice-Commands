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
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.
  The runner cannot check this rule (it sees only the git tree): you own it.

## Regression test (checked automatically — "fail-before")
- KIND docs items: skip this section — NO test file and no REGRESSION / REGRESSION-CMD lines; the runner's docs-only diff check
  replaces it (any non-doc file in the diff escalates).
- Add or change a test file whose PATH CONTAINS `test`. The runner copies your added/changed test files onto the pre-fix
  commit and runs `REGRESSION-CMD` there: it MUST FAIL by assertion, then PASS on your commit.
- On a CORRECTION round (any round after the first build) the runner runs `REGRESSION-CMD` at the ROUND's OWN base — the commit this
  round's builder started from, which already holds the earlier rounds' code — not at the item start. It MUST fail there, so target
  THIS round's defect: repeating the round-1 command passes at that base and escalates `test cannot fail` (F18).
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
- `REGRESSION-CMD` runs ONE test, so every other test you add or change would get no pre-fix run. More tests than the
  REGRESSION test → add ONE more line before DONE: `NEW-TESTS-CMD: <one command>` running all of them (same no-shell
  rules). The runner records its result as evidence only — it never decides anything.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
This section applies to no other item. Such an item makes the test suite faster; it adds no feature.
- You may fold duplicate tests into parametrized tests (one table-driven test replaces its copies).
- You may remove a test case only with proof. Apply the mutation the removed test caught in a throwaway `git worktree` under
  the OS temp dir. Show that a REMAINING test still fails there. Your result prints the mutation and that test's name.
- Give that worktree an absolute path and install the project's dependencies in it first (e.g. `bun install --frozen-lockfile`).
- Remove the worktree after the proof: `git worktree remove --force <path>`, then `git worktree prune`. Nothing stays outside
  the repo and no `.git/worktrees` entry stays behind.
- No new tests, no product code. Never remove a `REGRESSION` test without that proof.
- The runner's TEST-ONLY diff rule still holds: add or modify test files only (no delete, rename or copy), and every changed path
  must contain "test". So you remove test cases inside a file, never a whole file.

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
More tests than the REGRESSION test → add ONE line before DONE: `NEW-TESTS-CMD: <one command>` (same no-shell rules;
evidence only, never a verdict).


## Item

ITEM: v3-29b-real-vosk-test — the v3-29 model-path tests use the REAL Vosk model (hold the timing only), not a pure fake
TIER: 0
KIND: code
USER-SPEC: user "ok run v3-29b" 2026-12-09 (tests touching the model use the real Vosk model; only timing may be controlled)
TEST-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py

SYMPTOM (Architect item error in v3-29, measured 2026-12-09):
1. `tests/test_model_path_reuse.py` replaces `controller.Model` with a pure fake (tagged objects, no Vosk). The v3-29 item
   asked for it on a wrong cost assumption: one real `vosk.Model('vosk-model-small-en-us-0.15')` load measures 0.54 s here.
2. The project pattern is a wrapper over the REAL model: `SlowModel` (`tests/test_commands_editor.py:495`, holds the load on
   an Event) and `FlakyModel` (`:627`, fails once). The v3-29 tests must follow it.

EXPECTED:
1. Every test in `tests/test_model_path_reuse.py` loads the REAL Vosk model through a wrapper that records the path it was
   called with and may hold the call on a `threading.Event` (no sleeps, no fixed-ms waits). Tell path A from path B by the
   recorded path, or by two path strings for the same model folder (e.g. relative and absolute via
   `listener.resolve_model_path` / `model_locator`), never by a fake object.
2. The same behaviours stay proven as today (same-path reuse = one load; different path retargets and the stored model is
   for the NEW path; stale error discarded; `_ANY_MODEL` adoption; `_load_model` returns the caller's path). Keep the
   `V329REG` regression test and its token on that ONE test.
3. Each assertion that a stored model belongs to a path checks it against the real load for that path (e.g. the wrapper's
   returned object for that call), so a stale model would still fail the test.
4. File time stays <= ~10 s (measure and report it).

SCOPE (tests only; no product code): tests/test_model_path_reuse.py. A shared wrapper may move into
`tests/app_helpers.py` only if `test_commands_editor.py` keeps working unchanged. Do NOT touch controller.py or any
product file, CLAUDE.md, or .forge/**.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)
- L69 Test controller model logic with a fake `controller.Model` (distinct tagged object per path, first call held on an Event):
  ~1 s vs ~60 s for a real Vosk load. A retarget fix re-checks the shared key under the lock in BOTH success and error branches. (v3-29)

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
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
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
v3-29b-real-vosk-test · TIER 0 · KIND code · single investigator

SYMPTOM            MEASURED (reproduced). `tests/test_model_path_reuse.py` is pure-fake: `FakeModelFactory.__call__` returns
                   `types.SimpleNamespace(tag=path)` (:45) and the docstring says "no real Vosk model is built here" (:7);
                   the only model-shaped assertions are `controller.model.tag == b` (:68, :82).
                   Cost assumption wrong (MEASURED, py -3, this machine): one real
                   `Model('.../vosk-model-small-en-us-0.15')` = 0.493 s; a second/third load = 0.491 / 0.559 s.
                   File today: `py -3 -m pytest -q tests/test_model_path_reuse.py` → 5 passed in 0.41 s.
                   Project pattern is a real-model wrapper: `SlowModel` (test_commands_editor.py:495, Event-held) and
                   `FlakyModel` (:627).

ROOT CAUSE         MEASURED. v3-29 priced a real load at ~60 s (lesson L69) instead of ~0.5 s, so the tests took the
                   cheap route and hand-rolled a mock. Consequence: the path identity they assert is a fake tag, so a
                   product change that returns "some object for the right string" without a real Vosk load would still
                   pass — the tests never prove the controller holds the REAL model of the requested path.
                   MEASURED blast radius: product path `controller._load_model_in_background` calls
                   `Model(resolve_model_path(model_path))` (controller.py:1039) and stores it at :1064; identity is
                   re-checked against `_model_path` at :1010/:1042/:1057. `FakeModelFactory` is imported by no other
                   file (grep: no hits outside this test file), so only this file changes.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS 1. tests/test_model_path_reuse.py only: replace `FakeModelFactory` with `RealModelLoad(real_model)`:
                   `__call__` appends the path to `self.calls`, sets `started`, `release.wait(10.0)`, then returns the
                   REAL `self._real_model(path)` and appends it to `self.loaded` (no sleep, no fixed-ms wait).
                   `make_controller` captures `controller_module.Model` BEFORE monkeypatching it (:1039 is the only
                   seam). Keep `app_helpers.tray_module` / `close_controller` / `wait_until` usage as today.
                 2. A and B = two strings for the ONE real folder: `BASE = str(model_locator.model_path(MODEL_PATH))`,
                   `PATH_A = BASE`, `PATH_B = BASE + os.sep` (MEASURED: Vosk loads both, distinct `vosk.Model`
                   objects; `resolve_model_path` keeps both verbatim, so the wrapper records `[PATH_A, PATH_B]`).
                   Derive from model_locator, NOT app_dir-relative: a fail-before worktree has no model folder and a
                   relative path would resolve to that missing folder.
                 3. Keep all five test names, incl. `test_a_load_for_another_path_is_never_reused_V329REG` (the only
                   test with that token). Assert order per test: `calls == [...]` then `len(loaded) == N` then
                   `controller.model is load.loaded[i]` — the len assert first keeps the pre-fix failure an AssertionError,
                   not IndexError (MEASURED: identity-first dies with IndexError pre-fix). Failed-load test uses a real
                   missing folder (`tmp_path/"no-model-here"`): the real `Model` raises `Exception("Failed to create a
                   model")` in 0.001 s. Injected-model test injects the REAL session `model` fixture.
                 4. REGRESSION: `test_a_load_for_another_path_is_never_reused_V329REG` in tests/test_model_path_reuse.py —
                   `py -3 -m pytest -q tests/test_model_path_reuse.py`.
                   MEASURED on the rebuilt file: post-fix (HEAD 3e97285, temp copy) 5 passed in 4.09/4.10/4.62 s;
                   pre-fix controller (263da5f, temp `git archive`) 3 failed BY ASSERTION (calls == [A] only;
                   `model_error` == 'Failed to create a model') and 2 passed.
                 5. Stay green: tests/test_model_path_reuse.py (5), tests/test_commands_editor.py (16, MEASURED 21
                   passed together in 57.9 s; it is NOT edited), tests/test_model_path.py (model resolution). Full suite
                   is the runner's TEST-CMD rerun; no product file is touched.
                   Wrapper stays local to the test file (no tests/app_helpers.py move).

ALTERNATIVES CONSIDERED  (1) Two real model folders (copy the 68 MB folder into tmp per test): distinct paths/folders,
                   rejected — +1-2 s copy and disk churn per test for no extra proof over a second path string.
                   (2) Relative + absolute via `resolve_model_path` (the item's example): rejected — both resolve to
                   the SAME absolute string, so the wrapper records one path twice and cannot tell A from B by the
                   record, and the relative form breaks in a fail-before worktree (no model folder there).
                   (3) Keep the fake but add one real-model smoke test: rejected by the item (every test uses the real model).

RISK / BLAST RADIUS Only this test file; no product behaviour can change. Must NOT change: controller.py, any other
                   test file, the single `V329REG` token, the model folder in the repo tree. Test cost rises
                   0.4 s → ~4.5 s (6 real loads, budget ≤10 s, MEASURED 4.09-4.62 s). `PATH_B` is the same folder
                   with a trailing separator — if `Model()` ever normalises/validates that string, the test breaks
                   loudly (it would raise), not silently. Vosk now prints ~5 LOG lines per load (6 loads per run).

QUESTION FOR ARCHITECT Is `PATH_B = PATH_A + os.sep` acceptable as the "two path strings for the same model folder",
                   or do you require the relative/absolute pair (which the wrapper cannot distinguish and which breaks
                   in the fail-before worktree, both MEASURED)? My recommendation: keep the trailing-separator pair.

## LESSONS PROPOSED
- A real `vosk.Model('vosk-model-small-en-us-0.15')` load measures 0.49-0.56 s here, so a controller model test can
  afford 1-2 REAL loads (~1 s per retarget test; whole file 4.1-4.6 s) — L69's "~60 s per real load" cost is wrong.
- Two path strings for the ONE real model folder (absolute, and the same + `os.sep`) both load and yield DISTINCT
  `vosk.Model` objects, which is how a test proves "the stored model is the new path's" without a second 68 MB folder.
- In a test that asserts on a list the pre-fix code may leave SHORT (e.g. `wrapper.loaded`), assert
  `len(...) == N` before indexing: `is loaded[1]` fails pre-fix as IndexError, which is not a fail-before assertion.
- Test model paths must come from `model_locator.model_path`, never `app_dir()`-relative: the fail-before worktree has
  no model folder, and a relative path there resolves to the missing worktree folder instead of the main checkout.
```