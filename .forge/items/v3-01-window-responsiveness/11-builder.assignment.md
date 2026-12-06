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

ITEM: v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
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
v3-01 Window responsiveness — TIER 2, KIND code, risk high (scroll + tray open + switch contrast + theme switch)

SYMPTOM (all runs: real CustomTkinter 6.0.0, main thread, window mapped only at `-alpha 0` and geometry `+20000+20000`, 20 Recent rows / 6 command cards)
- **Scroll**: one wheel notch (delta −120) moves **20.0 px** (yview Δ 0.012453 × 1606 px content) → **50 notches** to the bottom of the Recent list; per notch the Tk thread pays **3.64 ms** (handler 0.16 ms + idle repaint 3.20 ms for the 20 px strip). Prototype 48 px/notch: **21 notches**, 10.11 ms/notch; 60 px: 17 notches, 10.28 ms/notch — total work to traverse the list is the same (182 / 212 / 175 ms), i.e. cost is **per pixel (~0.16 ms/px), not per notch**.
- **Open**: `show()` returns in **20.8 ms** (median), the first fully painted frame needs `show()+update()` = **464 ms** median (5×: 464/459/471/455/471; 662 ms on the Activity tab; 954 ms on the first ever map). Measured: **791 `<Map>` events** per deiconify (bind on all 706 widgets) — every hide→show re-maps and repaints the whole tree. The window is therefore visible and unpainted for ~0.45 s.
- **White**: *not* a widget background. All **696 raw `-background` values read before the first map are theme colours** (dark: #15171c/#1c1f26/#242832 + the intentional orb/chip tints; no #ffffff / #f0f0f0 / named grey). `GetClassLongPtr(GCLP_HBRBACKGROUND)` = 0 (no class brush); the client DC of the never-painted layered window reads #000000, so the composited colour could not be sampled → the white is the **unpainted window surface** during those 464 ms (colour = user report + HYPOTHESIS).
- **Theme switch**: pick via the Settings control = **1518 ms**; `set_appearance_mode` alone **356–363 ms** + 165 ms repaint, and CTk **withdraws + re-deiconifies the root** once per switch (measured `deiconify` call). The save path **restarts the listener**: `apply_settings` with *identical* settings → factory call **+1**, 307 ms with an instant fake (real mic stop is documented up to 2 s).
- **Light switch**: real widget colours `button_color` #ffffff, `fg_color` #e6e9ee, `progress_color` #4c9eff, card #ffffff → knob/off **1.22**, knob/on **2.75**, off/card **1.14** (need ≥3). Dark: knob/off 13.03, knob/on **2.75**, off/card **1.38** (both ON and off fail 3:1 there too).

ROOT CAUSE
- **Scroll** (MEASURED): `customtkinter/windows/widgets/ctk_scrollable_frame.py:256-262` sets `yscrollincrement=1` on Windows and `:264-278` `_mouse_wheel_all` scrolls `-int(event.delta / 6)` = 20 units = **20 px per notch** (`:272`) — 42 % of a Windows 3-line notch. The step, not the per-step cost, is the slowness.
- **Open** (MEASURED): `window.py:457-462` `show()` = `deiconify()` + `lift()` and returns; the map/paint of 791 Tk windows (~0.6 ms each) happens in the next event pass, at alpha 1.
- **Theme** (MEASURED): `window.py:2693` `_on_theme_selected` → `_start_apply` (`:1918`) → `controller.py:574-578` always `_stop_locked()`+`_start_locked()` for a UI-only setting; plus `ctk_tk.py:265/284/288/319`: `_set_appearance_mode` → `_windows_set_titlebar_color` withdraws and re-deiconifies the root (561 ms; **187 ms** with `CTk._deactivate_windows_window_header_manipulation = True`).
- **Switch** (MEASURED): `window.py:558/880/899` `button_color="#ffffff"` on `fg_color=ui_theme.SURFACE_3` (`ui_theme.py:34` light #e6e9ee) and `progress_color=ACCENT` #4c9eff.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `widgets.py`: `ScrollFrame(ctk.CTkScrollableFrame)` overriding `_mouse_wheel_all` (`ctk_scrollable_frame.py:264-278`) to `-int(event.delta / 120 * 48)` units, keeping `_check_if_valid_scroll`; `window.py:611/742/826` use it (50 → 21 notches).
- `window.py:show()`: `-alpha 0` → `deiconify` → `lift` → `root.update()` (paints; CTk does the same at `ctk_tk.py:96`) → `-alpha 1`; remember the first paint. Flash impossible by construction; paint cost unchanged (MEASURED 427 vs 428 ms).
- `controller.py:apply_settings`: save + notify as today, but stop/start **only when `commands`/`mic_device`/`model_path` differ** from the loaded settings (−307 ms…2 s on every theme/sound save).
- `window.py:apply_theme()`: set `CTk._deactivate_windows_window_header_manipulation = True` and recolour the titlebar with the same `DwmSetWindowAttribute` call CTk uses (`ctk_tk.py:300-320`) so no withdraw/deiconify (561 → 187 ms).
- `ui_theme.py`: `SWITCH_OFF = ("#7c8494", "#6b7280")`, `SWITCH_ON = ACCENT_2`; `window.py` switches use them. Ratios: light knob/off 3.76, off/card 3.76 (win 3.51); dark knob/off 4.83, off/card 3.41 (win 3.71); knob/on 3.65 both (off vs on 1.03 light / 1.32 dark — state is read by knob position + hue).
- REGRESSION `tests/test_window_responsiveness.py`, run `py -3 -m pytest -q -rf tests/test_window_responsiveness.py`: (1) one notch moves ≥ 40 px of content (pre-fix exactly 20); (2) `-alpha` sequence recorded through a wrapped `root.attributes` — 0.0 before deiconify, 1.0 only after a paint (pre-fix: no call at all), plus root + every scroll canvas `bg` == `ui_theme.WIN`/theme colour before the first map, dark **and** light (pin — this already passes today, say so); (3) theme pick saves and the listener factory count is unchanged (pre-fix +1); (4) every `CTkSwitch` in both themes: knob/off, knob/on, off/card ≥ 3 (pre-fix light 1.22).
- Must stay green: `test_ui_shell` (theme), `test_settings_tab`, `test_activity`, `test_commands_editor` (save → restart), `test_mic_picker` (mic pick → restart, no-op pick → nothing), `test_window` — note `tests/test_window.py:483` calls `window.show()` and maps the shared root **visibly** today; it must be parked off-screen + alpha 0 (one line) or the new mapping rule is broken by an existing test.

ALTERNATIVES CONSIDERED
1. Keep the window mapped while "hidden" (`-alpha 0` + geometry parked at `+20000+20000`): MEASURED hide 5.8 ms / show **7.1 ms** instead of 464 ms — but the hidden window stays in Alt+Tab/taskbar and the park must be outside every monitor; rejected as the default, kept as an option for the Architect.
2. Cheaper Recent rows: 14 Tk windows per row (280 of the tab's 329; synthetic bench: CTk label 3.3–4.4 ms vs plain Tk label 1.2–1.6 ms per map) would cut ~0.6 ms × 140 ≈ 85 ms of the open plus the per-pixel scroll cost — a real lever, but a bigger rewrite against "same look", not needed for the reported symptom.

RISK / BLAST RADIUS
`apply_settings` is the ONE apply path (commands / mic / theme / sound): the conditional restart must still restart on a command or mic change (both pinned by existing tests), keep the atomic save, the `_notify()`, the stale-run guard and `RESTART_MESSAGE`. `show()` gains a `root.update()` re-entry inside `drain()` (re-entrant `after` callbacks can run, `drain` cannot — it re-arms last). The CTk titlebar flag is a **class** attribute (process-wide): set it once, keep the titlebar colour correct for both modes. Switch tokens touch only the 3 CTkSwitches — `ACCENT` must NOT change (buttons/text stay #4c9eff). Must not change: tab switching, clicks, the 100 ms drain, the meter (v2-06), the settings file format, recognition/listener.

QUESTION FOR ARCHITECT
May v3-01 edit `controller.py::apply_settings` (a 6-line guard)? FOLD 2 demands the theme save not restart the listener, and the "ONE apply path" is exactly why the guard belongs there, not in `window.py` — and which open strategy: alpha-0 paint (flash-free, ~0.46 s until the window appears) or the keep-mapped park (7 ms, but the window stays in Alt+Tab and must be parked off every monitor)?

## LESSONS PROPOSED
- CTk 6.0.0 scroll: `_set_scroll_increments` pins `yscrollincrement=1` and `_mouse_wheel_all` uses `-int(delta/6)` → 20 px per notch; a 1606 px list needs 50 notches. Scroll cost is per pixel (~0.16 ms/px), so a bigger step costs nothing extra in total.
- Re-mapping a deiconified CTk window costs ~0.6 ms per Tk window (791 `<Map>` events, 464 ms median) and CTk labels 3.3–4.4 ms vs 1.2–1.6 ms for plain Tk labels in a synthetic bench: never rebuild the window, count widget *windows*.
- `ctk.set_appearance_mode` withdraws + re-deiconifies the ROOT (`ctk_tk.py:284/319`): a theme switch = 561 ms with it, 187 ms with `CTk._deactivate_windows_window_header_manipulation = True`.
- `controller.apply_settings` restarts the listener for ANY save, including a theme-only one (factory +1, 307 ms with an instant fake).
- Measuring scroll: a direct `canvas.yview("scroll", n, "units")` from Python was a NO-OP in every probe on an unmapped/re-mapped canvas; the wheel `event_generate("<MouseWheel>", delta=-120, when="now")` path works — measure through the event, not the canvas call.
- `tests/test_window.py:483` calls `window.show()` → the shared root is mapped visibly for that test (the pre-existing L27 exception the new mapping rule must fix).

## Gate 1 decision (Architect)

APPROVE — controller guard allowed (re-scope); open strategy = alpha-0 paint; keep-mapped park rejected.

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests (including the one-line park + alpha-0 fix at `tests/test_window.py:483`), and `controller.py::apply_settings` ONLY for a restart guard. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Guard baseline: compare against the settings the RUNNING listener started with, not `self.settings`. `apply_settings` overwrites `self.settings` before the restart, even when the restart fails. After a failed restart, a retry with the same settings would then skip the restart and report success while the old hotkeys still run. Keep that baseline in the controller and set it in `_start_locked`. Add a REG test: failed restart → retry with the same settings → restart happens. Always stop a stale run, whatever the diff.
2. Take the restart field list from what `_start_locked` / the listener factory actually reads. Cite the lines. Do not trust the list in this note.
3. `show()`: do the alpha-0 → deiconify → update → alpha-1 sequence only when the window was withdrawn. If the window is already visible, only lift it, so there is no blink. Cite Tk `wm attributes -alpha` (Tk docs or the tkinter source).
4. `show()` calls `root.update()` from inside `drain()`. Prove `drain` cannot run re-entrantly, and that the 100 ms re-arm is unchanged.
5. Titlebar flag: set `_deactivate_windows_window_header_manipulation` before the root is created. Then your own DWM call must also colour the titlebar at startup for every theme. Read the DWM attribute back in a test (`DwmGetWindowAttribute`) for dark and light. Report whether the titlebar repaints without a withdraw. If it does not, say so: do not hide it.
6. Open speed: this plan removes the flash but does not make the open faster (~0.46 s). Do not claim "faster open" in the result. Report the measured before/after. The user judges the feel at v3.CP; lighter Recent rows can become a follow-up item.
7. Switch colours: state the final hex values and the ratios read back from the widgets, for dark and light, on and off.

Recommendation: run the builder with the amended scope; put the open-speed gap on the v3.CP checklist.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## AUDIT — v3-01 (second, adversarial)

I rebuilt the evidence from the code and my own runs (temp worktree at `8f1f20e`, removed).

### Q1 — does it fix the item?

**1. Scroll — PASS.** Root cause confirmed at the installed source: `yscrollincrement=1` + `-int(delta/6)` = 20 px/notch (`customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278`). Fix is `widgets.py:169-204` (48 px step + sub-notch remainder) and all three scrollers use it (`window.py:659,790,874`; `grep CTkScrollableFrame` shows no unfixed sibling). The runner's fail-before (`08`) is genuine: `assert 20.0 >= 40` at `8f1f20e`, pass at `384502a`; it would catch a revert to stock CTk. The measurable (px/notch and notches vs the list's own height) is machine-independent.

**2. Flash-free open — PASS (flash), not faster (allowed).** `window.py:487-508`: withdrawn/iconic → `-alpha 0` → deiconify → lift → `update()` → `-alpha 1`; visible → `lift()` only. Tk `wm attributes -alpha` is the cited attribute. `"iconic"` is included (pre-fix always deiconified, so lift-only would have regressed a minimised window — fixed and tested). `drain()` guard at `window.py:443-447,485` keeps one 100 ms re-arm (test passes; pre-fix it armed twice). Open remains ~0.46 s to fully painted (gate note 6 allows that; not a defect, but the user's "slow" is not fixed).

**3. Switch contrast — PASS.** `ui_theme.py:44-46`; all three switches use `SWITCH_OFF`/`SWITCH_ON` (`window.py:601-610,924-951`); knob stays `#ffffff`, `ACCENT` untouched. I recomputed WCAG from the real colours: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65 — all ≥3. Pre-fix fails for the defect (dark knob/on 2.75, light knob/off 1.22).

**4. Theme save without restart — PASS.** Guard compares against `_started_settings` (set only in `_start_locked`, `controller.py:321`), fields = exactly what `build_listener` passes (`controller.py:55-60`: commands/mic_device/model_path), stale runs still stopped, save/`_notify`/`RESTART_MESSAGE` untouched (`controller.py:553-618`). Retry-after-failed-restart test exists and fails pre-fix (`listening is False`).

**5. Keep tab switch / clicks / meter / drain — PASS.** Existing assertions only changed where forced by the token (`test_ui_shell.py:323-326`).

### Tests I ran (real CTk, main thread; no app/exe normal start)
- `pytest -q -rf tests/test_window_responsiveness.py` → **14 passed**
- `pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_controller.py tests/test_settings_tab.py` → **54 passed**
- `pytest -q -rf tests/test_commands_editor.py tests/test_commands_cards.py tests/test_mic_picker.py tests/test_activity.py tests/test_smooth_meter.py` → **103 passed**
- Order check: `pytest ...::test_every_tab_wheel_step_is_os_like ...::test_the_exit_request_ends_every_thread_and_destroys_the_root` → **1 failed, 1 passed** (`assert [<Thread(vcv-dispatch…)>] == []`, `test_window.py:535`)
- Pre-fix worktree `8f1f20e` + current test file: **3 failed** for the right reasons (light/dark switch 2.75, theme save factory count 2≠1, retry `listening False`)
- `dist\VoiceCommands\VoiceCommands.exe --self-test --settings <temp> --report <temp>` → **RESULT: ok** (frozen 2.1.0)

**Test quality:** the scroll measure is real event→`yview`, not a mock; the switch test reads real widget colours; no fake accepts any request. Gaps below.

### Q2 — findings

**MAJOR — leaked dispatcher thread; order-dependent failure of an existing test.** `tests/test_window_responsiveness.py:185` builds its own `AppController` (whose `__init__` starts `vcv-dispatch`, `controller.py:161-163`) and the `finally` at `:223-225` only closes the window and resets the theme — never `controller.exit()`. Any run where this file precedes `test_window.py` fails the unchanged `test_the_exit_request_ends_every_thread_and_destroys_the_root` (reproduced above). Fix: `controller.exit()` in that `finally`.

**minors**
- The module docstring (`:9-16`) now claims only `test_V3_01_SCROLL_REG…` "must fail there"; 3+ tests fail pre-fix (switch, theme, retry — measured), and "REGRESSION" was dropped from the two folded tests (`:426`, `:573`). Substance is fine; the documentation is wrong.
- `test_the_switch_tokens_are_the_real_widget_colours` (`:459`) reads `ui_theme.SWITCH_OFF`, which does not exist pre-fix → `AttributeError`, contradicting "never as a load error". Harmless for the runner's `-k V3_01_SCROLL_REG` fail-before, misleading for a full-file one.
- `test_show_is_transparent_until_the_first_paint` (`:263`) and `test_show_of_a_visible_window_only_lifts_it` (`:319`) leave the shared session root at `-alpha 0` (the wrapper forwards 0.0 and never restores); the `test_window.py` park fix does not cover these.
- `show()` has no `try/finally` around `root.update()`; a raise there leaves the window mapped and transparent, and every later `show()` takes the visible branch → permanently invisible until restart.
- `test_a_theme_change_saves…` (`:571`) waits only for `apply_running is False`; a refused restart (`RESTART_MESSAGE`) still writes the file and keeps `starts == 1` + `listening is True`, so the test would pass on a failed apply. Assert the apply result/`apply_message` too.

Scope is clean: 7 files only, no `CLAUDE.md`/`.forge`/listener/design/installer/model edits, no new deps. The no-withdraw titlebar repaint still needs the v3.CP eye check (gate note 5) — unproven, not hidden.

## LESSONS PROPOSED
- A test that constructs its own `AppController` must `exit()` it in a `finally`: the dispatcher thread is not a fixture (and not `windows()`'s job), so a later `dispatcher_threads() == []` test fails under another file order (measured).
- [runner] A builder report with several folded `REGRESSION` tests is checked by fail-before only for the single `REGRESSION-CMD`; require the fail-before to run the whole new test file, or the folded regressions' pre-fix failure is never machine-checked (here 3 of 4 were unverified by the runner).

VERDICT: REJECT: major — `test_every_tab_wheel_step_is_os_like` never exits its controller, leaking a live `vcv-dispatch` thread that fails the existing exit test when the files run in the other order (reproduced).

Reason: audit REJECT: major — `test_every_tab_wheel_step_is_os_like` never exits its controller, leaving a live `vcv-dispatch` thread that fails the existing `test_the_exit_request_ends_every_thread_and_destroys_the_root` when the two files run in the other order (add `controller.exit()` to the finally).