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

ITEM: v3-01-window-responsiveness-r (re-run of v3-01-window-responsiveness) — v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
PRE-FIX: escalated/v3-01-window-responsiveness
TIER: 2
KIND: code
risk: high
USER-SPEC: (folds: ledger I24 light-theme switch contrast, I25 slow theme switch) user 2026-12-06 I17 ("the new UI is perfect, although its responsiveness is somewhat lacking") + I22 ("v3.0 for now") + the user's report: "switching is kinda fine, clicking is fine, scrolling is slow, opening window from tray has visual white glitches and slow kinda". The design (design/ui-v2.html, I13) stays as it is: same look, same layout.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, on the installed 2.1.0):
1. Scrolling is slow. Each tab is a `ctk.CTkScrollableFrame` (`window.py:611` Activity, `:742` Commands, `:826`
   Settings); the Activity Recent list (up to 20 rows with chips) and the Commands cards are the long ones.
2. Opening the window from the tray (`window.py:457` `show()` → `root.deiconify()`) shows white areas for a moment
   (unpainted Tk/canvas backgrounds before CTk draws) and feels slow.
Tab switching and clicks are fine — do not regress them.

WANTED:
1. MEASURE first (investigator), on this PC, real CustomTkinter:
   - scroll: the Tk main-thread time per scroll step (`<MouseWheel>` event → idle) on each tab with realistic content
     (20 Recent rows; 6 command cards), and what CTk does per step (cite the installed
     customtkinter/windows/widgets/ctk_scrollable_frame.py lines: scroll increment, `_mouse_wheel_all`, canvas
     redraws). Say why it is slow: per-step cost, too small a scroll increment, or redraw of every child.
   - open: time from `show()` to the first fully painted frame, and which widgets are white first (root bg, canvas bg,
     titlebar). Cite the CTk/Tk lines (ctk_tk.py deiconify / titlebar code).
   Report numbers, not guesses.
2. FIX scrolling so it feels smooth: e.g. a larger, OS-like scroll step, cheaper rows (fewer nested CTk frames/canvases
   per row if a lighter widget gives the same look), no full re-layout per step. Same look.
3. FIX opening: no white flash (e.g. root/canvas backgrounds set to the theme colour before first map; show the window
   fully transparent, paint with `update_idletasks()`, then make it opaque; keep the built window and only deiconify),
   and faster to fully painted. Dark, light and system themes all without a flash.
4. Keep: tab switching and click behaviour, the 100 ms drain, the meter (v2-06), every existing test.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py` if needed, tests.

TESTS (real CustomTkinter on the main thread; all lessons):
- A window may be MAPPED in tests only when it is fully transparent (`-alpha 0`) AND placed off-screen, so nothing ever
  appears on the user's desktop; it is always destroyed afterwards. State how you check both before mapping.
- scroll: main-thread time per scroll step on the Recent list with 20 rows, before vs after (REGRESSION: the
  per-step cost or the step count to scroll the list must fail before the fix — choose the measurable the investigator
  proves is the cause; make it machine-independent, v3-00 style: compare against a baseline measured in the same run
  or count work (redraws/configure calls), not a fixed ms bound).
- open: the root and every scroll canvas have the theme background BEFORE the first map (dark + light) — read the
  real Tk `bg` values; the window is never opaque before its first idle paint (record the `-alpha` sequence).
- tab switch / clicks / meter / drain: existing tests stay green unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it). The Architect installs
only with the user's OK; the user judges the feel at checkpoint v3.CP.

FOLDED REQUIREMENTS (binding, same weight as the sections above; numbering continues them):
FOLD into v3-01 (user I24, 2026-12-06): "like it loads white and changes to dark when [opening], also light theme has the toggles colored, the button itself is white so it merges with the background"
Add to SYMPTOM:
3. Light theme: the CTkSwitch knob (white / design #c9ced8 off-knob on --surface-3) merges with the light card
   background, so a switch's state and position are hard to see. (The design CSS lines 66-70 have the same weakness in
   light mode: knob #c9ced8 on a light surface-3.)
Add to WANTED:
5. Switches readable in BOTH themes: measured WCAG non-text contrast >= 3:1 between the knob and its track, and
   between the OFF track and the card behind it, in dark AND light, on and off (compute from the real CTk widget
   colours read back from the widgets, L47). Keep the design's look otherwise (accent track when on); the smallest
   token change that reaches 3:1 (e.g. a darker light-theme off-track, or a knob border/shade). State the colours chosen.
Add to TESTS:
- switches: read the real `button_color`/`fg_color`/`progress_color` of every CTkSwitch in both themes and assert the
  contrast ratios >= 3:1 (REGRESSION: fails before the fix in light theme).
Add to SCOPE: `ui_theme.py` light tokens for the switch.

FOLD 2 into v3-01 (user I25, 2026-12-06): "switching themes is slow also"
Add to SYMPTOM:
4. Switching the theme (Settings → Appearance Dark/Light/System) is slow. CTk's `set_appearance_mode` redraws every
   widget; the app may also rebuild or re-key its own views (`_render_theme`) and saves settings + restarts the
   listener through the ONE apply path (window.py ~2680 `_start_apply(..., theme=...)`) — a listener restart for a
   theme change may be part of the delay.
Add to WANTED:
6. Measure the theme switch: total time, split into CTk redraw, app re-render, and the save/apply path (does a theme
   change restart the listener? if yes, it must not: a theme is a UI-only setting — save it without a listener
   restart, keeping the atomic save and the "never claims what the file does not hold" rule). Then make it faster.
Add to TESTS:
- a theme change saves settings.json and does NOT restart the listener (count listener starts; REGRESSION if the
  pre-fix restarts it); the switch is applied to every widget (existing theme tests stay green).

OUT OF SCOPE: recognition, listener, controller logic, the installer, the design itself (colours, layout, texts),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call (Tk
`wm attributes -alpha`: cite the Tk docs or tkinter source); only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a VISIBLE window, or touch the user's real app, settings, Run value or
install (L42, L46); the user's installed VoiceCommands.exe is running and holds the mutex — never start app.py or the
exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-01-window-responsiveness, escalated — 3 audit REJECTs (last: major — the CTk titlebar flag skips CTk's constructor withdraw, so StatusWindow maps an opaque on-screen window during _build (window.py:573) before its trailing withdraw() (window.py:400), flashing at startup and in every own-root test.)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-01-window-responsiveness/05-auditor.result.md, .forge/items/v3-01-window-responsiveness/06-auditor.result.md, .forge/items/v3-01-window-responsiveness/09-auditor.result.md, .forge/items/v3-01-window-responsiveness/10-auditor.result.md, .forge/items/v3-01-window-responsiveness/13-auditor.result.md, .forge/items/v3-01-window-responsiveness/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-01-window-responsiveness/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
The record code on `escalated/v3-01-window-responsiveness` (d59287c..9f4fc2a) fixed every round-1/round-2 major
(minimised-window restore, vacuous titlebar test, leaked `vcv-dispatch` thread). The builder MAY reuse it; the auditors
judge it fresh. Carry ALL Gate 1 notes of the original item (02-gate1.decision.md, notes 1-7 + amended scope).
Open findings of the last round (13/14-auditor.result.md) — fix each, with a test:
1. BLOCKER: `window.py:117` sets CTk's `_deactivate_windows_window_header_manipulation`, which also skips CTk's
   constructor withdraw; `_build()`'s `update_idletasks()` (`window.py:573`) then MAPS an opaque on-screen window
   before the trailing `withdraw()` (`window.py:400`): a startup flash, and every `own_root=True` test shows a window on
   the user's desktop. Fix: withdraw (and/or `-alpha 0`) the root BEFORE `_build()`; pin `root.winfo_ismapped() == 0`
   right after construction, for own-root and shared-root paths. REGRESSION: this pin fails on the record code.
2. minor: tests save `root.wm_geometry()` (raw px) and restore with `root.geometry(saved)`, which CTk re-scales ×1.25
   (`scaling_base_class.py:144-156`). Restore with the unscaled value (or `wm_geometry`) and assert the size round-trips.
3. minor: `show()`'s `try` wraps only `update()`; a raise in `deiconify()`/`lift()` leaves alpha 0. Put the whole
   sequence in the try and reset alpha 1 in `finally`; test it with a raising `deiconify`.
4. minor: `tests/test_window.py:483+` maps at alpha 0 but ends opaque off-screen: end every mapped test root withdrawn
   at alpha 0 (the item's mapping rule, letter and intent).
5. Report as a list: each finding above → the fix line(s) → the test name → its pre-fix failure mode.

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
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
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

ITEM / TIER
v3-01-window-responsiveness-r, TIER 2 (code). Read-only audit of the 5 open findings on the record code 9f4fc2a (record code is NOT in the working tree; measured from a `git archive` copy in OS temp). No pytest run: the record suite maps visible windows on this desktop (that is finding 1); the probes below are the evidence.

SYMPTOM
1. Construction: with the record flag on, `ctk.CTk()` → `state=normal, alpha=1.0`; real `StatusWindow` (own root, parked only for safety): at `_build` entry `(normal, ismapped=1, alpha=1.0, 600x825+288+288)`; `iconbitmap` runs 0.096 s into the ctor and the root stays MAPped until the trailing withdraw 0.581 s later → ~0.58 s opaque on-screen at startup.
2. Scroll: record 48.0 px/notch, 21 notches to bottom, 0.65 ms/notch; pre-fix dev 20.0 px/notch, 50 notches, 0.64 ms/notch (20 rows, content 1606 px). Cause is the step size, not per-step cost/child redraw.
3. `show()`: raised `deiconify`/`lift` → alpha left at 0.0 (only `update` is in the `try`); `show()` wall time 0.305 s.
4. Theme: `set_appearance_mode+update` 95–110 ms steady (first 252 ms); listener restart is already gone.
5. Switch contrast from real tokens: light 3.76 (knob/off), 3.76 (off/card), 3.51 (off/win), 3.65 (knob/on); dark 4.83 / 3.41 / 3.71 / 3.65 — all ≥3:1.

ROOT CAUSE
- Finding 1 (BLOCKER) MEASURED. `window.py:117` sets `ctk.CTk._deactivate_windows_window_header_manipulation = True`. CTk's ONLY constructor withdraw is inside `_windows_set_titlebar_color` (`ctk_tk.py:276` guard, `:286-290` `super().withdraw(); super().update()`), so the flag leaves the root `normal`/`alpha 1.0`. The first call that MAPS it is `root.iconbitmap(...)` at `window.py:395-398` (MEASURED ismapped 0→1 on that call, state normal), NOT `_build`'s `update_idletasks()` (`:573`), which only paints. `withdraw()` is only at `:400`. **A fix "before `_build`" is too late** — it must be right after `:377`.
- Finding 2 MEASURED: save `wm_geometry()` = `600x825+32000+32000`; restore with `CTk.geometry(saved)` → `750x1031` (×1.25 again); `wm_geometry(saved)` → `600x825`. Record sites: `test_window_responsiveness.py:148/180,249/271,288/326,345/371`, `test_window.py:487/504`.
- Finding 3 MEASURED: `show()` `window.py:505-511` wraps only `update()`; `deiconify`/`lift` raises leave alpha 0.0.
- Finding 4: `test_window.py:486/503-504` restores `saved_alpha` (1.0) and on-screen geometry after the mapped test → ends withdrawn but alpha 1.0 (test-only, letter of the mapping rule).
- HYPOTHESIS: withdrawing a root before DWM/iconbitmap still applies the titlebar/icon; verified only logically (probe kept ismapped 0 through `winfo_id`/`iconbitmap`); the builder must read `dark_mode` back.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `window.py:377` (record): `self.root.withdraw()` immediately after the root is created, before `title/geometry/iconbitmap`; keep `:400` (covers own and shared root).
- `window.py:501-513`: put `deiconify()`/`lift()` inside the `try`; `finally: attributes("-alpha", 1.0)`; keep the visible branch lift-only.
- Tests: replace `geometry(saved)` with `wm_geometry(saved)` (5 sites) + assert the size round-trips; end every mapped test withdrawn at alpha 0.
- REGRESSION `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` — `tests/test_window_responsiveness.py`: monkeypatch `CTk.iconbitmap` to RECORD `(wm_state, ismapped, alpha)` and not call Tk (so nothing can map); assert `state == "withdrawn"`, own-root and shared-root (shared root first `deiconify()`d), dark+light. Record code gives `('normal', 0, 1.0)` → assertion fails; fix gives `('withdrawn', 0, 1.0)`. **Do NOT use "ismapped==0 right after construction": MEASURED 0 on the record code too (trailing withdraw) — vacuous.**
- REGRESSION `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises` — raising `deiconify` → alpha 1.0 (record: 0.0).
- TEST-ONLY `test_geometry_restore_round_trips` (finding 2; fail-before is vacuous because the changed test file is copied — evidence is the 600→750 measurement).
- Run: `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` then full `py -3 -m pytest -q -rf`. Must stay green: full inventory (record baseline 301 passed, 2 skipped), esp. `test_window.py`, `test_ui_shell.py`, `test_controller.py`, `test_settings_tab.py`, `test_commands_editor.py`, `test_activity.py`, `test_smooth_meter.py`, `test_tray.py`, `test_mic_picker.py`, `test_app.py`.

ALTERNATIVES CONSIDERED
- `-alpha 0` before build only: still MAPS a toplevel (transparent) and leaves DWM paint work; `withdraw()` is the native hidden state — rejected as weaker.
- Drop the flag and let CTk withdraw+deiconify: restores the measured 561→321 ms titlebar cost and the switch flash — rejected.
- Delay the build until after map: still maps an unpainted window; larger change — rejected.

RISK / BLAST RADIUS
- Every `StatusWindow` root is withdrawn during `_build` (production + tests); layout (`update_idletasks`) is unaffected. Must NOT change: the flag, scroll step (48 px/remainder), switch tokens, theme no-restart guard, drain/meter, design.
- Existing own-root tests stop putting a window on the desktop; `test_ui_shell.py:308`, `test_window.py:505`, all `own_root=True` builds.
- Titlebar: the DWM write now happens on a withdrawn hwnd; the existing `DwmGetWindowAttribute` dark/light read-back test must still pass.
- `show()` visible branch unchanged (no blink); minimised restore unchanged.

QUESTION FOR ARCHITECT
The prescribed pin "`winfo_ismapped()==0` right after construction" is vacuous on the record code (MEASURED 0, because the trailing `withdraw()` runs). Do you accept the iconbitmap-time `state == "withdrawn"` regression (which never maps anything) as the blocker proof, and the corrected fix point (right after `:377`, not "before `_build`", since `iconbitmap` maps first)?

## LESSONS PROPOSED
- `root.iconbitmap` is the first call that maps a `normal` CTk root (`winfo_ismapped` 0→1, state stays normal); hide the root right after creation, not "before `_build`".
- `_deactivate_windows_window_header_manipulation = True` also skips CTk's only constructor withdraw (`ctk_tk.py:276-290`), leaving `state=normal, alpha=1.0` until the first HWND materialisation.
- Restoring `wm_geometry()` through `CTk.geometry()` double-scales (600x825 → 750x1031); use `wm_geometry(saved)`.
- A "never mapped" pin taken AFTER construction is vacuous (the trailing withdraw makes ismapped 0 on the buggy code); observe the `iconbitmap` call or `_build` entry.

## Gate 1 decision (Architect)

APPROVE — accept the iconbitmap-time `state == "withdrawn"` test as proof that blocker 1 is fixed; the withdraw goes right after the root is obtained, not "before `_build`".

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests, and `controller.py::apply_settings` ONLY for a restart guard. The restart guard and its tests stay as in the original Gate 1 notes 1–2. The tests include the one-line fix at `tests/test_window.py:483+`. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, `app.py`, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Carry the original Gate 1 notes 1–7 (`.forge/items/v3-01-window-responsiveness/02-gate1.decision.md`).
2. Withdraw the root immediately after `StatusWindow` gets it, on BOTH paths: the root it creates and a root passed in. Do this before `title`, `geometry` and `iconbitmap`. Keep the trailing `withdraw()`.
3. Titlebar risk: on Windows, Tk can create the wrapper window handle only at the first map. A DWM write on a never-mapped root can then be lost.
   - Add a test: construct (withdrawn) → `show()` (off-screen, alpha 0) → `DwmGetWindowAttribute` on the real wrapper handle. Run it for dark and light.
   - If the value does not match the theme, re-apply the DWM attribute in `show()` before alpha goes to 1. Report which case you measured.
4. Read `app.py` and report whether anything maps the shared root before `StatusWindow` withdraws it. Do not edit `app.py`. If something maps it, report this under "OPEN" and do not hide it.
5. Regression tests as planned: `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` (own root and shared root, dark and light), `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises`, and `test_geometry_restore_round_trips`. For the geometry test, state that it cannot fail before the fix, and give the 600→750 measurement as the evidence.
6. Mapped tests: replace `geometry(saved)` with `wm_geometry(saved)` at all 5 sites. End every mapped root withdrawn at alpha 0, then destroy it.
7. Do not change the titlebar flag, the 48 px scroll step, the switch tokens, the no-restart theme guard, the drain or the meter.
8. Report the 5 findings as a list: finding → fix lines → test name → failure before the fix. Paste the full `pytest -q -rf` summary (baseline: 301 passed, 2 skipped). Paste the exe `--self-test` RESULT.

Recommendation: run the builder with these notes. Check the titlebar read-back after `show()` first, because it is the one open risk.