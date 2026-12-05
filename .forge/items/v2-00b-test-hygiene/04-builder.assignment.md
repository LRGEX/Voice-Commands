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

ITEM: v2-00b test hygiene — fix the flaky tooltip test (it asserts before the event that sets the value) and make every test that runs app.main() use test-only quit-event names
TIER: 0
KIND: code
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, 3 full-suite runs at cdeba1c):
1. `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip` failed 1 run of 3
   (`tests\test_controller.py:121: AssertionError`). The test waits only for `controller.warnings != []`
   (test_controller.py:117) and then asserts `controller.state == "listening"` and `controller.command_count == 1`;
   the `warning` event arrives BEFORE the `listening` event that sets those (lesson L19: "wait for the event that sets a
   value before asserting it").
2. v2-00 auditor (06): `tests/test_app.py:73,156,228` call `app.main()` without `quit_event_name`, so test instances
   create and serve the PRODUCTION quit event `Local\VoiceCommands.Quit` while the user's app runs (lesson L46).

SCOPE (tests only; no product code):
1. The tooltip test waits for the values it asserts (`state == "listening"` AND `command_count == 1`, with the
   existing `app_helpers.wait_until`) before asserting them. No assertion is removed or weakened.
2. Every test call of `app.main()` passes a test-unique `quit_event_name` (and keeps its test-unique `lock_name`).
   Add a conftest guard that fails a test which opens or creates the production quit event name, the same way the
   existing guards block the real APPDATA/Run key (L8/L42 pattern), with a canary test that cannot harm the real event.
3. Prove the flake is gone: run the tooltip test 30 times in a row (`pytest --count` is NOT installed — use a loop in a
   shell or `-k` in a loop) and the full suite 3 times; paste the counts.

REGRESSION: the guard test (opening the production quit event from a test fails).
REGRESSION-CMD: py -3 -m pytest -q <the guard test file> -k <its REG token>

OUT OF SCOPE: product code, the installer, the UI. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install
software. RULES: never signal the user's REAL running app; never show a window; all lessons apply.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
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
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)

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
v2-00b test hygiene · Tier 0 · code

SYMPTOM            NOT REPRODUCED after 70 attempts, but the hazard is real and measured:
  · 30× `py -3 -m pytest -q tests/test_controller.py -k unknown_word_warning` → pass=30 fail=0
  · 8× the whole file → pass=8 fail=0 · 20× the test with 6 CPU burners I started and killed → pass=20 fail=0
  · reason it is rare here: the bad window lasts 1.1 ms (temp probe, 20 runs: delta between the two subscriber
    notifies min 0.90 ms / median 1.09 ms / max 1.33 ms), so a 10 ms `wait_until` landed in it 0/20; on a loaded
    full suite the dispatcher can be descheduled past one poll, which matches the Architect's 1/3 at cdeba1c.
  · the second symptom IS measured: a passive temp plugin (`PYTHONPATH=<temp> pytest -p quitwatch`, no repo edit,
    full suite 180 passed / 2 skipped, 74 s) recorded the PRODUCTION event `Local\VoiceCommands.Quit` being created
    by exactly 4 tests — tests/test_app.py::test_paused_mode…, ::test_the_app_bridge…ITEM05_REG,
    ::test_app_main_migrates_the_old_start_bat_vbs and tests/test_lock.py::test_tray_main_releases_the_lock_when_setup_fails
    (the item's list misses test_lock.py:92 and does not need test_lock.py:73: the held lock returns at app.py:67).

ROOT CAUSE         A. MEASURED race. The listener queues `warning` per unknown word (listener.py:297 via :233) and
  queues `listening` later (listener.py:248) with only the surviving commands. Meanwhile the controller has ALREADY
  set the pre-filter values when the run started — controller.py:286-288 `self.listening = True;
  self.command_count = len(config.commands); self.state = STATE_LISTENING` (2 commands / "listening") — and only the
  `listening` event handler narrows them: controller.py:577-580 `self.command_count = len(event["commands"])` (1).
  So after the `warning` notify the controller reads (warnings=1, command_count=2, state="listening"); probe output:
  `(0.11 s, warnings 1, count 2, 'listening')` then `(0.11 s, warnings 1, count 1, 'listening')` — the first notify
  carrying a warning has count 2 (10/10 busy-poll runs). tests/test_controller.py:117 waits only on
  `controller.warnings != []` and :121 asserts `command_count == 1` → the audit's `test_controller.py:121`.
  NOTE for the fix: :120 `state == "listening"` is ALREADY true when `start_listener()` returns, so waiting on state
  alone cannot fix it; the wait must include `command_count == 1`.
  B. MEASURED default leak. app.py:73-74 `quit_request.create(quit_request.EVENT_NAME if quit_event_name is None …)`;
  the 4 tests above call `app.main()` without `quit_event_name`, so a test process holds a handle to the user's real
  event — while it lives, a `--quit`'s OpenEventW probe never returns FILE_NOT_FOUND (quit_request.py:129-136), i.e.
  the "app is gone" proof used by the installer (L46). test_quit.py:143/test_installer.py:265 already pass unique names.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
 1. tests/test_controller.py:117-121 — one `app_helpers.wait_until` over the exact conjunction
    `controller.warnings != [] and controller.state == "listening" and controller.command_count == 1`; no assertion
    removed or weakened (the 1.1 ms gap is far inside the 2 s budget).
 2. tests/conftest.py — `unique_quit_event_name` fixture (`Local\VoiceCommands.Test.Quit.<uuid>`, same shape as
    test_quit.py:37) + autouse `no_real_quit_event` that swaps `quit_request._kernel32` for a proxy rejecting the
    production name (normcased) on `CreateEventW`/`OpenEventW`, raising AssertionError BEFORE the Win32 call, so it
    also covers `create()`, `_open()` and `request_quit()`.
 3. Pass `quit_event_name=unique_quit_event_name` at tests/test_app.py:73,156,228 and tests/test_lock.py:92 (measured
    4th site), plus tests/test_self_test.py:99,111 for the greppable rule (they return at app.py:59 before the event).
 4. REGRESSION `test_a_test_may_not_touch_the_production_quit_event_VC200B_REG` in tests/test_quit.py — asserts
    `create()` (production default) and `_open(SYNCHRONIZE, EVENT_NAME)` are refused, and that a unique name still
    creates+closes. L42-safe: never `SetEvent`/`request_quit` on the real name, and each fallback branch closes the
    probe handle if the guard ever regresses (create/open+close neither signals nor removes the user's event).
    Run: `py -3 -m pytest -q tests/test_quit.py -k VC200B_REG`
 5. Must stay green (guard is autouse suite-wide): tests/test_quit.py, test_app.py, test_lock.py, test_self_test.py,
    test_installer.py (spawns `--quit` with its own name, test_installer.py:265), test_controller.py; then the 30×
    loop, the full suite 3× (baseline here: 180 passed, 2 skipped, 74 s) and `git diff --name-status -M`.

ALTERNATIVES CONSIDERED
 · Wait for `command_count == 1` only, or drop the assertion → equivalent but weaker/masking; rejected (the item
   forbids weakening, and the conjunction states the two facts the test is about).
 · Require an explicit quit event name in `app.main()` (no product default) → product change, out of scope, and a
   forgotten kwarg would still be silent; the runtime guard catches it instead.
 · Static check that every `app.main(` line passes `quit_event_name` → brittle source scanning; grep cannot see a
   nested call or a subprocess, so it stays the runtime guard.

RISK / BLAST RADIUS   The autouse guard is the only wide change: it fails ANY test whose product path touches the
 production event — measured over the full suite as exactly the 4 tests above, all fixed in step 3. Must NOT change:
 recognition logic, controller event order, app.py's default (a real `--quit` still uses EVENT_NAME), the installer's
 own event name, and the "event gone ⇒ lock free" ordering (app.py:148). Test-time only; no product behaviour.

QUESTION FOR ARCHITECT   Scope lists 3 sites; I measured a 4th (tests/test_lock.py:92) and 2 harmless self-test calls —
include all 6 so `grep "app.main(" tests | grep -v quit_event_name` is empty, or keep the diff to the 4 that reach
the event?

## LESSONS PROPOSED
- The controller is "listening" before the run reports: `_start_locked` sets `state`/`command_count` from the RAW
  config (controller.py:286-288) and only the `listening` event narrows them to the vocabulary-filtered list
  (:577-580). A test that waits on `state == "listening"` is already satisfied — the filtered `command_count` is the
  thing to wait for. (measured: count 2 at the first warning notify, 10/10)
- Reading which tests touch a real system object without editing the repo: a passive pytest plugin in OS temp
  (`PYTHONPATH=<temp> pytest -p myplugin`, proxy around the module's Win32 object printed in a session fixture) gave
  the exact 4 production quit-event call sites plus a green full suite as proof it changed nothing.
```

## Continue

A previous builder attempt timed out or stalled. Its commits are already on the branch — read them, verify they work, and continue from there; do not redo them:

(no commits yet)

Its uncommitted leftovers were set aside by the runner; do not look for or use any git stash.