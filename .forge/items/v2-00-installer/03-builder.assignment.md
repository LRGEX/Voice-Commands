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

ITEM: v2-00 installer — an Inno Setup per-user installer (`VoiceCommandsSetup-<version>.exe`) with a Start-menu shortcut and an Apps & features uninstall entry; install/upgrade/uninstall close the running app cleanly; uninstall removes autostart and asks whether to keep the settings
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v2.0 + Design intake I10 (per-user app layout), I12 ("first stage is the installer"), I14 (full auto, "approve anything necessary")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app is installed by hand (the Architect copied `dist\VoiceCommands` to `%LOCALAPPDATA%\Programs\VoiceCommands`
and made the Start-menu shortcut). There is no uninstall entry, no version, and nothing closes a running app before
files are replaced or removed.

FACTS (measured by the Architect, 2026-12-05):
- Inno Setup 6.7.3 is installed per-user: `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe` (not on PATH).
- `py -3 build_exe.py` builds `dist\VoiceCommands\` (177 MB, ~30 s); `VoiceCommands.exe --self-test` exists.
- The running app holds the named mutex `Local\VoiceCommands.Listener` (instance_lock.py). Its "Start with Windows" is
  the HKCU Run value `VoiceCommands` (autostart.py). Settings: `%APPDATA%\VoiceCommands\settings.json`.
- The user's app runs NOW from `%LOCALAPPDATA%\Programs\VoiceCommands\VoiceCommands.exe` (manual install).

DESIGN (binding):
1. App version: one constant (e.g. `version.py: VERSION = "2.0.0"`) used by the installer, the window footer/About
   later (v2.4), and `--self-test`'s report header.
2. Graceful quit: `VoiceCommands.exe --quit` asks a RUNNING instance to exit cleanly (e.g. a named event the app waits
   on in a small thread → the normal Exit path: listener joined, Tk destroyed on the main thread (L22), tray stopped,
   lock released) and returns 0 when it is gone (or 0 at once when none runs). Cite the Win32 docs for the event
   calls. Never call Tk from that thread.
3. `installer\VoiceCommands.iss`: AppId = one fixed GUID; AppName "Voice Commands"; AppVersion from version.py (pass
   it with ISCC `/D`); `PrivilegesRequired=lowest`; DefaultDirName `{localappdata}\Programs\VoiceCommands`; source =
   `dist\VoiceCommands\*` (recursesubdirs); Start-menu shortcut "Voice Commands" in `{userprograms}`; optional desktop
   icon task (unchecked); finish page "Launch Voice Commands" (postinstall, nowait, skipifsilent); UninstallDisplayIcon
   = the exe. Output `dist\VoiceCommandsSetup-<version>.exe`.
4. Before install/upgrade and before uninstall, the installer runs `VoiceCommands.exe --quit` from the install dir if
   it exists (wait up to 10 s), so no file is in use. Cite the Inno docs for `[Code]` / `PrepareToInstall` /
   `CurUninstallStepChanged` or `[UninstallRun]` (whichever is used).
5. Uninstall removes the HKCU Run value `VoiceCommands` (only that value; leave every other Run value alone — L42),
   removes the shortcuts and the install dir, and asks "Also delete your settings?" (default No). A silent uninstall
   (`/SILENT` / `/VERYSILENT`) keeps the settings.
6. `build_installer.py`: runs `build_exe.py`, then ISCC with the version, prints the setup path + size. `BUILD.md`
   gains the installer section.

TESTS:
- fast (default suite): `--quit` with no running instance → exit 0 quickly; `--quit` against a running test instance
  (test-unique mutex/event names, listening OFF, no window shown, no tray `run()` — reuse the v0-04 test seams) → the
  instance exits through the normal Exit path within 5 s; the .iss text holds the binding settings (parse it); the
  version is the same in version.py, the .iss /D call and the self-test header.
- slow (`-m slow`, `VCV_BUILD_TEST=1`): build the exe + the setup into tmp; run the setup SILENTLY into a tmp `/DIR=`
  with `/CURRENTUSER /NOICONS /SUPPRESSMSGBOXES /NORESTART` and a TEST AppId (a `/D` override, so the user's real
  install is never touched); check the installed exe's `--self-test` → RESULT ok; run the generated uninstaller
  silently; assert the tmp dir is gone and the TEST AppId's HKCU Uninstall key is gone. Snapshot BEFORE and compare
  AFTER: HKCU `...\CurrentVersion\Run` values, HKCU `...\CurrentVersion\Uninstall` subkeys, the user's Start-menu
  Programs folder — all must be identical (L42). The builder runs the slow test once and pastes its output.
- REGRESSION: the `--quit` against a running instance test (pre-fix has no --quit).

OUT OF SCOPE: the UI redesign (v2.1+), code signing, auto-update, an admin/all-users install, installing over the
user's REAL install (the Architect does that after v2.4), recognition changes, `vosk-model-small-en-us-0.15/`
(protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES (L27, L36, L42 and all lessons): never touch the user's real install dir, real Run value, real Start-menu
shortcut or real Apps & features entry; never `--quit` the user's REAL running app (use test-unique names); never show
a window or dialog on the desktop (silent installer flags only; the test instance stays withdrawn); save real state
before any real-system probe and prove it unchanged after; delete every tmp folder and test registry key.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)
- L36 A measured number in a result names its conditions (model loaded? listening? cold/warm). Never use
  `start`/GUI or a real Start.bat run in a role (old L27/L29, archived). (spot check v0-05)
- L37 Audio on this PC: only MME (and DirectSound) accept 16000 Hz/1 ch/int16; WASAPI and WDM-KS refuse. MME cuts
  device names to 31 chars; one mic appears on 4 host APIs, so look names up on MME only. `import sounddevice` costs
  ~237 ms (Pa_Initialize) — never import it lazily in a Tk callback. Hot-plug needs `sd._terminate()`+`_initialize()`
  with no open stream. (v1-01b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L40 PyInstaller 6 onedir: `--add-data` lands in `_internal/`, never beside the .exe (the model is copied post-build).
  `--collect-all vosk` pulls tqdm → pandas/scipy (267 MB): exclude them (177 MB with the model). A `--windowed` exe has
  `sys.stdout = None`: the self-test's evidence is its `--report` file. Build: `py -3 build_exe.py` (~30 s). (v1-02)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)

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
v2-00 installer — Tier 1, KIND code, risk high

SYMPTOM
not reproduced: there is no defect, the capability is absent. Measured on HEAD 71b7b0c (repo unchanged after my run:
`git status --porcelain` shows only the runner's own untracked .forge files, HEAD 71b7b0c):
- `py -3 app.py --quit` → `app.py: error: unrecognized arguments: --quit`, EXIT=2.
- `ls -d installer` → No such file or directory; grep finds no `version.py`, no `VERSION`, no `build_installer`,
  no ISCC call in the repo (only inside `.forge/items/**` assignments).
- `dist\VoiceCommands.exe --self-test --report …` → exit 0, `RESULT: ok`, header has NO version line (3.6 s).

ROOT CAUSE
The app has exactly one exit route and no second source of truth for a version; nothing outside the process can end it.
- MEASURED `app.py:114-126` `_parse_args` knows only --paused/--show/--self-test/--settings/--report; `app.py:56-59`
  takes the mutex as its first act, so nothing outside can even detect the app.
- MEASURED the only exit path is Tk-bound: `app.py:64-66` `request_exit()` → `window.request("exit")`
  (`window.py:188-190`) → `drain()` (`window.py:206-232`, the only Tk writer) → `_shutdown()` (`window.py:1075-1082`)
  → `app.shutdown()` (`app.py:68-73`: controller.exit, window.close, tray.stop, lock.release).
- MEASURED `instance_lock.py:30` one mutex, also taken by `discord_clip_voice.py`, so "mutex busy" alone names no
  process and gives no way to ask it to leave; `autostart.py:32` `RUN_VALUE = "VoiceCommands"` is the only Run-value
  name (the .iss would hold a second copy of it); `settings.py:35-36,52-54` = `%APPDATA%\VoiceCommands\settings.json`.
- MEASURED the mechanism the design needs, cross-process, in %TEMP% (ctypes CreateEventW/OpenEventW/SetEvent/
  WaitForSingleObject): a child holding a manual-reset `Local\…` event woke 0.051 s after SetEvent; the event object
  disappeared 0.021 s after the owner closed its handle while the owner process still lived, and OpenEventW then failed
  with ERROR_FILE_NOT_FOUND (2) → "no instance ⇒ exit 0 at once" and "gone" are both expressible. `python app.py`
  module-level import cost 0.66 s cold (frozen startup is inside the measured 3.6 s).
- MEASURED Inno 6.7.3 (`%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`, `/?` lists `/D<name>[=<value>]`): a skeleton
  .iss with `PrivilegesRequired=lowest`, `DefaultDirName={localappdata}\Programs\VoiceCommands`,
  `{userprograms}` shortcut, `[Registry] … Flags: uninsdeletevalue`, `[Run] postinstall skipifsilent`,
  `UninstallDisplayIcon={app}\VoiceCommands.exe`, `[Code] PrepareToInstall` + `CurUninstallStepChanged` +
  `SuppressibleMsgBox` + `Exec(…ewWaitUntilTerminated)` compiles (2.1 MB setup); `Source: dist\VoiceCommands\*`
  (179 MB, recursesubdirs, lzma2) compiled in 47 s into a 62 MB setup.
- MEASURED ISCC `/D<name>=<value>` CANNOT carry a space even quoted (`/DQuitArgs="--quit --quit-event X"` →
  `Unknown option: --quit-event`); `/DQuitEvent=NAME` + `#if QuitEvent != ""` `#define QuitArgs "--quit --quit-event " + QuitEvent`
  compiled and produced exactly that string (checked via the output filename). Git-Bash also mangles `/D…` into a path
  (`You may not specify more than one script filename`) unless `MSYS2_ARG_CONV_EXCL='*'`.
- HYPOTHESIS (unmeasurable without a real install): `SuppressibleMsgBox` returns its DefaultButton under
  `/SILENT|/VERYSILENT|/SUPPRESSMSGBOXES` (Inno docs, [Code] section), and `AppId={{GUID}` + PrivilegesRequired=lowest
  writes `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{GUID}`.
- MEASURED (L42 class, NOT in the item): the generated uninstaller deletes the Run value NAME and runs the quit args
  COMPILED INTO IT. A tmp install with only a TEST AppId would still delete the user's real `VoiceCommands` Run value
  and `--quit` the user's REAL running app. `tests/conftest.py:56-207` guards only the pytest process, not a spawned
  uninstaller. So AppId, RunValue AND the quit event must all be /D-overridable.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `version.py` (new): `VERSION = "2.0.0"`, the single source; `installer/VoiceCommands.iss` then has NO version literal
  (`#ifndef AppVersion` → `#error`, MEASURED `#error` works) and `build_installer.py` always passes `/DAppVersion=`.
- `quit_request.py` (new, ctypes like `instance_lock.py:8-24` with the CreateEventW/OpenEventW/SetEvent/
  WaitForSingleObject/CloseHandle doc links): `EVENT_NAME=r"Local\VoiceCommands.Quit"`, `create(name)`,
  `request_quit(name, timeout=10)` (absent ⇒ 0 at once; else SetEvent then poll OpenEvent until gone ⇒ 0, timeout ⇒ 1).
- `app.py`: `--quit` / `--quit-event NAME` handled ABOVE `instance_lock` (like `--self-test`, `app.py:49-55`);
  `main(quit_request=False, quit_event_name=None)`; after `tray.run()` start a daemon `WaitForSingleObject(handle,100)`
  loop that calls the SAME `request_exit()` (`app.py:64-66`) — never Tk; close the event handle in `finally`
  (`app.py:98-110`) as the LAST statement, after `lock.release()`. `self_test.py:136-139`: `version: {VERSION}` in the
  header + add both new modules to `_check_imports` (`self_test.py:60`).
- `installer/VoiceCommands.iss` + `build_installer.py`: everything in DESIGN 3/4/5, plus `/D`-overridable
  `AppId`, `RunValue`, `QuitEvent`, `DefaultDirName`, `OutputDir/OutputBaseFilename`, `CloseApplications=no`
  ([Code] `PrepareToInstall` + `usUninstall` do the `--quit` and the `SuppressibleMsgBox(… MB_DEFBUTTON2, IDNO)`);
  `build_installer.py` finds ISCC via `--iscc`/env/PATH/the per-user default, exposes a pure `iscc_args()` for tests.
  `BUILD.md`: installer section.
- REGRESSION: `tests/test_quit.py::test_quit_exits_a_running_instance_VC200_REG` —
  `py -3 -m pytest -q tests/test_quit.py` — real `app.main(start_listening=False, lock_name=…, quit_event_name=<uuid>)`
  in-process (TrayIcon.run patched, window withdrawn) with a Timer thread running the REAL CLI
  `py -3 app.py --quit --quit-event <uuid>`; asserts rc 0, exit < 5 s, `lock.release` seen (probe `InstanceLock` acquires
  after), `tk_violations == []`; the Timer must ALSO queue a fallback exit at ~8 s so the pre-fix run terminates
  (pre-fix: subprocess rc 2 → plain assertion failure). Fast extras in the same file/`tests/test_installer.py`:
  `--quit` with no instance → rc 0 < 2 s; parse `installer/VoiceCommands.iss` (existence check + `pytest.fail`, RL9) for
  every DESIGN 3/4/5 literal, `RunValue` == `autostart.RUN_VALUE`, settings folder == `settings.SETTINGS_FOLDER`,
  the /D set from `build_installer.iscc_args()`, version == the report header; slow (`VCV_BUILD_TEST=1 -m slow`):
  build + TEST-AppId/TEST-RunValue/TEST-QuitEvent silent install into tmp `/DIR`, exe `--self-test` ok, silent
  uninstall, tmp dir + TEST Uninstall key gone, HKCU Run values / Uninstall subkeys / the user's Start-menu Programs
  folder identical before/after.
- Must stay green: whole suite (`py -3 -m pytest -q`, last 176 pass) — specifically `test_packaging.py:19-22`
  (`PRODUCT_MODULES`/`LOCAL_MODULES` must gain the new stdlib-only modules or the requirements test fails),
  `test_app.py` (app.main seam pins), `test_lock.py`, `test_self_test.py`.

ALTERNATIVES CONSIDERED
- Let Inno's Restart Manager do it (`CloseApplications=yes`, no `--quit`): rejected — RM sends WM_CLOSE, which
  `window.py:171,1072-1073` maps to hide-to-tray, so the app would never exit; and it pops a dialog in a normal install.
- Kill the PID from `[Code]` (tasklist/TerminateProcess): rejected — not the normal Exit path (listener not joined,
  lock not released by the app, a settings save could be cut mid-write), which DESIGN 2 forbids.

RISK / BLAST RADIUS
- `--quit` is a wiring change in `app.py`'s exit order: the event handle must close only AFTER `lock.release()` (L39) and
  the watcher must never touch Tk; a daemon thread blocked in a Win32 wait must not delay interpreter exit.
- `--quit` while `discord_clip_voice.py` (console) runs: returns 0 without stopping it (the wrapper has no event).
- A `--quit` in the millisecond before the app creates the event reads "not running" (HYPOTHESIS, unchanged by the fix).
- Must NOT change: recognition, the tray/window exit semantics, the real Run value / real AppId / real install dir
  (roles never touch them; the Architect installs after v2.4), `vosk-model-small-en-us-0.15/`.

QUESTION FOR ARCHITECT
Do you approve the two test-only seams the L42-safe slow test needs — `VoiceCommands.exe --quit --quit-event <name>` and
`/D`-overridable `AppId` / `RunValue` / `QuitEvent` in the .iss (defaults = the real ones)? Without them the generated
uninstaller deletes the user's real Run value and can quit his running app (measured mechanism, above).

## LESSONS PROPOSED
- ISCC `/D<name>=<value>` cannot carry a space even quoted (`Unknown option: --quit-event`): build multi-flag strings
  inside the .iss (`#if X != ""` + string concat, both measured), pass only space-free values from the command line.
- In Git-Bash, `ISCC /Dx=1` is path-converted to `/c/…/Git/Dx=1` → "You may not specify more than one script filename";
  set `MSYS2_ARG_CONV_EXCL='*'`.
- An Inno uninstaller repeats the Run-value NAME and the quit-args compiled into it, so a tmp "test install" still hits
  the user's real Run value and real running app unless AppId + RunValue + quit event are all overridable (L42 class).
- Measured packaging numbers: ISCC lzma2 over the 179 MB `dist\VoiceCommands` = 47 s → 62 MB setup; frozen exe
  startup + full self-test = 3.6 s; a manual `--quit` round trip must fit well inside that budget.
```

## Gate 1 decision (Architect)

APPROVE — approve both test-only seams (`--quit-event <name>`, and `/D`-overridable AppId, RunValue and QuitEvent; the defaults are the real values); this is not a re-scope.

Notes for the builder:
1. **Event timing.** Create the quit event right after `lock.acquire()` succeeds. Start the watcher thread only after `window` exists. A manual-reset event stays signalled, so an early `--quit` is still handled. This makes the "not running" window during startup smaller.
2. **Watcher thread.** The watcher only calls `request_exit()`. It never calls Tk, the controller or the tray. Make it a daemon with a 100 ms wait so it never blocks interpreter exit. Close the event handle as the last statement in `finally`, after `lock.release()` (L39).
3. **Run value.** The installer must not create or change the Run value at install. "Start with Windows" stays the app's own switch. Remove only the value at uninstall: use `ValueType: none` + `uninsdeletevalue`, or `RegDeleteValue` in `usUninstall`. Cite the Inno docs for the one you use. In the slow test, assert that the TEST RunValue does not exist after the silent install.
4. **Old exe without `--quit`.** The current manual install has no `--quit`, so argparse returns rc 2. `PrepareToInstall` must not hang or crash on any non-zero rc. Log the rc and continue, and let Inno's file-in-use handling take over. Describe this in "DOCS FOR ARCHITECT": before the first real setup run, the Architect exits the app from the tray.
5. **`request_quit` polling.** Close every handle that `OpenEventW` returns during polling. If the requester keeps a handle open, the event never disappears and every call times out.
6. **`version.py` and `instance_lock.py`.** Add both new modules to `PRODUCT_MODULES`/`LOCAL_MODULES` in `test_packaging.py` and to `_check_imports`. Pin `--quit` with no instance at < 2 s.
7. **Slow test cleanup.** If the slow test fails, a `finally` still runs the TEST uninstaller. It also deletes the tmp dir and the TEST Uninstall key. Paste the slow-test output in the result.
8. **Lessons.** The proposed lessons are measured and useful. The Architect files them after acceptance.

Recommendation: build as planned with notes 1-7. Notes 3 and 4 have the highest risk.