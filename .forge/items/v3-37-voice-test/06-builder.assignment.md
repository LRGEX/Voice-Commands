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

ITEM: v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (direction "Voice test"; mockup design/ui-v3-refine.html scene 5 "Test voice"); README fixes recorded in the ledger HANDOFF (v3-35b review)
SYMPTOM (Impeccable critique 2026-12-12, F8 P2): the card's "Test" (window.py, controller.test_command, v3-15) runs the
  ACTION at once while Voice Commands has focus, so a game-scoped hotkey goes nowhere, and success gives no feedback.
  Gamers' real failure is RECOGNITION (low confidence), which the app gives no way to test. README.md (v3-35b) still says
  "Press **Test**" (~line 46) and claims the update "verifies its SHA-256 hash" without the condition (~lines 25-26, ~108;
  updater.py:209 verifies only `if expected is not None`).
EXPECTED (match the mockup):
1. Each command card's actions: "Test voice" (mic icon, ACCENT_TEXT) and "Run action" (play icon), both drawn icons with
   labels in the v3-35 style, keyboard-focusable with the v3-34 focus ring.
2. Test voice, while Listening is ON: an inline panel under that card says 'Say "<phrase>" now' with a pulsing record dot
   and "Listening for 5 s. Nothing is pressed during a test." For 5 s the RUNNING listener (never a second listener, never
   a second mic stream) reports that command's phrase (or one of its aliases) with its confidence and does NOT perform
   its action, play the trigger sound, consume cooldown, or add a Recent row for it. Other commands behave exactly as
   always during the test. Results: a gauge 0-100 % with a marker at the command's threshold and a verdict:
   - >= threshold: 'Heard "<phrase>" at 95%. It would fire.' (OK_TEXT)
   - < threshold: 'Heard "<phrase>" at 84%, below 90%. It would NOT fire.' (BAD_TEXT) + a link "Lower the threshold"
     that opens that command's editor with More options open.
   - nothing heard in 5 s: 'Nothing heard. Check the microphone or speak closer.' (MUTED)
   The panel closes on a new test, tab change, Esc, or editor open. Only one test at a time.
3. Test voice while Listening is OFF (or the mic is in error/reconnecting): the button stays enabled and the panel says
   "Turn on Listening to test your voice." with the "Start listening" action (same path as the header switch). It never
   opens the mic by itself.
4. Run action: the old test_command path, unchanged in effect, after a visible 3 s countdown in the button text
   ("Pressing in 3…", 2…, 1…) so the user can switch to the game; then "Sent Alt+C" (or the action summary) for ~2 s; a
   failure shows the v3-35 card-local message. Esc or a tab change cancels a running countdown (nothing is sent).
5. README.md: replace "Press **Test** to run the action once." with the Test voice / Run action behaviour; change both
   SHA-256 claims to say the setup is verified against its SHA-256 hash when the release lists one. No other README change.
GUARDS: recognition logic FROZEN (grammar = phrases + [unk], exact-match rule, per-command confidence/cooldown
  semantics, vocabulary check, silence re-fire) — the test only intercepts the ACTION of one command for 5 s; never two
  listeners; Tk thread never waits; no change to icons.py's mark/tray drawing or the V -> bars animation (user I66);
  v3-31..v3-36 behaviour unchanged; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74); tests use the
  REAL Vosk model with WAV fixtures (L69), never the real mic or real keys.
SCOPE: listener.py (a per-command test hold that reports instead of acting), controller.py (test session state, 5 s
  timeout, snapshot fields), window.py, the v3-35 icon module (mic + play icons), README.md (point 5 only),
  tests/test_v37_voice_test.py (new). Existing tests only where they pin the old "Test" button. Do NOT touch icons.py,
  settings.py (format), actions.py, global_hotkey.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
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
- L76 Commands tab has TWO surfaces: notice labels repainted in place from state vs `editor_list` rebuilt on render — put
  transient UI (Undo) on the right one. "Field is focused" is measurable only on a MAPPED toplevel. Pin a copied field
  with a value that differs from the default (e.g. a disabled command for Duplicate), or a dropped field passes. (v3-36)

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

**ITEM / TIER**
`v3-37-voice-test` · Tier 2 · KIND code · risk high · gate-effort high (feature item, not a regression: the current behaviour *is* the defect).

**SYMPTOM**
not reproduced as a failure — it is current product behaviour, measured by reading + running the tests that pin it:
- `py -3 -m pytest -q tests/test_actions_core.py -k "test_command"` → `2 passed … in 0.64s`; `tests/test_actions_ui.py:308` invokes the card's Test and asserts the runner was called at once (`calls == [("media","play_pause")]`) — no countdown, no focus switch.
- `controller._run_test_action` records only FAILURES (`controller.py:1669-1677`); the same test asserts `action_test_error is None` after a success → no success feedback exists.
- No per-command confidence can be obtained on demand: the only path that reports a confidence for one command is a real recognition (`ignored  low-confidence` → an Activity Recent row `LOW_CONFIDENCE_CHIP`, window.py:489).
- README claims confirmed: `README.md:46` "Press **Test** to run the action once."; `README.md:25-26` and `:108` "verifies its SHA-256 hash" unconditionally, while `updater.py:209` is `if expected is not None and digest.hexdigest().lower() != expected:`.

**ROOT CAUSE**
The card's single action button is wired to the *action* path, and that path is the only one the listener exposes — **MEASURED**:
- `window.py:248` `TEST_BUTTON = "Test"`; `:2465-2472` the button (`icon="check"`) → `window.py:3300-3309 test_command_clicked` → `controller.test_command` → `window-own thread vcv-action-test` → `actions.execute` **immediately** (`controller.py:1651-1668`).
- `listener.py:508-537 _accept` is the ONLY recognition consumer: exact match (`:516`), `conf = min(w["conf"])` (`:519`), cutoff (`:520-522`), apps (`:526-531`), cooldown (`:532-535`), action (`:536-537`). A hit is either acted on or `_ignore`d; nothing can *report* a confidence for one chosen command without acting. `_ignore` is also what writes the Recent row (`controller.py:1565-1579`), i.e. any existing-event-based test would still add history and spend cooldown.
- HYPOTHESIS (not measurable without a real key send): a game-scoped hotkey goes nowhere because `actions.execute` sends to the foreground window, which is our own window while the user clicks Test.
- The 5 s window needs the audio **block** clock, not a wall clock (`listener.py:81-83 LEVEL_SEC = 0.1 s`, precedent v3-20 at `:446-459`): a WAV fixture decodes ~46× faster than real time, so a wall-clock deadline is untestable (L49).

**INVESTIGATOR AGREEMENT**
single investigator

**PLAN + TEST RADIUS**
- `listener.py`: `Listener.__init__` gets `self._voice_test = None` (plain attribute, GIL-atomic write, never a lock → Tk never waits). `begin_voice_test(phrases)` (phrase + aliases as a tuple/set, plus `blocks_left = VOICE_TEST_BLOCKS = 50`, `heard = False`), `end_voice_test()`. In `_accept` insert **between :519 and :520** (before the cutoff, apps and cooldown): if a hold matches `result.get("text")` → put `{"type": "voice-test", "phrase": <spoken text>, "confidence": conf}` once (`heard = True`) and `return` — no `_run_action`, no `last_fire`, no `triggered`, no `ignored`. Decrement `blocks_left` in the level-block loop (`:421-430`); at 0 clear the hold and put `{"type": "voice-test-timeout"}` only if `not heard`. Every other command and every no-hold run is byte-identical (`_voice_test is None`).
- `controller.py`: session state under `_run_lock` — `begin_voice_test(command)` (ends any session first, snapshots `min_confidence`, arms the live `self._listener` via `getattr(listener, "begin_voice_test", None)`), `end_voice_test()`; `_handle` for the two new event kinds (ignore when no session); clear the session on `_stop_locked`/`_start_locked`/`apply_settings`; add `"voice_test"` to `snapshot()` (`:1701-1735`): `{phase: "listening"|"heard"|"timeout"|"no-listening", phrase, spoken, confidence, threshold}`. Step 3: if `listening` is False or `state == STATE_ERROR`/`reconnecting`, `begin_voice_test` stores the session as `no-listening` and the *successful* `_start_locked` arms it — the mic is only ever opened by the user's click (spec gap, see RISK).
- `ui_icons.py` (the v3-35 module, not `icons.py`): add `"mic"` and `"play"` to `NAMES` (`:37-38`) + `SHAPES` (`:55-79`), drawn with the existing `_stroke`/`_arc` (mic = capsule + yoke + stem, play = triangle) — same 24-unit grid (`design/ui-v3-refine.html:302-303`).
- `window.py`: constants `VOICE_TEST_BUTTON = "Test voice"`, `RUN_ACTION_BUTTON = "Run action"`, `VOICE_TEST_*` copy exactly as the item quotes it, `RUN_ACTION_STEPS = 3`, `RUN_ACTION_SENT_MS = 2000`. Card gains `entry["voice_test_button"]` (ACCENT_TEXT icon+label) and `entry["voice_test"]` (panel frame, `background=SURFACE_2`, `grid_remove`d; children: pulsing dot, head, body, gauge track+bar+threshold marker, verdict label, `_link_button` "Lower the threshold"/"Start listening"). Keep the `entry["test_button"]` key for the run button (now "Run action"). Paint from `snapshot()["voice_test"]` **in both `_render_editor` paths** (the rebuild *and* the early return at `:2252-2254`, like `_render_command_switches`) — a click never changes the structural key. `test_command_clicked` becomes the 3-tick countdown (`Pressing in 3…`/2…/1…) then `controller.test_command`; the new `controller.action_test_sent` (phrase) paints `"Sent Alt+C"` (via `widgets.hotkey_label`) or `"Sent " + actions.action_summary` for ~2 s. Cancel countdown/panel on `_on_tab_changed` (`:1939`, next to `_disarm_undo`), `_on_window_escape` (`:4193`, which must now act without `form_open`), editor open (`edit_command_clicked`/`_open_form`), a rebuild, and `close()`; the panel closes the controller session (`end_voice_test`). "Lower the threshold" = `edit_command_clicked(index)` then `self.more_open = True; self._paint_more_options()`. The pulse re-arms OUTSIDE the guarded pass and only while `phase == "listening"` (L70); `focus_rings.register_tree(self.editor_list)` at `:2308` already covers the new buttons (v3-34 ring).
- `README.md` (point 5 only): line 46 → Test voice / Run action copy; lines 25-26 and 108 → "…and, when the release lists one, verifies its SHA-256 hash".
- **REGRESSION**: `tests/test_v37_voice_test.py::test_V337_VOICE_TEST_REG_reports_confidence_without_acting` — run `py -3 -m pytest -q tests/test_v37_voice_test.py` from repo root, **level A** (direct `Listener` call, REAL model + `tests/fixtures/phrase.wav`+`other.wav`): after `begin_voice_test`, asst 1 `voice-test` event with `confidence == 1.0` (measured), sender never called for that command, no `triggered`/`ignored` row, `history == []`, `last_trigger is None`, the cooldown unspent (`phrase_twice.wav` → still no fire for it), and the OTHER command still fires `ctrl+f1` in the same run; plus `min_confidence=1.01` → the below-threshold report still arrives. Supporting level-B tests in the same file: panel copy/gauge/marker/verdict colours, "Lower the threshold" → editor + `more_open`, the no-listening panel, close on tab/Esc/editor, countdown text + cancel, `Sent Alt+C`. Fail-before: every new seam is reached with a `require()`/`constant()` helper (`tests/test_v36_undo_duplicate.py:74-86`) so the pre-fix run fails through `pytest.fail("… not built yet")`, never AttributeError/TypeError (L18/L75).
- Must stay green: the FULL suite (`TEST-CMD: py -3 -m pytest -q`, window.py radius) — in particular `test_listener.py`, `test_multi_command.py`, `test_command_aliases.py`, `test_silence_refire.py`, `test_app_filter.py`, `test_controller.py`, `test_activity.py`, `test_actions_core.py`, `test_logo_mark.py`, `test_packaging.py` (ui_icons already listed, `:19-30`), `test_suite_hygiene.py`. Updated pins (old "Test"): `tests/test_actions_ui.py:306,308,334,350` and `tests/test_v36_copy_icons.py:114,234,255`. The new file aliases `shared_root` (`tests/conftest.py:446`, no own CTk root) so `MAPPED_ROOT_MODULES` (`tests/test_suite_hygiene.py:18-22`) needs no entry — if the builder maps its own root instead, it MUST join that set (L74).

**ALTERNATIVES CONSIDERED**
- Derive the verdict from the existing `triggered`/`ignored` events + a controller-side filter: rejected — the action and the cooldown are already executed inside `listener._accept` (`:532-537`) before any event leaves the run, and the Recent row is written by the dispatcher from the same event, so nothing outside the listener can suppress them.
- A window-owned `after(5000)` deadline with a plain listener flag: rejected — the "nothing heard" path would need a real 5 s wait in tests, and a destroyed/hidden window would leave the hold armed (block clock is the v3-20 precedent, `listener.py:81`).
- A second recognizer/listener for the test: forbidden (one mic stream, one listener).

**RISK / BLAST RADIUS**
`listener._accept` is the frozen recognition path — the new branch must be a strict no-op when `_voice_test is None` (all existing listener/alias/refire/app-filter/cooldown tests are the pin). Match the hold by **phrase text, never object identity**: `editor_state()["commands"]` and the running listener's commands are different instances after a settings reload. Do NOT change: grammar (`phrases + [unk]`), exact-match rule, per-command confidence/cooldown, vocabulary check, silence re-fire, `icons.py`/mark+morph, `ui_theme` token values, `settings.py` format, `actions.py`, `global_hotkey.py`, `tray.py`, `widgets.py` (not in scope — the gauge lives in window.py). Two behaviour notes to accept: (a) a phrase spoken in the last 0.5 s recognizer chunk of the window is reported after the hold expired → it then fires normally (correct, but the panel may say "Nothing heard"); (b) a timing-dependent pulse must keep one live `after` job only. Known spec gaps I resolved: mic-error/reconnecting = `listening` False → the "Turn on Listening …" panel; a successful "Start listening" arms the pending session (the click, not the app, opens the mic). Known gap I did NOT resolve: a switched-OFF command is absent from the running grammar (`listener._known_commands`), so its voice test can only ever end in "Nothing heard. Check the microphone…", which is misleading.

**QUESTION FOR ARCHITECT**
What should "Test voice" do on a card whose switch is OFF (its phrase is not in the running listener's grammar, so a real test can only report "Nothing heard") — disable the button with a reason line ("Turn this command on to test it"), or keep it and show the misleading microphone message?

## LESSONS PROPOSED
- [project] Every WAV fixture decodes at confidence **1.0** on a 2-command grammar (measured: phrase.wav/other.wav/phrase_twice.wav all 1.0), so a below-threshold case needs `min_confidence > 1.0` (pattern `tests/test_multi_command.py:141` uses 1.01); a 0.95 threshold can never be under-cut.
- [project] A per-card transient panel must be painted on BOTH `_render_editor` paths (the rebuild and the early return at `window.py:2252-2254`, like `_render_command_switches`): a click changes no structural key, so a rebuild-only paint shows the panel only after an unrelated edit (L76).
- [project] README line numbers in item text go stale within one item (v3-35b recorded "88 lines", the file is 115 now): cite grep-able copy (`Press **Test**`, `verifies its SHA-256 hash`), never a line number.

## Gate 1 decision (Architect)

APPROVE — plan and full-suite test radius are sound; apply the binding notes below.

Notes for builder and auditor:

1. **Disabled command (`not command.enabled`) — answer to Question for Architect:**
   Keep the `"Test voice"` button enabled (same pattern as Listening OFF in requirement 3, no extra clutter on disabled cards). In `controller.begin_voice_test(command)`, check `not command.enabled` first: do NOT arm a listener hold; store `phase="disabled"` for that command's phrase and show the inline panel with `"Turn this command on to test it."` (`MUTED`, no pulsing dot, no gauge, no `"Start listening"` link). Never let a disabled command fall through to the misleading `"Nothing heard. Check the microphone or speak closer."` message.

2. **`listener.py` voice-test hold — clear on match, expire AFTER `_accept`, and add a session `token`:**
   - **Clear immediately on match:** When `_accept` matches the active hold, emit `{"type": "voice-test", "token": hold["token"], "phrase": spoken, "confidence": conf}` and clear `self._voice_test = None` (only if `self._voice_test is hold`) before returning. Do NOT keep the hold alive with `heard=True` until `blocks_left == 0`: once heard, the test is finished (`Test finished`) and normal recognition must resume immediately instead of swallowing subsequent speech.
   - **Proving unspent cooldown in the REGRESSION test:** Because the hold clears on the first match without touching `last_fire`, running `phrase_twice.wav` under a voice test intercepts the first `"discord clip that"` (emits `voice-test`, no fire, no `triggered`/`ignored`) and lets the SECOND `"discord clip that"` (~1.5 s later, inside the 3 s cooldown) **fire** `alt+c` — which directly proves the voice test consumed no cooldown. Also pin the single-utterance `phrase.wav` + `other.wav` case (0 fires for the tested command, `ctrl+f1` fires for the other command, `history == []`, `last_trigger is None`), an alias match, a `min_confidence=1.01` below-threshold report, and a 50-block timeout (`voice-test-timeout`).
   - **Expire `blocks_left` AFTER the `chunk_tail` / `_accept` loop:** Count the `LEVEL_BYTES` blocks processed in the iteration, run `chunk_tail` → `_accept`, and only THEN decrement `hold["blocks_left"]` and (if `<= 0` and `self._voice_test is hold`) clear `self._voice_test = None` and emit `{"type": "voice-test-timeout", "token": hold["token"]}`. That prevents a phrase spoken in the final 0.5 s chunk of the 5 s window from timing out before `_accept` sees it and firing accidentally.
   - **Monotonic session `token`:** Pass a monotonic integer `token` from `controller` into `listener.begin_voice_test(phrases, token=token)` and echo it on both `voice-test` and `voice-test-timeout`. `controller._handle` ignores any event whose `token` does not match the active session, preventing a queued timeout/result from a prior or cancelled test from corrupting a new one.

3. **`controller.py` lifecycle transitions (resolving the `_start_locked` wording):**
   - `_stop_locked`, `_note_end`, and `apply_settings`: clear any active voice-test session (and call `end_voice_test()` on a live listener).
   - `_handle` for `"error"`: if an active voice-test session is in `phase == "listening"`, transition it to `phase == "no-listening"` (or clear it) so the panel never hangs on `"Say … now"` after a microphone error.
   - `_start_locked`: under `_run_lock` BEFORE `thread.start()`, if there is a pending `phase == "no-listening"` voice-test session AND that command is still present and `enabled` in `config.commands`, assign a fresh `token`, transition it to `phase == "listening"`, and arm `listener.begin_voice_test(phrases, token=token)` on the new listener; otherwise clear the voice-test session.

4. **`window.py` details (`Run action` countdown, labels, gauge, pulse, Esc):**
   - Use `"+".join(widgets.hotkey_label(command.hotkey))` for hotkey `"Sent ..."` labels (`widgets.hotkey_label` returns a `list[str]`, not a `str`), and `actions.action_summary(command)` for non-hotkey actions.
   - Expose `RUN_ACTION_STEP_MS = 1000` (default 1 s) as an instance attribute/constant so `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, and `tests/test_v37_voice_test.py` can run without 3-second real sleeps or flakes.
   - Enforce at most one active countdown at a time; cancel without firing on Esc, tab change, editor open, rebuild, or `close()`; clicking `"Run action"` clears `action_test_message` immediately (preserving existing error-clear tests); only paint `"Sent …"` on success (a failure restores `"Run action"` + play icon and shows the v3-35 card-local error).
   - Clamp gauge bar fill and threshold marker position to `[0.0, 1.0]` so test commands with `min_confidence > 1.0` (e.g., `1.01`) render cleanly inside the track, while comparing raw `confidence >= threshold` for the verdict.
   - Use curly quotes `\u201c...\u201d` consistently with `window.py` (`UNDO_DELETED`, card phrases) and `design/ui-v3-refine.html`, and report the actual `spoken` phrase (primary or alias) in `Heard “{spoken}” at …`.
   - Keep at most ONE live pulse `after` job, re-armed outside the guarded pass only while `phase == "listening"`, and cancel it on phase exit / panel close / `close()`.
   - Remember `confirm_row` `columnspan` in `actions_row` must cover all action columns once `"Test voice"` + spacer are added.

5. **Scope & guards check:**
   - Do NOT touch `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py` token values, `CLAUDE.md`, or `.forge/**`.
   - Update `README.md` for point 5 only (the `"Press **Test**"` step and both SHA-256 claims in `## Update` and `## Privacy` to qualify `"when the release lists one"`).
   - Keep `tests/test_v37_voice_test.py` aliasing `shared_root` (if it ever maps its own root, add it to `MAPPED_ROOT_MODULES` in `tests/test_suite_hygiene.py`).

## Continue

A previous builder attempt timed out or stalled. Its commits are already on the branch — read them, verify they work, and continue from there; do not redo them:

64ed845 fix(listener): hold one command's phrase for a 5 s voice-test report

Its uncommitted leftovers were set aside by the runner; do not look for or use any git stash.