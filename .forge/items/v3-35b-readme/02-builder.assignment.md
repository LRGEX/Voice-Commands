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

ITEM: v3-35b-readme — a public README.md for the GitHub repo, the target of the in-app Help link (About › Help › "Open on GitHub", https://github.com/LRGEX/Voice-Commands#readme)
TIER: 0
KIND: docs
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, Impeccable F27 help); README gap measured by the v3-35 investigator
SYMPTOM: The repo has never had a README (`git log --all --diff-filter=A -- "README*"` is empty, measured in v3-35). Since
  v3-35 the app's About › Help row links to the repo's #readme, and the public GitHub Releases page is where new users
  arrive. Both show no explanation of what the app does, how to install it or how to fix a missed command.
EXPECTED: one new file `README.md` at the repo root, plain English, short sentences, for PC gamers (users = both the
  developer and the public, PRODUCT.md). Facts ONLY from the repo (CLAUDE.md "Files", BUILD.md, PRODUCT.md, the app's own
  UI copy in window.py); invent nothing (no screenshots, testimonials, download counts, game support claims). Sections:
  1. What it is (offline voice trigger: a spoken phrase fires a hotkey / media key / typed text / app launch / URL; the
     default "discord clip that" -> Alt+C, Discord's clip shortcut).
  2. Install / update / uninstall (the VoiceCommandsSetup-<version>.exe from GitHub Releases; per-user install, Start
     menu "Voice Commands"; in-app Settings › Updates; Apps & features to uninstall; settings kept in
     %APPDATA%\VoiceCommands\settings.json).
  3. Your first command (Commands tab › Add command, phrase of two or more English words, choose the action, More
     options, Test voice / Run action, the ON/OFF switch, Listening switch, tray).
  4. How recognition works (Vosk small English model, fully offline; the recognizer knows ONLY your phrases, so other
     speech in any language cannot trigger; per-command confidence threshold and cooldown; aliases; only-in-apps filter;
     repeat after silence).
  5. Settings (microphone, start with Windows, sound on trigger, appearance, global pause hotkey via Windows
     RegisterHotKey — no keyboard hook, backup export/import, updates).
  6. Troubleshooting (mic not moving; "Low confidence" in Recent and how to adjust; command ignored because of the app
     filter; the window does not open -> start it again from the Start menu; errors in %APPDATA%\VoiceCommands\error.log).
  7. Privacy (nothing leaves the PC except the GitHub update check; no audio stored).
  8. Building from source: one short paragraph pointing to BUILD.md. License line only if a LICENSE file exists.
  Keep it under ~180 lines. Use the app's exact UI labels as they are in window.py at this commit.
SCOPE: README.md (new) only. Do NOT touch any code, tests, CLAUDE.md, BUILD.md, or .forge/**.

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

```
ITEM / TIER
v3-35b-readme — TEIR 0, KIND docs (new root README.md, nothing else).

SYMPTOM            measured, reproduced:
  $ ls | grep -i readme        -> empty
  $ git log --all --diff-filter=A --oneline -- "README*"  -> empty (0 lines, HEAD 6e0d30b)
  $ ls | grep -i licen         -> empty (no LICENSE file -> no license line)
  The Help link exists and resolves to nothing: window.py:401 HELP_URL = "...Voice-Commands#readme"; window.py:6007 opens it.

ROOT CAUSE         MEASURED: the repo has never had a README; nothing pins one either
  - `grep -rn README tests/ *.py .github/` -> only window.py comments (397, 540, 1751, 6000)
    and an unrelated temp-repo fixture (tests/test_model_path.py:39-40). So a docs-only change
    needs no code/test edits and cannot turn any suite red.
  - Docs item, so no fail-before assertion is possible (KIND: docs, see REGRESSION).

  Facts the builder needs (all MEASURED here, so the packet is self-sufficient):
  * Defaults: listener.py:58-61 PHRASE "discord clip that", HOTKEY "alt+c", MIN_CONFIDENCE 0.90,
    COOLDOWN_SEC 3; first-run command at listener.py:216. version.py VERSION = "2.4.1" (do not pin a number in prose).
  * Paths: settings+log in %APPDATA%\VoiceCommands (settings.json, error_log.py:26,40); install per-user
    {localappdata}\Programs\VoiceCommands (installer/VoiceCommands.iss:112), Start-menu group
    "Voice Commands" (:113,145), Apps & features name "Voice Commands" (:125), no admin (:9).
    Artifact "VoiceCommandsSetup-<version>.exe" (build_installer.py:72, .iss:97); uninstall asks
    "Also delete your settings?" default No, silent keeps them (BUILD.md "Uninstall").
  * Update: Settings > Updates, "Check for updates" (window.py:420), startup + every 6 h
    (controller.py:63), setup from GitHub Releases with SHA-256 check (updater.py:42).
  * Privacy nuance (fixes item #7): the app's own only outbound request is that GitHub release check
    (network imports exist only in updater.py; actions.py/window.py use webbrowser + urllib.parse for
    user-clicked links). Say: nothing leaves the PC except the update check; no audio is stored
    (no audio write in listener.py).
  * Pause hotkey = Win32 RegisterHotKey, no keyboard hook (global_hotkey.py:2-15).
  * Exact UI labels (window.py): tabs Activity/Commands/Settings (:141,142,147); "Your commands" (:143),
    lead "Only these phrases are recognised. Any other speech, in any language, is ignored." (:145-146);
    "Add command" (:157), "More options" (:161), "Test" (:248, used :2422, runs the action once :3246),
    action labels Hotkey / Media key / Type text / Launch app / Open URL (:229-233), "Action type" (:240),
    "Only in apps" (:183), "Pick running app" (:184), "Aliases (optional)" (:189),
    "Fire again after silence" (:195), "Silence delay (s)" (:196),
    phrase help "Two or more English words. …" (:170-171); header "Listening"/"Paused"/
    "Microphone problem" (:257-259), Listening switch (:264); Settings rows "Start with Windows" (:523),
    "Sound on trigger" (:389), "Appearance" (:392), "Pause hotkey" (:446), "Export…"/"Import…" (:527-528),
    "Check for updates" (:420), "Show in folder"; About "Help" / "How it works and FAQ" / "Open on GitHub"
    (:398-401). Card titles are drawn UPPERCASE literals ("MICROPHONE" :1224, "RECENT" :1239,
    "LAST TRIGGER" :1171, "GENERAL" :1515, "BACKUP" :1660, "UPDATES" :1696, "ABOUT" :1735) — quote
    controls exactly, card names as prose. Recent chip "Low confidence" (:5599), "{percent}% · needs
    {threshold}%" (:484), "Cooldown" (:5597); tray menu "Open window"/"Listening"/
    "Start with Windows"/"Exit" (tray.py:146-153).
  * MEASURED item/code contradiction #1: EXPECTED #3 says "Test voice / Run action"; at this commit the
    button is "Test" (:248) and "Test voice"+"Run action" arrive in v3-37 (ledger v3.6 roadmap row).
  * MEASURED item/code contradiction #2: EXPECTED #6 advice is correct and works since v3-30 —
    a second start signals show_request and the running window opens (app.py:73-81).
  * App filter is SILENT on mismatch: listener.py:530 emits ignored(reason="wrong-app"),
    controller.py:1572-1575 keeps it out of Recent — the README must not promise a message.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
1. Create `README.md` at the repo root only (the anchor #readme only resolves for a root README).
2. Sections 1-8 as the item lists, ≤180 lines, short sentences, plain PC-gamer English; numbers/
   names exactly as measured above (VoiceCommandsSetup-<version>.exe, %APPDATA%\VoiceCommands\…,
   per-user install, Start menu "Voice Commands", Windows 10/11 from PRODUCT.md).
3. Section 3: add one command via "Add command" (phrase = two or more English words, :170), pick the
   action type, open "More options", press "Test" to run the action once, then the card ON/OFF switch
   and the header "Listening" switch; mention the tray icon (green listening / grey paused / red error,
   PRODUCT.md/logos) without promising icons beyond the app.
4. Section 4/5: recognition = Vosk small English model offline, grammar = your phrases + [unk],
   per-command confidence (default 90%) and cooldown (3 s), aliases, "Only in apps", silence re-fire;
   Settings = mic, "Start with Windows", "Sound on trigger", "Appearance", "Pause hotkey"
   (RegisterHotKey, no keyboard hook), Backup Export…/Import…, Updates.
5. Troubleshooting: meter off while paused (MIC_HELP_PAUSED, :487), "Low confidence" row + lower the
   per-command threshold, app filter mismatch is silent (check the "Only in …" badge), window hidden ->
   click the tray icon or start it again from the Start menu (works: app.py:73-81), errors in
   %APPDATA%\VoiceCommands\error.log. Build section: one paragraph -> BUILD.md (`py -3 build_exe.py`,
   `py -3 build_installer.py`). NO license line (no LICENSE file).
REGRESSION: NO test file (KIND: docs; only .md paths are allowed). Verification = the END of the
   builder's result quotes `git diff --name-status -M` showing exactly `A	README.md` and nothing else.
   No suite needs to run; no test reads README.md (measured above). Optional self-check the builder may
   paste: `git status --porcelain` lists only `?? README.md` (plus the runner's own .forge paths).

ALTERNATIVES CONSIDERED
- Put the guide into the GitHub Release notes / a wiki instead: rejected — the in-app Help link
  hard-codes `#readme` (window.py:401) and release notes are per-version, so neither is the page a
  new user lands on.
- Split into README.md + docs/FAQ.md: rejected — the budget is ~180 lines and one file keeps the
  Help link honest; a second doc adds a link to maintain for no reader benefit.
- Use the item's "Test voice / Run action" wording: rejected — that label does not exist until
  v3-37 (measured above); it would be false at this commit.

RISK / BLAST RADIUS
Docs-only: no code, test, CLAUDE.md, BUILD.md or .forge/** file changes, so no behaviour can change and
no suite can redden. What must NOT change: UI labels or behaviour in window.py (the README copies them,
never the reverse), the version number, and any invented claim (no screenshots, testimonials, download
counts, game-support or anti-cheat guarantees beyond "no keyboard hook, no injection" from PRODUCT.md).
Keep ≤180 lines and keep every path/number exactly as measured.

QUESTION FOR ARCHITECT
v3-37 (Test voice + Run action) ships AFTER this README, so a literal "Test (voice test)" sentence goes
stale within a week — is neutral wording ("the Test button runs the action once; a spoken Test arrives
in the next update" is NOT wanted) acceptable, i.e. describe the button as "Test" only, with v3-37 free
to update that line in its own item?

## LESSONS PROPOSED
- A docs item that names UI copy must be checked against window.py AT ITS COMMIT: v3-35b's EXPECTED
  cites "Test voice / Run action", which is v3-37's label; window.py:248 TEST_BUTTON = "Test" today.
- Card titles in window.py are drawn UPPERCASE literals (`_card_label(parent, "RECENT")`, :1171-1735);
  the row/control labels below them are the exact mixed-case strings a README may quote.
```