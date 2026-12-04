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

ITEM: v0-04 tray app — app.py + tray.py: the listener on a worker thread, a tray icon with status colour + tooltip, a Listening on/off toggle, Exit, and a single-instance lock shared with the console wrapper
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" and "Architecture" (user "approved") + Roadmap v0.4 + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only as a console script. The user wants a tray app (v0) with a status window next (v0-05). This item
adds the tray and the thread structure the window will plug into.

DESIGN (binding, from the approved architecture):
- Threads: the MAIN thread is reserved for Tk (v0-05 puts the CustomTkinter window there). So the tray must NOT own
  the main thread: use pystray's detached mode or its own thread — the investigator MEASURES in the installed pystray
  0.19.5 source (`%APPDATA%\Python\Python312\site-packages\pystray\_win32.py` + `_base.py`) which calls are safe from
  which thread on Windows (run / run_detached / icon.icon / icon.title / icon.menu / update_menu / stop) and cites the
  lines. In this item the main thread runs a small loop (or `threading.Event.wait`) that v0-05 replaces with Tk.
- One `AppController` (in `app.py` or `controller.py`) owns the state: listening on/off, last status, the listener
  thread, the events queue. Only the controller starts/stops the listener. UI parts (tray now, window later) call
  controller methods and read its state; they never touch the listener or its thread directly.
- Events flow: Listener → its `queue.Queue` → ONE dispatcher thread in the controller → state update → notify
  subscribers (the tray). No other thread reads the listener queue.
- Toggle OFF = set the listener's stop event and join it (≤ 2 s); the mic stream is closed. Toggle ON = a NEW Listener
  on a new thread with the current settings (settings.load). Toggling twice quickly must never leave two listener
  threads (two listeners = double hotkeys).
- Exit = stop the listener (join ≤ 2 s), stop the dispatcher, stop the tray icon, release the lock, process ends.
- Status → icon: green = listening, grey = paused (off), red = error (listener error event or no command left), plus
  a short tooltip ("Voice Commands — listening (2 commands)" / "paused" / "error: <message>"). Icons are drawn with
  Pillow in code (no image files needed). Last trigger shown in the tooltip ("last: discord clip that 1.00").
- Menu: a disabled status line, "Listening" (checked item = toggle), "Exit". ("Open window" comes in v0-05.)
- Single instance: a Windows named mutex via ctypes (`CreateMutexW` + `GetLastError() == ERROR_ALREADY_EXISTS`;
  cite the Microsoft docs) named e.g. `Local\VoiceCommands.Listener`. BOTH `app.py` and `discord_clip_voice.py`
  take it, so the tray app and the console wrapper can never run together. A second start prints / shows
  "already running" and exits with code 0 without starting a listener. The mutex is released at exit (and by the OS
  on a crash).
- Settings errors and listener warnings (unknown words) appear in the tooltip/status line, never as a crash.

SCOPE: `app.py` (entry: `py -3 app.py`), `tray.py`, the controller module, the lock helper, the lock call in
`discord_clip_voice.py`, tests. `listener.py` / `settings.py` only if a seam is missing, and then no behaviour
change (state each line changed).

TESTS (real pystray/Pillow objects, real Listener on WAV sources with an injected sender, real Windows mutex; lessons
L1–L15):
- controller: toggle on → listening event → state "listening"; toggle off → listener thread dead within 2 s and state
  "paused"; on/off/on/off fast (10 cycles) → never more than ONE live listener thread (count threads);
- dispatcher: a triggered event from a WAV fixture updates "last trigger"; an error event → state "error";
- exit: every thread the app started is dead within 3 s;
- tray: the icon image per state is created (size, colour of the centre pixel differs per state); the menu has the
  3 entries and the checked state follows the controller. Do NOT call `icon.run()` in tests (no real tray icon).
- single instance: first acquire OK, a second acquire with the same (test-unique) name reports "already running",
  release then re-acquire OK; `discord_clip_voice.main` exits 0 without a listener when the lock is held;
- REGRESSION: the 10-cycle toggle test (no second listener thread).

MANUAL CHECK (builder, once, write the result): start `py -3 app.py` for ~10 s with a fake/WAV audio source or with
the listener OFF (do NOT open the real mic, do NOT send real keys — the user's own listener may be running), confirm
the tray icon appears and Exit ends the process; then confirm no python process from this check is left.

OUT OF SCOPE: the window (v0-05), pythonw/startup (v0-06), settings editing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (pystray, Pillow ImageDraw, ctypes CreateMutexW/GetLastError/ReleaseMutex/CloseHandle); test-only helpers
live under `tests/` (L15); never open the real mic or send real keys.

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
- L14 `git rev-parse --git-common-dir` prints the MAIN `.git` (absolute) from a linked worktree but `.git` (relative)
  in the main checkout; resolve it against the cwd. `model_locator.py` checks the local model folder FIRST. (v0-03b)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)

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

All measurements are in. Here is the gate packet.

```
ITEM / TIER
v0-04 tray app (app.py + tray.py + controller + lock) · Tier 2 · code · NEW-CODE · risk high

SYMPTOM
not a defect — no tray code exists at all. `grep -rn "pystray|tray|mutex" --include=*.py .` → zero hits;
`py -3 -m pytest -q --collect-only` → `56 tests collected in 0.05s`; deps present: pystray 0.19.5,
pillow 12.3.0, customtkinter 6.0.0 (`py -3 -c "import pystray,PIL,customtkinter;…"`). No .forge/specs/ dir;
the spec is ledger Decisions 2026-12-04 + Roadmap v0.4 (I5 "Locked").

ROOT CAUSE
The layer is missing, and six measured platform facts dictate its shape (all MEASURED unless marked):
 1. `Icon.run()` "must be called from the main thread" (_base.py:194) → unusable with Tk in v0-05.
    `run_detached()` spawns its OWN NON-daemon thread (_win32.py:130-131). m1: returns in 0.1 s, `icon._thread`
    daemon=False → a missed `stop()` hangs the process forever.
 2. `stop()` = `PostMessage(WM_STOP)` (_win32.py:133-134) → cross-thread safe: m1 stop() from another thread
    returned in 0.000 s, loop thread dead in <0.05 s. BUT `stop()` is guarded by `if self._running`
    (_base.py:249) which `_mark_ready` sets only once the loop is up (_base.py:299). m2: `run_detached(); stop()`
    → returned 0.0000 s, `_running=False`, and 0.4 s later the loop thread was ALIVE with `_running=True`
    (silent leak). ⇒ readiness must be recorded in the `setup` callback, which pystray runs on its setup thread
    after `_mark_ready` (_base.py:390-403), and Stop/Exit must wait on it.
 3. `icon.icon` / `icon.title` setters call `Shell_NotifyIcon` on the CALLING thread (_base.py:127-138, 146-153 →
    _win32.py:71-85); m1: set from another thread while the loop owned the window, 0.014 s, no error.
 4. `menu`/`update_menu` rebuilds the HMENU on the calling thread (_win32.py:99-112) while the loop thread uses that
    same handle in `TrackPopupMenuEx` (_win32.py:193-225) — the ONE call the dispatcher must NOT make. It is not
    needed: every menu click is wrapped by `_handler`, which re-runs `update_menu()` on the loop thread in a
    `finally` (_win32.py:283 + _base.py:314-332), re-evaluating `checked`. So the checked item follows the
    controller for free; only the status LINE text goes stale until the next click.
 5. `NOTIFYICONDATAW.szTip` is `WCHAR*128` (_util/win32.py:160). m8: `icon.title = "t"*129` on a visible icon
    raises `ValueError: string too long (129, maximum length 128)` inside the setter → would kill the dispatcher.
    127/128 chars pass. The tooltip must be capped (pystray pipes `title` straight into `szTip`, _win32.py:80-85).
 6. Mutex (m3/m4): a second `CreateMutexW` returns a VALID handle + last-error 183 ⇒ check the error, not the
    handle. `bInitialOwner=False` ⇒ `ReleaseMutex` fails with 288 ERROR_NOT_OWNER even on the creating thread, so
    "release" = `CloseHandle` (object dies with the last handle; OS closes it on a crash) — after CloseHandle the
    next acquire reports err 0. Use one `WinDLL("kernel32", use_last_error=True)` + `ctypes.get_last_error()`
    (mixing plain `windll` read 0 instead of 183). `CreateMutexW(None, False, "")` SUCCEEDS as an unnamed mutex ⇒
    reject an empty name.
 No listener seam is missing: `Listener(events=…, stop_event=…, send_key=…, audio_source=…, model=…)` (listener.py:94)
 already lets ONE controller-owned queue serve every new Listener, so the dispatcher never switches queues.
 listener.py / settings.py need no change.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
 • instance_lock.py — `LOCK_NAME = r"Local\VoiceCommands.Listener"`, `InstanceLock.acquire()` (set_last_error(0) →
   CreateMutexW(None, False, name) → handle and err==183 = "already running"; empty name → ValueError),
   `release()` = CloseHandle. Docs: CreateMutexW / GetLastError / CloseHandle (synchapi, errhandlingapi,
   handleapi) + ERROR_ALREADY_EXISTS 183 + "Local\" namespace (termserv/kernel-object-namespaces) +
   docs.python.org/3/library/ctypes.html#ctypes.get_last_error.
 • controller.py — `AppController`: ONE `queue.Queue` + ONE dispatcher thread (`get(timeout=0.25)`, L2) +
   `subscribe(fn)`; `start_listener()` from `settings.load(path)` via an injectable `listener_factory`; thread names
   "vcv-listener"/"vcv-dispatch" so tests can count them; `stop_listener()` = stop_event.set() + join(2) under one
   toggle lock (never a second listener); `toggle()`; `exit()`; `state`/`tooltip` ("listening (N commands)",
   "paused", "error: …", "last: <phrase> <conf>"); settings errors in `self.errors` → tooltip, never raised.
 • tray.py — 3 Pillow RGB 64×64 images built once (`Image.new` + `ImageDraw.Draw().ellipse`, docs pillow
   Image.html/ImageDraw.html); menu = disabled status line + "Listening" (`checked=lambda item: c.listening`) +
   "Exit"; `run()` = `run_detached(setup=…)` setting `visible=True` + a ready Event; `stop()` = wait ready (≤2 s)
   then `icon.stop()`; `refresh()` touches icon/title only on change, title capped ≤120 chars.
 • app.py — `main()`: lock → controller + tray → main thread `Event().wait()`; Exit releases the lock, returns 0.
 • discord_clip_voice.py — `main(settings_path=None, lock_name=None) -> int`: lock FIRST (a second start must not
   write settings.json), print "already running", return 0; `sys.exit(main())` at the bottom.
 REGRESSION: `test_toggle_10_cycles_ITEM04_REG_one_listener_thread` in `tests/test_app.py`;
   `py -3 -m pytest -q tests/test_app.py -k ITEM04` from the repo root.
   FAIL-BEFORE TRAP (L13/L18): a test file importing app/tray/controller at module level is a LOAD error in the
   before tree. Import them INSIDE the tests through `tests/app_helpers.py` (copied: path contains "test") whose
   ModuleNotFoundError handler raises `pytest.fail("tray item not built yet")` — no load-error words.
 Plus tests/test_lock.py (first/second/re-acquire, empty name, `discord_clip_voice.main(lock_name=…)` → 0 with the
 lock held), tests/test_tray.py (images + 3 menu entries + checked; never run()/run_detached), tests/test_controller.py
 (on→listening, off→dead ≤2 s, 10 cycles = ≤1 live listener thread, trigger/error → state, exit = all threads dead ≤3 s).
 Must stay green — all 56: test_listener, test_multi_command, test_model_path, test_settings, conftest guards.
 EDIT tests/test_settings.py:265-268 (call it with a test-unique `lock_name`; path-less main() then still hits the
 APPDATA guard) and keep tests/test_listener.py:151 true (importing the wrapper creates no mutex).

ALTERNATIVES CONSIDERED
 • `icon.run()` on a dedicated thread instead of `run_detached()`: the docstring forbids it (_base.py:194) and it
   blocks, leaving no main thread for v0-05's Tk. Rejected.
 • `ReleaseMutex` as the lock release: measured ERROR_NOT_OWNER (288) with the standard `bInitialOwner=False`
   create; `CloseHandle` is the correct release and also covers a crash. Rejected.
 • A dispatcher per listener (its own queue per toggle): needs re-pointing each cycle and briefly runs two
   dispatchers — the same class of bug as two listeners. One queue, one dispatcher. Rejected.

RISK / BLAST RADIUS
 Must NOT change: grammar/threshold/cooldown, the event dict shapes, `Listener.run()` semantics, the console
 wrapper's stop/join, the 56 tests. New visible behaviour: a second start exits 0 with "already running"
 (Start.bat too). The tray loop thread is non-daemon, so Exit must really stop the icon — the exit test asserts
 THREADS die, not that main() returned. `_IterableSource._feed` is a daemon thread (listener.py:208) that lingers
 while a generator blocks, so the exit test's source must end ≤50 ms after the stop. `Model()` costs 0.45 s per
 toggle (measured) → inject the session `model` fixture in tests; production toggle shows ~0.5 s before
 "listening". DestroyIcon/LoadImage inside a cross-thread `icon.icon` (_win32.py:344-366) racing the loop's paint
 is an accepted bounded race — HYPOTHESIS, not reproduced as a fault. Menu status text refreshes only on a click;
 the tooltip carries live status.

QUESTION FOR ARCHITECT
 An unexpected listener end (WAV EOF in tests, or `run()` returning without a stop request) — state "paused" or
 "error"? I propose "paused" + tooltip "listener ended" (red stays reserved for the `error` event / no command left).

## LESSONS PROPOSED
- pystray 0.19.5 `run_detached()` starts a NON-daemon thread (_win32.py:131) and `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`): the icon leaks and the process never exits. Record readiness in the `setup`
  callback and wait for it before stopping (measured).
- `NOTIFYICONDATAW.szTip` is 128 wide (`_util/win32.py:160`): setting `icon.title` to 129+ chars on a visible icon
  raises ValueError inside the setter (measured) — cap the tooltip.
- Win32 mutex singleton: the second `CreateMutexW` still returns a valid handle (err 183); with
  `bInitialOwner=False` `ReleaseMutex` always fails 288, so CloseHandle is the release (measured).
- [runner] An item's REGRESSION for a NEW-CODE item cannot fail by assertion on the before tree unless the new
  modules are imported inside the tests behind an existence check — a module-level import is graded a load error
  (L13/L18). State that in the item so the builder does not get a vacuous fail-before.
```

## Gate 1 decision (Architect)

APPROVE — plan as written, plus the binding notes below.

Notes (binding on the builder):
1. Answer to the investigator's question: an unexpected listener end sets state "paused" with tooltip "listener ended", and `listening` becomes False. The next toggle ON then starts a new listener. Exception: if an `error` event came before the end, keep state "error". Do not overwrite it with "paused".
2. Manual check without the mic: `app.main()` must accept `start_listening: bool = True`, and `app.py` must accept a `--paused` CLI flag. The builder runs the manual check with `py -3 app.py --paused` only. In that mode no `Listener` and no `sounddevice` stream exist.
3. Lock order in `app.py`: take the lock before `settings.load`, the same as in `discord_clip_voice.py`. A second start must not write `settings.json`.
4. Exit path: `controller.exit()` must never join the thread it runs on. Exit comes from the tray loop thread and joins the listener and dispatcher threads. The tray loop then ends through `icon.stop()`. Add an assertion or guard for `threading.current_thread()`.
5. The main thread must not wait without a timeout. Use `while not done.wait(0.5): pass` so that Ctrl+C still works on Windows. v0-05 replaces this loop with Tk.
6. Subscriber exceptions: the dispatcher catches and records every exception a subscriber raises (for example in `tray.refresh`). The dispatcher thread must never die from one.
7. The `Model()` cost per toggle (~0.5 s) is accepted for v0. Do not cache the model in this item.
8. Lessons: accept all four proposed lessons for the ledger after gate 2.

Recommendation: send the item to the builder with notes 1–6 attached to the assignment.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
Q1 — does it fix the item completely?

**Assigned claims from this diff: PASS.**
1. *A refused start repaints the tray* — `start_listener` now calls `_notify()` after `_toggle_lock` (`controller.py:103-115`), and the extended `test_a_run_that_misses_the_join_budget_is_never_doubled` pins it. Measured against pre-fix `8ad247d` (temp copy of the pre-fix tree + HEAD test files): the assertion `any("has not stopped" in text for text in seen)` **FAILED** there — correct defect, not tautological.
2. *A setup error releases the lock* — `app.py:43-62` builds the controller/tray inside `try` and null-guards the `finally`; `test_tray_main_releases_the_lock_when_setup_fails` **FAILED** on `8ad247d` (probe `acquire()` False). Root cause confirmed at `app.py:30-62` (lock → try → finally release).
3. *Pins for gate note 1 and the self-join guard* (added by this diff, guarding code that already existed): non-tautological — I mutated the temp HEAD copy three ways and each test went red: `_note_end` guard → `if True` → test 1 FAILED; `stop_listener` `state != STATE_ERROR` → `if True` → test 2 FAILED; unconditional dispatcher join → self-join test FAILED (`controller.py:188-196`, `:204-215`).

**Item-level FAIL (the diff does not cause it, but the item is not complete):** an unexpected listener end changes state and **never notifies subscribers**. `_run_listener`'s finally calls `_note_end` (`controller.py:199-215`); the Listener's last event is `{"type":"stopped"}` (`listener.py:157`) and `_handle` deliberately changes nothing for it (`controller.py:245-247`), so the dispatcher's `_notify()` (`controller.py:228`) fires while the state is still `listening`, and `_note_end` then sets `paused`/`"listener ended"` with no notify. The tray keeps the previous icon/title **forever** (no further event arrives). Measured with a real `TrayIcon` + real `Listener` on `phrase.wav`, 3/3 runs:

```
EOF title  = 'Voice Commands — listening (1 command) — last: discord clip that 1.00'
EOF tooltip= 'Voice Commands — paused (listener ended) — last: discord clip that 1.00'
(toggle-off path is fine: the pause happens before the "stopped" event is dispatched)
```

Reachability: with the real mic, `run()` only ends via error (notifies) or stop (state set before the event), so today the stale path needs an injected/WAV source (gate note 2's manual mode, tests, future sources). The controller nonetheless defines and displays that state; the tray contradicts it and there is no test asserting tray ↔ controller agreement.

Test commands + results (project repo, unmodified):
- `py -3 -m pytest -q` → **81 passed** (10.4 s)
- `py -3 -m pytest -q tests/test_app.py tests/test_controller.py tests/test_tray.py tests/test_lock.py` → **25 passed**
- pre-fix `8ad247d` temp tree + HEAD `tests/` (model copied in): lock test FAILED, refusal assertion FAILED, the two pin tests passed as expected
- mutation checks on temp HEAD copy: 3/3 red as listed above

Test-quality note: no accept-anything fake; `_FakeRun`/`_StuckListener` fake only `run()`/`stop_event`, never the controller logic, and `_FakeRun`'s `shown` event makes the error precede the end deterministically (L12-style). Fail-before in `09-failbefore.result.md` ran **only** `tests/test_app.py -k ITEM04`, so the two new controller tests and the new lock test had no runner fail-before evidence — I supplied it by hand above.

Q2 — findings
- **major** — tray status not notified on the unexpected-end path (`controller.py:204-215`; `tray.py:92-103` only repaints from `refresh`). Fix: `_notify()` after the state change, outside `_run_lock`, plus a test `tray.icon.title == controller.tooltip[:TITLE_MAX]` after a WAV EOF. (If the Architect judges it out of this item, it must at least be pinned as a follow-up; the UI would otherwise lie about the state.)
- **minor** — `subscribe()` still documents "on the dispatcher thread" (`controller.py:98-100`) while the refusal path notifies on the caller's thread (`controller.py:113`), so `tray.refresh` (`tray.py:92-103`) can run concurrently; a Tk subscriber in v0-05 would be a real hit. Still open from audit 10.
- **minor** — nothing tests `app.main(start_listening=False)` / `--paused` (no `Listener`, no `sounddevice` stream — gate note 2's mode); only the manual check covers it, and `tests/conftest.py` would merely catch a mic, not a missing-mode bug.
- **minor** — `requirements-dev.txt` now declares pystray/pillow, but no runtime requirements exist: after a Start.bat-only install, `py -3 app.py` fails at import. Out of scope here (Start.bat), so: **DOCS FOR ARCHITECT** — v0-06 must add `pystray pillow` to Start.bat, and CLAUDE.md's *Files* section should list `app.py`, `tray.py`, `controller.py`, `instance_lock.py` and the tray entry (`py -3 app.py [--paused]`).
- **minor** — manual check: 6 s (item said ~10 s) and the real process was "stopped by me"; the Exit click was exercised in-process, not on the live icon. Residual risk is the real WM_STOP-from-click path; a single real click would settle it.

## LESSONS PROPOSED
- A state change made on the listener thread (`_note_end`) must notify subscribers itself: the run's final `stopped` event is usually dispatched *before* it, so the tray keeps the previous title (measured 3/3 stale).
- Pin tray/controller agreement (`tray.icon.title == controller.tooltip`) after every terminal state (EOF, error, toggle), not just `controller.state`.
- [runner] Fail-before with a `-k` selector covers only the tests it selects: four new tests in this diff, two with no pre-fix run at all.

VERDICT: REJECT: tray keeps a stale "listening" icon/tooltip after the listener ends on its own — controller.py:204-215 changes state without notifying, and no test asserts tray/controller agreement.

Reason: audit REJECT: tray keeps a stale "listening" icon/tooltip after the listener ends on its own — controller.py:204-215 changes state without notifying, and no test asserts tray/controller agreement.