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

ITEM: v0-06 startup — Start.bat installs every runtime dependency and launches the tray app with no console (`pyw -3 app.py`); Enable-Startup writes a hidden-window VBS; a console fallback stays available
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.6 + Decisions 2026-12-04 "Architecture" ("Startup via pythonw app.py", user "approved") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`Start.bat` pip-installs only `vosk sounddevice keyboard` and runs the CONSOLE wrapper `discord_clip_voice.py`, then
`pause`. `app.py` (tray + window) needs `pystray pillow customtkinter` too, and the user wants no console window.
`Enable-Startup.bat` writes a VBS that runs Start.bat with window style 7 (minimized console).
`requirements-dev.txt` lacks `customtkinter` (window.py imports it).

SCOPE:
1. `Start.bat`: keep the Python-find, winget fallback and model download exactly as they are. The pip line installs
   `vosk sounddevice keyboard pystray pillow customtkinter`. Then it launches the tray app WITHOUT a console:
   `start "" pyw -3 app.py` (cite the Python docs for the `pyw` launcher), and exits without `pause`. If the pip install
   fails, it shows the error and pauses (so the user can read it) and does NOT launch.
   If the tray app is already running, `app.py`'s single-instance lock already makes the second start exit 0.
2. New `Start-Console.bat`: the old behaviour for debugging — same checks, runs `py -3 discord_clip_voice.py`,
   then `pause`.
3. `Enable-Startup.bat`: the VBS it writes runs `Start.bat` with window style 0 (hidden), `False` (no wait). Keep the
   file name `DiscordClipVoice.vbs` and the Startup folder path (the user already has that file).
   `Disable-Startup.bat` unchanged in behaviour.
4. `requirements.txt` (runtime: vosk sounddevice keyboard pystray pillow customtkinter) and `requirements-dev.txt`
   (`-r requirements.txt` + pytest). Start.bat may install from `requirements.txt` instead of the inline list.
5. A dry-run switch for tests ONLY: when the environment variable `VCV_DRY_RUN=1` is set, Start.bat / Start-Console.bat
   print the pip command and the launch command instead of running them (no pip, no app start, no pause).

TESTS (real `cmd.exe` runs of the real .bat files; NEVER the real Startup folder, NEVER a real app start):
- Enable-Startup.bat run with `APPDATA` pointing to a `tmp_path` folder (the bat reads `%APPDATA%`): the VBS appears
  at `<tmp>\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`, its text runs `Start.bat` with style
  0 and the absolute repo path; Disable-Startup.bat removes it. Feed `pause` an empty stdin so the test never hangs.
- Start.bat with `VCV_DRY_RUN=1`: output names all 6 packages (or requirements.txt holding them) and `pyw -3 app.py`;
  no `pause` wait; exit code 0. Start-Console.bat dry run names `discord_clip_voice.py`.
- requirements.txt lists exactly the 6 runtime packages; every third-party module imported by app.py, tray.py,
  window.py, controller.py, listener.py, settings.py, instance_lock.py is covered (parse imports with `ast`).
- REGRESSION: the Start.bat dry-run test (it names pystray/customtkinter and pyw app.py; the pre-fix Start.bat does
  neither).

OUT OF SCOPE: the real Startup folder (the Architect rewrites the user's VBS after accept, with the user's OK);
stopping the user's running console listener (PID 51088); any Python product code change; recognition changes;
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed) and
never run Start.bat without `VCV_DRY_RUN=1`.

RULES: real cmd.exe, no mocks of the .bat files; cite docs for `start`, `pyw`, VBS `WScript.Shell.Run` window styles;
never open the real mic, send real keys, or start the tray app with listening ON.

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

Measured everything I need. Writing the gate packet.

```
ITEM / TIER
v0-06 startup · Tier 1 · KIND code · single investigator packet (feature gap, no defect)

SYMPTOM (observed)
Pre-fix `Start.bat` with `VCV_DRY_RUN=1` ignores the switch entirely (stub `py.exe`/`pyw.exe`
= Git's echo.exe first on PATH so nothing real ran), exit 0:
  `-3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard`
  `-3 discord_clip_voice.py`
  `Press any key to continue . . .`
`where pyw` → `C:\Windows\pyw.exe`; `pyw -3 -c "import sys"` → 3.12.10. `requirements.txt` does
NOT exist; `requirements-dev.txt` = pytest, pystray, pillow (no customtkinter). Pre-fix VBS text
(APPDATA=temp, Startup dir pre-created): `CreateObject("WScript.Shell").Run
"""C:\...\DiscordClipVoice\Start.bat""", 7, False`. Pre-fix `Enable-Startup.bat` with the Startup
folder MISSING (what tmp_path gives) prints `The system cannot find the path specified.` then still
`Done. ...` and exits 0 — no VBS written. `py -3 -m pytest --collect-only -q` → 101 tests.

ROOT CAUSE
Feature gap, three independent parts, all MEASURED:
- Start.bat:23 pip-installs 3 packages; Start.bat:25 launches the console wrapper; :26 pauses.
  No branch reads VCV_DRY_RUN (measured above), no `start`/`pyw` anywhere.
- Enable-Startup.bat:3 hard-codes window style `7` (= minimized console). WSH `Run`'s
  intWindowStyle 0 = hidden, 7 = minimized; style 0 needs no console at all.
- requirements.txt absent; requirements-dev.txt:1-3 repeats 3 names instead of `-r requirements.txt`.
Third-party imports by ast over app/tray/window/controller/listener/settings/instance_lock:
`PIL`(pillow) tray.py:42, `pystray` tray.py:43, `customtkinter` window.py:38, `keyboard`
listener.py:35 + settings.py:26, `sounddevice` listener.py:36, `vosk` listener.py:37. Nothing else
(instance_lock.py/controller.py/app.py: stdlib + local only) → the 6-package set is exact.
Model path is relative (listener.py:44) and `start` inherits cwd, so `cd /d "%~dp0"` (Start.bat:3)
must stay, else pythonw's cwd breaks the model.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
1. Start.bat: keep lines 5-21 (find + winget fallback + model download) byte-identical; add right
   after `cd /d "%~dp0"`: `if "%VCV_DRY_RUN%"=="1" (echo <pip cmd with -r requirements.txt> &
   echo start "" pyw -3 app.py & exit /b 0)` (measured: the guard is valid with the var unset).
   Then pip `-r requirements.txt` + `if errorlevel 1 (echo the error & pause & exit /b 1)`; then
   `start "" pyw -3 app.py` (no `pause`). Docs: pyw = "windowed version that avoids creating a
   console window" (docs.python.org/3/using/windows.html); `start`'s first quoted token is the
   title (learn.microsoft.com/.../windows-commands/start); intWindowStyle table (the old
   cc364502 URL now 404s — measured; cite the WSH Run reference or ShowWindow's SW_ 0/1/7 values).
2. New Start-Console.bat: same 4 lines of checks + the same dry-run block, then
   `%PY% discord_clip_voice.py` + `pause`.
3. Enable-Startup.bat:3: `7` → `0` (name, path, `%~dp0`, `False` unchanged). Disable-Startup.bat
   untouched.
4. requirements.txt = the 6 names; requirements-dev.txt = `-r requirements.txt` + `pytest`.
5. tests/test_startup_bats.py (only this file; no new helper — see L15):
   - test_enable_startup_writes_hidden_vbs_and_disable_removes_it — APPDATA=tmp_path, test
     mkdirs `...\Programs\Startup` itself (real Windows always has it; measured that pre-fix then
     writes style 7, so the fail is the `, 0, False` assertion, not a missing file). Compare the
     repo path case-insensitively (`%~dp0` keeps the caller's casing).
   - test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG  (REGRESSION, L3 token in the NAME)
   - test_start_console_bat_dry_run_names_console_wrapper
   - test_requirements_txt_covers_every_third_party_import (ast; PIL→pillow map; `pytest.fail` if
     requirements.txt is absent so the before-run is an assertion, not an error)
   Run: `py -3 -m pytest -q tests/test_startup_bats.py`; full `py -3 -m pytest -q`.
   Keep green: all 101 existing tests (no Python product code changes, so nothing else is at risk;
   risk is low enough to just run the full suite).
   SAFETY (measured, this is the load-bearing detail of the REG test): pre-fix, with the real `py`
   the REG test would pip-install AND start the real console listener (real Alt+C) AND, in the
   before-tree where the model folder is absent, `curl`-download the model into that tree. Fix: the
   test puts `py.bat`/`pyw.bat` shims first on PATH (they log their args, exit 0). A .bat invoked
   without `call` never returns to its caller (measured: OUTER-2 never printed), so pre-fix the BAT
   dies at `py -3 --version` with an EMPTY dry-run output → clean assertion failure, no pip, no
   download, no listener. Post-fix it is green only if the dry-run block sits BEFORE the launcher
   find, so `py` is never invoked — hence step 1's placement. Also pass stdin=DEVNULL (measured:
   `pause` returns at once) and the ABSOLUTE .bat path: this box has
   `NoDefaultCurrentDirectoryInExePath=1`, so a bare name in cwd is "not recognized".

ALTERNATIVES CONSIDERED
- Keep Start.bat as the console launcher and have the VBS run `pythonw` directly: rejected — the
  model download/first-install belongs where the user double-clicks, and scope 1 fixes Start.bat.
- Startup shortcut (.lnk) / HKCU Run key instead of the VBS: rejected — the user already has
  DiscordClipVoice.vbs and the item freezes that file name and path (and a Run key can't hide a
  window style).
- Have the test create its own copy of Start.bat in tmp instead of stubbing PATH: rejected — it is
  no longer the real file, and `%~dp0` would point at a folder without the model (download).

RISK / BLAST RADIUS
- The user's OLD console listener (PID 51088) does not hold `Local\VoiceCommands.Listener`
  (instance_lock.py:30), so the tray app the fixed Start.bat launches WILL acquire the lock and run
  beside it → double Alt+C. Accept-time coordination stays with the Architect (already in the
  ledger) — do not "fix" it here.
- pythonw has no console: app.py:40's `already running` print and any startup traceback vanish. A
  pip exit 0 with a broken install is now silent — keep the `errorlevel` pause, and treat the
  tray/controller error paths as the only user-visible channel.
- `pyw` must be on PATH (it is here, C:\Windows); the winget fallback branch sets only `PY`. If
  `start` cannot find pyw it sets errorlevel, so add `if errorlevel 1 pause` after it.
- Must NOT change: lines 5-21 of Start.bat, `cd /d "%~dp0"`, the lock name, the model folder
  (protected), recognition code, Disable-Startup behaviour, VBS file name/path.

QUESTION FOR ARCHITECT
May the `VCV_DRY_RUN` block go immediately after `cd /d "%~dp0"` (i.e. before the launcher find,
whose text stays identical)? It is the only placement that lets the regression test's `py`/`pyw`
shims keep the fail-before run harmless while still turning the fixed script green — see SAFETY.

## LESSONS PROPOSED
- [runner] This harness sets `NoDefaultCurrentDirectoryInExePath=1`: `cmd /c Some.bat` in the cwd
  fails with "not recognized"; use an absolute path or `.\Some.bat`. Any test that runs a .bat
  must not rely on the cwd search.
- A `.bat` invoked from another `.bat` WITHOUT `call` never returns: the caller's remaining lines
  are skipped (measured: OUTER-2 never printed). This is also the trick that keeps a fail-before
  run of a .bat from doing real work — a `.bat` shim on PATH kills the old script at the shim call.
- `pause` returns immediately with `stdin=subprocess.DEVNULL`; `subprocess.run([r"...\x.bat"])`
  works on Windows without `shell=True` (measured, exit 0, output captured).
```

## Gate 1 decision (Architect)

APPROVE — dry-run block directly after `cd /d "%~dp0"` is allowed; apply the notes below.

Notes for the builder:
1. **Placement answer:** put the `VCV_DRY_RUN` block immediately after `Start.bat:3` and keep lines 5-21 byte-identical. This placement is the same in `Start-Console.bat`. The dry run then does not run the Python find. This is acceptable because the switch is for tests only (scope 5).
2. **winget fallback and `pyw`:** the fallback sets `PY` to the full `py.exe` path, so a bare `pyw` can be missing from PATH in that session. After line 21, set `PYW=pyw`. If `PY` is not `py -3`, set `PYW` to `%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe`. Launch with `start "" "%PYW%" -3 app.py` (keep the quotes). The dry-run output must still contain the text `pyw -3 app.py`.
3. **Hidden window and `pause`:** with VBS style 0, a pip failure at login makes `pause` wait in a window that nobody can see. Keep the pause for runs started by a double-click. Add the error text to `start-error.log` in the repo folder. Report this limit under DOCS FOR ARCHITECT.
4. **`echo` of special characters:** escape `&`, `|`, `>` and `<` with `^` in the dry-run echo lines. Show in the result that the dry-run output prints the exact commands.
5. **`requirements-dev.txt`:** `-r requirements.txt` resolves relative to the file's own folder. Confirm this with a pip docs URL. Do not run pip.
6. **REG test shims:** put the `py.bat` and `pyw.bat` shim folder FIRST on PATH. Use the absolute `.bat` path and `stdin=DEVNULL`. Add a timeout to `subprocess.run` (for example 60 s). Show the fail-before run: an empty dry-run output, no pip, no download, no listener.
7. **Do not change:** `Disable-Startup.bat`, the VBS file name and path, the lock name, the model folder, and the recognition code. Do not touch `CLAUDE.md` or `.forge/**`.
8. **Architect, after accept:** get the user's OK, then stop the old console listener (PID 51088). Only then rewrite the real Startup VBS and start the tray app. This prevents double Alt+C clips.

Recommendation: start the build with these notes, and stop the old listener before the first real start of the tray app.