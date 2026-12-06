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

ITEM: v3-05-new-logo-r (re-run of v3-05-new-logo) — v3-05 New logo "E · Solid key" everywhere, the listening animation in the window header, no footer, and "Developed by" + the LRGEX logo in About
PRE-FIX: escalated/v3-05-new-logo
TIER: 2
KIND: code
risk: high
USER-SPEC: user 2026-12-06 I35: design/Listening mode animation-html.zip (`Listening.dc.html`, mark "E · Solid key") — "ok E and the animation in the window mode only". The tray icon stays STILL (grey paused / green listening); the animation runs only in the window, only while it is visible. FOLD (user I36, screenshot): remove the window footer ("Offline · nothing leaves this PC" / "Close hides to tray") — "not needed".
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The current logo is drawn by `icons.py` (`logo(size, colour)`, `write_ico`, `window_icon_path`; tray, window and exe
icon). The window header shows a status orb with a "breathe" animation (`window.py` ~180 BREATHE_*, ~595 header orb,
~377 `_breathe_*`). The user approved a new mark and a listening animation.

THE DESIGN (binding values; from `design/Listening mode animation-html.zip` → `Listening.dc.html`, mark E):
- Mark (viewBox 0 0 120 120): a rounded square `rect x=6 y=6 w=108 h=108 rx=28`, fill = mark colour, with three strokes
  CUT OUT of it (mask; stroke width 14, round caps).
- OFF (mic off / paused): the strokes form a "V": m1 `M32 30 L60 88`, m2 `M60 88 L60 88` (a dot), m3 `M88 30 L60 88`;
  colour `#8A9099`.
- ON (listening): the strokes are three vertical bars: m1 `M36 44 L36 76`, m2 `M60 30 L60 90`, m3 `M84 44 L84 76`;
  colour `#3DDC84`.
- OFF → ON: the strokes morph from the V to the bars in 0.45 s, `cubic-bezier(.4,0,.2,1)` (and back on ON → OFF).
- ON, then: each bar bounces `scaleY .35 ↔ 1` around its own centre, 0.9 s ease-in-out, alternate, infinite; phase
  offsets m1 +0.45 s delay, m2 +0.15 s, m3 −0.15 s.
- ON halo: a rounded-square outline (radius 40 at 160 px, 4 px, mark colour) that scales .85 → 1.25 while fading .5 → 0,
  1.8 s ease-out, infinite.
- Reduced motion (Windows "Show animations" off — `SystemParametersInfo(SPI_GETCLIENTAREAANIMATION)`): no bounce, no
  halo, no morph tween (jump to the end shape).
- Tray (24 px) and every icon size: the STILL mark — OFF = grey V, ON = green bars (no halo). Error state keeps today's
  red meaning (state the colour used).

WANTED:
1. `icons.py`: draw mark E with Pillow (stdlib/Pillow only, no SVG library; numpy excluded from the build, L49) at any
   size, both states; exe/window .ico and the tray images from it. Supersample (e.g. 4x) for clean round caps.
2. Window header: replace the orb with the mark (same header size/place). Animate with Tk `after` frames on the MAIN
   thread only (L22): <= 30 fps, ONLY while the window is visible and listening (hidden/minimised/paused = no timer
   at all, measured by counting `after` jobs). Prefer pre-rendered frames (e.g. Pillow images cached per theme) over
   per-frame drawing; measure and report the main-thread cost per frame (L55/L59 style, deterministic where possible).
   Remove the old breathe animation.
3. FOLD (I36): remove the footer row (both texts and its frame) and give its height back to the tab content; nothing else
   moves. Update or remove the tests that pin the footer texts (name them and why).
4. Keep: every state colour meaning (listening / paused / error) and the tray tooltip; the meter, theme, open (no
   flash), and every v3-0x behaviour.

FOLD (user I37, "also fold it into 05"): About card — "Developed by" + the LRGEX logo, one image per theme.
- Files (committed by the Architect before this run; do NOT edit them): `assets/lrgex-logo-dark-theme.png` (grey
  letters) and `assets/lrgex-logo-light-theme.png` (navy letters); both 1039x215 RGBA, orange accents, transparent.
- About card (`window.py` ~1026 `_about_row`): a row "Developed by" + the logo as `ctk.CTkImage(light_image=…,
  dark_image=…)` (cite ctk_image.py), Pillow LANCZOS to ~16 px high (≈ 77 px wide; aspect kept) — user: "reduce size to fit the aesthetic of the app":
  no taller than the About row's value text line, aligned with it, right side like the other values; state the size.
  User: "small but readable" — the logo image is used AS IS (never edit, recolour, crop or re-space it); only scale it
  down proportionally so it is about as tall as the "Developed by" text beside it, still readable. The user judges by eye.
- Ship with the exe: resolve `assets/` like `listener.app_dir()` (exe folder when frozen, source folder otherwise; never
  the cwd); `build_exe.py` copies `assets/` beside the exe (keep its structure; cite PyInstaller docs); the exe
  `--self-test` gains `OK assets` (both files load).
- The row is exactly: the text "Developed by" + the LRGEX logo image. No "LRGEX" text anywhere (user: "no LRGEX text
  needed"). The images ALWAYS ship (user: "it shouldn't be missing, it should be shipped with the exe"): `build_exe.py`
  FAILS the build when `assets/` or either PNG is missing, and the exe `--self-test` reports FAIL (exit 1) when they are
  not beside the exe. (Only as a last guard, the window must not crash if a file vanished after install.)
- Tests: About shows "Developed by" + a CTkImage from the two files (pixel probe of a letter: navy-ish light, grey dark);
  no widget shows the text "LRGEX"; a build without `assets/` fails; a self-test without them reports FAIL; `build_exe.py` copies `assets/` (unit-test the copy step, no full
  build); self-test `OK assets`.

SCOPE: `build_exe.py` (ship `assets/`), `self_test.py` (assets check), `icons.py`, `window.py` (header mark + animation + footer removal), `tray.py` (icon images only), `ui_theme.py` (mark colours),
tests. Commit NO new image files (L47: the icons are drawn in code); the two LRGEX PNGs are the only image files and the Architect commits them.

TESTS (real Pillow + real CustomTkinter on the main thread; a window may be mapped only transparent + off-screen):
- icons: the OFF and ON images at 24 and 256 px — pixel probes: inside the V/bars = transparent cut-out, the square body =
  the state colour; the .ico holds every ICO_SIZES size.
- animation: frames are scheduled only while visible + listening; zero timers when hidden, minimised or paused; a
  pause stops the bounce and shows the V within one morph; reduced motion = no timers after the end shape.
- REGRESSION: the tray image for ON is the green bars mark (fails before: the old logo).
- footer: no widget shows either footer text; the tab area grows by the footer's former height.
- per-frame main-thread cost measured and reported; existing tests green (name any changed and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok with the `OK assets` line (paste it). The user judges the look.

OUT OF SCOPE: recognition, listener, controller logic, installer script (it uses the generated .ico), other window parts,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. DOCS FOR ARCHITECT in the result.
Roles never install software.

RULES: tests import the REAL libraries; cite docs/installed source for every NEW external API (Pillow ImageDraw, Tk
`after`, `SystemParametersInfo`); never open the real mic, send real keys, play real sound, show a VISIBLE window, or
touch the user's real app, settings, Run value or install (L42, L46, F117); never start app.py or the exe in normal
mode; prefer deterministic checks (L59); run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-05-new-logo, escalated — 3 audit REJECTs (last: major — the diff removes the only assertion pinning the bounce loop (`_anim_mode == "loop"`), and a loop-disabling mutation passes the entire relevant suite; also unpself_test asset-size guard removed and `_start_animation` still doesn't cancel-before-arm.)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-05-new-logo/05-auditor.result.md, .forge/items/v3-05-new-logo/06-auditor.result.md, .forge/items/v3-05-new-logo/09-auditor.result.md, .forge/items/v3-05-new-logo/10-auditor.result.md, .forge/items/v3-05-new-logo/13-auditor.result.md, .forge/items/v3-05-new-logo/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-05-new-logo/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-07):
Reuse the record code on `escalated/v3-05-new-logo` (c9b8df9, 28a01cc, 252c5ba): mark E everywhere, the header animation
(forward morph, bounce loop, halo, reverse morph on pause), footer removed, About "Developed by" + LRGEX logo, assets
shipped. Logo / footer / About passed every audit; the open findings are all in the header animation and the self-test.
Carry Gate 1's notes (02-gate1.decision.md: mark ~34 px, …). Fix each, with a test, and list finding → fix → test → pre-fix mode:
1. MAJOR (14-auditor): the bounce LOOP has no pinning assertion any more (`_anim_mode == "loop"` was removed); a mutation
   that disables the loop passes the whole relevant suite. Pin the loop deterministically: after the forward morph, a
   loop frame job is scheduled and successive frames change the bar heights per the design (scaleY .35 ↔ 1, phases).
   Show the loop-disabling mutation now FAILS a test.
2. `self_test.py`: the asset-size guard was removed — restore it (both PNGs load, expected size 1039x215) and keep
   `OK assets`; a missing/garbled file → FAIL.
3. `_start_animation` must cancel any pending animation job BEFORE arming a new one (exactly one job at any time; pause,
   resume, hide, show, theme change in any order). Pin "<= 1 pending job" across those sequences, and zero when hidden.
4. Keep the earlier fixes: reverse morph with the design's cubic-bezier on pause; no timer survives `hide()`; the
   regression test fails pre-fix for the defect itself (not a missing attribute); NEW-TESTS-CMD covers every copied
   test file.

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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)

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

All measurements are done and the repo is untouched. Here is the packet.

```
ITEM / TIER
v3-05-new-logo-r (re-run of v3-05-new-logo) / Tier 2 — code

SYMPTOM
Not a user-visible symptom; spec item. The three open audit findings reproduce by measurement on the
record code `escalated/v3-05-new-logo` (252c5ba), on a `git archive` copy in OS temp (repo untouched):
 1. `py -3 -m pytest -q -rf tests/test_logo_mark.py` → 18 passed. With the loop switch in
    `anim_tick` removed, it is still 18 passed — the bounce loop is unguarded.
 2. `window._start_animation(); window._start_animation()` → two live Tk jobs: `['after#4', 'after#3']`.
 3. `self_test._check_assets()` with two 10x10 PNGs → returns `"2 logo(s) in <tmp>/assets"` (no size guard);
    the real files are 1039x215. A garbled file does raise `UnidentifiedImageError` today.

ROOT CAUSE
1. MAJOR — no pin on the bounce loop. `tests/test_logo_mark.py:268-296`
   (`test_V3_05_REVERSE_REG_...`) settles 12 ticks through the forward morph and never asserts the
   `"loop"` transition; `git show 252c5ba -- tests/test_logo_mark.py` shows the deleted line
   `-    assert window._anim_mode == "loop"`. MEASURED: disabling the transition
   (`window.py:2685-2690`: drop `self._anim_frames = self._loop_images(); self._anim_mode = "loop"`)
   leaves 18/18 green. No other test greps loop mode (`grep _anim_mode tests/text_logo_mark.py` → only
   reverse assertions).
2. MINOR/MAJOR — `_start_animation` (`window.py:2643-2649`) assigns `self._anim_job = self.root.after(...)`
   with no cancel, unlike the now-fixed `_start_reverse_morph` (`window.py:2651-2669`). Safe only because
   its one caller (`_sync_animation`, `window.py:2524-2525`) tests `_anim_job is None`; a direct second
   arm leaves 2 jobs (MEASURED above).
3. MINOR — `self_test._check_assets` (`self_test.py:129-142`) only `handle.load()`s; the size guard was
   deleted in 252c5ba (same commit message: "self-test only loads the two PNGs (no exact source size)").
   MEASURED: 10x10 PNGs pass.
Confirmed intact (finding 4): reverse morph + `cubic_bezier` exist; MEASURED at c9b8df9 the reverse REG
fails at `tests/test_logo_mark.py:289` with `assert None is not None` = the pause-snap defect, not a
missing attribute. With the loop assertion restored, it passes at 28a01cc.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `window.py:2643` `_start_animation`: take `job, self._anim_job = self._anim_job, None` and
  `after_cancel(job)` before arming (same block as `_start_reverse_morph`).
- `self_test.py:126`: add `ASSET_SIZE = (1039, 215)`; in `_check_assets` raise
  `RuntimeError(f"{name} is {w}x{h}, expected 1039x215")` after `load()`; keep the `OK assets` detail.
- `tests/test_logo_mark.py:232` `test_V3_05_ONE_JOB_REG_...`: extend with a direct second
  `window._start_animation()` then `assert len(animation_job_ids(window)) == 1` (PRE-FIX: 2).
- `tests/test_logo_mark.py:268` `test_V3_05_REVERSE_REG_...`: restore
  `assert getattr(window, "_anim_mode", None) == "loop"` after the 12-tick settle (L18-safe form).
- Add `test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars`: after `ANIM_MORPH_FRAMES` ticks assert
  mode `"loop"`, `window._anim_frames is window._loop_images()`, and per bar measure the cut-out height in
  the frame's PIL image (`_light_image`, transparent run at x = 36/60/84 units): `min <= 0.75*full` and
  `max/min >= 1.7` (design scaleY .35↔1; MEASURED ranges: m1 8-16, m2 12-26, m3 6-12 px). This fails the
  loop-disabling mutation (MEASURED: mutation + this test → `test_candidate_bounce_loop` failed).
- Add `test_self_test_rejects_a_wrong_size_logo` (10x10 PNGs, `monkeypatch listener.app_dir`) →
  `pytest.raises(RuntimeError)`. MEASURED: fails before the guard, passes after.
- REGRESSION: `test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer` (extended) —
  file `tests/test_logo_mark.py`; run `py -3 -m pytest -q -rf tests/test_logo_mark.py`. Its pre-fix mode is
  the measured 2-job double arm, and the pause-then-hide path fails at 28a01cc (`2 == 1`); the bounce test's
  fail-before proof is the loop-disabling mutation (no earlier commit lacks the loop — c9b8df9 has it).
- NEW-TESTS-CMD must cover every copied test file: tests/test_logo_mark.py, test_self_test.py,
  test_tray.py, test_ui_shell.py, test_window.py. Keep those five green, then the full suite once.
- Per-frame cost (not re-measured this run): cached swap 0.103 ms/frame, one-off 53 ms / 54 frames
  (13-auditor); `ANIM_MS >= 34` and `< ANIM_MS/1000` per frame are still pinned at
  `tests/test_logo_mark.py:403-405`.

ALTERNATIVES CONSIDERED
- Pin the loop by pixel-equality of each frame against `icons.draw_mark(...)` recomputed with the design's
  stroke scales: rejected — re-implements the production math in the test (tautology) and is brittle to AA.
- Pin the loop by `_anim_frames is _loop_images()` only: rejected — a mutation that keeps the frames but
  stops advancing (static bar) would pass; the measured height ratio catches it.
- Leave `_start_animation` caller-guarded only: rejected — Gate 1 requires each arm to cancel the earlier
  job id, and a future direct call re-introduces the 2-job class (measured now).

RISK / BLAST RADIUS
Fixes touch only the header animation scheduler and the self-test asset check; the `_start_animation`
cancel is a no-op on the production path (caller already guards `_anim_job is None`). The size guard now
FAILS a wrong-but-loadable shipped PNG by design. Must NOT change: mark geometry/colours, halo, reverse
morph + bezier, timer predicate (`visible + listening + not minimised`, one job), footer removal, About
logo, tray stills/tooltip, `icons.py`, `build_exe.py` copy behaviour.

QUESTION FOR ARCHITECT
Should `build_exe.copy_assets` also reject a wrong-size PNG (build-time), or is presence at build +
size check in `--self-test` enough?

## LESSONS PROPOSED
- A "removed assertion" audit finding is not fixed by adding a sibling test: the pin must live where the
  old one was, or a loop-disabling mutation stays invisible (measured 18/18 green).
- Grep every scheduling site when fixing an overwrite-without-cancel bug (`_start_reverse_morph` was fixed
  but `_start_animation` kept the same shape two functions above).
```

## Gate 1 decision (Architect)

APPROVE — fix each finding where the old pin was; size check in `--self-test` only.
Notes:
1. Answer to the investigator's question: do not add a size check to `build_exe.copy_assets`. The build fails when a file is missing, and the `--self-test` after the build checks the size. Keep `build_exe.py` unchanged.
2. Bounce test: read every frame of one full loop cycle, not only the frames that come first. Keep the measured limits (`min <= 0.75*full`, `max/min >= 1.7`). Report the measured min and max per bar.
3. Item note 3 asks for "<= 1 pending job" across pause, resume, hide, show and theme change. Add one sequence test that covers all five actions, with a theme change in the middle, and assert zero jobs after `hide()`. If an existing test already covers this, name it and its line.
4. Self-test: the garbled-PNG FAIL is measured but not pinned by a test. Add a test for a garbled file (the result must be FAIL or a raised error), next to the wrong-size test.
5. In the result, list finding → fix → test → pre-fix mode, as item note 3 asks. Paste the mutation run that disables the bounce loop and makes the new test fail.
6. Lessons proposed: accept both. The Architect adds them to the lessons file.

Recommendation: let the builder start from 252c5ba on `escalated/v3-05-new-logo` with these notes.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item completely?

**The four re-run findings: PASS.**
1. Bounce-loop pin — restored `assert _anim_mode == "loop"` / `_anim_frames is _loop_images()` (`tests/test_logo_mark.py:324`, `:307`) plus the full 36-frame cycle test. I mutated `window.py:2692-2696` (removed the loop transition): `test_V3_05_BOUNCE_REG…` **FAILED** `assert 'forward' == 'loop'`, and `test_V3_05_REVERSE_REG…` also failed. PASS.
2. Asset-size guard — `self_test.ASSET_SIZE = (1039,215)` at `self_test.py:127`, checked at `:140-147`. I removed the check in a temp worktree: `test_self_test_rejects_a_wrong_size_logo` **FAILED** `DID NOT RAISE RuntimeError`; good. PASS.
3. `_start_animation` cancel-before-arm — `window.py:2643-2653`. Runner fail-before: 2 live `anim_tick` jobs before → 1 after. PASS. Same cancel shape is in `_start_reverse_morph` (`:2661-2677`) and `anim_tick` (`:2679-2685`).
4. Earlier fixes — reverse morph with `cubic-bezier(.4,0,.2,1)` (`window.py:240-266`, `:2705`), no job after `hide()` (`:2505`, test `:365`), reduced motion jumps to the end shape (`:2505`). PASS.

**But the item is not completely fixed (MAJOR, new):** the OFF "V" arms have no pixel probe. `test_V3_05_TRAY_REG` (`:132`), `test_the_mark_reads_the_same_at_24_and_256_px` (`:164`) and `test_the_logo_draws_the_mark_e…` (`test_ui_shell.py:449`) probe the **dot** (60,88) and body only. I mutated `icons.py:57-59` to `OFF_STROKES = (((60,88),(60,88)),)` (dot only, no arms): all three mark/tray/UI tests **passed** (3 passed). The item's TESTS require "pixel probes: inside the V/bars = transparent cut-out"; the two V arms are unpinned. On the real mark, (46,59)/(74,59) at 64 px and 256 px read alpha 0 while the body centre is opaque, so a one-line probe catches this.

**Commands run:**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **22 passed** (18.25 s).
- `py -3 -m pytest -q -rf tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (49.34 s).
- Loop/size/V mutations above (temp worktrees, removed + pruned).
- Measurement (item WANTED #2): cached swap **0.227 ms/frame**, max 0.458 ms, 36 frames; one-off **61.2 ms** for 54 pre-rendered frames. Not in the builder report, but measured here.

**Test-quality note:** `test_self_test_rejects_a_wrong_size_logo`'s true before-mode is `DID NOT RAISE` (valid), but the saved NEW-TESTS before-run shows it *passing* because the runner copied the product `self_test.py` into the before-tree (filename contains "test"); `test_self_test_rejects_a_garbled_logo`'s before-mode is `AttributeError` on the new `ASSET_SIZE` constant, not the garbled-load behaviour (it pins existing behaviour, acceptable per Gate 1 note 4, but its before-mode does not fit its purpose).

## Q2 — Findings by severity

**Major**
- OFF V arms unpinned (above): a core-logo regression passes the suite.

**Minor**
- Per-frame cost and the loop-disabling mutation output were not pasted in `03-builder.result.md` (Gate 1 note 5 / WANTED #2); evidence exists only in test stdout.
- Full suite reported at **324.77 s**, over `testHygiene.maxSuiteSec = 320`; the new 652-line file adds ~18 s. A hygiene decision is due.
- `test_V3_05_BOUNCE_REG` pins amplitude/loop presence but not the design phase offsets `BAR_OFFSETS = (9,3,-3)`; a wrong phase set passes.
- Re-showing the window while already listening restarts the full V→bars morph (grey V flash ≈0.45 s) because `hide()` cancels the frames (`window.py:2505`) and `show()` starts forward again; not tested.
- `self_test._check_tray` calls `icon_image(COLOURS[listening])` without `on=True`, so it draws the OFF V; harmless (size only).
- Halo rendering has no assertion at all (user-eyeballed only).

## LESSONS PROPOSED
- [runner] Fail-before treats any path containing "test" as a test file: it copied the product `self_test.py`, so the size-guard before-run used fixed code and the new wrong-size test passed pre-fix (04-failbefore: "copied test files: self_test.py"). Copy only `tests/` or `test_*` files.
- A mark's pixel probe must cover **every** stroke of the design: probing one of three strokes (the OFF dot) left the two V arms mutable with the suite green.
- Gate requests to "paste the mutation run" and "report the per-frame cost" are deliverables; prose summaries are not evidence.

VERDICT: REJECT: major — the OFF mark's two V arms have no pixel probe; a dot-only `OFF_STROKES` mutation passes every mark/tray/UI test, though the item requires inside-the-V cut-out probes.

Reason: audit REJECT: major — the OFF mark's two V arms have no pixel probe; a dot-only `OFF_STROKES` mutation passes every mark/tray/UI test, though the item requires inside-the-V cut-out probes.