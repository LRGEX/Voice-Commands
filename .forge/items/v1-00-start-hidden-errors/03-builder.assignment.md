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

ITEM: v1-00 Start.bat hidden-mode errors — at login (hidden window) a failure never waits at an invisible `pause`; it logs and shows one visible message; start-error.log is gitignored
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.0 + Next action (user: "go v1", 2026-12-05) + v0-06 review note
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect reading Start.bat after v0-06):
The Startup VBS runs `Start.bat` with window style 0 (hidden). When the pip install or the `start` of the tray app
fails, `Start.bat` writes `start-error.log` and then runs `pause` — in a hidden console nobody can see or close. The
user gets no tray icon and no message; a `cmd.exe` stays alive forever. `start-error.log` is also not gitignored.

SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure: appends to `start-error.log`
   (as today), shows ONE visible message to the user (e.g. `mshta`/`msg`/PowerShell `MessageBox` — the investigator
   picks the simplest built-in Windows option and cites its docs), and exits non-zero WITHOUT `pause`.
   Without `/hidden` (double-click), behaviour is as today: echo + `pause`.
2. `Enable-Startup.bat` writes the VBS so it runs `Start.bat /hidden` (style 0, no wait). Keep the file name and folder.
3. `.gitignore` gains `start-error.log`.
4. `VCV_DRY_RUN=1` keeps printing the commands only; with `/hidden` the dry run also prints the message command it
   WOULD show, and shows nothing.
5. A test-only failure switch: `VCV_FORCE_FAIL=pip` (dry run only) makes the dry run take the failure branch, so the
   tests reach it without a real pip failure and without any GUI.

TESTS (real cmd.exe runs of the real .bat files with `VCV_DRY_RUN=1`; `APPDATA` pointed at `tmp_path`; stdin empty):
- `/hidden` + `VCV_FORCE_FAIL=pip`: exits non-zero within 10 s (no `pause` wait), output names the message command,
  `start-error.log` line written (use a tmp copy of the repo's bat or a log-path override — never leave a log in the
  repo);
- no `/hidden` + `VCV_FORCE_FAIL=pip`: reaches `pause` (empty stdin ends it) — behaviour as today;
- Enable-Startup writes a VBS whose command runs `Start.bat /hidden` with style 0;
- REGRESSION: the `/hidden` failure test (pre-fix Start.bat has no `/hidden` branch and pauses).

OUT OF SCOPE: Python product code, the real Startup folder (the Architect re-runs Enable-Startup after accept),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. Put proposed CLAUDE.md wording in the
result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27, L28): NEVER show a real dialog or any GUI on the user's desktop — the message command is only PRINTED in
dry runs; never run Start.bat without `VCV_DRY_RUN=1`; never start the tray app (the user's own one is running and
holds the lock); cite docs for every new Windows command used.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L17 Win32 single instance: a second `CreateMutexW` returns a valid handle with GetLastError 183; with
  `bInitialOwner=False`, `ReleaseMutex` fails (288), so `CloseHandle` is the release. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L25 This PC's `_tkinter` intermittently reports an existing `init.tcl`/`tk.tcl` as unreadable ("Can't find a usable
  init.tcl"); plain `tkinter.Tk()` reproduces it. A one-off Tk start failure is environment, not the change. (v0-05)
- L26 `pystray.MenuItem(default=True)` is what a left click on the tray icon runs (`_base.py:630-637`). (v0-05)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L28 Start.bat launches `pyw app.py` with `start`; a caller that pipes Start.bat's output waits until the app exits
  (the app inherits the pipe). Start the real app via the Startup VBS or `Start-Process`, never through a pipe. (v0-06)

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

All measurements done. Repo untouched (HEAD `d9c4e83`, `git status` = only the runner's `.forge` files).

```
ITEM / TIER     v1-00 Start.bat hidden-mode errors   ·   TIER 1   ·   KIND code

SYMPTOM         MEASURED. Repro in %TEMP%\vcv-repro (temp copy of the real Start.bat, the single pip line
                replaced by `cmd /c exit 1`, model dir pre-created; no network, no install, no GUI):
                A) hidden stdin = live console, nothing typed:
                   `Popen([Start.bat,"/hidden"], stdin=PIPE)` -> "STILL ALIVE after 10 s" (killed by the
                   repro). Output: "The package install failed… / Press any key to continue . . ."  => the
                   hidden login job blocks forever at `pause`, user sees nothing.
                B) real repo Start.bat, VCV_DRY_RUN=1 + /hidden + VCV_FORCE_FAIL=pip, stdin=DEVNULL:
                   rc=0, output = the two echo lines only, no message command, start-error.log not created
                   => /hidden and VCV_FORCE_FAIL are not implemented at all (grep: 0 hits in *.bat).

ROOT CAUSE      MEASURED, Start.bat:35-40 and :44-49 — the failure branches are `echo`, append to
                start-error.log, then `pause` UNCONDITIONALLY, with no argument parsing at all
                (Start.bat has no `%~1` anywhere); Start.bat:6-10 — the dry run always `exit /b 0` after two
                echos, so no test can reach the failure branch. The Startup VBS passes no flag
                (Enable-Startup.bat:3 `Run """%~dp0Start.bat""", 0, False`), so hidden and double-click runs
                are indistinguishable. With a hidden console `pause` has no visible prompt and no keystroke:
                the job never exits (repro A).
                MEASURED no-op in scope 3: `.gitignore:7` already lists `start-error.log`
                (`git check-ignore -v` -> `.gitignore:7:start-error.log`), added in bb2e61d (v0-06). Item
                scope 3 is already satisfied — nothing to add.

INVESTIGATOR    single investigator
AGREEMENT

PLAN + TEST     * Start.bat: at top, `if /i "%~1"=="/hidden" set "HIDDEN=1"` and one
RADIUS            `set "MSGBOX=powershell -NoProfile -NonInteractive -WindowStyle Hidden -Command "..."
                  `[System.Windows.MessageBox]::Show('<text>','Discord Clip Voice','OK','Warning')` — chosen
                  because powershell is in every Windows 10/11 (MEASURED 5.1.26100.9818 here, and
                  `Add-Type -AssemblyName PresentationFramework` resolves MessageBox/OK/Warning, rc=0).
                  It is one process, one box, no dependency, no deprecation. Rejected: `msg.exe` (present
                  at C:\Windows\System32\msg.exe here, but its doc page scopes it to server SKUs and it
                  needs a message session — HYPOTHESIS: unreliable/absent on Home) and `mshta`
                  (legacy/deprecated, policy- and SmartScreen-blockable).
                * Replace both `if errorlevel 1 ( … )` blocks with `if errorlevel 1 goto :fail_pip` /
                  `:fail_start` plus a shared `:fail` routine: echo, append the log line, then
                  `if defined HIDDEN` -> show the box (or, when `VCV_DRY_RUN=1`, only `echo` the command)
                  and `exit /b 1` with NO `pause`; otherwise `pause` + `exit /b 1` exactly as today.
                * Dry run (Start.bat:6-10): keep the two echos + `exit /b 0`, and before exiting print the
                  message command when HIDDEN (`echo rem on failure this would show: %MSGBOX%`);
                  `if /i "%VCV_FORCE_FAIL%"=="pip" goto :fail_pip` so the forced failure goes through the
                  same routine (log line written, box printed not shown, no pause when HIDDEN).
                  Use goto labels only, never `( … %MSGBOX% … )`: the expansion contains `)` and would
                  break a block (HYPOTHESIS, but free to avoid).
                * Enable-Startup.bat:3 -> `> "%S%" echo CreateObject("WScript.Shell").Run
                  """%~dp0Start.bat"" /hidden", 0, False`. MEASURED twice: the echoed line round-trips byte for
                  byte through cmd's redirect+echo (no `&` needed), and that exact VBS string, run with
                  cscript against a temp probe.bat, gives `ARGS=[/hidden]` with style 0 / no wait.
                * tests/test_startup_bats.py only (existing module -> no new imported helper, L15):
                  `run_bat(path, extra_env, args=())`; helper `copy_start_bat(tmp_path)` (copies the REPO
                  Start.bat so `%~dp0start-error.log` lands in tmp_path — the repo is never written, which
                  the existing dry-run tests assert; no log-path override needed).
                  REGRESSION: `test_start_bat_hidden_failure_exits_without_pause_REG` — `/hidden` +
                  VCV_DRY_RUN=1 + VCV_FORCE_FAIL=pip, stdin=DEVNULL, timeout 10 s: rc != 0, output names
                  `powershell` and `MessageBox`, "Press any key" absent, tmp start-error.log holds
                  "the package install failed". Plus `test_start_bat_hidden_dry_run_prints_message_command`,
                  `test_start_bat_visible_failure_still_pauses` (no /hidden -> "Press any key" present, rc 1)
                  and `test_enable_startup_runs_start_bat_hidden` (/hidden in VBS, `, 0, False` kept).
                  Run: `py -3 -m pytest -q tests/test_startup_bats.py`  (item TEST-CMD `py -3 -m pytest -q`).
                  All four fail by ASSERTION pre-fix (the copy is of the pre-fix Start.bat).
                * Must stay green: the existing 4 tests in tests/test_startup_bats.py — the enable test's
                  `", 0, False" / "Start.bat" / str(REPO)` assertions survive `/hidden`, and both dry-run
                  tests' `not (REPO/"start-error.log").exists()` survives because the new tests use copies.

ALTERNATIVES    * Keep `pause` and only add a message: rejected — the hidden cmd.exe still lives forever
CONSIDERED        and the startup item never completes; the item requires exit-without-pause.
                * Detect hidden mode instead of a flag (e.g. check the window style / a `VCV_HIDDEN` env in
                  the VBS): rejected — window-style introspection from cmd needs a helper binary, and an env
                  var must be set by the VBS anyway; an argument is the smallest surface and the item's spec.

RISK / BLAST    Only Start.bat + Enable-Startup.bat:3 + one test module. Must NOT change: the real-run order
RADIUS          (py probe -> model download -> pip -> `start "" pyw -3 app.py`), the noscreen start, the dry
                run's inertness (no py/pyw call, no repo log), Start-Console.bat (it keeps its unconditional
                `pause`; it is the manual debug wrapper, never the login path), and any Python product code.
                Behaviour change to watch: a hidden-mode failure now exits 1 immediately, so a retry needs a
                new login/launch — intended. The VBS arg forwarding was measured on a probe, not on the real
                Startup entry (the Architect re-runs Enable-Startup at accept); nothing else to verify.
                `start-error.log` already gitignored (bb2e61d) — confirmed, no action.

QUESTION FOR    Scope 3 (.gitignore) is already done in bb2e61d — confirm the Builder must NOT touch
ARCHITECT       .gitignore, and drop scope 3 from the item (an optional `git check-ignore` pin would be
                vacuous: it passes pre-fix)? Also confirm the box text may say just "see start-error.log"
                without a full path.

## LESSONS PROPOSED
- cmd `pause` with stdin DEVNULL returns immediately ("Press any key to continue . . ." is printed), so
  `subprocess.run(..., stdin=DEVNULL)` cannot prove a `pause` hang: hold stdin open (`Popen(..., stdin=PIPE)`
  and `wait(timeout=)`) — measured here, COMMUNICATE() closes the pipe and hides the bug. [v1-00 investigator]
- Echo a VBS line without `&` (`Run """…\X.bat"" /hidden", 0, False`): `> file echo A & B` splits at `&`,
  and this exact form round-trips through cmd and forwards the arg (probed with cscript). [v1-00 investigator]
- PowerShell `Add-Type -AssemblyName PresentationFramework` + `[System.Windows.MessageBox]::Show` is the only
  built-in one-dialog option present on every Win10/11 without a deprecation flag (msg.exe is server-scoped,
  mshta is legacy). [v1-00 investigator]
```
Environment notes: nothing written outside `%TEMP%`; no test suite run (read-only role, RL8), no GUI shown, no
`Start.bat` run without `VCV_DRY_RUN=1`, no process I did not start was touched.

## Gate 1 decision (Architect)

APPROVE — scope item 3 is removed (already done in bb2e61d). The 5 conditions below are binding on the Builder.
AMENDED SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure appends to `start-error.log` as today. Then it shows ONE PowerShell `[System.Windows.MessageBox]::Show` dialog and exits non-zero with no `pause`. Without `/hidden`, a failure does what it does today: echo, then `pause`.
2. `Enable-Startup.bat` writes the VBS so that it runs `Start.bat /hidden` with window style 0 and no wait. Keep the file name and the folder.
3. Removed. `.gitignore` already lists `start-error.log` (bb2e61d). The Builder does not edit `.gitignore`.
4. `VCV_DRY_RUN=1` still only prints the commands. With `/hidden`, the dry run also prints the dialog command and shows nothing.
5. `VCV_FORCE_FAIL=pip` is a test-only switch and works in the dry run only. It sends the run through the same failure routine.

Conditions:
- C1: Do not use `%MSGBOX%` inside a parenthesized block. Turn the dry-run section into labels and `goto`, for example `if not "%VCV_DRY_RUN%"=="1" goto :real`. Put the `echo` of the dialog command, the `VCV_FORCE_FAIL` check and the failure routine outside all `( … )` blocks.
- C2: The dialog text must contain no `'`, `&`, `|`, `<`, `>`, `%` or `)`. Write "did not", not "didn't". The text must say that `start-error.log` is in the Discord Clip Voice folder. A full `%~dp0` path is also allowed if the text has none of those characters.
- C3: Under "DOCS", cite the Microsoft Learn page for `System.Windows.MessageBox.Show(String, String, MessageBoxButton, MessageBoxImage)`. Also cite the WSH `Run` method page for the argument that `Enable-Startup.bat` passes.
- C4: In the Enable-Startup test, assert that `/hidden` comes after `Start.bat` inside the `Run` string. Do not only check that `/hidden` is somewhere in the file. Keep the existing assertions.
- C5: Only the copied `Start.bat` runs with `VCV_FORCE_FAIL`. The tests never run the repo's `Start.bat` with it. Keep the full suite green: `py -3 -m pytest -q`.

Recommendation: The Builder starts with C1, because the change to the dry-run block decides how the rest of `Start.bat` is laid out.