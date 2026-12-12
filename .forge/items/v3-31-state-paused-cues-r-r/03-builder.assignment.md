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

ITEM: v3-31-state-paused-cues-r-r (re-run of v3-31-state-paused-cues-r) — v3-31-state-paused-cues-r (re-run of v3-31-state-paused-cues) — v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
ARCHITECT NOTE: v3-31 and v3-31-r escalated on Architect item errors (TEST-CMD narrower than the packet's window test radius, Gate 1 rejected twice each). Measured 2026-12-12: 41 of 49 test files touch the window, so for window.py items the honest radius is the FULL suite: TEST-CMD is the whole suite. Gate 1 round-1 design note stays binding: a deferred-only repaint does NOT satisfy first-paint F1/F2/F36 on a paused start.
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, all critique findings; mockup design/ui-v3-refine.html scene 1 "Paused start" + scene 2)
SYMPTOM (Impeccable critique 2026-12-12, F1 verified by the Architect at file:line):
F1 (P1) A paused start shows the tab "Commands (0)" above 2 command cards. `controller.ensure_editor_ready()` /
   `ensure_settings_ready()` load settings.json lazily and never notify; `_on_tab_changed` (window.py:1646) calls
   `_paint_editor()` (window.py ~1700), which never calls `_sync_commands_tab()`; only `_render()` (window.py:3782) does,
   and `drain()` renders only on `work or self._dirty`.
F2 (P1) Same cause: Activity › Microphone shows "Windows default" while Settings shows the saved device (HyperX).
F3 (P1) While NOT listening, Activity › Last trigger still says "Say one of your commands. It shows here." (LAST_EMPTY).
F9 (P2) Activity and Settings meters draw a green dot at 0 when off (`bar.set(0)` with progress_color OK).
F10 (P2) Settings › Microphone help says "Speak to test. The bar should move" while paused (the bar cannot move).
F21 (P2) The listening empty state does not name the phrases to say.
F35 (P3) Saving an edited command closes the form silently.
F36 (P3) The paused subtitle drops the "N commands · mic" context the listening subtitle has.
EXPECTED (match the mockup's copy and states):
1. From the FIRST paint of every tab (paused or listening start), the Commands tab label count and the Activity mic name
   equal the loaded settings (F1, F2). A lazy settings load must leave the window consistent (e.g. mark dirty / repaint
   the tab label and mic name), never wait on the Tk thread.
2. Not listening: Last trigger empty text = "Paused. Your commands do nothing until you turn on Listening." plus a
   primary "Start listening" button that does exactly what the header switch does (same path, same guards) (F3).
   Listening with no trigger yet: 'Say "<p1>" or "<p2>". The result shows here.' naming up to 3 ENABLED phrases, then
   "…" (F21). An existing last trigger is shown as today.
3. A meter that is off shows no coloured fill (track colour only); while listening it behaves exactly as today (F9).
4. Settings › Microphone help when not listening: "Turn on Listening to test the microphone."; when listening keep the
   current help text (F10).
5. After Save of an EDITED command, that command's card border shows ACCENT for ~1.5 s (`after()`), then returns (F35).
6. Paused subtitle: "Paused · <n> commands · <mic name>" in the same shape as the listening subtitle (F36).
GUARDS: no change to icons.py, the header mark frames or the V -> bars morph/bounce code (user I66); recognition logic
  frozen; the Tk thread never waits; existing behaviour outside these points unchanged.
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new), tests/test_app.py (the 1-line `settings_path` fixture edit the v3-31 Gate 1 named).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues, escalated — gate1 rejected twice (last: TEST-CMD in item.md still misses 7 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`, `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py`), and `SCOPE` does not yet include the 1-line `settings_path` fixture edit in `tests/test_app.py`.) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues-r, escalated — gate1 rejected twice (last: TEST-CMD in item.md misses 4 window test files from the packet's test radius (`tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, `tests/test_window_switch_ring.py`).) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues-r/04-gate1.decision.md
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
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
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

I have the measurements I need. Here is the packet.

```
ITEM / TIER
v3-31-state-paused-cues-r-r / Tier 1 (code)

SYMPTOM            MEASURED on HEAD a964049 (`py -3 %TEMP%\vcv-repro-rr\repro.py`, exit 0; real withdrawn CTk root, real
  AppController + 2 commands + `mic_device:"HyperX QuadCast S"`, real Vosk model injected, never started):
  first drain → tabs `['Activity','Commands (0)','Settings']`, mic card `'Windows default'`, last-empty
  `'Say one of your commands. It shows here.'` gridded, subtitle `'Turn on to listen for your commands'`, both meters
  `('#35c97a','#35c97a')` at 0, `_dirty False`, settings loaded False (F1,F2,F3,F9,F36). After `show_commands_tab()`
  + drain → settings loaded True, 2 editor rows, label STILL `'Commands (0)'`, mic still `'Windows default'`,
  `_dirty False` (F1,F2). repro3 (Settings tab): picker `'HyperX QuadCast S (not connected)'` while the Activity card
  says `'Windows default'`; help label `'Speak to test. The bar should move; …'`, meter transform 0, paused (F2,F10).
  repro2: real Edit-button + form Save → form closed, card `border_width 0` / `('#dde1e7','#2f3440')`, 3 live `after`
  jobs, no flash (F35); `_render_last({"last_trigger": None})` → `'Say one of your commands. It shows here.'` (F21).
  Not reproduced: nothing.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` re-labels the segment (window.py:3788 via `_count_commands` :1710,
  which falls back to `editor_state()`) and paints the mic card (:3782); `drain()` renders only on `work or self._dirty`
  (:803) and `_dirty` starts False after the first pass (:586), so the first paint happens with `settings is None`.
  `_on_tab_changed` (:1646) SETTINGS branch (:1655-1660) / COMMANDS branch (:1662-1668) load lazily and never mark dirty;
  `_paint_editor` (:1732) never calls `_sync_commands_tab` (:1717). The lazy loads notify nobody (controller.py:867, :938).
  (2) F3/F21 MEASURED: `_render_last` (:4419) reads only `snapshot["last_trigger"]`, caches key None and always grids
  the constant LAST_EMPTY (:417 grid :1027) — no state, no phrases, no button.
  (3) F9 MEASURED: off branch `bar.set(0)` + `progress_color=ui_theme.OK` (:4570-4571), `_build_meter` starts OK (:1121);
  `target = self.controller.level if self._listening else None` (:4550), so "off" is level None.
  (4) F10 MEASURED: help text is an unstored local CTkLabel (:1285) from SETTINGS_HELP (:352) — the label was found only
  by widget walk (type `CTkLabel`), no attribute, no state read.
  (5) F35 MEASURED: `form_save_clicked` (:3146) → `_start_apply` (:3676) → `_finish_apply` (:3718) closes the form
  (:3741-3743) and repaints cards `border_width 0` (:1981-1982); nothing remembers the saved index.
  (6) F36: `_header_subtitle` returns HEADER_PAUSED_HINT (:3999) for every non-listening state.
  MEASURED scope: path-less `AppController().settings_file` RAISES under conftest's `no_real_appdata` guard
  (`repro4.py`); `settings.load` CREATES a missing file (settings.py:431-437) ⇒ a `start()` hook must test existence.
  tests/test_app.py:225 is the only path-less real controller reaching `window.start()` (app.py:162; test_quit.py
  replaces StatusWindow, test_app.py:111 passes a path). Pins I ran now: `tests/test_activity.py tests/test_ui_shell.py
  tests/test_commands_editor.py tests/test_app.py` → 57 passed, 119.82 s.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file):
  self.controller.ensure_settings_ready()` BEFORE `after(0, self.drain)`; `__init__`/`drain` stay load-free
  (test_commands_editor.py:727 pins it). Gives the paused first paint F1/F2/F36 without a deferred-only repaint.
- `_on_tab_changed`: after `_paint_settings()` and after `_paint_editor()` add
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` + `self._dirty = True` (a lazy load leaves the
  window consistent). F36 `_header_subtitle` (:3990): paused → f"Paused · {n} command{s} · {mic}" from
  `_count_commands` + `_mic_label` (:4005); keep HEADER_PAUSED_HINT defined (:236, test_ui_shell.py:61 reads it).
- F3/F21 keyed in `_render_last` on (state, enabled phrases): paused → LAST_PAUSED "Paused. Your commands do nothing
  until you turn on Listening." + primary `Start listening` button `command=self._on_switch` (:4789, same toggle thread),
  gridded only paused-and-empty, `state` copied from `_render_status`'s switch guard (:3953-3954); listening → enabled
  phrases, ≤3 joined `“a” or “b”`, `…` after the third, 0 enabled keeps LAST_EMPTY; existing trigger unchanged.
- F9: off branch `progress_color=OK if self._listening else ui_theme.SURFACE_2` (:4570) with `_listening` in the cache
  key, `_build_meter` start colour SURFACE_2 (:1121) — `level is None` is ALSO listening-with-no-chunk (:4550), so the
  colour must not key on None alone. F10: store the help label (:1285) and switch it between SETTINGS_HELP and
  "Turn on Listening to test the microphone." from `_render_settings` by `snapshot["listening"]`.
- F35: `form_save_clicked` (:3146) passes `flash_index=self.editing_index` (never Add/Delete/card switch) through
  `_start_apply`/`_finish_apply`; after `_paint_editor()` set `editor_rows[i]["card"]` `border_width=1`/ACCENT and
  restore the stored values after 1500 ms (`after_cancel` before re-arm, `winfo_exists`, skip on failure and on a
  skipped-word WARN outline). tests/test_app.py:225 → `made = real_controller(settings_path=tmp_path / "settings.json")`.
  Old-copy pins to change (item allows): tests/test_ui_shell.py:133 and tests/test_activity.py:498-501.
- REGRESSION: `tests/test_v36_state_cues.py`, 9 Level B tests — `..._f1_commands_label_first_paint_after_start`,
  `..._f1_commands_label_after_lazy_load`, `..._f2_mic_name_first_paint`, `..._f3_paused_empty_says_paused_and_starts`,
  `..._f21_listening_empty_names_phrases`, `..._f9_off_meter_has_no_colour_fill`, `..._f10_help_follows_listening`,
  `..._f35_saved_edit_flashes_border`, `..._f36_paused_subtitle_names_count_and_mic`; run
  `py -3 -m pytest -q tests/test_v36_state_cues.py`. Real StatusWindow + real AppController with injected
  model/audio/hotkey; first-paint tests `own_root=True` + `close()`. Pre-fix failures assert PRE-EXISTING observables
  (segment values, `cget("text")`, `cget("progress_color")`, `grid_info()`, border width/colour) — never a new attribute
  (L62). TEST RADIUS = the item's `TEST-CMD` line as it now stands (whole suite): direct window construction is 28 files
  (`grep -lE "windows_on|make_window|editor_helpers|StatusWindow" tests/test_*.py`), and per the Architect note 41/49
  files reach the window indirectly.

ALTERNATIVES CONSIDERED
- Deferred-only repaint (`_dirty` on tab change alone) — rejected: measured, the first paint still shows Commands (0) /
  Windows default; Gate 1 round-1 named it.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a
  window neither reads nor creates settings.json.
- Controller notify hook in `ensure_settings_ready`/`ensure_editor_ready` — rejected: `notify()` wakes every subscriber
  (tray.refresh) and still cannot fix the first paint; a window-local existence-guarded load is smaller.

RISK / BLAST RADIUS   `start()`'s load also runs `_apply_hotkey` (controller.py:771): a file WITHOUT `pause_hotkey` leaves
  the hotkey off, so conftest's `no_real_hotkey` stays quiet on the migration test's tmp path; it must NOT create
  settings.json on a first run (existence guard) and must not touch the model load. Copy changes break exactly the two
  pins above (both measured green today) and the F3 button must stay gridded ONLY while paused-and-empty so
  test_activity.py:498 (`grid_info() != {}`) keeps meaning. The flash must not clobber a skipped-word WARN outline, must
  cancel a previous job, and a second apply during the 1.5 s must not crash a repainted card. MUST NOT change: icons.py,
  the header mark frames / V → bars morph/bounce, listener.py, settings.py, actions.py, updater.py, installer/,
  recognition, and the existing `_on_switch` path (reused as-is).

QUESTION FOR ARCHITECT   none — the two former gate findings (TEST-CMD radius, `tests/test_app.py` in SCOPE) are now
  correct in item.md; the technical plan is unchanged and measured.

## LESSONS PROPOSED
- A meter's "off" state in window.py is `level is None`, which is ALSO listening-with-no-chunk yet (`target = ... if
  self._listening else None`, window.py:4550): recolour by `self._listening` AND put it in the meter cache key, or the
  paused→listening-silent transition keeps the old colour.
- The Settings › Microphone help label is a local with no attribute (window.py:1285); a widget-text pin needs a recursive
  `cget("text")` walk (CTkLabel reports `winfo_class() == "Frame"`, a `winfo_class()=="CTkLabel"` filter finds nothing).
```

## Gate 1 decision (Architect)

APPROVE — plan is measured, complete, and within scope; full-suite TEST-CMD covers the window test radius.

Notes for the builder:
- In `window.py` `start()`, also set `self._dirty = True` after the existence-guarded `ensure_settings_ready()` call so a pre-`start()` drain cannot skip the loaded repaint.
- Keep the F3 `"Start listening"` button's `state` synced with the header switch guard on every `_render_status` / `_render_last` pass, and ensure the button is `grid_remove()`d whenever listening or when `last_trigger` is present.
- Match the F21 phrase-list quote/punctuation style to `item.md` / `design/ui-v3-refine.html` consistently between implementation and `tests/test_v36_state_cues.py`.
- Keep `icons.py` and the header V → bars animation untouched (`tests/test_logo_mark.py` is covered by the full-suite `TEST-CMD`).