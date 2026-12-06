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

ITEM: v3-05 New logo "E · Solid key" everywhere, the listening animation in the window header, no footer, and "Developed by" + the LRGEX logo in About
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

All the evidence is gathered. Here is the packet.

```
ITEM / TIER
v3-05 New logo "E · Solid key" everywhere + header listening animation + footer removal + About "Developed by"/LRGEX logo — TIER 2, KIND code, risk high.

SYMPTOM            (needed work, not a defect) Measured pre-state, `py -3 -m pytest -q tests/test_ui_shell.py tests/test_tray.py -rf` → 21 passed in 14.12 s.
  - icons.py:40 `logo()` draws the v2 badge + dark PILL (:21) — no mark E.
  - window.py:602-613 header = `status_orb` frame 42 px + `orb_core` 14 px; :2339-2389 the breathe.
  - window.py:665-673 the footer row + :668/:672 its two texts; :333-334 of tests pins its 1 px rule.
  - window.py:1030-1035 About has Version/model/path rows only — no image row.
  - Nothing ships `assets/` (build_exe.py:110-115 copies only the model); self_test.py:96-101 has no assets check.
  - No reduced-motion (SPI) read anywhere; `_visible` is written ONLY in show()/hide() (window.py:532, 540).

ROOT CAUSE         (the gaps, each MEASURED)
  1. The mark is not drawable by the current code and no mask/cut-out exists (icons.py:53-61 fills a pill).
     MEASURED with a 4x-supersampled L-mask + putalpha (temp /tmp/vcv_probe_mark2.py, Pillow 12.3.0):
     ON 256: corner (0,0)=(0,0,0,0); body (16,60)=(61,220,132,255); centre (60,60) alpha 0 (bar cut);
     stroke centre-lines alpha min/max 0/0; modal opaque = exactly the state colour. Same at 64. .ico from a
     256 source holds all six sizes. At 24 px strokes still read alpha 0..3 but edges blend (LANCZOS), so
     24 px tests must probe stroke centres / modal colour, not edges. Pillow `ImageDraw.line` has NO cap
     style and a zero-length line draws ONE pixel (measured bbox (32,32,33,33)) — round caps and the m2 dot
     must be `ellipse`s (icons.py:1-22's docstring lists the APIs to extend).
  2. Timer lifecycle cannot satisfy "no timer when minimised": the predicate is `_visible and _listening`
     (window.py:2347, 2366) and nothing observes a minimise — grep shows no `<Map>`/`<Unmap>` binding and no
     `wm_state()` in the tick. MEASURED (plain Tk, alpha 0 at +8000+8000): `iconify()` on a mapped root →
     `<Unmap>` + wm_state "iconic"; `deiconify()` → `<Map>`; `iconify()` on a NEVER-mapped root → "iconic",
     ismapped 0, with an `<Unmap>` event. A CTk root at rest already holds 2 `after` jobs (measured), so the
     test must count the animation's OWN id (L59).
  3. Per-frame cost is affordable pre-rendered (MEASURED, withdrawn CTk root, 30 cached CTkImages, 42 px):
     `CTkLabel.configure(image=)` 0.239 ms/frame; drawing one 42 px mark 0.71 ms → 36 pre-rendered frames
     = 27 ms one-off; a 256 px .ico export 18 ms; 24/64 px = 0.28/1.40 ms. CTkImage caches one
     ImageTk.PhotoImage per (scaled size, mode) (ctk image/ctk_image.py:88-104), so a swap is a cache hit.
  4. Footer removal is deterministic to pin: MEASURED on a withdrawn root — `grid_size()` is (1,5) today, the
     body's bottom is 54 px short of the root's bottom; with rows 0-2 only it is exactly equal (200 == 200)
     and `grid_size()` = (1,3). NOTE (measured): `geometry("480x700")` is IGNORED while withdrawn (root
     reports 200x200), so pin the relative "body reaches the root's bottom", never an absolute height.
  5. Assets: `listener.app_dir()` (listener.py:101-112) is the exe folder when frozen; `installer/VoiceCommands.iss:126`
     copies `{SourceDir}\*` recursively, so an `assets/` folder beside the exe reaches the user automatically.
     MEASURED both PNGs: 1039x215 RGBA, transparent, dark-theme letters (179,179,179) grey, light-theme
     letters (4,0,31) navy, orange (205,127,50); 16 px high → 77.3 px wide (aspect 4.833).
  No existing test pins either footer TEXT (grep FOOTER_*/"Close hides"/"nothing leaves" over tests/ = 0 hits).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
 - icons.py: `mark(size, colour, on)` = L-mask (rounded_rectangle 6/6/108/108 rx28 + 3 strokes, width 14,
   round caps as endpoint ellipses) → putalpha → LANCZOS downscale from 4x; `write_ico(..., on=True)`,
   `window_icon_path()` unchanged. ui_theme.py: MARK_ON "#3ddc84", MARK_OFF "#8a9099", MARK_ERROR "#ef5d5d"
   (theme-independent → ONE frame cache, not per theme).
 - window.py: replace status_orb/orb_core with one CTkLabel 42 px (mark drawn ~34 px inside it so the halo
   fits; header height unchanged) and `reduced_motion()` via ctypes `SystemParametersInfoW(0x1042)`
   (docs: learn.microsoft.com/windows/win32/api/winuser/nf-winuser-systemparametersinfow; window.py:90 already
   imports ctypes). `_sync_animation()` predicate = `_visible and _listening and not _closed and
   wm_state() not in ("withdrawn","iconic")`, armed/cancelled from show/hide/render_status AND from `<Map>`/
   `<Unmap>` bindings on the root; 20 fps (50 ms) so offsets 0.45/0.15/-0.15 s are exactly 9/3/-3 of 36
   frames; morph 9 frames; reduced motion = end shape, 0 timers. Remove BREATHE_* (window.py:180-182, 2338-2389).
 - window.py: delete `_build_footer` (:587, :659-673) + FOOTER_OFFLINE/FOOTER_TRAY (:183-184); row 2 keeps
   weight 1 → the body grows. About: `_about_image_row` with
   `ctk.CTkImage(light_image=…light-theme.png…, dark_image=…dark-theme.png…, size=(77,16))`, Pillow LANCZOS,
   path `os.path.join(listener.app_dir(), "assets", …)`; a vanished file → row skipped, no raise.
 - tray.py: `COLOURS` → MARK_* values, `IMAGES` from `mark(64, colour, on=state==listening)`
   (listening green bars / paused grey V / error red V), tooltip untouched; self_test.py `_check_tray` updated.
 - build_exe.py: `copy_assets(dist_dir)` (SystemExit when `assets/` or either PNG is missing) after the
   PyInstaller run; self_test.py `_check_assets()` → `OK assets`.
 - REGRESSION: `test_logo_mark.py` in tests/ — `tray.IMAGES["listening"].getpixel((32,32))[3] == 0` and
   `IMAGES["paused"]` centre opaque + `icons.write_ico` six sizes (pre-fix the centre is the dark pill, alpha
   255 → assertion failure on a PRE-EXISTING API). Run: `py -3 -m pytest -q tests/test_logo_mark.py`.
   Animation/footer/assets tests live in the same file (iconify() for minimise, grid_size()==(1,3) +
   body-bottom==root-bottom for the footer, copy_assets on tmp dirs, CHECK_NAMES 8→9).
 - Update (and why): test_ui_shell.py:116 (orb_colour/orb_core → mark image), :296 (footer 1 px rule gone),
   :454 (old badge/pill probe), :488 (breathe → animation), SHELL_API :38-41; test_window.py:334 (orb_colour);
   test_self_test.py:44 CHECK_NAMES; test_tray.py:28 docstring/probe point. Stay green: test_settings_tab,
   test_packaging, test_activity, test_window_responsiveness, test_commands_*, then the full `py -3 -m pytest -q`.

ALTERNATIVES CONSIDERED
 - Draw each animation frame live with ImageDraw per tick: rejected — 0.71 ms + garbage per frame vs 0.24 ms
   for a cached CTkImage swap, and it allocates Pillow objects on the Tk thread (v3-01 latency work).
 - Bind only `wm_state()` polling in the 100 ms drain instead of `<Map>`/`<Unmap>`: rejected — the timer would
   still be armed up to 100 ms after a minimise and the item demands zero timers; the bindings are measured to
   fire on iconify (above).

RISK / BLAST RADIUS
 Every read of `orb_colour`/`orb_core` (window.py:435-437, 2304-2309; tests above) moves to the mark; the
 header row height must stay 42 px and the About card's column layout unchanged. Must NOT change: state colour
 MEANINGS (listening ok / paused / error red #ef5d5d as a V), the tooltip, meter polling, theme switching
 (247→134 ms path), the no-flash show(), and every v3-0x behaviour. The 42 px cell is the one real design
 squeeze: the halo at 1.25x cannot fit the cell.

QUESTION FOR ARCHITECT
 The halo (1.25x of the mark) does not fit the 42 px header cell: OK to draw the mark at ~34 px inside the same
 42 px cell (header height unchanged, halo fades out at the cell edge), or should the header grow ~5 px?

## LESSONS PROPOSED
- Pillow's `ImageDraw.line` has no cap style and a zero-length line paints ONE pixel (measured bbox (32,32,33,33)): round caps and the mark-E dot need an `ellipse` per endpoint. A 4x L-mode mask + `putalpha` gives exact cut-outs (alpha 0 on stroke centres at 24/64/256 px).
- A withdrawn Tk root ignores `geometry()` (reports 200x200) yet lays out children exactly; `iconify()` on a never-mapped root reaches wm_state "iconic" and fires `<Unmap>` with ismapped 0 — deterministic minimise tests with no visible window.
- A CTk root at rest already has 2 `after` jobs; count the animation's own job id, and CTkImage caches one PhotoImage per (scaled size, mode) so a pre-rendered frame swap costs 0.24 ms.
```

## Gate 1 decision (Architect)

APPROVE — draw the mark at about 34 px inside the same 42 px header cell. The header height stays the same.

Notes for the builder (binding):
- Answer to the Investigator's question: draw the mark at about 34 px in the 42 px cell. The header height does not change. The halo scales from 0.85 to 1.25 of the mark size. The cell edge can clip the halo only where its alpha is near 0. State the final mark size and halo size in the result.
- `<Map>`/`<Unmap>` on the root also fire for child widgets, because the root is in every child's bindtags. Tab swaps and `grid_remove` cause these events. Only act when `event.widget is root`, or make `_sync_animation()` idempotent. Add a test: a tab switch while listening does not add a second animation job.
- Keep one animation job at most. Each arm cancels the earlier job id before it schedules a new one. Pin this with the job-id count (L59).
- DPI scaling: CTkImage resizes the PIL source to the scaled size. Make the pre-rendered frames at `42 × widget scaling`, so that a scaling above 1.0 does not blur them. Draw the frames once, lazily, at the first animation start, not in the window build. Report the one-off cost and the cost per frame.
- The morph goes in both directions. A pause during the bounce ends on the still V in no more than 9 frames. The error state shows a still red V (`#ef5d5d`) and has no timer.
- Read reduced motion once per arm, not once per tick. Test it with an injected value; the real SPI value is not used in the test.
- The exe/window .ico uses the ON mark (green bars). The tray uses ON = green bars, paused = grey V, error = red V, all still. The tooltip does not change.
- The self-test FAIL test injects a temporary app dir without `assets/`. It never moves or deletes the real `assets/` folder.
- Scope is unchanged from item.md.

Recommendation: Run the builder on this plan with the notes above.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item?

**Behaviour: PASS.** The pause now reverses instead of snapping:
- `_sync_animation` starts the reverse only while visible/not-minimised/not-error (`window.py:2524-2535`).
- `_start_reverse_morph` + `_reverse_tick` play 9 pre-rendered ON→V frames and then the still V (`window.py:2651-2695`).
- `cubic_bezier`/`morph_ease` implement `cubic-bezier(.4,0,.2,1)` and both morph directions use it (`window.py:239-266`, `_morph_frames` 2607-2627).
- Hidden/minimised/error cancel with no job (`_sync_animation`, `_reverse_tick`); reduced motion shows the end shape with no timer (`window.py:2519-2531`).
- Gate-1 `<Map>/<Unmap>` filter is present (`event.widget is not self.root`, `window.py:2479-2494`) and `_sync_animation` is idempotent.

**Regression evidence: FAIL.** The saved fail-before (`08-failbefore.result.md`) ran at `70fb832` — before the whole feature — and the test *errored in fixture setup* (`window` has no `reduced_motion`). I re-ran at the true pre-fix commit `c9b8df9`: the marked regression test fails at `tests/test_logo_mark.py:228` on `_anim_mode` (an attribute introduced by this very fix), **before** reaching the meaningful assertion at line 235 (`_anim_job is not None`). So it does not yet demonstrate catching the snap. (A sibling modified test, `tests/test_logo_mark.py:185-186`, does assert `_anim_job is not None` first and *would* fail pre-fix for the right reason — so the fix is one reorder away. The builder's docstring claim “fails on the PRE-EXISTING animation API” is false.)

**Commands / results**
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → **16 passed**, 10.6 s.
- `py -3 -m pytest -q tests/test_tray.py tests/test_ui_shell.py tests/test_self_test.py -rf` → **22 passed, 1 skipped**.
- `py -3 -m pytest -q tests/test_window.py -rf` → **20 passed**.
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report <tmp>` → **RESULT: ok**, incl. `OK assets -- 2 logo(s) in …\dist\VoiceCommands\assets` (exit 0).
- Per-frame cost: **51.9 ms one-off** for 54 PIL frames; **0.105 ms/frame** cached swap (max 0.164 ms, 36 frames).

**Test-quality note**
- `## NEW-TESTS-CMD` ran only `tests/test_logo_mark.py`, but the fail-before copied `tests/test_self_test.py`, `tests/test_tray.py`, `tests/test_ui_shell.py`, `tests/test_window.py` (all changed and holding tests). Per the assignment that is a missed coverage finding.
- The tab-switch assertion (`tests/test_logo_mark.py:165-171`) calls `_sync_animation()` manually, so it passes via idempotency even if the `<Map>` child filter were removed; it does not actually pin the event path.
- `test_the_morph_uses_the_design_cubic_bezier` only tests the pure function, not that frames consume it.

## Q2 — Does it introduce anything?

**Major**
1. Dedicated regression test's pre-fix failure mode is the new `_anim_mode` API, not the pause-snap defect; saved fail-before is against the pre-feature base and errors in the fixture. This is the L18 vacuous-fail-before pattern and the builder docstring repeats the false claim.
2. `NEW-TESTS-CMD` omits four copied test files.

**Minor**
- Stale docstrings still say “footer” (`window.py:683`) and “breathe” (`window.py:439`); no behaviour impact.
- Pausing within the first 50 ms of listening jumps to full bars before reversing (visual only, untested).
- Tab-switch test doesn't distinguish the child-event filter (see above).

No scope creep, no protection violations, no weakened tests beyond the footer-token assertions correctly removed with the footer.

## LESSONS PROPOSED
- A REGRESSION test whose pre-fix failure is a missing *new* attribute proves nothing: assert a pre-existing observable (here `_anim_job is not None`) before any new API. Evidence: `tests/test_logo_mark.py:228` at `c9b8df9`.
- [runner] For a re-audit, fail-before must use the immediate previous builder commit, not the item's pre-feature base: v3-05's run at `70fb832` only proved the fixture could not load.

VERDICT: REJECT: regression test fails pre-fix on new `_anim_mode`, not the pause-snap defect (fail-before run at the pre-feature base), and NEW-TESTS-CMD skips four copied test files.

Reason: audit REJECT: `_start_reverse_morph` leaves the prior forward animation `after` job pending; a hidden window keeps a timer after a pause-reverse (measured 2 jobs, 1 survives `hide()`)