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

ITEM: v3-33-layout-gaps — no empty gaps, one control column, scrollbar only when needed, version shown once (Impeccable F11-F17, F31-F33, F38, F40)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 3, 4, 7)
SYMPTOM (Impeccable critique 2026-12-12; captures 618x872 from the source with the user's settings copy):
F11 (P2) Settings cards: empty notice CTkLabels still reserve ~28 px each (window.py ~1290, 1313, 1342, 1367, 1423,
   1458): dead gaps under the mic help, Sound, Appearance, Pause hotkey and Backup; Settings is ~4 screens tall.
F12 (P2) The same empty-label gaps in the inline editor (window.py ~2309, 2314, 2408, 2541, 2542, 2559).
F13 (P2) widgets.ScrollFrame shows its scrollbar with a full-height thumb when the content fits (Activity, Commands).
F14 (P2) The version shows 3 times (Updates "v2.4.1", "Current version: v2.4.1", About "Version 2.4.1").
F15 (P2) Settings › Pause hotkey field: an inner box breaks the field's right border (placeholder CTkLabel default width
   in a narrower `grid_propagate(False)` field, window.py ~1379-1389, 3563).
F16 (P2) "Type it instead" under the pause field floats off-axis and looks like static text.
F17 (P2) General card has no common control column (Start-with-Windows switch at the right edge, Sound switch ~75 px
   left because of its Test button, theme and pause controls their own widths).
F31 (P3) The Commands header "Commands 2" repeats the tab's count.
F32 (P3) Recent "Clear" is active on an empty list.
F33 (P3) About › Settings file: the end-ellipsis hides "settings.json"; the button says "Open".
F38 (P3) From source, Start with Windows shows "available in VoiceCommands.exe" as lower-case debug-looking text.
F40 (P3) The editor's Cancel/Save sit left-aligned at the bottom of the form.
EXPECTED (match the mockup):
1. One helper shows a notice label only when it has text (`grid()`) and removes it otherwise (`grid_remove()`); every
   Settings and editor notice uses it, so an empty notice takes 0 px (F11, F12). Messages still appear in place.
2. ScrollFrame hides its scrollbar while the content fits and shows it as soon as it does not (window resize, cards
   added/removed, theme switch); scrolling itself unchanged (F13).
3. Version appears ONCE, in About. The Updates card's idle status reads "You're on the latest version" (plus the
   last-check time if already known); update-available / progress / error states unchanged (F14).
4. Pause hotkey field draws one unbroken border at every state (empty, recording, set) (F15).
5. "Type it instead" (pause row and editor) is a link-style button: ACCENT_TEXT, aligned with its field's left edge,
   `cursor="hand2"` (F16).
6. General card: every row's main control sits in ONE right-aligned column of equal width; the Sound "Test" becomes a
   link "Play sample" inside the Sound subtitle line (F17). Mockup scene 7.
7. Commands header reads "Your commands" (no count; the tab keeps "Commands (n)") (F31).
8. Recent "Clear" hidden while the list is empty (F32).
9. About › Settings file: middle ellipsis that keeps the file name ("C:\Users\…\VoiceCommands\settings.json"), button
   "Show in folder" (F33).
10. From source: "Only in the installed app" in sentence case; in the exe no gap (helper of point 1) (F38).
11. Editor action row right-aligned, Save (primary) rightmost, Cancel left of it (F40).
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31/v3-32 behaviour and
  tokens unchanged; recognition logic frozen.
SCOPE: window.py, widgets.py, tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy.
  Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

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
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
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
- L71 window.py test radius = the FULL suite (41/49 test files build the window via helpers/fixtures; grep by name misses
  them). A start()-time settings load must be existence-guarded (`settings.load` CREATES the file; conftest forbids the
  default path) and runs `ensure_settings_ready()` side effects (hotkey). A meter's "off" keys on `_listening`. (v3-31)
- L72 CTk 6.0.0: a CTkButton's text is a real `_text_label`; pin fg AND hover colours; CTkFont has only normal|bold. A
  segmented button's `configure(values=…)` rebuilds every segment and `get()` keeps a stale value: hook its select/
  unselect methods for state cues. Measure a text token on EVERY surface it is drawn on (WIN/SURFACE/SURFACE_2). (v3-32)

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
v3-33-layout-gaps / Tier 1 (code, kind: code)

SYMPTOM
Measured on a `git archive HEAD` (3a13a9d) copy in OS temp — a scratch pytest with the real `StatusWindow` on the session root, the real `AppController`, an explicit tmp settings path and a model stand-in for the vocabulary check (`py -3 -m pytest -q tests/test_probe_measure.py -s`, 2 passed):
- Settings content **1517 px**; with the 7 empty notices `grid_remove()`d: **1202 px → 315 px dead space**, each empty notice **35 px** (`mic_notice/autostart_reason/sound/theme/pause_message/settings_notice`: `text=''`, `manager='grid'`).
- Editor card **1215 px**; empty message labels removed → **765 px**; 6 empty ones 35 px each (hotkey, action, refire, silence, form_message, recorder_hint).
- Version 3×: `['v2.4.1', 'Current version: v2.4.1', '2.4.1']` (F14).
- All three tabs: `_scrollbar.winfo_manager()='grid'`, `reqwidth=20`; content Activity **459 px**, Commands **234 px** vs a ~612 px viewport (660 px window minus titlebar/header/tabs) → fits, bar still gridded, `start/end=(0.0, 1.0)` = full-height thumb (F13).
- General rows have **2/3/2/4 grid columns**, bboxes 98/153/182/212 px → no common column; the Sound switch sits 73 px from the card edge (Test 65 px + padx 8) (F17).
- Pause "Type it instead": `text_color=('#5d6573','#9ba2ae')` (MUTED), `width=90` → the text is centred inside the button, off the field's left edge (screenshot `design/refine-before/dark-settings-2.png`) (F16).
- Pause field 137×35 (`border_width=1`); inner `pause_recorder_body` **88×35 at padx 10** → its right edge lands at x=98, exactly the notch in the screenshot (F15).
- About path: real path measures **350 px** vs the 240 px budget → `'C:\Users\n1a1b1\AppData\Roaming\VoiceC…'` (file name gone), button `'Open'` (F33).
- `autostart_reason_label` = `'available in VoiceCommands.exe'` (F38).
- Commands header labels `['Commands']` + a separate count label `'1'` (F31); Clear `manager='grid'`, `mapped=1` on an empty history (F32); editor buttons frame `sticky='w'`, Cancel x=0 (F40).

ROOT CAUSE (all MEASURED)
1. **F11/F12**: every notice/message label is gridded once at build and only ever `.configure(text=…)` — `mic_notice_label` window.py:1337/1340, `autostart_reason_label` :1360/:1363, `sound_notice_label` :1389/:1392, `theme_notice_label` :1415/:1418, `pause_hotkey_message_label` :1471/:1474, `settings_notice_label` :1506/:1509, `editor_notice_label` :1222/:1225, `delete_reason_label` :1218/:1221, `recorder_hint_label` :2386/:2390, and `_form_message_label` :1276-1283 (9 field lines). Only `_set_picker_notice` (:3696-3705) hides itself — the pattern exists, it is just not shared.
2. **F13**: CTk grids the scrollbar unconditionally (`customtkinter/windows/widgets/ctk_scrollable_frame.py:128`) and starts at `_start_value=0/_end_value=1` (ctk_scrollbar.py:63-64); `widgets.ScrollFrame` (:454-498) only rewires the *command*, never the visibility — 0 hits for `_scrollbar.grid_remove` in the tree.
3. **F14**: `update_version_label` (window.py:1516) + the `else` branch of `_render_update` (:1896, `UPDATE_CURRENT` :382) + About (:1565) each draw the version.
4. **F15**: `pause_recorder_field` has `grid_propagate(False)` (110×28 → 137×35 physical) but its inner `pause_recorder_body` CTkFrame is gridded `sticky="w"` at full interior height (:1431-1433), and a child window is opaque → its SURFACE_2 rectangle covers the field's 1 px border from x=10..98. (Exact clipping arithmetic HYPOTHESIS; the notch position = the body's right edge is measured.)
5. **F17/F16/F31/F33/F38/F40**: `_setting_row` (:1645-1666) creates a fresh 1-weighted-column frame per row and each caller drops its control into a different column (switch col1 :1352, Test col2 :1385, theme col1 :1414, field col1 :1430 + Save col2 + Clear col3); the link buttons are MUTED padded CTkButtons; the header reuses `COMMANDS_TAB` (:1197) plus `commands_count_label` (:1202); `_ellipsize_px` (:5255-5266) is tail-only; `AUTOSTART_UNAVAILABLE = autostart.AVAILABLE_IN_EXE` (:476, `autostart.py:36`); the editor's button row is `sticky="w"` (:2623).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `widgets.py` `ScrollFrame`: register its own `_sync_scrollbar(first, last)` as the canvas `yscrollcommand` (call `self._scrollbar.set(first, last)`, then `grid_remove()` when `first<=0 and last>=1`, `grid()` otherwise, only on a change). Wheel/`_scroll_command` untouched.
- `window.py` Settings: one `_notice(widget, text, color=None)` helper (configure + `grid()`/`grid_remove()`), the 6 Settings notices built hidden and set only through it; `_setting_row` gets ONE right-aligned control column (column 1, equal `minsize`) for the switch/theme/field (Save/Clear in column 2); Sound `Test` → `Play sample` ACCENT_TEXT link inside the subtitle line (keep the attribute `sound_test_button`); pause field without the inner body frame (placeholder/keycaps inset ≥2 px on every side), pause + editor "Type it instead" → text-only ACCENT_TEXT buttons `anchor="w"`; drop `update_version_label`, idle/up-to-date status → `You're on the latest version` (the window stamps a "checked at" time itself when it sees a check complete); `_form_message_label` hides when empty; editor button row `sticky="e"`.
- Copy/misc: header `Your commands` (delete `commands_count_label`), Recent Clear hidden when the history is empty (`_render_recent` :4771-4789), `_ellipsize_middle_px` keeping `…\VoiceCommands\settings.json` + button `Show in folder`, reason sentence case.
- REGRESSION: `tests/test_v36_layout.py`, level **B** (`shared_root` + one module-scoped window/controller, L68); run `py -3 -m pytest -q`. Every assertion reads a PRE-EXISTING observable and fails as an assertion pre-fix: `mic_notice_label.winfo_manager()==""`, editor card height/`hotkey_problem_label` manager, `canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 1.0)` → `_scrollbar.winfo_manager()==""` (verified: pre-fix stays `'grid'`, with the wrapper `''`/`'grid'`), one version string in Settings, `pause_recorder_field` children all gridded with `pady>=2`, both `type_instead` buttons `text_color==ACCENT_TEXT`, each setting row's column 1 `minsize>0` and equal, header/`Play sample`/`Show in folder` texts, `clear_button.winfo_manager()==""`, `about_path_label` ends with `settings.json` and fits 240 px.
- Existing tests to update (they pin the old layout/copy only): `test_v34_polish.py:146-148` (type-instead column/x), `test_settings_tab.py:141-172` (tail ellipsis; `"Test"` at :253/:317), `test_window.py:746` (+ `test_autostart.py:87` if `autostart.py` changes), `test_self_update_ui.py:104-126` (idle copy, `update_version_label`), `test_v36_contrast.py:219` (`commands_count_label`). Whole suite must stay green (L71: window.py → full `py -3 -m pytest -q`).

ALTERNATIVES CONSIDERED
- Rebuild the Settings/editor cards per change instead of a notice helper — rejected: L64, a rebuild loses typed text and costs a full card rebuild per keystroke; `grid_remove()` is the established pattern here.
- Keep the always-visible scrollbar and only recolour it — rejected: F13/mockup want absence, and the 20 px gutter costs the card width; the wrapper hook is 6 lines.
- Replace CTk's scrollbar with a plain `tkinter.ttk.Scrollbar` that self-hides — rejected: it changes the look (CTk's rounded thumb) and the theme tokens; grading is a layout gap, not a renderer swap.

RISK / BLAST RADIUS
11 findings, ~20 label sites + 4 layout structures in `window.py` plus `widgets.ScrollFrame`; every `*_notice_label`/`*_problem_label` text is asserted by many tests (they stay green as long as the helper still sets `text`). Must NOT change: the mark frames/morph (`icons.py` untouched), `ui_theme` token values, `_render_settings`' caching, `ScrollFrame`'s wheel/`_scroll_command` behaviour, and any measured copy of v3-31/v3-32. The `idle → "You're on the latest version"` line is a claim the controller cannot back: a *silent failed* startup check also lands on `idle` (controller.py:636), so after an offline start the card would claim "latest"; fixing that needs `controller.py` (out of SCOPE) — accept or reword. The new notice helper changes row privacy/height, so the Settings scrollbar may legitimately disappear (the F13 test must force overflow, as `test_window_responsiveness` already does).

QUESTION FOR ARCHITECT
May the builder edit `autostart.py:36` (`AVAILABLE_IN_EXE` → `"Only in the installed app"`) plus its two pins `tests/test_autostart.py:87` and `tests/test_window.py:746`? It is the ONE copy of the string (`window.py:476` aliases it, `autostart.reason()` and the tray use it), but `autostart.py` is not in SCOPE.

## LESSONS PROPOSED
- A `git archive HEAD | tar -x -C $TMP` copy with a scratch test under its `tests/` is a safe probe bed for UI measurements: the repo's conftest guards apply, and `app_helpers.make_controller(path, StandInModel())` avoids the model fixture (no `.git` → `model_locator` cannot fall back).
- A child Tk window is opaque over its parent's CTk canvas: an inner CTkFrame sized to the parent's interior height cuts a `border_width=1` field's border at the child's own right edge (measured field 137×35, body 88×35 at padx 10 → notch at x=98).
- A scrollbar wrapper is testable without a mapped window: `canvas.tk.call(canvas.cget("yscrollcommand"), first, last)` runs the registered Python callback, so `_scrollbar.winfo_manager()` is `''`/`'grid'` as the callback decides.

## Gate 1 decision (Architect)

APPROVE — solid measured plan covering all 11 findings; re-scoped to allow the single-string update in `autostart.py`.

AMENDED SCOPE: window.py, widgets.py, autostart.py (`AVAILABLE_IN_EXE` string only), tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy (including `tests/test_autostart.py` and `tests/test_window.py`). Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.

Notes:
- Answer to Question for Architect: yes, update `autostart.py:36` (`AVAILABLE_IN_EXE = "Only in the installed app"`) and its test pins (`tests/test_autostart.py`, `tests/test_window.py`, and any other test pinning the old string) so `window.py:476` keeps its single source of truth. Do not touch any other logic in `autostart.py`.
- Updates idle copy (F14): keep `"You're on the latest version"` (plus the window-stamped last-check time once a check completes) as specified in `item.md` EXPECTED #3; do not touch `controller.py`.
- Regression test (`tests/test_v36_layout.py`): follow L68 (module-scoped `StatusWindow` on `shared_root`), verify `ScrollFrame` both hides when content fits and shows when content overflows, and verify `cursor="hand2"` on both `"Type it instead"` links.
- Guards: `icons.py`, header mark frames/morph, `ui_theme.py` token values, and recognition logic remain untouched; full `py -3 -m pytest -q` (including `tests/test_logo_mark.py`) must pass.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item?

| # | Claim | Verdict | Evidence (post-fix tree, HEAD 59d883d) |
|---|---|---|---|
| F11 | Empty Settings notices take 0 px | PASS | `window.py:1289-1315` (`_form_message_label` + `grid_remove`; `_notice` = text + `_update_visible`), applied at `1236/1240, 1388, 1412, 1440, 1466, 1522, 1557, 2105, 3987, 4042, 5098, 5172, 5285` |
| F12 | Same in the editor | PASS | all 6 rows via `_form_message_label`/`_notice`/explicit hide (`2444-2452, 2565-2571, 2724, 2928, 2964-2976, 3098`) |
| F13 | Scrollbar only while needed | PASS | `widgets.py:462-500`: canvas `yscrollcommand` → `_sync_scrollbar`, `grid_remove()` at (0,1), `grid()` otherwise. Both directions proven naturally in the standalone test; my probe shows the real Commands/Activity/Settings frames are wired to it |
| F14 | Version once, in About | PASS | only `window.py:1605`; `update_version_label` gone; `UPDATE_LATEST` `392`, `_update_latest_text` `1910-1913`, stamp `1938` |
| F15 | One unbroken border, every state | PASS | `1472-1495`: inner body frame gone, children inset `padx=10, pady=2`, field 32 high. I also probed the **set** state: keycaps frame is inset `padx 12 / pady 2` |
| F16 | Link-style "Type it instead" | PASS | `_link_button` `1317-1330` (ACCENT_TEXT, `width=1`+`anchor="w"`, CTk's `hand2`), used at `1512` and `2454` |
| F17 | One right-aligned control column | **FAIL** | see Q2 major |
| F31 | "Your commands" | PASS | `142`, `1214`; count label removed; tab still `Commands (1)` |
| F32 | Clear hidden on an empty list | PASS | `4847-4851` |
| F33 | Middle ellipsis + "Show in folder" | PASS | `_ellipsize_middle_px` `5317-5361` (keeps name, measured, `startswith("C:")`), `372` |
| F38 | Sentence case, no gap in the exe | PASS | `autostart.py:36`; `window.py:487` reads it; `_notice` hides it when empty |
| F40 | Editor actions right, Save rightmost | PASS | `2679-2691` (`sticky="e"`, Cancel col 0, Save col 1) |

**Commands run:** `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed** (8.4 s); `py -3 -m pytest -q` (TEST-CMD) → **624 passed, 2 skipped** (13 m 47 s). Fail-before file read, not re-run: the REG test fails pre-fix on the F11 assertion (`mic_notice_label still reserves its row`), i.e. for this defect, and it is not a mock/tautology.

**Test quality:** level B as documented, no fakes, no E2E claim needed; the two new helpers are reached behind `hasattr` and fail pre-fix as named assertions (L18-safe). `test_V336_a_notice_still_appears_in_place` passing pre-fix is the declared control, correct in that role.
- **major, test blind spot:** the F17 block (`tests/test_v36_layout.py:135-146`) reads back the `minsize` the builder just wrote and asserts `"e" in sticky` — true for `"ew"`. It therefore cannot see that the layout does not do what it claims (below). Only `grid_bbox`/`winfo_x` on the live rows can.
- minor: the REG test's pre-fix failure stops at its first block, so the F15/F16/F31/F32/F40 assertions are never reached pre-fix; their pre-fix failure is implied by the diff, not measured.
- minor: the runner's NEW-TESTS-CMD ran only `tests/test_v36_layout.py` while 6 test files were copied, so the 5 changed pins (`Only in the installed app`, idle update copy, `Play sample`, path ellipsis) were never exercised at 3a13a9d.

## Q2 — Findings

**major — F17/EXPECTED 6 is only partly delivered; the pause row's main control is still off the common column.**
`_setting_row` (`window.py:1691-1700`) gives every row `col0 weight=1`, `col1 minsize=170`. But `pause_hotkey_clear_button` is gridded at **column 3** (`1510-1511`) and is **never hidden** — `_paint_pause_hotkey_mode` (`3735-3751`) toggles only field/entry/save. Measured on the real window (withdrawn root, `grid_bbox`/`winfo_x`, physical px, scale 1.25): autostart/sound `col1 = 0..170`, appearance `0..182`, pause `col1 = 0..170` **plus `col3 = 170..230`** — so in a laid-out card the switch/theme right edge is the row's right edge while the pause field's right edge is **60 px (48 design px) in**, i.e. the same per-row right-edge disagreement F17 reports (the pre-fix file sat at the same offset). The Appearance column also measures **182 px, not the 170** of `SETTING_CONTROL_WIDTH` (`376`): the theme selector is 167 px and its scaled `padx=(12,0)` is 15 px, so `167+15=182 > 170` — the builder's constant comment ("wide enough … measures 167 px") forgot the padding. Both are 2-line fixes (reserve the trailing width in every row, or drop the padx from the constant); the test must assert positions, not the config. Evidence that would settle the intent question: a rendered 618×872 General card beside mockup scene 7 — but the measurement itself is unambiguous and contradicts the code's own comment "an extra button goes to column 2, never into the main column's place".

**minor:**
- `_render_settings_notice` (`window.py:5467-5476`) sets the Backup notice with `configure(text=…)+_update_visible` instead of `_notice`, contradicting EXPECTED 1's "every Settings notice uses it" (same effect, duplicated logic).
- `autostart.py:20` docstring still quotes the old user string `("available in VoiceCommands.exe")` — stale after the copy change at `:36`.
- F15 is pinned only in the empty state; the recording/set states are unasserted (verified by hand, they are inset — a pin would be cheaper than the hand check).
- Nothing out of scope: diff is exactly 9 files, no `icons.py`/`ui_theme.py`/`controller.py`/`settings.py`/`listener.py` change, no new deps, no token or recognition change, no destructive ops.

## LESSONS PROPOSED
- A layout regression must assert geometry, not configuration: `grid_columnconfigure(minsize)` + `"e" in sticky` passed while the real rows were 60 px out of line (v3-33 `grid_bbox` evidence).
- A "one column of N px" constant must include the row's own `padx`: 167 px control + 15 px scaled padx = a 182 px column behind a `minsize=170` (v3-33 Appearance row).
- [runner] `NEW-TESTS-CMD` should run every copied test file, not only the new one: 5 changed pins here were never exercised at the pre-fix commit.

VERDICT: REJECT: major — F17/EXPECTED 6 incomplete (pause field 48 design px left of the common right column behind an always-gridded Clear; Appearance column measures 182 px vs 170) and the REG test's F17 assertions read only the configured minsize/sticky, so they cannot catch either.

Reason: audit REJECT: major — F17/EXPECTED 6 incomplete (pause field 48 design px left of the common right column behind an always-gridded Clear; Appearance column measures 182 px vs 170) and the REG test's F17 assertions read only the configured minsize/sticky, so they cannot catch either.