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

ITEM: v0-05 status window — a CustomTkinter window on the main thread, opened from the tray: status, Listening switch, the command list (read-only), recent triggers, warnings/errors; close = hide to tray
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" + "Architecture" (user "approved") + Roadmap v0.5 + I3 (user: "add the window in v0") + I2 ("small, beautiful, doesn't take time") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The tray app (v0-04) shows state only as an icon colour and a 128-char tooltip. The user wants a window in v0 that
shows what the app hears and does.

DESIGN (binding, from the approved architecture + lessons L16–L20):
- Tk runs ONLY on the main thread: `app.py` creates the CustomTkinter root on the main thread and runs `mainloop()`
  there (replacing v0-04's main-thread wait). The root starts hidden (`withdraw`) unless `--show` is given.
- NO thread other than the main thread calls Tk/CustomTkinter. The tray thread and the controller's dispatcher thread
  only put requests into a `queue.Queue`; the window drains it with `root.after(<=100 ms, …)` on the main thread.
  ("open window", "state changed", "exit"). The investigator measures and cites the Tkinter threading rule (Python
  docs `tkinter` "Threading model") and confirms no Tk call path from another thread exists (grep every call site).
- The controller stays the single owner of state (v0-04). Add to the controller, under its existing lock, a bounded
  history (e.g. `collections.deque(maxlen=50)`) of recent events: time, phrase, hotkey, confidence, outcome
  (fired | ignored: low-confidence | ignored: cooldown), plus current warnings and the last error. The window READS
  a snapshot; it never mutates controller state except through `toggle()` / `exit()`.
- Tray menu gains "Open window" (default item = double-click). The window close button HIDES it (the app keeps
  running in the tray); tray "Exit" ends everything (listener joined, dispatcher stopped, Tk `quit` + `destroy` on the
  main thread, tray stopped, lock released).
- Window content (dark theme, CustomTkinter defaults, one accent colour; about 440×560, resizable, a minimum size):
  1. header: app name + a coloured status dot (green listening / grey paused / red error) + status text;
  2. a "Listening" switch bound to `controller.toggle()` that follows the real state (also when toggled from the tray);
  3. "Commands": one row per command — phrase → hotkey, confidence, cooldown (read-only; editing is v1);
  4. "Recent": newest first, the last 20 history entries — time (HH:MM:SS), phrase, confidence (2 decimals), outcome;
     fired rows in the accent colour, ignored rows muted;
  5. a warnings/errors line (unknown words, settings errors, listener error), hidden when empty.
- Performance: the window rebuilds only what changed; the drain loop does no work when the queue is empty. Measure
  the app's RSS (working set) with the window hidden vs shown and write both numbers in the result (target: shown
  adds < 40 MB).

SCOPE: `window.py` (new), `app.py`, `tray.py` (menu item + default action), `controller.py` (history only), tests.
`listener.py` / `settings.py` unchanged.

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn, real pystray menu objects without
`icon.run()`, real Listener on WAV fixtures with an injected sender; L1–L20):
- the window shows the commands from settings (2 commands → 2 rows with phrase and hotkey);
- a triggered event from a WAV fixture → after draining, the newest Recent row shows the phrase, confidence and
  "fired"; a cooldown repeat → an "ignored: cooldown" row;
- state agreement after every terminal state (EOF, error, toggle from the window, toggle from the tray): window
  status text == controller status == tray title (L19);
- thread rule: a test that calls the tray's "Open window" handler and the controller notify FROM A WORKER THREAD and
  asserts no Tk call happened off the main thread (e.g. wrap the window's Tk-touching methods with a check of
  `threading.current_thread() is threading.main_thread()` that records violations; assert the list is empty);
- close button hides (window withdrawn, app and listener still running); Exit ends every thread the app started
  within 3 s and the root is destroyed;
- REGRESSION: the off-main-thread test (it cannot pass on a design that calls Tk from the tray thread).

MANUAL CHECK (builder, once): `py -3 app.py --paused --show` with listening OFF (never the real mic, never real keys;
the user's old console listener PID 51088 may be running and does not hold the lock — do NOT start listening), take
a screenshot of the window to the item result as evidence (save it under the scratch/temp folder, NOT in the repo),
open/hide it from the tray handler, Exit; confirm no python process from this check is left.

OUT OF SCOPE: editing commands or settings (v1), pythonw/startup (v0-06), recognition changes, sounds/notifications,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (customtkinter widgets used, `after`, `withdraw`/`deiconify`, `protocol("WM_DELETE_WINDOW")`, pystray
`MenuItem(default=True)`); test-only helpers live under `tests/` (L15); never open the real mic or send real keys.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L6 `keyboard.parse_hotkey` accepts non-strings (`5`, `True` → raw scan codes; lists pass). A hotkey validator rejects
  non-`str` BEFORE calling it. `""`, `"alt+"`, `"alt+nope"` raise ValueError. (v0-02)
- L7 Phrases must be single-spaced: Vosk's result text is single-spaced, so `"a  b"` would never match. The phrase
  validator rejects runs of spaces. (v0-02)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L10 Vosk silently drops grammar words the model does not know (log: `Ignoring word missing in vocabulary`); the
  phrase then decodes as `[unk] …` and never fires. `Model.vosk_model_find_word(word)` returns -1 for an unknown word.
  (v0-03)
- L12 Cooldown is wall-clock, but WAV fixtures are fed faster than real time: pin cooldown semantics with events
  ("B fires", "A twice → one ignored(cooldown)"), never with a claimed real-time gap. (v0-03 auditor)
- L13 Fail-before runs in a worktree WITHOUT the gitignored Vosk model: a model test there dies in the `model` fixture
  ("Failed to create a model"), which is NOT proof the test catches the bug. Fixed by v0-03b (model resolved from the
  main repo) + `failBefore.loadErrorPatterns`. (v0-03 auditor)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L17 Win32 single instance: a second `CreateMutexW` returns a valid handle with GetLastError 183; with
  `bInitialOwner=False`, `ReleaseMutex` fails (288), so `CloseHandle` is the release. (v0-04)
- L18 A listener join that times out is a STATE: keep the unjoined run registered and refuse a new start, or the next
  start doubles the hotkey. A toggle test that waits for zero threads before each start cannot catch a missing join;
  pin it with a run that refuses to stop. (v0-04 auditors)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)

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
v0-05-window-status · Tier 2 · KIND code · NEW-CODE · risk high

SYMPTOM
not reproduced as a defect (feature item). MEASURED: `grep -rn "tkinter\|customtkinter" --include=*.py . | grep -v /tests/`
→ 0 hits; state exists only as tray.py:105-111 (3 menu items) + `controller.tooltip`; app.py:51 is an idle
`quit_event.wait(POLL_SEC)` loop (the main thread a window needs is spent waiting). Baseline `py -3 -m pytest -q`
→ 83 passed, 1 warning, 11.2 s (HEAD 1ef9331; `git status` unchanged by this role).

ROOT CAUSE
Feature gap, plus mechanisms that constrain the fix:
• MEASURED (docs + probe): Tk threading rule — local docs `C:\Program Files\Python312\Doc\html\library\tkinter.html`
  §Threading model: each interpreter "can be used only by the one thread that created it"; "If the Tcl interpreter is
  not running the event loop and processing events, any tkinter calls made from threads other than the one running the
  Tcl interpreter will fail." Probe (`$TEMP/vcv_inv_v005/tk_thread*.py`): cross-thread `root.after` while the main
  thread slept blocked 1.08 s, then `RuntimeError('main thread is not in main loop')`; with `mainloop()` running the
  same call returned in 0.00 s. A direct tray/dispatcher→Tk call is therefore not safe — it works only while Tk is in
  its event loop, and it blocks a controller thread meanwhile.
• MEASURED (code): the window cannot render the required content from today's controller. `_start_listener` loads the
  commands and keeps only `len(config.commands)` (controller.py:133-145); the "listening" event carries phrase+hotkey
  only (listener.py:127-129 → controller.py:243-248), so confidence/cooldown are lost; `_handle` drops `ignored`
  events (controller.py:257-259), so there is no history/outcome; there is no snapshot API.
• MEASURED (library): CTk 6.0.0 `__init__` already withdraws + `update()`s and leaves 3 pending `after` jobs
  (ctk_tk.py:265-300); destroying a root without cancelling them prints Tcl `invalid command name …update /
  check_dpi_scaling / _windows_set_titlebar_icon` on stderr (probe; clean after `after_cancel`). `CTkSwitch.toggle()`
  runs `command`, `select()/deselect()` do not (ctk_switch.py:407-427). `pystray.MenuItem(default=True)` is the
  left-click action (probe: `icon()` ran the default item; `_base.py:630-637`, `_win32.py:203-204`). `root.protocol
  ("WM_DELETE_WINDOW")` returns a Tcl command name, and `root.tk.call(that)` runs the real close handler (probe).
• MEASURED: v0-04's paused guarantee conflicts with "commands from settings" while never started: tests/test_app.py:71
  asserts the settings file is not even created, and `settings.load` writes it when missing (settings.py:120-126).
• Scope gap (HYPOTHESIS-free, from the code above): the item says "controller.py (history only)", but the controller
  must also retain the loaded command list — otherwise the window must load settings itself (second state owner).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
• window.py (new): wrap the root app.py creates; Tk-free entry points `request(kind)` / `on_state_changed()` do only
  `queue.put`; `drain()` (called by `root.after(100, drain)`) reads `controller.snapshot()` and rewrites only changed
  sections (status text, switch via select/deselect, commands tuple, `history_seq`); every Tk-touching method starts
  with `_assert_main_thread()` appending to `self.tk_violations`; close handler = `withdraw`, open = `deiconify`+`lift`.
• controller.py: add a short-held `_state_lock` (NOT `_run_lock`, which is held across `join()` at 158-181) + a
  `deque(maxlen=50)` history (triggered→fired, ignored→"ignored: <reason>", epoch time), retain the loaded
  `config.commands` for display, add `snapshot()` (state, status_text, listening, commands, history, warnings, errors,
  message) returning copies.
• tray.py: add `MenuItem("Open window", …, default=True)` before Exit; `_open`/`_exit` call injected queue-only
  callbacks (never Tk, never `root.after`).
• app.py: create `ctk.CTk()` on the main thread, `withdraw()` unless `--show`, arm `after(100, drain)`, `mainloop()`;
  the drain's exit path does controller.exit → root.quit/destroy → tray.stop → lock.release; keep `main(start_listening,
  lock_name)`; add a SIGINT handler that enqueues exit (Ctrl+C measured dead under mainloop: KeyboardInterrupt raised in
  an after callback is printed and `mainloop()` keeps running).
• tests: tests/test_window.py (real CTk root withdrawn + real pystray menu objects, drive `drain()`); update
  tests/test_tray.py:47-52 (4 items) and tests/test_app.py:46-55 (RecordingTray signature). REGRESSION:
  `tests/test_window.py::test_worker_thread_requests_never_touch_tk_REG` — run
  `py -3 -m pytest -q tests/test_window.py` (full suite: `py -3 -m pytest -q`). Fail-before is the L15-style
  "window.py is not built yet" assertion (NEW-CODE has no pre-fix window to call; the guard lines are review-pinned).
  Must stay green: all 8 suites / 83 tests (thread+UI item is cross-cutting).

ALTERNATIVES CONSIDERED
• Let the tray/dispatcher call `root.after(0, render)` directly: rejected — measured 1.08 s block + RuntimeError when
  the main thread is not in the event loop; it stalls the controller during shutdown/startup.
• Poll `controller` from a plain `root.after` timer instead of subscribe+queue: workable but needs a snapshot every
  100 ms and cannot deliver the exit/open requests; the queue gives exact wakeups and an idle no-op drain.
• Tk in a dedicated thread, pystray on the main thread: rejected — docs say an interpreter is usable only by its
  creating thread; it would need a second reverse queue and blocks the shutdown path for no gain.

RISK / BLAST RADIUS
• Ctrl+C stops working in `app.py` (measured) — add the SIGINT→queue handler; `--paused` must stay settings-free.
• Main-thread freeze: the switch calls `controller.toggle()` → `stop_listener` join up to 2 s (controller.py:170-172).
• Exit budget: stop_listener 2 s + dispatcher join 2 s (controller.py:172,201) can exceed the 3 s claim; the exit test
  must use a normal listener (a wedged run is refused by design, L18).
• Test hygiene: cancel `root.tk.call("after","info")` ids before `destroy()` (measured stderr noise otherwise); one Tk
  root at a time (docs) — 3 sequential create/destroy cycles measured fine.
• Must NOT change: recognition logic, listener.py/settings.py, the single-instance lock, tray cross-thread setters
  (L16), `_note_end`/refused-start notifications (L19).

QUESTION FOR ARCHITECT
In `--paused`/never-started state, should the window show the settings' commands (requires loading/creating
settings.json at startup and relaxing tests/test_app.py:71) or an empty "no commands loaded yet" list populated from
the last run? The latter keeps v0-04's guarantee and needs only "retain the loaded commands" in the controller.

## LESSONS PROPOSED
- CustomTkinter 6.0.0 leaves pending `after` jobs (`update`, `check_dpi_scaling`, `_windows_set_titlebar_icon`) on a
  root; destroying it prints Tcl `invalid command name …` on stderr unless `root.tk.call("after","info")` ids are
  cancelled first (measured; ctk 6.0.0 ctk_tk.py:265-300).
- `CTkSwitch.toggle()` runs its `command`; `select()/deselect()` do not (ctk_switch.py:407-427) — render with
  select/deselect, simulate a click with toggle().
- `pystray.MenuItem(default=True)` is what a left click runs (`_base.py:630-637`, `_win32.py:203-204`); measured
  `icon()` executes exactly that item.
- `settings.json` caps `min_confidence` at 1 (settings.py:87-90), so L1's 1.01 low-confidence setup is unreachable
  through settings; force a low-confidence row via the listener-factory seam, not the JSON file.
- A Python 3.12 Windows install ships the whole docs tree at `C:\Program Files\Python312\Doc\html` (cite the local
  `library/tkinter.html` §Threading model instead of guessing).
```

## Gate 1 decision (Architect)

APPROVE — the plan is sound; four corrections and one re-scope follow.

1. Use the existing `_run_lock` for the history, the kept commands and `snapshot()`. Do not add `_state_lock`. `_run_lock` is released before `join()` (controller.py:159-172); the lock held across `join()` is `_toggle_lock`.
2. Run `controller.toggle()` from the switch on a short-lived worker thread, never on the Tk main thread. Then render the switch only from `drain()` with `select()`/`deselect()`. A second click during a toggle runs after the first one, because `_toggle_lock` makes toggles wait in line. Add a test: after a switch click, the main thread returns in under 0.2 s.
3. Answer to the question: keep v0-04's `--paused` rule. Do not load or create `settings.json` while the app has never started; `tests/test_app.py:71` stays as it is. When no commands have been loaded yet, show "No commands loaded yet — turn Listening on". After a stop, show the last loaded commands.
4. The "2 commands → 2 rows" test: start a real Listener on a WAV fixture with a settings file in `tmp_path` that has 2 commands. Then drain the window and assert the rows.
5. History entries: take the phrase, confidence and reason from the existing `triggered`/`ignored` event fields. Do not change `listener.py`. If an `ignored` event has no confidence, show "—" and record this in the result.

AMENDED SCOPE: `window.py` (new). `app.py`: the CTk root on the main thread, `mainloop`, `--show`, and a SIGINT handler that only puts an exit request on the queue. `tray.py`: an "Open window" item with `default=True`, and queue-only callbacks. `controller.py`: under the existing `_run_lock`, add a `deque(maxlen=50)` history and keep the last loaded `config.commands` for display. Also add `snapshot()`, which returns copies of state, status text, listening, commands, history, warnings, errors and message. Tests: add `tests/test_window.py`, and update `tests/test_tray.py` and `tests/test_app.py` (RecordingTray signature) only for the new menu item and signature. `listener.py`, `settings.py`, the paused no-settings rule, the instance lock and the L16/L19 behaviours do not change. Everything else in item.md (design, tests, manual check, out of scope, forbidden paths, rules) stays as written.

Recommendation: approve with corrections 1–2. The new lock is unneeded, and a `toggle()` on the main thread can freeze the window for up to 2 s.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
Verified everything I need. Writing the audit.

## Q1 — does it deliver the item completely? **FAIL (one binding requirement)**

Verified at file:line, not from the message:

- **Main-thread Tk / queue bridge** — PASS. `app.py:56` (root built on main), `app.py:71` (`mainloop`), `window.py:104-113` (`request`/`on_state_changed` are Tk-free), tray callbacks are queue-only (`tray.py:134-144`), drain via `root.after(100)` (`window.py:118-141`). Nothing off-main touches Tk today (grepped every call site; `_assert_main_thread` guards `start/drain/show/hide/close/_on_switch`).
- **Commands/Recent/notice/close-hides/Exit** — PASS. Rows `window.py:249-262`, `-265-285`; notice hides (`-287-299`); `WM_DELETE_WINDOW → hide` (`window.py:122`); Exit joined+destroyed (`app.py:46-51`, test_app real-mainloop run).
- **Switch "follows the real state (also from the tray)"** — **FAIL**: `window.py:293-301` only repaints when the *snapshot value changed* since the last render, while a click already flipped the switch visually. Reproduced with a real window + a listener that misses its 2 s join (L18 state, `controller.py:180-186`):
  ```
  1 listening=True  switch=1 status='listening (1 command)'
  2 listening=False switch=0 status='paused'                     # stop timed out
  3 listening=False switch=1 status='paused'  errors=['the previous listener has not stopped yet']
  ```
  After the refused start the switch shows **ON while the app is not listening** (and cannot start), until the user clicks again. The online tests only cover successful toggles (`tests/test_window.py:305-345`); no test covers a refused/failed start (`grep "not stopped yet" tests/` → nothing). Fix is one line (compare against `listening_switch.get()`, or always `select()/deselect()`).

**Test commands + results** (my run, HEAD `12de626`, clean tree): `py -3 -m pytest -q tests/test_window.py` → **14 passed** (6.4 s); `pytest -q tests/test_tray.py tests/test_app.py` → **11 passed** (3.9 s); full `py -3 -m pytest -q` → **99 passed** (22.9 s). No real key/mic (conftest guards intact); no process left behind by me.

**Fail-before** (`04-failbefore.result.md`): before-tree fails with `Failed: window.py is not built yet` — that proves *module absence* only; it is the maximum possible evidence for a NEW-CODE item, so the regression test's *ability to catch an off-main Tk call* is not demonstrated, only asserted. That makes the wiring gap below matter more.

**Test-quality finding (major)**: the ITEM05_REG test injects its **own** queue-only callback — `tests/test_window.py:365-366` (`on_open=lambda: window.request("open")`) — so the production bridge `app.py:59` (`on_open=lambda: window.request("open")`) is never invoked by any test (`test_app.py:52` records `on_open` and never calls it). Mutation `on_open=window.show` (a direct Tk call from the pystray thread — exactly the defect this test exists for) survives all 99 tests. The test does genuinely cover `window.on_state_changed` (dispatcher `_notify` → queue) and the window's own guard.

## Q2 — findings

**Major**
1. Switch/state desync after a refused start (`window.py:293-301`) — see Q1 repro; violates the binding "follows the real state" line and is untested.
2. Regression test bypasses the production tray→window bridge (`tests/test_window.py:365-366` vs `app.py:59`); the app's `on_open` wiring has zero coverage.

**Minor**
- `status_text` calls Tk (`self.status_label.cget`, `window.py:96-99`) with no `_assert_main_thread`, contradicting the module docstring ("Every Tk-touching method starts with `_assert_main_thread()`", `window.py:13-16`). No off-main caller today.
- `tests/conftest.py:50-91` adds a session-wide autouse fixture that retries `CTk()` 5×; test-only infrastructure outside the Gate-1 file list. I could not reproduce the claimed Tcl flake (0/25 runs × 13 roots in a plain process); it cannot mask a persistent breakage (re-raises after 5), so harmless but unverified.
- `tests/test_window.py:5` says "root is created once per test"; it is session-scoped (`:58-60`).
- Item wording says default item = *double*-click; pystray fires the default item on a **single** left click (`_win32.py:203-204`, `_base.py:629-637`) — matches Gate 1, report only.
- Fixed `wraplength=400` (`window.py:191`) vs a resizable window: text will not rewrap on resize (UX only).

**Checks that came back clean**: `listener.py`/`settings.py` untouched; no new deps; lock idempotent on the double-release path (`instance_lock.py:71-76`); `_remember`/`snapshot` use only `_run_lock` (no lock inversion, Gate-1 correction 1 obeyed); `toggle()` runs off the Tk thread (correction 2 obeyed); `--paused` still never loads settings (test_app passes); tests never run the icon or touch the real desktop; no protected/forbidden path touched; tree clean.
**RSS (item requires numbers)**: measured myself — baseline 49.8 MB, controller+root+window **hidden 56.8 MB**, **shown 58.4 MB** → shown adds **1.6 MB** (target < 40 MB met). The builder's own two numbers are in the result I was not given.

## LESSONS PROPOSED
- A widget that flips itself on click plus a "last rendered value" cache desyncs when the action is refused: compare against the widget's real state, and test the refused path (v0-05 switch showed ON while paused).
- A test that injects its own copy of a production callback does not cover the app's wiring: with `on_open=window.show` at `app.py:59` the ITEM05_REG test still passes.

VERDICT: REJECT: switch shows Listening ON while paused after a refused start (window.py:293-301, untested) + the ITEM05_REG test injects its own on_open, so app.py's real tray→Tk bridge is unguarded (on_open=window.show survives all 99 tests)

Reason: audit REJECT: major — the thread-rule REG never exercises a controller notify from the worker (start_listener notifies only on refusal), asserts tk_violations before the dispatcher can notify, and never asserts L20's controller.errors side effect; a Tk call in on_state_changed passes the named REG test.