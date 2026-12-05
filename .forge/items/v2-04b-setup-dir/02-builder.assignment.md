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

ITEM: v2-04b setup dir — `py -3 build_installer.py` with no options must write the setup to `dist\`, not into the app folder `dist\VoiceCommands\`
TIER: 0
KIND: code
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, at 680ad35):
`py -3 build_installer.py` printed `built: ...\dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe`. Spec (v2-00 item
DESIGN 3, `build_installer.py:2,11` docstring, `installer\VoiceCommands.iss:89` default OutputDir `..\dist`) says
`dist\VoiceCommandsSetup-<version>.exe`. Root cause: `build_installer.py` `main()`:
`setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir` — `exe` is
`dist\VoiceCommands\VoiceCommands.exe`, so its dirname is the APP folder; the `--setup-dir` help says "default: the
--dist folder". The slow test passes `--setup-dir`/`output_dir` explicitly, so the default path was never exercised.
Risk: a setup inside the folder ISCC packages (`Source: "{#SourceDir}\*"`) can be swept into a later setup.

SCOPE:
1. The default setup dir = the folder that CONTAINS the app folder (the `--dist` folder; `dist\` by default):
   `os.path.dirname(os.path.dirname(exe))`, or reuse build_exe's resolved dist dir — whichever is explicit and clear.
2. A fast test of `main()`'s argument wiring WITHOUT building: monkeypatch `build_exe.build` to return a fake exe path
   under tmp_path and `build_installer`/`find_iscc` to record their arguments; assert `output_dir` is the parent of the
   app folder and `source_dir` is the app folder, for both the default and an explicit `--dist`.
3. The slow test (if it can) also covers the default setup location; otherwise state why not.

REGRESSION: the main()-wiring test (pre-fix gives the app folder as output_dir).
OUT OF SCOPE: everything else. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install software, never run the
setup on the real system, never touch the user's running app. Run pytest with `-rf`; mutations print that they applied.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)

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
v2-04b setup dir — `py -3 build_installer.py` (no options) must write the setup to `dist\`, not
`dist\VoiceCommands\`. TIER 0, KIND code.

SYMPTOM            REPRODUCED (scratch script in OS temp, monkeypatched build to avoid a real build):
  py -3 /tmp/v2-04b/repro.py  (rc=0)   [main([""]) → build_installer.main([])]
    argv=[]                              output_dir == app folder        -> True
                                         output_dir == parent of app dir -> False
    argv=['--dist', <tmp>\d]             output_dir == app folder        -> True
    argv=['--dist', ..., '--setup-dir', <tmp>\o]   output_dir honoured (explicit path works)
  Also on disk: `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` (65 330 542 B, 21:01) sits INSIDE the
  app folder while `dist\VoiceCommandsSetup-2.0.0.exe` (65 264 737 B, 14:44) is the correct earlier one.

ROOT CAUSE         MEASURED: `build_installer.py:135`
    setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir
  `exe` is `<dist>\VoiceCommands\VoiceCommands.exe` (`build_exe.py:101`), so `dirname(exe)` is the APP
  folder, not the `--dist` folder the help text (`build_installer.py:119`) and the docstring (`:2,11`)
  promise. Same value for an explicit `--dist` (repro, 2nd case) — the bug is in the derivation, not in
  `--dist`. `build_installer`/`iscc_args` are correct and untouched: `/DOutputDir` gets whatever main
  passes (`build_installer.py:139`); the .iss default `OutputDir "..\dist"` (`installer\VoiceCommands.iss:88-89`)
  is also right, main just overrides it. HYPOTHESIS (mechanism line only, not compiled): `iscc`'s
  `Source: "{#SourceDir}\*"; Flags: ... recursesubdirs` (`:126`) then packages that setup into the next one.
  Why never caught: no test calls `main()` at all (`grep "main(" tests/*.py` → no hit) and the slow test
  passes `output_dir=` explicitly (`tests/test_installer.py:285-288`).

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
  - `build_installer.py:135-136`: derive the app folder once, then the default setup dir from its parent:
    `app_dir = os.path.dirname(exe)` ; `setup_dir = os.path.dirname(app_dir) if options.setup_dir is None
    else options.setup_dir`; keep `source_dir=app_dir` (`:138`) so only the setup folder moves.
  - No doc change needed: `BUILD.md:94,108`, docstring `:2,11` and the `--setup-dir` help already say `dist\`.
  - REGRESSION `test_main_writes_the_setup_beside_the_app_folder` in `tests/test_installer.py` (fast):
    monkeypatch `build_exe.build` → `<tmp>/dist/VoiceCommands/VoiceCommands.exe` (`os.makedirs` it),
    `build_installer.build_installer` → records `source_dir`/`output_dir` and writes a stub file at
    `output_dir/<base>.exe` (main calls `os.path.getsize`), `build_installer.find_iscc` → "ISCC.exe";
    assert `output_dir == str(tmp/dist)` and `source_dir == str(tmp/dist/VoiceCommands)` for `main([])`
    AND `main(["--dist", <tmp>/other])`; a third case with `--setup-dir` pins the override.
    Pre-fix these assert the APP folder → fails by value assertion (proved by the repro above).
    Run: `py -3 -m pytest -q tests/test_installer.py -m "not slow" -rf`
  - Slow test: NOT extended. It must not write the repo's `dist\` (real setup lives there) and it already
    passes a test-unique `output_dir` + `OutputBaseFilename` to avoid touching real artifacts; the default
    wiring is fully covered by the fast test above.
  - Suites to stay green: `tests/test_installer.py` (baseline today: 2 passed, 1 deselected) + full
    `py -3 -m pytest -q` in the builder/runner.

ALTERNATIVES CONSIDERED
  1. Have `build_exe.build()` return the dist dir too (or read `options.dist`): the resolved dist lives
     inside build() (`build_exe.py:79`), so main would re-implement the `None → REPO/dist` +
     `abspath` defaulting — two sources of truth for one path. Rejected.
  2. Drop `/DOutputDir` from `iscc_args` and let the .iss default `..\dist` apply: no override for
     `--setup-dir` and the tests/break-glass path, and it couples the location to iscc's cwd. Rejected.

RISK / BLAST RADIUS
  Only the default value of one local in `main()`; `iscc_args`, `setup_path`, `build_installer` and the
  .iss are unchanged, so explicit `--setup-dir` callers (the slow test) behave identically. Must NOT
  change: `source_dir` (must stay the app folder) and `/DOutputBaseFilename`.
  Note for the Architect (housekeeping, not this item): the stale 65 MB setup at
  `dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe` should be deleted, or the next build will sweep it in.
  Honesty note: my repro's fake installer created one 1-byte scratch file inside `dist\VoiceCommands\`;
  I deleted it — `git status --porcelain` is identical to before the run (.forge entries only).

QUESTION FOR ARCHITECT   none
```

## LESSONS PROPOSED
- `build_exe.build()` returns only the exe path; the resolved `--dist` is internal (`build_exe.py:79,101`), so any caller needing "the dist folder" must derive `dirname(dirname(exe))` — that derivation is what broke (v2-04b).
- A CLI default that no test exercises is invisible: `grep "main(" tests/` had no hit, so `build_installer.main()`'s wiring was unpinned while every test passed; pin `main()` with monkeypatched `build*` (stub the output file, since `main()` calls `os.path.getsize`).
- A monkeypatched `main()` repro must point its fake output dir away from the repo: the first draft wrote into the real `dist\VoiceCommands` (gitignored, so `git status` never showed it).