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

ITEM: v3-03 Window polish — a visible toggle knob in the light theme, no duplicated elements on a fast scrollbar drag, a faster theme switch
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

All probes ran read-only (HEAD `dbc4fd1` unchanged, only the runner's own `.forge` files untracked). Scratch scripts live in `%TEMP%\vcv-v303`. Report:

```
ITEM / TIER
v3-03 Window polish (knob visible in light, no duplicate rows on a fast scrollbar drag, faster theme
switch) / Tier 2, KIND code, risk high.

SYMPTOM
Not reproduced as pixels (a window may only be mapped fully transparent + off-screen, so no screenshot);
the three mechanisms were measured instead, on the real StatusWindow (real CTk 6.0.0, real Vosk model,
480x660 mapped at +32000+32000, alpha 0, withdrawn afterwards). Widget scaling on this PC = 1.25.
1. knob: real canvas item coords — knob bbox off [-2,0,32,30] / on [22,0,56,30]; visible track
   (inner_parts) [1,2,53,28] on a 55x30 canvas. The knob overhangs the track by 3 px at each end and
   2 px top/bottom, over a border ring painted in the CARD colour: white knob vs light card = 1.0:1
   (measured fills: knob #ffffff, ring #ffffff light / #1c1f26 dark). That is the "grey half-circle".
2. scroll: 30 drag motions (Button-1 + B1-Motion on the real scrollbar) -> 30 canvas moves, 1 per event.
   MEASURED after `canvas.yview("moveto",0.3)` returns: every Recent row's row-frame is still at its OLD
   screen y — offset error 482 px = exactly the scroll distance (161 px for moveto 0.1) — and only
   settles to 0 after one idle pass. One mapped drag frame costs 12.8 ms median (18 ms earlier run) with
   the 20 CTk rows; the drag reports every ~8-16 ms, so the paint/idle pass is outrun and a frame shows
   the scrolled background with the row windows ghosted at their old offsets.
3. theme: medians of 7 in one run: 247 ms with the 20 CTk Recent rows, 148 ms with the same 20 rows as
   plain Tk widgets, 129 ms with no rows at all. (Hidden Commands+Settings tabs would be another 87 ms:
   61 ms with them destroyed.) Titlebar DWM 0.1 ms, final repaint 0.3 ms.

ROOT CAUSE
1. MEASURED. window.py:614-620 / :937-941 / :956-960 pass corner_radius=12 and NO border_width, so CTk's
   theme default 3 applies (assets/themes/dark-blue.json:51, ctk_switch.py:75). CTk fills the 3 px border
   ring with the parent's bg because border_color defaults to "transparent" (ctk_switch.py:223-229), and
   the knob is always switch_height tall: _draw() passes corner_radius in the button_corner_radius slot
   (ctk_switch.py:204-216) and the font_shapes painter spans the knob from y=0 to y=height
   (draw_engine.py:938-1010). v3-01 checked knob/off and off/card but never knob/card: the knob's overhang
   is white on white in the light theme (1.0:1) — the 3:1 numbers in ui_theme.py:40-45 only hold where the
   knob overlaps the track.
   Fix geometry measured: border_width=0 -> knob bbox [-2,0,32,30] inside track [-2,-1,56,31] in both
   states and themes (the knob becomes exactly the track's cap; only track colours are ever under it:
   knob/off 3.76 light & 4.83 dark, knob/on 3.65 both).
2. MEASURED. ctk_scrollable_frame.py:60-62 hands the scrollbar the BOUND `self._parent_canvas.yview`
   captured at construction, and ctk_scrollbar.py:260-262 issues exactly one `moveto` per motion event —
   no coalescing anywhere. A canvas scroll moves the canvas' drawn content immediately but its window
   items (each Recent row = 13 Tk windows, 260 of the window's 492) only on the NEXT idle pass
   (measured lag = the whole scroll distance, above). Therefore the class the user sees is a frame where
   the content moved and the rows did not.
3. MEASURED. ctk.set_appearance_mode -> AppearanceModeTracker.update_callbacks -> every registered CTk
   widget runs CTkBaseClass._set_appearance_mode (ctk_base_class.py:220-223) = _draw() plus a FULL
   `update idletasks` (205 idle passes counted inside one switch). Cost is ~1.2 ms per registered widget;
   the 20 CTk Recent rows are 100 of the 203 observers (5 CTk widgets each) = ~200 ms of the 247.
   Suppressing the inner idle passes and doing one at the end is NOT faster (measured 249 vs 269 ms).
   The Architect's gc note does not apply: window.py:2720 gc.collect() (24 ms measured) is reached only
   from window.py:1213, 1918, 2381, 2479 (editor/banner/keys rebuilds), never from apply_theme or a scroll.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- window.py (:614-620, :937-941, :956-960): add `border_width=0` to all three switches; keep 44x24,
  corner_radius=12, fg=SWITCH_OFF, progress=SWITCH_ON, button #ffffff. Geometry: the knob is the track's
  own cap (no card-coloured ring in the product at all).
- widgets.py ScrollFrame: install our own scrollbar command (`self._scrollbar.configure(command=...)`) that
  does `self._parent_canvas.yview(*args)` then `self._parent_canvas.update_idletasks()`, and route
  `_mouse_wheel_all` through the same helper. Measured: row-window lag 482 px -> 0 px, drag frame
  12.8 -> 5.4 ms, queued burst 60.4 -> 38.9 ms.
- window.py _build_recent_row/_update_recent_row/apply_theme: build the 20 Recent rows from plain Tk
  widgets (Frame + 3 Labels, sharing one CTkFont — a CTkFont is a tkinter.font.Font) with the chip drawn
  on a 1-window tkinter.Canvas (rounded rect 10 px + text item), and recolour them from apply_theme.
  Measured: theme 247 -> 144 ms (<=150), observers 203 -> 103, Tk windows 492 -> 332, tray open
  393 -> 275 ms, drag frame 9-21 -> 0-9 ms. Keep the row dict keys (frame/time/phrase/confidence/chip),
  the reuse-in-place and the max-20 behaviour.
- REGRESSION tests, new file tests/test_window_polish.py (real CTk on the main thread; the scroll test must
  map the window transparent + off-screen — on a withdrawn root the window items never settle, measured):
  * test_V3_03_SWITCH_REG_knob_stays_inside_the_track — for all 3 switches, dark+light, on+off: read
    canvas.bbox("slider_parts") vs canvas.bbox("inner_parts") and the item fills; assert the knob bbox is
    inside the track bbox and every fill under the knob has contrast >= 3. Today: off [-2,0,32,30] vs
    [1,2,53,28] -> fails.
  * test_V3_03_SCROLL_REG_row_windows_do_not_trail_the_scroll — settle, record
    `frame.winfo_rooty() - (canvas.winfo_rooty() + frame.winfo_y() - yview0*content)` per row, call
    `scroller._scrollbar._command("moveto", 0.3)`, assert every offset moved by <= 1 px. Today: 482 px.
  * test_V3_03_THEME_REG_recent_rows_add_no_appearance_work — count the CTk appearance observers under
    window.recent_frame (today 100, must be 0) plus a same-run median ratio of 3: ms(switch with 20 rows) /
    ms(switch with the rows removed) <= 1.6 (today ~1.9-2.5, after ~1.1). The ratio is the noisy part; the
    observer count carries the deterministic fail-before.
  Run: `py -3 -m pytest -q -rf tests/test_window_polish.py`
- Must stay green: the whole suite (`py -3 -m pytest -q`), in particular tests/test_window_responsiveness.py
  (scroll step 48 px, no-flash open, switch tokens/contrast, theme save without listener restart),
  tests/test_unit? no — tests/test_activity.py (Recent rows), tests/test_window.py, tests/test_ui_shell.py.
  tests/test_activity.py:566-571 reads `row["chip"].cget("fg_color")/("text_color")`; a canvas chip changes
  that assertion to the canvas item fills — name the change in the result.

ALTERNATIVES CONSIDERED
- Knob COLOUR instead of geometry: to clear 3:1 against BOTH the white light card (luminance 1.0) and the
  #7c8494 track (0.229) the knob would have to be near-black (Y <= 0.043) in light mode — throws away the
  design's white knob and leaves a 3 px knob notch hanging outside the track's pill. Rejected: same edit
  size, worse look.
- Coalesce the scrollbar commands with after_idle (the item's first suggestion): MEASURED to coalesce
  nothing — 30 queued motions produced 31 applies, because Tk runs the idle callback between two queued
  motion events — and it would not remove the ghost rows anyway (the canvas still moves one idle pass
  before its window items). Rejected in favour of the flush command.
- Hide the window (alpha 0) during the theme switch and show it after: all of the cost is inside
  set_appearance_mode (130-260 ms of _draw + idle work), so hiding saves nothing — it swaps a progressive
  redraw for a same-length blank interval. Rejected.

RISK / BLAST RADIUS
- border_width=0 changes drawing only: no API/behaviour change; the colours, the 44x24 size, the header
  layout and the disabled (source-built) autostart switch are unchanged. Must NOT change: SWITCH_OFF /
  SWITCH_ON / the white knob, the 3:1 tokens, any other widget's look.
- The scroll flush runs `update idletasks` inside a Tk callback, so pending idle work (CTk geometry) runs
  earlier than before; the 48 px wheel step, the sub-notch remainder and every scrollbar drag must still
  land on the same positions (test_V3_01_SCROLL_REG covers the step). ScrollFrame serves all three tabs.
- Lighter rows must keep the Activity list's look (fonts, paddings, chip tint + 10 px radius, ellipsis),
  the "build once, update in place" reuse and the id-stability tests, and must be recoloured on a theme
  change (plain Tk widgets get no AppearanceModeTracker callback — if that is forgotten the rows stay
  dark on a white card). _clear's gc.collect discipline (L22) must keep working on the new row widgets.
- The theme switch must still save settings.json without restarting the listener (v3-01 test) and must not
  withdraw/deiconify the root.

QUESTION FOR ARCHITECT
The chip decides the target: all-plain rows land at 144 ms (<=150) but need the chip as our own 1-window
canvas and the 3 chip-colour assertions in tests/test_activity.py:566-571 adapted; keeping the chip a
CTkLabel keeps the exact look and those tests but lands at 174 ms (target missed). Which do you take?

## LESSONS PROPOSED
- A Tk canvas scrolls its DRAWN content at once but moves its embedded window items only on the next idle
  pass: measured 482 px of lag right after canvas.yview("moveto",0.3), 0 after one update_idletasks; a
  `yview` + `update_idletasks` in the scrollbar command also made the drag frame CHEAPER (12.8 -> 5.4 ms).
- after_idle does NOT coalesce queued Tk motion events: 30 queued B1-Motion events produced 31 applies.
  Do not plan a "one move per idle pass" fix without measuring the apply count first.
- CTk's appearance switch costs ~1.2 ms per registered widget and forces one full `update idletasks` per
  widget (205 counted in one switch); coalescing those into one pass is not faster (249 vs 269 ms). The
  only real lever is FEWER CTk widgets: 20 CTk rows = 100 observers = ~100 ms.
- window._clear()'s gc.collect() is ~24 ms here and is NOT on the theme-switch or scroll path (only the
  editor/banner/keys rebuilds call it).
- A CTkSwitch knob is always switch_height tall (corner_radius is passed as the knob's corner radius), so
  it can never be inset inside the track; `border_width=0` is the only way to keep it off the card colour.
```

## Gate 1 decision (Architect)

APPROVE — chip on a canvas (144 ms path); the conditions below are binding.

Conditions for the builder:
1. Draw the chip with CTk's own anti-aliased shape painter: a `customtkinter.CTkCanvas` plus `DrawEngine` rounded rect (radius 10, scaled). Do not use `create_polygon(smooth=True)`, because it gives jagged corners on Windows. Cite the installed source lines. Prove that the chip adds 0 appearance observers.
2. Scaling: a plain Tk widget gets no CTk widget scaling (1.25 on this PC). Give every font the scaled size, the way `CTkFont.create_scaled_tuple` does, and scale every padx/pady. Add a test that compares the new rows with a CTk-built reference row at the current scaling. Compare the row height (±1 px) and the font pixel size of the time, phrase and confidence labels.
3. Recolour on every appearance change, not only from `apply_theme`. "System" mode can flip when the OS theme changes. Register ONE callback for the whole list with `AppearanceModeTracker`, cite it, and unregister it on destroy. Add a test: after the switch, every row's frame, label and chip fill equals the new theme's tokens.
4. The test_activity.py:566-571 changes must assert the SAME colour values on the canvas item fills. Do not weaken them. Name the changes in the result.
5. Scroll flush: `test_V3_01_SCROLL_REG` (48 px step, sub-notch remainder) must stay unchanged and green. Report the drag positions for the same moveto burst before and after the change, and show that they are identical.
6. Knob test: also assert that no knob pixel column is outside the track's x-range in either state. Then the outer edge columns cannot show the card colour.
7. The theme test: the observer count (100 → 0) is the hard REG assertion. Keep the ratio assertion at ≤1.6, as the median of 3 in the same run (L55).
8. Known limit: a DPI change while the app runs (a window moved to another monitor) does not rescale the plain rows. State this in the result.
9. Report the open-time change (WANTED 4) and the exe `--self-test` RESULT.

The scope is unchanged: window.py, widgets.py, ui_theme.py and tests (test_activity.py edits included). This is not a re-scope.

Recommendation: let the item run; I will check conditions 1-3 most closely at gate 2.