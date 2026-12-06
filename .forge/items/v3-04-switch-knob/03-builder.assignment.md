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

ITEM: v3-04 Toggle knob with a visible edge — a track-coloured ring around the knob in every theme and state (the design's inset knob)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-06 I34 ("approved"), on the installed v3-03-r build with a screenshot: "only problem the toggle is still white in light theme". design/ui-v2.html `.switch` (CSS lines 66-70): the knob sits INSIDE the track with a 3 px track-coloured gap (off knob #c9ced8, on knob #fff).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, measured by the v3-03-r investigator):
The 3 CTkSwitches (`window.py` ~626, ~958, ~977) use `switch_height=24, corner_radius=12, border_width=0`,
`button_color="#ffffff"`. A CTkSwitch knob is always switch_height tall, so with `border_width=0` the knob is exactly as
tall as the track: at the track's ends and top/bottom the white knob touches the light card directly. On an OFF switch
("Sound on trigger") the knob blends into the card. v3-03 required "knob inside the track" but not a visible edge
between knob and card — an Architect item gap (second time on this point).
CTk facts (installed customtkinter/windows/widgets/ctk_switch.py): `border_color` defaults to "transparent" (line 30),
which paints the border ring in the parent background (lines 224-231); `border_width` (line 75) draws that ring around
the track AND insets the knob; `configure(border_color=...)` is supported (line 286).

WANTED:
1. Give every switch a ring of TRACK colour around the knob (e.g. `border_width` 2-3 with `border_color` = the current
   track colour): grey `SWITCH_OFF` when off, blue `SWITCH_ON` when on. The ring must follow every state change: user
   click, programmatic `select()/deselect()` (the Listening and autostart switches are set from controller state),
   a refused change that reverts, and a theme change. Cite the CTk lines you rely on.
2. Knob colour: keep the design (white on, light grey #c9ced8-like off) only if the contrast rule below holds; else pick
   the nearest colour that does. State the final geometry and colours.
3. Same size and position of the switches as today (44 x 24); same look otherwise.

SCOPE: `window.py` (the 3 switches + one shared helper), `widgets.py` if a small switch helper belongs there,
`ui_theme.py` (knob colours), tests.

TESTS (real CustomTkinter on the main thread; a window may be mapped only fully transparent AND off-screen; L56, L57):
- For every CTkSwitch, dark + light, on + off: read the real canvas items. Assert that the knob is fully inside the
  track's outer outline with a ring of >= 2 px, that EVERY canvas item touching the knob's outline is filled with the
  current TRACK colour (never the card/parent colour), and contrast >= 3:1 knob vs ring and ring vs card.
  REGRESSION: the light OFF case fails before the fix (knob touches the card).
- The ring colour follows: click, `select()`, `deselect()`, a refused toggle that reverts, and a theme switch.
- Existing switch/theme tests stay green (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it). The Architect installs with
the user's OK; the user judges the look by eye.

OUT OF SCOPE: anything but the switch look; recognition, listener, controller, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite installed source lines for every NEW CTk API use; only the main thread
touches Tk (L22); never open the real mic, send real keys, play real sound, show a VISIBLE window, or touch the user's
real app, settings, Run value or install (L42, L46, F117); never start app.py or the exe in normal mode; prefer
deterministic checks (colours, coordinates) to timing (L59); run pytest with `-rf` and report any failing test BY NAME.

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
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)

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

All evidence gathered. Report:

```
ITEM / TIER
v3-04 Toggle knob with a visible edge — Tier 1 (code).

SYMPTOM
Reproduced (bare real widget, temp probe, customtkinter 6.0.0, widget scaling 1.25):
  PRE-FIX light on=0  knob bbox=(-2, 0, 32, 30)  track bbox=(-2, -1, 56, 31)
                      gaps (left, top, right, bottom) = (0, 1, 24, 1)
  PRE-FIX light on=1  knob bbox=(22, 0, 56, 30)  gaps = (24, 1, 0, 1)
i.e. the white knob's left/top/bottom (off) or right/top/bottom (on) edge IS the track's
own cap: ring = 0, white on white card. `py -3 -m pytest -q tests/test_window_polish.py
-k SWITCH` = 1 passed in 1.82s (the v3-03 test only proves "inside", and 0 >= 0 passes).

ROOT CAUSE
The knob can never be inset by configuration: CTkSwitch always draws it at exactly the
track's height.
- MEASURED ctk_switch.py:209/:217 pass `self._corner_radius` as BOTH the track's corner
  radius and the knob's `button_corner_radius`; draw_engine.py:996-997 place the knob
  halves at y=`button_corner_radius` and y=`height-button_corner_radius`, so the knob
  spans 0..switch_height always (font_shapes = this platform,
  core_rendering/__init__.py:10).
- REFUTES the item's WANTED 1: `border_width=2/3` does NOT inset the knob. MEASURED with
  bw=2: knob bbox still (-2,0,32,30), only inner_parts shrinks to (0,1,54,29); with bw=3
  knob stays (-2,0,32,30), inner_parts (1,2,53,28), border_parts=(-2,-1,56,31) filled
  with `border_color` (ctk_switch.py:224-231). The border ring sits at the track's OUTER
  edge (slider_parts is tag_raised over it), so `border_color=SWITCH_OFF` is invisible
  and the knob still flushes with the card. (= lesson L59.)
- MEASURED second trap: in the OFF state the base still paints a full accent circle
  exactly under the 24 px knob (`progress_parts` bbox (-2,-1,32,31), fill #3a86e8). It is
  hidden today only because knob r == that circle's r. Shrinking the knob alone exposes a
  ~4 px BLUE halo on every OFF switch.
- Design (design/ui-v2.html:67-70): track 44x24 r12, knob 18x18 at left/top 3 (off) /
  left 23 (on) = r9, centres x=12/x=32, y=12.

INVESTIGATOR AGREEMENT
single investigator.

PLAN + TEST RADIUS
1. widgets.py: `class Switch(ctk.CTkSwitch)` + `SWITCH_KNOB_GAP = 3`; override
   `_draw(no_color_updates=False)`: `super()._draw(no_color_updates)`, then
   `canvas.coords(tag, x, y, self._apply_widget_scaling(self._corner_radius - GAP))` for
   `slider_oval_1_a`/`_b` (keep the base's x,y; ctk_canvas.py:83-95 takes an INT radius,
   `_apply_widget_scaling` truncates: 9 -> 11 at 125%), then
   `canvas.itemconfig("progress_parts", state="normal" if self._check_state else "hidden")`.
   Every path calls `_draw`: click/`toggle` -> `set` (ctk_switch.py:406-408), select/
   deselect (:419-422), theme change (ctk_base_class.py:220-222), scaling, configure.
2. ui_theme.py: `SWITCH_KNOB = ("#ffffff", "#ffffff")` + comment. MEASURED contrasts:
   knob/track 3.76 light-off, 4.83 dark-off, 3.65 on; ring/card 3.76, 3.41, 3.65 (4.52
   dark-on). The design's #c9ced8 off knob is 2.38:1 -> rejected, white stays.
   Final geometry: track 44x24 r12; knob 18x18 (r9) at (12,12)/(32,12); 3 px ring
   (4 px at 125 %).
3. window.py:626/957/976 use `widgets.Switch(...)` + `button_color=ui_theme.SWITCH_KNOB`
   (hover too); `border_width` stays 0; docstring notes the invariant
   switch_height == 2*corner_radius.
4. REGRESSION (new file, no new-module import so it fails by ASSERTION pre-fix):
   `tests/test_window_switch_ring.py::test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour`
   run `py -3 -m pytest -q tests/test_window_switch_ring.py -rf`.
   Per switch x light/dark x off/on: knob centre+radius from `canvas.coords("slider_oval_1_a")`
   and the aa font size, track rect from `canvas.cget("width"/"height")`; assert
   min(gap) >= 2 (PRE-FIX 0 -> fails); `progress_parts` visible iff checked with fill ==
   SWITCH_ON, `inner_parts` fill == SWITCH_OFF, no `border_parts`; contrast(knob, track) and
   contrast(track, SURFACE) >= 3. Then the ring follows `toggle()`, `select()`,
   `deselect()`, a refused sound-switch toggle that reverts (test_settings_tab.py:205-219
   pattern), and a theme switch.
5. Stay green: tests/test_window_polish.py, tests/test_ui_shell.py,
   tests/test_settings_tab.py,
   tests/test_window_responsiveness.py::test_the_switch_tokens_are_the_real_widget_colours
   (it pins cget fg_color/progress_color, untouched). No existing test should need edits.

ALTERNATIVES CONSIDERED
1. The item's own `border_width` 2-3 + `border_color`=track colour: rejected, MEASURED
   above — the ring is at the outer edge and the knob covers it; ring stays 0.
2. A from-scratch canvas switch widget: rejected — it would re-implement variable/command/
   hover/disabled/appearance handling and break the `ctk.CTkSwitch` lookups the v3-03 and
   token tests rely on.
3. Re-implementing CTkSwitch._draw wholesale: rejected (≈40 duplicated lines) — post-
   processing the two aa-circle items is 6 lines and keeps CTk's colour machinery.

RISK / BLAST RADIUS
The knob shrinks 24 -> 18 px: the only intended visual change. Hiding `progress_parts`
when off only touches the canvas `state` option, never `fill`, so CTk's invariant
("item colours never depend on the checked state", ctk_switch.py:222) holds; our override
re-applies it after every draw (measured across toggle/select/deselect/theme/scaling/hover).
Must NOT change: switch size/position (44x24), `border_width=0`, knob white, the
SWITCH_OFF/SWITCH_ON tokens, get/select/deselect/toggle/state semantics, and no parent-bg
(border_parts) ring. A future switch with switch_height != 2*corner_radius loses the top/
bottom ring — the new test catches that.

QUESTION FOR ARCHITECT
WANTED 1 prescribes `border_width` + `border_color`, which cannot produce the ring
(measured). The ring needs the knob to shrink from 24 to 18 px, i.e. a visibly smaller
knob than v3-03 shipped — the design's own geometry. Confirm the user expects the smaller
knob before the Builder spends the cycle.

## LESSONS PROPOSED
- CTkSwitch's knob is always switch_height tall and `border_width` does NOT inset it
  (bw=3: knob bbox unchanged 0..30, only inner_parts shrinks 1..28) — an inset knob needs
  the aa-circle radius changed post-draw, and the OFF state then needs `progress_parts`
  hidden (its accent circle sits exactly under today's knob). (v3-04)
- CTkCanvas aa-circle radii must be ints (ctk_canvas.py:65-72 dict keys) and
  `_apply_widget_scaling` truncates: a 9 px knob radius renders 11 px at 125 % scaling. (v3-04)
```

## Gate 1 decision (Architect)

APPROVE — plan accepted; the knob shrinks to the design's 18 px inset knob, white in both states.

AMENDED SCOPE: Every CTkSwitch in `window.py` (~626, ~957, ~976) becomes `widgets.Switch`. This subclass of `ctk.CTkSwitch` overrides `_draw`. After `super()._draw()`, it sets the knob aa-circle radius to `corner_radius - SWITCH_KNOB_GAP` (gap 3, through `_apply_widget_scaling`). It shows `progress_parts` only when checked. Track stays 44x24, r12, `border_width=0`, with tokens SWITCH_OFF/SWITCH_ON. The knob is 18x18 (r9), centred at (12,12) off and (32,12) on, with a 3 px ring of track colour at 100 % scaling. `ui_theme.SWITCH_KNOB = ("#ffffff", "#ffffff")` sets `button_color` and `button_hover_color`. Files: `window.py`, `widgets.py`, `ui_theme.py`, tests. Out of scope: everything else in item.md OUT OF SCOPE. FORBIDDEN PATHS and RULES do not change.

Notes for the builder:
1. Cite the installed CTk lines for each private hook: `CTkSwitch._draw`, the `canvas.coords` aa-circle override, the `slider_oval_1_a/_b` tags, `progress_parts`, and `_apply_widget_scaling`. Pin the behaviour to customtkinter 6.0.0 in a code comment.
2. In `widgets.Switch`, assert or document `switch_height == 2 * corner_radius`.
3. The REGRESSION test reads the real switches in the built window, not a new import. It must fail by assertion before the fix (light OFF gap = 0). Paste the failing assertion.
4. Compute the gap from the real scaled canvas values; do not hard-code 100 %. Also assert one case at widget scaling 1.25: gap ≥ 2 and every int radius > 0.
5. Assert that hover does not bring back the halo or change the ring. Read the canvas items after `_on_enter`/`_on_leave`.
6. Do not edit existing tests. If one has to change, name it and give the reason.
7. AFTER-BUILD: run `py -3 build_exe.py` and the exe `--self-test --report`, and paste RESULT ok. Run the full suite with `-rf` and report the suite time.
8. DOCS FOR ARCHITECT: propose the CLAUDE.md `window.py` wording for `widgets.Switch` and the inset knob.

Recommendation: Let the Builder start now. After the build, install it only with the user's OK, so they can check the knob by eye.