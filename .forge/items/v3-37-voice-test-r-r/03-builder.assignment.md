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
  So the test must reach the defect through code that already exists before your fix — do not import a new file/export you added
  statically: behind an existence check only (`import * as x`, then a boolean on `typeof x.fn`).
- The runner runs fail-before itself and saves the evidence (`NN-failbefore.result.md` in the item folder); never re-run
  fail-before by hand.
- Before writing a test, read the project's `README.md` / docs (hard-won facts; when the project names its own testing
  method file, that file wins) and copy the nearest test AT THE LOWEST LEVEL that fails — never copy a full-flow test
  when a direct call proves the defect.
- Test levels (issue #107): A = a direct function call (the DEFAULT) · B = one component with fakes · C = a full program
  run, only for wiring or process behaviour, with one line `E2E because <reason>` in the test file. The REGRESSION test
  sits at the lowest level that fails for this defect. Wait on events; a raw sleep over 100 ms only at level C, with a
  stated reason. Add the test to the module's existing test file (a new file only for a new module or capability); new
  cases are rows of an existing table test. A small commit that only EXPORTS a function so a unit test can reach it is
  allowed (name it in the result).
- After the fix, run ONCE: the REGRESSION test, the test files of the touched modules and the typecheck (when the project has
  one). Also run the tests that import those modules when they are cheap to find. NEVER run the whole suite. No full baseline
  before your first edit: your start tree is already proven. If a test fails, run ONLY the failing tests at the pre-fix commit
  to tell a pre-existing red from your defect; report which.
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

ITEM: v3-37-voice-test-r-r (re-run of v3-37-voice-test-r) — v3-37-voice-test-r (re-run of v3-37-voice-test) — v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test-r by hand if the record code is the true pre-fix
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test by hand if the record code is the true pre-fix
TIER: 2
ARCHITECT NOTE: v3-37 and v3-37-r escalated on watchdog stalls, not on the code: the builder's silent full-suite run (TEST-CMD, ~15-19 min) outlived the 900 s idle watchdog. Fixed: watchdog.idleSec 1800 (A4). Record code: escalated/v3-37-voice-test-r (5ee2d3b = the whole feature + README point 5; earlier escalated/v3-37-voice-test 4 commits). Reuse 5ee2d3b, run the full suite ONCE, fix what fails, finish any missing EXPECTED point; judge it fresh. No PRE-FIX.
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (direction "Voice test"; mockup design/ui-v3-refine.html scene 5 "Test voice"); README fixes recorded in the ledger HANDOFF (v3-35b review)
SYMPTOM (Impeccable critique 2026-12-12, F8 P2): the card's "Test" (window.py, controller.test_command, v3-15) runs the
  ACTION at once while Voice Commands has focus, so a game-scoped hotkey goes nowhere, and success gives no feedback.
  Gamers' real failure is RECOGNITION (low confidence), which the app gives no way to test. README.md (v3-35b) still says
  "Press **Test**" (~line 46) and claims the update "verifies its SHA-256 hash" without the condition (~lines 25-26, ~108;
  updater.py:209 verifies only `if expected is not None`).
EXPECTED (match the mockup):
1. Each command card's actions: "Test voice" (mic icon, ACCENT_TEXT) and "Run action" (play icon), both drawn icons with
   labels in the v3-35 style, keyboard-focusable with the v3-34 focus ring.
2. Test voice, while Listening is ON: an inline panel under that card says 'Say "<phrase>" now' with a pulsing record dot
   and "Listening for 5 s. Nothing is pressed during a test." For 5 s the RUNNING listener (never a second listener, never
   a second mic stream) reports that command's phrase (or one of its aliases) with its confidence and does NOT perform
   its action, play the trigger sound, consume cooldown, or add a Recent row for it. Other commands behave exactly as
   always during the test. Results: a gauge 0-100 % with a marker at the command's threshold and a verdict:
   - >= threshold: 'Heard "<phrase>" at 95%. It would fire.' (OK_TEXT)
   - < threshold: 'Heard "<phrase>" at 84%, below 90%. It would NOT fire.' (BAD_TEXT) + a link "Lower the threshold"
     that opens that command's editor with More options open.
   - nothing heard in 5 s: 'Nothing heard. Check the microphone or speak closer.' (MUTED)
   The panel closes on a new test, tab change, Esc, or editor open. Only one test at a time.
3. Test voice while Listening is OFF (or the mic is in error/reconnecting): the button stays enabled and the panel says
   "Turn on Listening to test your voice." with the "Start listening" action (same path as the header switch). It never
   opens the mic by itself.
4. Run action: the old test_command path, unchanged in effect, after a visible 3 s countdown in the button text
   ("Pressing in 3…", 2…, 1…) so the user can switch to the game; then "Sent Alt+C" (or the action summary) for ~2 s; a
   failure shows the v3-35 card-local message. Esc or a tab change cancels a running countdown (nothing is sent).
5. README.md: replace "Press **Test** to run the action once." with the Test voice / Run action behaviour; change both
   SHA-256 claims to say the setup is verified against its SHA-256 hash when the release lists one. No other README change.
GUARDS: recognition logic FROZEN (grammar = phrases + [unk], exact-match rule, per-command confidence/cooldown
  semantics, vocabulary check, silence re-fire) — the test only intercepts the ACTION of one command for 5 s; never two
  listeners; Tk thread never waits; no change to icons.py's mark/tray drawing or the V -> bars animation (user I66);
  v3-31..v3-36 behaviour unchanged; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74); tests use the
  REAL Vosk model with WAV fixtures (L69), never the real mic or real keys.
SCOPE: listener.py (a per-command test hold that reports instead of acting), controller.py (test session state, 5 s
  timeout, snapshot fields), window.py, the v3-35 icon module (mic + play icons), README.md (point 5 only),
  tests/test_v37_voice_test.py (new). Existing tests only where they pin the old "Test" button. Do NOT touch icons.py,
  settings.py (format), actions.py, global_hotkey.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T18-41-03-813Z_01a26b8f-0145-7094-8970-1e5816c8347c.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test-r, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T21-02-09-592Z_01a26c10-2eb8-7051-90ba-a0a3acf426c4.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test-r/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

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
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)
- L70 A periodic Tk `after` chain dies silently on one raise (windowed build: stderr is None): keep the re-arm OUTSIDE
  the guarded pass, log via `error_log`, pin the chain by counting live `after info` jobs AND pin the log call. A watcher
  for a repeated user action loops (pin 2 pokes); conftest guards EVERY event name incl. `.Show`; canaries never signal. (v3-30)
- L71 window.py test radius = the FULL suite (41/49 test files build the window via helpers/fixtures; grep by name misses
  them). A start()-time settings load must be existence-guarded (`settings.load` CREATES the file; conftest forbids the
  default path) and runs `ensure_settings_ready()` side effects (hotkey). A meter's "off" keys on `_listening`. (v3-31)
- L72 CTk 6.0.0: a CTkButton's text is a real `_text_label`; pin fg AND hover colours; CTkFont has only normal|bold. A
  segmented button's `configure(values=…)` rebuilds every segment and `get()` keeps a stale value: hook its select/
  unselect methods for state cues. Measure a text token on EVERY surface it is drawn on (WIN/SURFACE/SURFACE_2). (v3-32)
- L73 Layout pins read LIVE geometry (`grid_bbox`, `winfo_x()+winfo_width()`), never configured `minsize`/`sticky`. A
  control column = widest control + the row's scaled padx; extra buttons go UNDER the control. Drive ScrollFrame's bar via
  `canvas.tk.call(canvas.cget("yscrollcommand"), a, b)`. "Every notice" = grep every *_notice/*message label writer. (v3-33)
- L74 A new test file with its own mapped root joins `tests/test_suite_hygiene.py::MAPPED_ROOT_MODULES` in the same change.
  Tk focus: CTk outer frames report takefocus 0; `grid_remove()` keeps focus on the hidden child (hand it to the disclosure);
  CTkOptionMenu/SegmentedButton refuse border_color (use a carrier frame). An armed recorder owns every key. (v3-34)
- L75 Segoe UI has no icon glyphs (✎ 🗑 fall back to the colour emoji font): draw icons (PIL -> CTkImage). CTkButton.bind()
  fires once per part (canvas, _text_label, _image_label): hover/tooltips need a pointer-inside check. A new seam reached
  via a NEW constructor kwarg dies fail-before as TypeError, not an assertion: reach it with getattr + require(). (v3-35)
- L76 Commands tab has TWO surfaces: notice labels repainted in place from state vs `editor_list` rebuilt on render — put
  transient UI (Undo) on the right one. "Field is focused" is measurable only on a MAPPED toplevel. Pin a copied field
  with a value that differs from the default (e.g. a disabled command for Duplicate), or a dropped field passes. (v3-36)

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
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs its narrow radius once and the runner's TEST-CMD rerun is the proof (F167: the full suite runs at batch end).
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).
- RL11 [F168/05,06,09,10,11 · F168-r/01,05 · F169b-r/05,06,07,09,10] A parser or classifier that decides PASS must be COMPLETE: use an
  ALLOW-list of measured shapes/options (never a deny-list of filters), treat any unrecognised line or option as fail/fallback, prove completeness by the tool's own marker on the stream that carries it; resolve a git rev before trusting an empty `git diff` (a bad rev = an EMPTY diff).
- RL12 [F168-test-env/01,03,04 · F169a-r/06,08 · F169b-r/07] Fixtures never depend on the caller's env (runner runs carry FORGE_RUNNER_ACTIVE=1); git helpers check exit codes; runRunner/fixture-commit cases set an explicit timeout.

## Investigator packet 1

ITEM / TIER
v3-37-voice-test-r-r (re-run 3 of v3-37-voice-test) · TIER 2 · risk: high

SYMPTOM
The escalation class is "builder did not finish after 3 continues" (stall), not a reported defect. MEASURED the stall mechanism: `py -3 -m pytest -q` on a `git archive` copy of `escalated/v3-37-voice-test-r` (5ee2d3b + config 3f294f3) in `/tmp/rec_v337` (model copied in) → **660 passed, 2 skipped, 0 failed in 1186.18 s** (`/tmp/rec_v337_full.log`). 1186 s > the then-live 900 s idle watchdog; the runner's own A4 note (ledger, 2026-12-13) says the same. The 2 skips are the `VCV_BUILD_TEST`-gated build tests (`tests/test_installer.py:311`, `tests/test_self_test.py:126`), not this item.
The item's own tests on that record code: `py -3 -m pytest -q tests/test_v37_voice_test.py` → **19 passed, 1 warning in 27.68 s**.

ROOT CAUSE
1. **The escalation is the watchdog, not the code** — MEASURED: the silent full suite takes 1186 s on this machine (above the old 900 s idle limit, below the new 1800 s, A4 3f294f3). Nothing in the record code needs a "pre-fix": the record tree is green.
2. **Record code implements EXPECTED 1-5** (MEASURED by reading `escalated/v3-37-voice-test-r`):
   - `VOICE_TEST_BUTTON`/`RUN_ACTION_BUTTON`, mic/play drawn in `ui_icons.NAMES`/`SHAPES` (`ui_icons.py:38,82-88`), Test voice ACCENT_TEXT, both Tab-reachable with the ring (`focus_rings.register_tree(self.editor_list)`, pinned by `test_both_card_actions_are_tab_reachable_with_the_focus_ring`).
   - One running listener only: `listener.begin_voice_test` (`listener.py:364`) sets a 50-block (5 s audio clock) hold; `_accept` REPORTS `{"type":"voice-test", token, phrase, spoken, confidence}` and returns before action/sound/cooldown/history, clearing the hold (`listener.py` `_accept` hold branch); timeout `{"type":"voice-test-timeout"}` (`VOICE_TEST_BLOCKS = 50`, `listener.py:90`). Controller owns the session + token/phase guard (`controller.py:1754-1812`, `1654-1672`).
   - Panel copy, gauge 0-100 %, clamped marker at the threshold, verdicts, "Lower the threshold" → editor with More options, timeout/off/disabled panels (`window.py:254-269`, `3572-3720`); ONE pulse job re-armed outside the pass (`window.py` `_pulse_tick`).
   - Run action: 3 s countdown in the button text, then the old `controller.test_command`, `Sent ...` for 2 s, Esc/tab/editor/rebuild cancel (`window.py:3459-3520`, `_on_window_escape` at `:4657`).
   - README point 5 rewritten and BOTH SHA-256 claims qualified (`README.md:25-26,46-50,110-113`) against `updater.py:209` (`if expected is not None`).
3. **One uncovered acceptance edge (not a defect):** Gate 1 note 3 requires a mic error during a test to move the panel to "Turn on Listening"; the code does it (`controller.py:1639`) and `_dispatch` notifies, but NO test pins it — `grep "error|no-listening"` in `tests/test_v37_voice_test.py` finds only the Listening-OFF case (line 400). HYPOTHESIS: the panel repaints correctly (the transition is inside `_handle`, and `_dispatch` notifies for any non-`level` event); not measured on a widget.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- Cherry-pick 5ee2d3b (and the 3f294f3 config commit already on dev) — do not rewrite: the record code is complete and green.
- Add ONE test in `tests/test_v37_voice_test.py`: `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` — start a test, put `{"type":"error","recoverable":True,"message":...}`, pump, assert `snapshot()["voice_test"]["phase"] == "no-listening"`, `vt_head == VOICE_TEST_TURN_ON`, `vt_link == "Start listening"`, gauge hidden, no `listener._voice_test` hold. (Level B, fakes as in the file.)
- Keep 5ee2d3b's V337 regressions: `test_V337_VOICE_TEST_REG_reports_confidence_without_acting` (level A, real Vosk + WAV) and `test_V337_VTUI_REG_test_voice_reports_the_confidence_and_presses_nothing` (level B). Run: `py -3 -m pytest -q tests/test_v37_voice_test.py` (no E2E: the listener path is level A on the real model, the UI the real Tk root).
- Full suite ONCE after the change: `py -3 -m pytest -q` (L71: window.py radius = 41/49 test files). Must stay green: `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, `tests/test_v36_undo_duplicate.py`, `tests/test_suite_hygiene.py` (no new mapped root — the file aliases `shared_root`), `tests/test_logo_mark.py`, plus every listener/refire/cooldown suite (frozen recognition).
- No new dependencies; do not touch `tests/app_helpers.py`, `icons.py`, `ui_theme.py`, `.forge/**`.

ALTERNATIVES CONSIDERED
- Treat it as a code defect and rebuild the feature from scratch — rejected: the record tree passes the full suite and all 19 item tests; rewriting would re-touch the frozen `_accept` path for no measured gain.
- Split README point 5 into a separate docs item — rejected: EXPECTED 5 is part of the same behaviour and the 14-line README diff is already verified against `updater.py:209`.

RISK / BLAST RADIUS
- `window.py` is the high-radius file (every test that builds the window); the actions_row column renumbering, `test_error` row 6→7 and the new `editor_rows` keys are the fragile parts — the full suite is the proof.
- `listener._accept` is on the hot path: with `_voice_test is None` it must behave byte-identically (frozen recognition); the level-A test's "other command fires, `ignored == []`" pins half of it, the existing listener/refire suites the rest.
- Must NOT change: grammar/exact-match/cooldown/vocabulary, icons.py's mark/tray and V→bars animation, `settings` format, `global_hotkey`, one-listener rule, or any v3-31..v3-36 behaviour.
- Verified I wrote nothing in the repo: `git status --porcelain` before/after is identical (only the runner's own `.forge/` untracked files), HEAD `ba9fe49` unchanged; all scratch work in `/tmp/rec_v337`.

QUESTION FOR ARCHITECT
Is the one uncovered acceptance edge (mic error during a test, Gate 1 note 3 — code present, no test) enough to require that single new test before acceptance, or may the builder accept 5ee2d3b as-is with the full-suite proof?

## LESSONS PROPOSED
- `escalated/<item>` code can be validated read-only by `git archive` into an OS-temp dir plus a copy of the UNTRACKED `vosk-model-small-en-us-0.15` (68 MB, not in git): the record full suite then runs unchanged (660 passed). Saves a whole builder round.
- The full suite on this machine is now 1186 s serial (~20 min), so any role that runs it must budget past the old 900 s assumption; per-file `py -3 -m pytest -q tests/test_v37_voice_test.py` is 28 s.

## Gate 1 decision (Architect)

APPROVE — reuse `5ee2d3b`, add the mic-error voice-test pin, and verify once with the full suite.

Notes for builder and auditor:

1. **Answer to Question for Architect — require the mic-error test:**
   - Yes, add `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` in `tests/test_v37_voice_test.py` rather than accepting `5ee2d3b` with EXPECTED 3 / parent Gate 1 note 3 unpinned on a `risk: high` Tier 2 item.
   - Check `controller._handle`'s `"error"` branch when transitioning an active `"listening"` voice-test session to `"no-listening"`: also clear the active listener's hold (`end_voice_test()`) if a listener reference is still attached, so no stale hold can linger on a synthetic/in-flight error.
   - In the new test, start a voice test while Listening is ON, enqueue a recoverable `"error"` event, pump the window, and assert `snapshot()["voice_test"]["phase"] == "no-listening"`, panel heading is `VOICE_TEST_TURN_ON`, action link is `"Start listening"`, the gauge is hidden, the pulse job is cancelled, and no listener hold remains.

2. **Cherry-pick hygiene & strict `SCOPE` check:**
   - Cherry-pick ONLY `5ee2d3b` onto the branch (`3f294f3` is already on `dev`; never touch `.forge/**`).
   - Confirm `git diff --name-only dev` stays strictly inside `item.md` `SCOPE`: `listener.py`, `controller.py`, `window.py`, `ui_icons.py`, `README.md` (point 5 only), `tests/test_v37_voice_test.py`, and existing tests only where they pin the old `"Test"` button. Do NOT touch `tests/app_helpers.py`, `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, or `.forge/**` (put any doc updates in `DOCS FOR ARCHITECT`).

3. **Inherited binding notes (judged fresh by both auditors):**
   - All binding notes from `.forge/items/v3-37-voice-test/02-gate1.decision.md` and `.forge/items/v3-37-voice-test-r/02-gate1.decision.md` still apply: disabled-command panel, unused `TEST_BUTTON` deleted, `phase != "listening"` guard on both `"voice-test"` and `"voice-test-timeout"`, listener hold clear-on-match / expire-after-`_accept` / monotonic token / real-Vosk cooldown-unspent proof, single pulse timer, clamped gauge, 3 s `Run action` countdown + Esc/tab cancel, `shared_root` alias (no new mapped root), and README point 5 only.

4. **Test execution:**
   - Run `py -3 -m pytest -q tests/test_v37_voice_test.py` first to verify the new test quickly, then run the full suite `py -3 -m pytest -q` ONCE after the final edit and report the clean result (including `tests/test_logo_mark.py`, `tests/test_suite_hygiene.py`, `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, `tests/test_v36_undo_duplicate.py`, and all listener/refire/cooldown tests).