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

ITEM: v3-38-no-default-commands — a fresh install starts with 0 commands and guides the user to add one; 0 commands is a normal state, not an error; the last command may be deleted
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12, ledger I67 ("it should be shipped with no default commands"; answers: guide to add, allow deleting the last command; "Approve" after the restart)
SYMPTOM (Architect, measured at 3b353b2):
1. A fresh install writes the shipped default command "discord clip that" -> Alt+C: `settings.Settings.commands`
   default_factory = `listener.default_commands()` (settings.py:63, listener.py:218-220).
2. A settings file with an empty command list loads as the DEFAULT with an error "commands: no usable command left, using
   the default" (settings.py:470-472), and validation rejects an empty list: "commands: must be a non-empty list of
   commands" (settings.py:545) — so 0 commands can never be saved, imported or exported.
3. The window forbids deleting the last command (`DELETE_LAST_REASON = "Keep at least one command"`, window.py:153).
4. The listener treats 0 enabled commands as a permanent error "no enabled command: enable at least one …"
   (listener.py ~389): with 0 commands the app would show an error state.
EXPECTED:
1. Fresh install (no settings.json): the app writes settings with `commands: []`. `default_commands()` is no longer the
   Settings default for NEW files. EXISTING settings.json files load exactly as today and keep their commands; a file
   whose list is EMPTY loads as 0 commands with NO error (an empty list is valid). A file whose commands are all
   unusable (validation errors) still reports those errors; whether it then holds 0 commands or the old default is the
   investigator's call, stated in the packet (prefer 0 commands + the error, no silent default).
2. `commands: []` is valid for save, export and import (settings.py validation); every other rule unchanged.
3. 0 commands is a NORMAL state: the controller does not start a listener (never the "no enabled command" error, never
   opens the mic), state = paused-like "no commands"; header title "No commands yet", subtitle "Add a command to start";
   the master Listening switch is disabled with the hint "Add a command first"; tray icon grey (paused) with tooltip
   "No commands yet"; the global pause hotkey does nothing harmful (stays off / no listener).
4. Window: with 0 commands the window opens on the COMMANDS tab (first open and every show while 0), showing an empty
   state card "No commands yet" + one line "Say a short phrase, and the app presses the key you choose." + a primary
   "Add command" button (same path as the header "Add command"). Activity's empty state says "No commands yet." with a
   link "Add your first command" to that tab. A Test voice / Run action needs a command, so nothing to change there.
5. Deleting the LAST command is allowed (remove DELETE_LAST_REASON and its guard): after the save, 0 commands -> the
   listener stops, the state of point 3 shows, and v3-36's 8 s Undo restores it (Undo then restarts Listening only if it
   was on before the delete).
6. Adding the first command from the empty state: on Save, Listening becomes AVAILABLE; it turns ON only if the user
   had it on before (fresh install: turn it on automatically after the first Save, because the user has never paused it —
   state this rule in the packet and pin it).
7. Self-test (`--self-test`): a settings file with 0 commands reports OK (grammar line "0 phrase(s) + [unk]" or
   "no commands yet"), not FAIL.
8. README.md: "discord clip that" is no longer described as a shipped default; it becomes an EXAMPLE in "Your first
   command" ("for example: say 'discord clip that' -> Alt+C, Discord's clip shortcut"); the intro says the app starts
   with no commands. No other README change.
GUARDS: recognition logic frozen for 1+ commands (grammar, exact match, confidence, cooldown, aliases, app filter, silence
  re-fire, voice test); never two listeners; the Tk thread never waits; no change to icons.py's mark/tray drawing or the
  V -> bars animation (user I66) — the grey tray icon is the existing paused icon; v3-31..v3-37 behaviour unchanged for
  1+ commands; tests use the REAL Vosk model and test settings paths only (conftest guards), never the user's
  %APPDATA% file; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: settings.py, listener.py (only the default/0-command entry points; recognition untouched), controller.py,
  window.py, tray.py (tooltip/state for 0 commands), self_test.py, README.md (point 8), tests/test_v38_no_default_commands.py
  (new). Existing tests only where they pin the shipped default command, the non-empty rule or DELETE_LAST_REASON — and
  existing tests that RELY on the default command must create their command explicitly. Do NOT touch icons.py, actions.py,
  updater.py, installer/, ui_theme.py token values, CLAUDE.md, or .forge/**.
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
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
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
- L76 Commands tab has TWO surfaces: notice labels repainted in place from state vs `editor_list` rebuilt on render — put
  transient UI (Undo) on the right one. "Field is focused" is measurable only on a MAPPED toplevel. Pin a copied field
  with a value that differs from the default (e.g. a disabled command for Duplicate), or a dropped field passes. (v3-36)
- L77 The full suite is ~20 min serial (1148-1186 s, 2026-12-12) and prints nothing: watchdog.idleSec must stay above it
  (1800 since A4). Listener-timed features run on the AUDIO clock (level blocks), testable with WAV fixtures; WAV fixtures
  decode at confidence 1.0 on a small grammar. A test hold is armed by the user action only, never by auto-reconnect. (v3-37)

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
v3-38-no-default-commands — Tier 2, KIND code, risk high.

SYMPTOM — all four confirmed, reproduced at 883961f (scratch script in %TEMP%, repo untouched)
- `py -3` (temp script, settings.load on a missing path): the fresh file is written with
  `"commands": [{"phrase": "discord clip that", ...}]`; `cfg.commands = ['discord clip that']`.
- same script, file `{"commands": []}`: `commands = ['discord clip that']`,
  `errors = ['commands: no usable command left, using the default']`.
- `settings._settings_problem(Settings(commands=[]))` -> `['commands: must be a non-empty list of commands']`;
  `export_settings(...)` raises it.
- all-unusable file -> `['commands[0]: phrase must be at least two words', 'commands: no usable command left, using the default']`, commands = default.
- `listener.Listener(commands=[]).run()` -> `[{'type':'error','message':'no enabled command: enable at least one command to listen'}, {'type':'stopped'}]`.
- real `AppController(settings_path=<empty-list file>, listener_factory=recorder)`: `start_listener() -> True`, and the factory was built with `['discord clip that']` (the fallback), i.e. today a 0-command run is only masked by the settings fallback.
- real `StatusWindow` on an empty-list file: `current_tab = Activity`, header `Paused / Paused · 1 command · Windows default`, `listening_switch state = normal`, `delete_reason_label = ''`, `add_button state = disabled`; a single-command file: `delete_command_clicked(0)` leaves `pending_delete = None`, `delete_reason_label = 'Keep at least one command'`; `confirm_delete_clicked()` with `pending_delete=0` leaves 1 command.
- README.md:6: "The default command is **"discord clip that"** and it presses **Alt+C** …".

ROOT CAUSE — five independent shapers of "a command always exists"
1. settings.py:63 `commands: list[Command] = field(default_factory=default_commands)` + load()'s missing-file
   branch (settings.py:430-436) saves `Settings()`, so the shipped command is written into every new file. MEASURED.
2. settings.py:470-473 `if not commands: errors.append("commands: no usable command left, using the
   default"); commands = default_commands()` — an EMPTY list and an ALL-BROKEN list are the same code
   path, so "0 commands" is impossible and an empty list also gains an error. MEASURED.
3. settings.py:543-545 `if not isinstance(commands, (list, tuple)) or not commands: return ["commands:
   must be a non-empty list of commands"]` — blocks export/import of 0 commands. MEASURED.
4. window.py:153 `DELETE_LAST_REASON`, painted at :2352, disabled per card at :2587, plus
   `delete_command_clicked` guard `len(state["commands"]) <= 1` (:4204) and `confirm_delete_clicked`'s
   `if not commands: return  # the list may never become empty` (:4235). MEASURED (above).
5. controller.py `_start_locked` (:434-500) unconditionally loads the model (:462), builds a listener
   (:468) and sets `listening = True` / `state = STATE_LISTENING` (:477-478) for ANY config; only after
   that does listener.py:387-391 report the "no enabled command" error. With 0 commands the app would
   therefore land in STATE_ERROR and open the microphone. MEASURED for the listener half; the
   controller half is MEASURED via the factory recorder (a listener is always built).
Also: README.md:6 states the shipped default. HYPOTHESIS-only note: `window.py:6372/6409/6498` use
`not state["commands"]` as the "settings not loaded" proxy (theme/sound/pause-hotkey saves) — with 0
commands that refuses a legitimate save; not reproduced, code read.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
1. settings.py: `commands: list[Command] = field(default_factory=list)`; delete the :470-473 fallback
   (an empty list -> 0 commands, NO error; an all-broken list -> the per-entry errors, 0 commands, no
   silent default); `_settings_problem` accepts an empty list (`isinstance(..., (list, tuple))` only);
   module docstring; drop `default_commands` from the listener import.
2. controller.py: `no_commands` property (`self.settings is not None and not self.settings.commands`) +
   `"no_commands"` in snapshot(); `status_text` -> `"No commands yet"` for it (tray tooltip becomes
   "Voice Commands — No commands yet", grey paused image already falls out of `IMAGES.get(..., paused)`);
   `_start_locked`: `if not config.commands:` record settings/errors/commands/sound, no model, no
   listener, no state change, return False; `self._user_paused` set in `toggle()`'s stop branch;
   `apply_settings` auto-starts when `had_commands is False and not _user_paused and
   any(c.enabled for c in new_settings.commands)` (fresh install: on; after a user pause: stays off).
3. listener.py: `if not self.commands:` before the model load in `run()` (events `stopped`) — defence
   only; recognition untouched.
4. window.py: copy constants ("No commands yet" / "Add a command to start" / "Add a command first" /
   "Say a short phrase, and the app presses the key you choose." / "Add your first command"); empty-
   state card in `_render_editor` when `not state["commands"] and not state["errors"]` with one primary
   "Add command" -> `add_command_clicked`; `_render_status` disables the master switch on
   `snapshot["no_commands"]` and swaps `listening_label`; `_render_header` title/subtitle;
   `_render_last_start` disabled; remove DELETE_LAST_REASON and the two delete guards; Activity
   last-card empty copy + link -> `show_commands_tab`; `show()` -> `show_commands_tab()` when
   `snapshot()["no_commands"]` (no settings load on the Tk thread, L71); the three "not loaded" proxies
   (:6372/6409/6498) -> `state["version"] is None`.
5. self_test.py, tray.py: NO change (measured: `KaldiRecognizer(m, 16000, json.dumps(["[unk]"]))` is
   fine, so a 0-command file yields "0 phrase(s) + [unk]" once load() stops erroring). Hard warning for
   the builder: `json.dumps([])` = `"[]"` SEGFAULTS vosk (measured, exit 139) — never build an empty
   grammar list. README.md:6 -> "starts with no commands"; the example moves into "Your first command"
   (README.md:36-41).
REGRESSION: `tests/test_v38_no_default_commands.py` (new), level B (real controller + real window on
`shared_root` via `app_helpers.windows_on`, real model fixture, no real mic/key):
`test_V38_REG_missing_file_loads_zero_commands`, `..._empty_list_is_valid_for_save_export_import`,
`..._broken_entries_report_errors_without_default`, `..._controller_starts_no_listener_and_no_model`,
`..._window_opens_on_commands_tab_with_empty_state` (tab + title/subtitle + switch disabled + label +
card copy + Add path), `..._last_command_can_be_deleted_and_undo_restarts` (on -> restarts, paused ->
stays off), `..._first_command_autostarts_unless_the_user_paused`, `..._self_test_reports_ok_without_
commands` (CLI in a subprocess: `--self-test --settings <0-command file>` exit 0 + grammar OK),
`..._readme_has_no_shipped_default`. Run: `py -3 -m pytest -q tests/test_v38_no_default_commands.py`.
Fail-before safety (L18/L75/RL10): new constants/seams reached with `getattr(...) + require()`, tests
assert BOOLEANS, no new module imported at module level, the grammar case only via the CLI subprocess.
File has no own Tk root -> MAPPED_ROOT_MODULES unchanged (L74 conditional).
Existing tests that must change only where they pin this: tests/test_settings.py:111/178-192/231-245,
tests/test_command_aliases.py:187/203/213/220, tests/test_commands_cards.py:139-157,
tests/test_commands_editor.py:196-211; tests/test_multi_command.py:213 stays true (listener default
vs settings re-export — use `listener.default_commands()` if the re-export is dropped).
Suites that must stay green: the FULL suite (`py -3 -m pytest -q`, the item's TEST-CMD, ~20 min).

ALTERNATIVES CONSIDERED
- New `STATE_NO_COMMANDS` constant instead of a `no_commands` flag on STATE_PAUSED: rejected — every
  pin of `state == STATE_PAUSED` (controller/tray/window, and `_stop_locked`'s state restore) would
  need review, and the tray colour mapping is already grey for paused; the flag keeps one state machine.
- Skip the controller guard and let `listener.run()`'s "no enabled command" become a benign paused
  state: rejected — it still loads the 121 MB model and would need STATE_ERROR repurposed, breaking the
  v3-19 disabled-all error path and tests/test_command_aliases.py:334.

RISK / BLAST RADIUS
Touches settings defaults (every Settings() consumer: self_test, load's broken-file branches, the
window's `_start_apply`) and the header/switch/delete render paths — full suite required. Must NOT
change: recognition for 1+ commands (grammar, confidence, cooldown, aliases, apps filter, silence
re-fire, voice test), one-listener-at-a-time, no new thread / no Tk wait, icons.py marks + animation
(the grey tray icon is the existing paused image), the v3-36 Undo mechanics, the disabled-all
(`>=1` command, all off) error state, and test settings paths / the real %APPDATA% file.

QUESTION FOR ARCHITECT
Does "no commands" cover only a 0-length list, or should ">=1 command, all switched off" also become the
new empty/no-listener state (today it is the v3-19 "no enabled command" error, pinned by
tests/test_command_aliases.py:334 and tests/test_mic_auto_reconnect.py)? The plan assumes 0-length only.

## LESSONS PROPOSED
- `KaldiRecognizer(model, 16000, "[]")` SEGFAULTS the process (exit 139, measured at v3-38); only
  `json.dumps(["[unk]"])` is safe. Any grammar built from a command list needs the `[unk]` token.
- settings.load() is the ONE place that decided "a command always exists" (default_factory + the
  `not commands` fallback); `Settings()`'s default leaks into `--self-test`, the fresh-install file and
  every broken-file branch, so a default list cannot be removed in one place only.
- window.py uses `not state["commands"]` as a proxy for "settings not loaded" (theme/sound/pause save
  guards); a valid 0-command state silently breaks those guards.
```

## Gate 1 decision (Architect)

APPROVE — sound architecture and full-suite test radius; follow the binding notes below

1. **Answer to Question for Architect — 0-length list only.** "No commands" covers ONLY `len(commands) == 0`. Leave the `>= 1` command, all switched off path on the existing v3-19 `"no enabled command"` error (`tests/test_command_aliases.py:334` and `tests/test_mic_auto_reconnect.py` stay intact).

2. **`controller.apply_settings` must handle the `>=1 -> 0` transition cleanly (critical bug fix).** Today `apply_settings` calls `_stop_locked()` and then `_start_locked(new_settings)` whenever `listening and restart`. If `_start_locked` returns `False` for `commands == []`, deleting the last command while listening would set `failed = True` and `_restart_pending = True`, return `(False, RESTART_MESSAGE)`, display an error on Commands, and prevent `_finish_apply` from arming the v3-36 Undo toast. Instead, when `not new_settings.commands`:
   - If `listening or stale`, call `_stop_locked()` only; if `_stop_locked()` returns `False`, return `(False, RESTART_MESSAGE)` as usual; otherwise clear `_started_settings = None`, `_restart_pending = False`, set `self.state = STATE_PAUSED` and `self.message = None`, and return `(True, None)`.
   - Never re-arm `vcv-reconnect` (`controller.py:1277-1292`) when `not new_settings.commands`.

3. **Auto-start intent tracking — use `_want_listening`, not one-way `_user_paused`.** Initialize `self._want_listening = False` on `AppController`:
   - `start_listener()` sets `self._want_listening = True` (under `_run_lock`, before the `not config.commands` early return in `_start_locked`, so normal fresh-install startup via `app.py` records intent to listen; `--paused` never calls `start_listener()`, so it stays `False`).
   - `stop_listener()` sets `self._want_listening = False`.
   - `toggle()`: when `not listening and not reconnecting and self.no_commands`, return `False` immediately without calling `start_listener()` (so the global pause hotkey or a stray toggle at 0 commands stays a safe no-op, plays no audio cue, and never flips `_want_listening`).
   - `apply_settings()` transitioning `>=1 -> 0` calls `_stop_locked()` (not `stop_listener()`), preserving `_want_listening` (`True` if it was on before delete, `False` if paused).
   - `apply_settings()` transitioning `0 -> >=1` (`had_commands` captured under `_run_lock` before overwriting `self.settings`) auto-starts iff `self._want_listening and any(c.enabled for c in new_settings.commands)`.

4. **`_start_locked` and `controller.no_commands` on errors / broken files.**
   - In `_start_locked`, when `not config.commands`, explicitly reset state under `_run_lock` (`self.state = STATE_PAUSED`, `self.message = None`, `self.command_count = 0`, `self.listening = False`, `self.commands = ()`, `self.settings = config`, `self.settings_errors = list(errors)`, `self.sound_on_trigger = bool(config.sound_on_trigger)`, `self._started_settings = None`, `self._restart_pending = False`) and return `False`, so a prior `STATE_ERROR` cannot stick. Also guard `start_listener()`'s reconnect re-arm (`controller.py:408`) with `and not self.no_commands`.
   - Define `no_commands` as `self.settings is not None and not self.settings.commands and not self.settings_errors`: on a broken `settings.json`, Add is disabled (`SETTINGS_BROKEN`), so the header, switch, and Activity tab must not instruct the user to `"Add a command to start"` / `"Add a command first"`. (`_start_locked` still checks `if not config.commands:`, so a broken file still never starts a listener or loads the model.)

5. **`tray.py` Listening item.** Disable the `"Listening"` menu item while `self.controller.no_commands` (`enabled=lambda item: not self.controller.no_commands`) so the tray menu matches the disabled header switch. Keep `icons.py` and the grey paused image untouched.

6. **`window.py` UI edge cases.**
   - `show()`: switch to Commands (`if self.controller.snapshot().get("no_commands") and self.current_tab != COMMANDS_TAB: self.show_commands_tab()`) BEFORE `deiconify()`/`root.update()` so the first mapped paint is already on Commands.
   - Commands empty-state card: render only when `not commands and not broken and not self.form_open` (clicking `"Add command"` replaces it with the New command form; Cancel brings it back). Disable its button while `self.apply_running`.
   - Delete guards: remove `DELETE_LAST_REASON` and all five `last_one` guards (`window.py:153`, `:2335/2351-2352`, `:2503`, `:2581-2587`, `:4204`, `:4234-4235`).
   - Activity Last Trigger card: in `_render_last_start`, HIDE `self.last_start_button` when `snapshot["no_commands"]` (do not show a disabled `"Start listening"` button next to `"Add your first command"`). Show `"No commands yet."` + the `"Add your first command"` link (calling `show_commands_tab`) only when `last is None and snapshot["no_commands"]`, hiding the link with `grid_remove()` otherwise.
   - Header: on `snapshot["no_commands"]`, show title `"No commands yet"`, subtitle `"Add a command to start"`, disable `listening_switch`, and set `listening_label` to `"Add a command first"`; restore `LISTENING_LABEL` and switch state as soon as a command exists.
   - Replace the three `not state["commands"]` proxies (`window.py:6372`, `:6409`, `:6498`) with `state["version"] is None` so theme, sound, and pause-hotkey saves work at 0 commands.

7. **Tests.** In addition to the planned `tests/test_v38_no_default_commands.py` cases, pin: (a) saving theme/sound/pause hotkey at 0 commands succeeds, (b) `_on_global_hotkey` / `toggle()` at 0 commands is a safe no-op (no listener, no sound, no `_want_listening` flip), (c) tray grey V icon + `"No commands yet"` tooltip + disabled `"Listening"` menu item, (d) Activity `"No commands yet."` + hidden `last_start_button` + `"Add your first command"` link, (e) empty-state card hides when `form_open` and returns on Cancel, (f) `--paused` / non-started 0-command controller stays paused after adding a command while a started fresh controller auto-starts, and (g) deleting the last command while listening returns `ok=True`, stops cleanly, arms Undo, and Undo restarts listening (while paused delete + Undo stays paused). Update any existing tests that relied on the old default fallback (including `tests/test_settings.py:55` and `tests/test_commands_editor.py:287`).