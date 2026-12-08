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

ITEM: v3-18-test-hygiene-r (re-run of v3-18-test-hygiene) — v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08 I54: keep the −12 % paired A/B speedup from `escalated/v3-18-test-hygiene` (`7f65dcd`: one shared session Tk root + `app_helpers.close_controller()` fast teardown + `test_suite_hygiene.py` guard), fix the 3 minor findings from `04-auditor`, and raise `testHygiene.maxSuiteSec` to `560` (already done in config). Do NOT require an absolute `< 390 s` suite wall time (proven unreachable test-only under host load in `05-builder.result.md`).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. Reuse `escalated/v3-18-test-hygiene` (`7f65dcd`: session-scoped `shared_root` in `tests/conftest.py`, `app_helpers.close_controller()` across teardown sites, `tests/test_suite_hygiene.py` AST guard).
2. Fix the 3 minor findings noted in `.forge/items/v3-18-test-hygiene/04-auditor.result.md` and `05-builder.result.md`:
   - `tests/test_pause_hotkey.py:177` (whose subject is `AppController.exit()`): revert to direct `controller.exit()` instead of `close_controller()`.
   - `tests/app_helpers.py` `close_controller()` docstring: state "best case" / stop listener before waking dispatcher.
   - `tests/test_sound.py`: replace fixed `time.sleep(...)` waits with `wait_until` / Event barriers where safe (L55).
3. **Acceptance criterion (I54):** All tests pass (`py -3 -m pytest -q -rf`), `tests/**`-only diff (`TEST-ONLY: true`), and paired A/B on `test_window.py` (or targeted module) confirms speedup without weakening any proof. No absolute `< 390 s` target (host load varies; `maxSuiteSec` is now `560`). No test folding or test deletion required.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-18-test-hygiene, escalated — builder contract: result's last line is not DONE <sha>
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-18-test-hygiene/04-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-18-test-hygiene/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

## TEST-ONLY builder contract (R29)

This item has `TEST-ONLY: true`: the defect lives ONLY in a test (the product code is right), so there is
no fail-before route — the fail-before worktree copies your changed test files, so the fixed test passes
there too. Close with EXACTLY this line, as plain text (no code block):

REGRESSION: none (test-only fix)

Write NO `REGRESSION-CMD:` line. The runner replaces fail-before with a diff check: add or modify test
files only — no delete, no rename, no copy — every changed path must contain "test", and package.json /
bun.lock are not allowed.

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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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
v3-18-test-hygiene-r · Tier 1 · KIND code · TEST-ONLY: true (reuse of escalated 7f65dcd + 3 minors)

SYMPTOM
Not a failure symptom: this is a re-run whose RECORD CODE IS NOT ON `dev`. Measured: `git merge-base --is-ancestor 7f65dcd dev` → exit 1; `git diff --stat e4610c1 HEAD -- tests/` → empty (dev's tests/ is still the pre-item tree); `git diff --stat 7f65dcd HEAD -- tests/` → 30 files, +198/−284. So the re-run must re-apply the -12 % work.

ROOT CAUSE
- The escalated work (7f65dcd) lives only on `escalated/v3-18-test-hygiene`; the re-run branch starts at a465bf4 which has none of it. MEASURED: `git apply --check` of `git diff e4610c1 7f65dcd -- tests/` (1800 lines, 30 files, A/M only) → exit 0, i.e. the patch still applies byte-clean and reproduces 7f65dcd's tests/ exactly.
- Two costs it addresses, re-verified on this tree: (a) 18 test modules call `app_helpers.tk_root()`, which builds a NEW `customtkinter.CTk()` per call (`tests/app_helpers.py:46-53`) → 18 Tcl interpreters per run and the `init.tcl` flake; (b) `POLL_TIMEOUT = 0.25` (`controller.py:41`) is waited out in `events.get(timeout=POLL_TIMEOUT)` (`controller.py:834`) and `exit()` joins that dispatcher (`controller.py:444-455`) → 0.25 s per idle teardown (parent probe 0.251-0.263 → 0.000 s).
- Blast radius of the 3 minors, on the escalated code: `tests/test_pause_hotkey.py:177` is `controller.exit()` on dev (subject = exit-time unregistration) and the escalated hunk @@ -174,12 +174,12 switches it to `close_controller` → that hunk must NOT be applied (they are the only 2 lines of that test's body; the two `finally:` sites may keep `close_controller`). `close_controller` (added by the patch) already stops the listener before the wake but its docstring claims the 0.000 s as fact. `tests/test_sound.py` fixed sleeps (dev 104/121/139/157, unchanged by the patch: only `finally:` lines differ) were left in place.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. Apply `git diff e4610c1 7f65dcd -- tests/` onto dev HEAD (30 A/M files, no product file) — measured clean; skip the `test_pause_hotkey.py` in-test hunk.
2. `tests/test_pause_hotkey.py:177`: keep the direct `controller.exit()` (the test's subject); its cost is only 0.37 s in that one test (36 passed in 1.49 s measured with it restored).
3. `tests/app_helpers.py close_controller` docstring: call 0.000 s the BEST case and name the residual window (exit() then runs `_stop_hotkey()`/`stop_listener()`, so a dispatcher scheduled there can still idle 0.25 s); keep the stop-listener-then-wake order.
4. `tests/test_sound.py`: replace all four fixed sleeps with `assert app_helpers.wait_until(lambda: not controller.listening, timeout=10)` (the fixture WAVs end in EOF). MEASURED in a /tmp copy of this tree: 9 passed 5.62 s → 4.72/4.90 s, and the proofs still bite — 3 mutations of the temp copy's `controller.py` (click on switch-off, click on an `ignored` event, two clicks per fire) each FAILED exactly the test they must.
5. Nothing else: no folding, no deletion, guard file `tests/test_suite_hygiene.py` carried as-is (1 passed, 0.91 s in a /tmp patched copy).
REGRESSION: none (TEST-ONLY: true per item.md; close with `REGRESSION: none (test-only fix)`). Carried static guard `tests/test_suite_hygiene.py::test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root`.
Run: `py -3 -m pytest -q -rf` (full, once) · targeted `py -3 -m pytest -q -rf tests/test_suite_hygiene.py tests/test_sound.py tests/test_pause_hotkey.py` · A/B: `py -3 -m pytest -q tests/test_window.py` on HEAD (throwaway worktree) vs the branch.
Must stay green: tests/test_window.py, test_activity.py, test_actions_ui.py, test_mic_picker.py, test_commands_editor.py (shared root), test_controller.py, test_pause_hotkey_ui.py/cue.py, plus the 3 mapped recorders. Paired A/B, my runs on this host (temp copies): test_window.py 28.46 → 25.71 s and 28.84 → 26.78 s (−7…−10 %; parent measured −12 %), so the reuse still buys the approved delta.
Suite limit: `.forge/runner.config.json:36 "maxSuiteSec": 560` — MEASURED, no change needed.

ALTERNATIVES CONSIDERED
- Keep 18 per-module roots and ship only `close_controller` (the ~41 s teardown win): rejected — it leaves the per-module interpreter churn and the `init.tcl` flake, and removes only ~1 s from a 470 s suite.
- Make `AppController.exit()` wake its own dispatcher (the same 0.25 s, at one place, product-side): rejected — TEST-ONLY scope; exit() is user-facing behaviour and gate 1 note 3 keeps its production path under test.
- Reach <390 s by folding window tests: excluded by I54 and already falsified by 05-builder's ~422 s floor.

RISK / BLAST RADIUS
28 test files change. 15 module fixtures (session/module-scoped `shared_root`) start aliasing the ONE session root: a test that leaves a window or a `<KeyPress>` binding behind now leaks into the next module instead of dying with its own interpreter (L66) — the 3 mapped recorders must stay on their own module-scoped 1x1 roots. 161 teardown sites change `exit()` → `close_controller()`: same end state plus one `{"type":"level","rms":None}` event; on a listening controller the join dominates (parent: 0.855 → 0.676 s). test_sound's four negative pins now settle on run EOF, proven against 3 mutations. Must NOT change: any product file, any REG test name/assertion, the recorder isolation, the test count semantics (483 + the 1 guard test).

QUESTION FOR ARCHITECT
none
```

## Gate 1 decision (Architect)

APPROVE — plan matches I54 and addresses all 3 minor auditor findings cleanly within `TEST-ONLY: true` scope.

Notes for the builder:
1. **Strict `TEST-ONLY: true` hygiene**: Verify `git diff --name-status dev` has only `A`/`M` entries under `tests/**` (no product files, no deletions/renames/copies, no edits to `CLAUDE.md` or `.forge/`). Keep `REGRESSION: none (test-only fix)` and close the result with `DONE <sha>`.
2. **Preserve recorder isolation & exit-subject coverage**: Keep the 3 mapped recorders (`test_commands_recorder.py`, `test_hotkey_recorder_keys.py`, `test_pause_hotkey_recorder.py`) on their own module-scoped 1×1 roots, and keep `tests/test_pause_hotkey.py:177` calling `controller.exit()` directly.
3. **Clean up temporary worktrees**: If you create a throwaway worktree for the paired A/B timing on `tests/test_window.py`, remove it (`git worktree remove`) before finishing so no stale detached worktree is left behind.