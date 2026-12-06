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

ITEM: v3-03-window-polish-r (re-run of v3-03-window-polish) — v3-03 Window polish — a visible toggle knob in the light theme, no duplicated elements on a fast scrollbar drag, a faster theme switch
Architect: no PRE-FIX — escalation class "REGRESSION-CMD fails at the builder commit e567dfe7" does not prove the code wrong; add PRE-FIX: escalated/v3-03-window-polish by hand if the record code is the true pre-fix
TIER: 2
KIND: code
risk: high
USER-SPEC: user 2026-12-06 I28 ("approved"), on the installed v3-01 build with a screenshot: "the light theme toggle still white", "dragging the scroll bar introduces duplication of elements when fast dragging", "switching dark to light or vice versa it's not instantaneous". The design (design/ui-v2.html, I13) stays: same look and layout; the design's switch has the knob INSIDE the track (CSS lines 66-70).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on the installed build, dev c7059dd):
1. Light theme: every CTkSwitch knob is white (`button_color` "#ffffff"). In CTk the knob is larger than the track and
   sticks out past its edges, so where it overlaps the card it is white on white: an OFF switch looks like a grey
   half-circle ("Sound on trigger" in the user's screenshot). v3-01 checked knob vs track and OFF track vs card, but NOT
   knob vs the card behind it — an Architect item gap (v3-01 item, fold 1, WANTED 5).
2. Dragging the scrollbar fast duplicates elements (stale copies of rows/cards stay painted for a moment). The mouse
   wheel is fine (v3-01: 48 px step).
3. Switching Dark <-> Light is visibly not instant (v3-01 measured: titlebar 187 ms + `set_appearance_mode` ~356-363 ms
   + ~165 ms repaint over ~790 Tk windows).

WANTED:
1. Knob visible in BOTH themes, ON and OFF: measured WCAG non-text contrast >= 3:1 between the knob and EVERY colour it
   touches when drawn — its track AND the card/background behind any part of the knob that is outside the track.
   Prefer the design's look: knob fully INSIDE the track (CTk geometry: e.g. `switch_height` / `button_length` /
   `border_width` with border = track colour — cite the installed ctk_switch.py / draw_engine.py lines), else a knob
   colour with the contrast. State the final geometry and colours.
2. Fast scrollbar drag: MEASURE the cause (cite CTk's ctk_scrollable_frame.py scrollbar command path; count redraws per
   drag step; Tk windows in the scrolled content). Fix so no stale copies remain visible: e.g. coalesce scroll commands
   to one per idle pass, `update_idletasks()` after each canvas move, or lighter rows (fewer Tk windows per Recent row:
   v3-01 investigator measured 14 Tk windows per row, CTk label 3.3-4.4 ms vs plain Tk label 1.2-1.6 ms per map) if the
   look stays the same. Prove the chosen fix with a measurable (redraw count / pending damage after a burst of
   scrollbar moves), not a screenshot.
3. Theme switch: measure the split again; target <= 150 ms to a fully repainted window, or explain the floor with
   numbers and make the switch ONE clean change (e.g. paint at alpha 0 then show, if that is shorter than the visible
   partial redraw — measure both).
4. If lighter Recent rows / Commands cards fix 2 and 3, apply them with the same look; report the open-time change too
   (v3-01: ~0.46 s to paint).
5. Keep: v3-01's open (no flash), the 48 px wheel step, the theme save without listener restart, the meter, tab
   switching, clicks, every existing test.

ARCHITECT NOTE (v3-02b investigator, measured): `window._clear()` calls `gc.collect()` (window.py ~2720), ~60-65 ms on
every editor/list rebuild — check whether it is on the theme-switch or scroll path before other fixes.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py`, tests.

TESTS (real CustomTkinter on the main thread; a window may be mapped only fully transparent AND off-screen and is always
withdrawn at alpha 0 afterwards; L56, L57):
- knob: for every CTkSwitch, dark + light, on + off: read the real drawn geometry (canvas item coords of knob and track)
  and colours; assert contrast >= 3:1 knob/track and knob/card wherever the knob extends beyond the track (or assert
  the knob is fully inside the track). REGRESSION: fails before the fix in light theme.
- scrollbar drag: a burst of N scrollbar `command` calls (moveto) — the measurable the investigator proves (e.g. one
  canvas move per idle pass, no pending stale region) — fails before the fix.
- theme: time to a fully repainted window, before vs after, as a same-run ratio (v3-00 style, L55); the listener is
  still not restarted.
- all existing tests green (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it). The Architect installs with
the user's OK; the user judges the look at v3.CP.

OUT OF SCOPE: recognition, listener, controller, the installer, the design's colours/layout/texts beyond the switch
knob, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, show a VISIBLE window, or
touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-03-window-polish, escalated — REGRESSION-CMD fails at the builder commit e567dfe7 (exit 1: F [100%] ================================== FAILURES =================================== ___________ test_V3_03_THEME_RE)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-03-window-polish/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
- The escalation was NOT a code defect: the runner's fail-before after-run at e567dfe failed with OLD-code behaviour
  (100 CTk observers), but the same REGRESSION-CMD passes at e567dfe in a fresh worktree (1 passed; whole
  test_window_polish.py 5 passed) and in the main checkout (1 passed). Cause unproven (HYPOTHESIS: stale __pycache__).
- Reuse the record code: `escalated/v3-03-window-polish` commit e567dfe (knob inside the track with border_width=0,
  scrollbar command flushed with update_idletasks, plain-Tk Recent rows + one appearance callback). Bring it onto this
  branch (e.g. `git cherry-pick e567dfe`), verify it, and keep the same REGRESSION test name/command.
- Before you finish: delete stale bytecode is NOT allowed outside your work tree rules, so instead run the
  REGRESSION-CMD once with `py -3 -B -m pytest ...` and once normally, and paste both results.
- Carry Gate 1's notes from .forge/items/v3-03-window-polish/02-gate1.decision.md.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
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
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)
  A silent cue is not an error: `PlaySound(SND_MEMORY)` returns OK for a 30 ms cue nobody hears. Gate cues on
  measurables (>= 120 ms, RMS vs a known-heard tone, raised-cosine edges) and confirm by ear. (v2-07)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L58 Time a test SERIALLY (xdist -n8 inflated tests 3-6x). A stuck-listener test may patch `JOIN_TIMEOUT` to 0.25 s when the
  run is held on a test Event (restore before cleanup). `window._clear()`'s `gc.collect()` costs ~60 ms per rebuild. (v3-02b)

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
v3-03-window-polish-r (re-run of v3-03-window-polish) / Tier 2, KIND code, risk high.

SYMPTOM
All 3 reproduced by measurement, on read-only `git archive` copies in %TEMP% (pre = dbc4fd1, record = e567dfe);
the repo was never touched (HEAD 337548a, `git status --porcelain` = only the runner's .forge files before/after).
1. Knob: pre, every CTkSwitch light+dark/on+off draws knob `[-2,0,32,30]` vs track `[1,2,53,28]` (inside=False,
   a 3 px overhang each end + 2 px top/bottom over a border ring painted in the card colour → white-on-white).
   Post: knob `[-2,0,32,30]` (on `[22,0,56,30]`) inside track `[-2,-1,56,31]`, all 3 switches, both themes/states.
2. Scroll: pre, right after `_scrollbar._command("moveto",0.3)` (yview 0.000→0.300, content 482 px) the 20 row
   windows still sit at their OLD y: lag 482.00 px = exactly the scroll distance; the command itself costs 0.01 ms
   (nothing settles). Post: lag 0.00 px, command 7.79 ms; 30 movetos = 154.9 ms (5.2 ms each), final yview 0.290.
3. Theme: pre `apply_theme` with 20 CTk rows 233.5 ms vs 123.2 without (ratio 1.895); post 154.5–163.9 vs
   127.1–134.8 (ratio 1.15–1.29), the list callback itself 24–35 ms; zero-row floor 127–135 ms.
Escalation reproduced exactly once: the REGRESSION failed on the RATIO only, 1.6166 > 1.6. Then 10/10 normal,
5/5 under 4 CPU hogs, 5/5 whole file, 5/5 `-B`. Pre-fix tree + the new tests fails at the observer assert (100).

ROOT CAUSE
MEASURED. (a) Knob: window.py:628/:959/:978 in e567dfe add `border_width=0`; CTk's default is 3
(ctk_switch.py:75) and the border ring is filled with the parent bg because border_color defaults to transparent
(ctk_switch.py:223-229), so the knob overhangs onto the card: white #ffffff vs light card 1.0:1. With
border_width=0 the knob becomes the track's cap; contrast measured: knob/off 3.76 light, 4.83 dark, knob/on 3.65
(white vs progress #3a86e8). Track: off #7c8494 light / #6b7280 dark.
(b) Scroll: CTkScrollableFrame binds the scrollbar straight to `canvas.yview` (ctk_scrollable_frame.py:60-62) and
CTkScrollbar sends one `moveto` per motion (ctk_scrollbar.py:262); a Tk canvas moves drawn content at once but its
window items only on the next idle pass. widgets.py:275-283 wraps the command: `yview(*args)` then
`update_idletasks()` (wheel at :306 uses the same helper). Tk windows in the list 264 → 104 (13 → 5 per row).
(c) Theme: CTkBaseClass._set_appearance_mode does `_draw()` + a full `update idletasks` per registered widget
(ctk_base_class.py:220-223); 20 CTk rows = 100 observers. e567dfe draws rows from plain Tk widgets with ONE
AppearanceModeTracker callback (window.py:772-775, :2696-2714, unregistered :2716-2721, close :552); total Tk
windows 492 → 332.
(d) THE ESCALATION IS THE TEST, NOT THE CODE, and not stale bytecode: the pasted after-run log in
04-failbefore.result.md fails at tests/test_window_polish.py:275 (`assert ratio <= 1.6`, 231.1/104.0 = 2.22).
The observer assert is line 266 and PASSED (0 observers). An old window.py would have failed line 266 with 100.
MEASURED: the ratio is not load-stable (1.15, 1.29, 1.62, 2.22) while the observer count is deterministic 0.
_clear()'s gc.collect() is not on the theme/scroll path (not called by apply_theme).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `git cherry-pick e567dfe` (record code; direct child of dbc4fd1, dev has no source change since). Product:
  window.py:628,959,978 (`border_width=0`), widgets.py:275-306 (ScrollFrame flush), window.py:2635-2721 (plain rows
  + Chip + one list callback).
- Fix the flake in the SAME REGRESSION: keep `assert observers == []` (line 266) and the
  `_recent_appearance_callback is not None` check as the hard, deterministic fail-before (100 → 0); REPLACE the
  `ratio <= 1.6` assert (line 275) with a deterministic count: 20 rows add ≤ 5 Tk windows each (< 120 for the list;
  pre 264). Keep the with/without measurement as a reported number (optionally a gross ≥ 2.0 guard, never the
  fail-before). This is the only change needed for the escalation.
- REGRESSION name/command unchanged: `test_V3_03_THEME_REG_recent_rows_add_no_appearance_work`,
  `py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG`.
- I ran it at e567dfe as instructed: normal → `1 passed ... in 2.66s`; `py -3 -B` → `1 passed ... in 2.67s`.
  Pre-fix: `FAILED ... [100] observ`, assertion at line 266, 1 failed.
- Must stay green: test_window_responsiveness.py (48 px step / no-flash open / save without listener restart),
  test_activity.py, test_window.py (I ran these three on e567dfe: 64 passed), test_ui_shell.py,
  test_commands_cards.py, and the full suite at the builder. All Gate 1 conditions 1-9 are in e567dfe; condition 7
  (ratio ≤1.6) is the one this plan amends.

ALTERNATIVES CONSIDERED
- Knob colour instead of geometry: to clear 3:1 against the white light card (Y=1.0) AND the #7c8494 track (0.229)
  the knob must be near-black (Y≤0.043) in light mode — loses the design's white knob and still leaves a 3 px notch
  outside the pill. Rejected.
- `after_idle` coalescing of scrollbar commands (the item's suggestion): coalesces nothing (queued motion events
  run between idle passes — 30 queued motions → 31 applies per the record) and cannot move the window items before
  the idle pass. Rejected for the flush.

RISK / BLAST RADIUS
- border_width=0 is drawing-only: must not change SWITCH_OFF/SWITCH_ON, the white knob, 44×24, corner_radius 12,
  the header layout or any other widget's look.
- ScrollFrame serves all 3 tabs; the flush runs `update_idletasks` inside a Tk callback (pending idle work runs
  earlier). The 48 px wheel step, the sub-notch remainder and `moveto` positions (0.3 → 0.3 both trees) must not
  change; test_V3_01_SCROLL_REG pins them.
- Plain rows get no CTk widget scaling, so a live DPI/monitor change does not rescale them (known limit, Gate 1
  cond 8); they MUST be recoloured by the one callback on every mode change (system flip) and the callback
  unregistered on destroy/close.
- The test change is assertion-only: the observer count stays the pre-fix discriminator.

QUESTION FOR ARCHITECT
Gate 1 condition 7 (ratio ≤1.6) is the assertion that flaked at e567dfe — do you accept replacing it with the
deterministic observer + Tk-window assertions (ratio kept as a reported number) in this re-run? My recommendation
is yes; keeping 1.6 risks a repeat of this escalation, and the record's own after-run proves the observer assert
already passed (so "stale __pycache__" is contradicted by the log).

## LESSONS PROPOSED
- [runner] The fail-before after-run log is authoritative: at e567dfe the observer assert (test line 266) passed and
  the RATIO assert (line 275, 231/104=2.22) failed. Old bytecode would have failed line 266 with 100 observers.
  Check which assertion line failed before naming a stale-cache cause.
- A theme ratio whose numerator is per-widget Tk `configure` calls is not stable: 1.15–1.29 typical, 1.62 once,
  2.22 in the runner's after-run, while the observer count stayed 0. Put the deterministic count in the REGRESSION
  and report the ratio only.
- CTkSwitch's default border_width=3 paints its ring in the parent bg (ctk_switch.py:75,223-229), so a knob taller
  than the track overhangs onto the card; border_width=0 makes the knob the track's cap
  (knob [-2,0,32,30] inside track [-2,-1,56,31]).
- A plain-Tk Recent row is 5 Tk windows (13 for the CTk row; whole window 492→332) and 0 appearance observers
  (20 CTk rows = 100): that, not the titlebar, is the theme-switch lever.
```

## Gate 1 decision (Architect)

APPROVE — reuse e567dfe and replace the flaky ratio assertion (my Gate 1 condition 7) with deterministic counts.

Binding conditions for the builder:
1. Run `git cherry-pick e567dfe` with no product change. All 9 conditions from `.forge/items/v3-03-window-polish/02-gate1.decision.md` still apply; only condition 7 changes.
2. New condition 7. In `test_V3_03_THEME_REG_recent_rows_add_no_appearance_work`, these must stay hard assertions:
   - `observers == []` (100 before the fix, 0 after). This is the fail-before.
   - The `_recent_appearance_callback is not None` check.
   - A new check: the 20 rows add fewer than 120 Tk windows (264 before the fix).
3. Remove the `ratio <= 1.6` assertion. Do not replace it with a timing guard of any size: the pre-fix ratio of 1.895 sits inside the measured load spread, so any limit either flakes or proves nothing.
4. Keep the theme-switch time from WANTED 3 as a measured number. Report the with/without times and the ratio (median of 3, same run) in the result and in the test output.
5. Keep the REGRESSION name and command. Paste one normal run and one `py -3 -B` run, then the full suite with `-rf`, with any failures listed by name.
6. Paste the `build_exe.py` result and the exe `--self-test` RESULT line.

This is not a re-scope: the files stay `window.py`, `widgets.py`, `ui_theme.py` and tests, and only one assertion changes.

The lessons the investigator proposed are correct. The first one (which assertion line failed comes before any stale-cache theory) also corrects my own I33 hypothesis. Add it to the ledger.

Recommendation: let the re-run proceed. At Gate 2, check that the three hard assertions fail on the old code (100 observers, 264 Tk windows).