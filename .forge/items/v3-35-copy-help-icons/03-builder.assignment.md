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

ITEM: v3-35-copy-help-icons — plain, consistent copy; drawn icons with text labels; card-local test errors; a help link; a low-confidence row that leads to the fix (Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 2, 3, 7)
SYMPTOM (Impeccable critique 2026-12-12):
F18 (P2) Command card actions mix a glyph "✎" and an emoji "🗑" (Segoe emoji fallback, other weight) with a text "Test";
   all muted, no labels or tooltips (window.py ~2120-2142).
F22 (P2) A Recent "Low confidence" row shows "84%" but not the command's threshold, and offers no way to fix it.
F24 (P2) Card meta jargon and spacing: "90% min", "Auto-refire: 3s silence" vs "3 s cooldown".
F25 (P2) Notice constants start in lower case (THEME_NOT_SAVED, SETTINGS_EXPORTED, MIC_REFRESHED, PAUSE_*, SOUND_* …).
F26 (P2) An action Test failure shows raw "action: <exception>" in the tab notice below all cards, far from the card.
F27 (P2) No help or "how it works" anywhere.
F28 (P2) The header master switch has no label; "Listening" appears only as the title when on.
F29 (P3) Sound subtitle says "A short click", but the cue is a two-note chime.
F34 (P3) The mic refresh "↻" is icon-only with no tooltip.
EXPECTED (match the mockup copy):
1. Card actions: drawn line icons (one stroke weight, rendered like icons.py renders the mark: PIL -> CTkImage, light
   and dark variants) WITH text labels: "Edit", "Delete" (and the existing Test, which v3-37 turns into "Test voice";
   keep its current behaviour here). Delete hover uses BAD_TEXT. No emoji or unicode glyphs as icons anywhere in the
   window (refresh, chevrons, card actions) (F18, F34: the refresh button gets an icon + a tooltip "Refresh the
   microphone list").
2. A small reusable tooltip (hover ~500 ms delay, Toplevel overrideredirect, theme colours, hides on leave/click/window
   hide) used for icon-only controls (F34) — must never steal focus.
3. Recent low-confidence row: chip text "84% · needs 90%" (that command's threshold); clicking the row opens that
   command's editor on the Commands tab (F22). Rows for deleted commands show the chip without the link.
4. Card meta: "fires at 90%+" and "3 s cooldown"; badges "Only in Wow.exe", "Repeats after 3 s silence"; one spacing
   style ("3 s") everywhere (F24).
5. Every user-facing message constant starts with a capital letter (sentence case) (F25).
6. An action Test failure shows a plain message ("Could not start <target>: file not found" style) in a label under THAT
   card; the raw exception goes to error_log (v3-30) (F26).
7. Commands tab lead line under the header: "Only these phrases are recognised. Any other speech, in any language, is
   ignored." About gains a row "Help — How it works and FAQ" with a link "Open on GitHub" to the repo README
   (https://github.com/LRGEX/Voice-Commands#readme), opened with the default browser (F27).
8. Header switch carries the visible label "Listening" (left of the track) in both states (F28).
9. Sound subtitle: "A short chime when a command fires" (F29).
GUARDS: no change to icons.py's existing mark/tray drawing or the V -> bars animation (user I66) — new action icons go in
  a NEW function or module; v3-31..v3-34 behaviour unchanged (incl. keyboard focus rings on the new buttons); recognition
  logic frozen. A new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, widgets.py, a new small icon module (e.g. ui_icons.py) if needed, controller.py (only to carry the
  per-command test error to the window, if needed), self_test.py + tests/test_packaging.py (registration only, L63),
  tests/test_v36_copy_icons.py (new). Existing tests only where they pin old copy. Do NOT touch icons.py, listener.py,
  settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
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

## ITEM / TIER
`v3-35-copy-help-icons` — Tier 1, KIND code (Impeccable F18, F22, F24–F29, F34).

## SYMPTOM
Not re-rendered (the critique's screenshots are the source). Every claim below was measured in the tree at HEAD `cdee020`. Baseline run: `py -3 -m pytest -q tests/test_commands_cards.py` → `10 passed … in 27.35s` (the old-copy pins are live).

## ROOT CAUSE
- **F18/F34 — glyph fallbacks (MEASURED).** `window.py:2321` `text="\u270e"` and `:2328` `text="\U0001f5d1"` (card Edit/Delete), `:1406` `text="\u21bb"` (mic refresh, icon-only, no tooltip), `:156-157` `MORE_OPTIONS_CLOSED/OPEN = "\u25b8/\u25be  More options"`, also `:4964` `"\u2713"` banner badge and `:4996` `"\u2715"` banner dismiss. Font measurement (fontTools 4.63.0, `getBestCmap`): `segoeui.ttf` **and** `segoeuib.ttf` contain **none** of U+270E, U+1F5D1, U+21BB, U+25B8, U+25BE, U+2713, U+2715; `seguiemj.ttf` (Segoe UI Emoji — colour font) contains **all seven**. So Tk renders every "icon" from a different font (mixed weight; the wastebasket as a colour emoji) → the F18/F34 defect is the fallback itself. No icon renderer for strokes exists: `icons.py` draws only the mark (`draw_mark`/`mark`/`write_ico`, filled rounded body + cut-out strokes); nothing for line icons, no `Tooltip` anywhere (`grep -n "Toplevel\|tooltip" window.py widgets.py` → nothing).
- **F22 (MEASURED).** `window.py:5343` paints the row's `%` from `entry["confidence"]` only; the chip is `_row_outcome` (`:5352-5364`) → `"Low confidence"`. `controller._remember` (`controller.py:1645-1651`) stores `time, phrase, hotkey, confidence, outcome, action_type, action_label, auto_refire` — **no threshold**. `_build_recent_row` (`:5243-5296`) binds no `<Button-1>`, so a row is inert. The threshold *is* available: `snapshot()["commands"]` (`controller.py:1680`) — no listener/controller change needed.
- **F24 (MEASURED).** `window.py:2210` `f"{…}% min"`, `:185` `REFIRE_BADGE = "Auto-refire: {delay:g}s silence"`, `:181` `APPS_BADGE_PREFIX = "Only in: "` — while `MORE_SUMMARY` (`:158`) already reads `"· fires at {percent}%+ · {cooldown} s cooldown · any app"`.
- **F25 (MEASURED).** 23 sentence constants start lowercase: `CHECKING_MODEL, MODEL_FAILED, VOCABULARY_WARNING` (`:144-146`), the 4 `THEME_*`/4 `SOUND_*`/5 `PAUSE_*` (`:360-437`), `SETTINGS_EXPORTED/IMPORTED/EXPORT_FAILED/IMPORT_FAILED` (`:392-396`), `MIC_REFRESHED`, `MIC_UNREADABLE` (`:494-495`), `COOLDOWN_EXTRA` (`:172`), plus inline `"unknown error"` (`:5836`).
- **F26 (MEASURED).** `controller.py:1642` `self.action_test_error = f"action: {exc}"` → `window.py:3103-3127` appends it to the **tab** notice (`editor_notice_label`, row 3 of the scroller) — no card association, no `error_log` call (`error_log.log_exception` exists, `error_log.py:126-129`, and must be called inside the `except`).
- **F27/F28/F29 (MEASURED).** No Help row: About is `ABOUT_VERSION/MODEL/SETTINGS` + developer (`window.py:1657-1692`); no Commands lead line (`_build_editor` `:1235-1266`); the header switch is bare (`:1041-1049`, `text=""`); `SOUND_SUBTITLE = "A short click when a command fires"` (`:375`) while `sounds.py:39-41` `CUE_NOTES = ((660.0,0.075),(990.0,0.075))` = a two-note chime.

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
1. **`ui_icons.py` (new, L63 ×3):** `line_icon(name, size, colour)` → PIL image (24-unit viewBox, 1.8 stroke, `supersample=4` + LANCZOS, round caps — the technique `icons.py` already measures), names `pencil/trash/refresh/chevron_right/chevron_down`; module-level PIL cache. Register in `self_test._check_imports` (`:63-67`), `tests/test_packaging.py::PRODUCT_MODULES` + `LOCAL_MODULES`. `icons.py` untouched.
2. **`widgets.py`:** `Tooltip(spacing≈500 ms)` (one per window, plain `tkinter.Toplevel` + `overrideredirect(True)`, colours from `ui_theme`, `after` job cancelled on leave/click/`hide()`/`<Unmap>`; never `focus_force`). Card actions become `CTkButton(image=…, text="Edit"/"Delete", compound="left")` with `_WindowImage` light/dark variants (per-`(name,mode,size)` CTkImage cache, L68); Delete hover swaps text **and** image to `BAD_TEXT` via `button.bind("<Enter>/<Leave>", add="+")` (CTkButton.bind reaches canvas + text + image label, `ctk_button.py:572-581`); pin via the handler so a per-part `<Leave>` flicker cannot mask it. Chevrons/banner `✓`/`✕` swapped for drawn icons.
3. **Copy sweep (window.py only):** `"fires at 90%+"`, `"3 s cooldown"`, `"Repeats after {delay:g} s silence"`, `"Only in " + apps`, the 23 constants of F25 (leave the value/fragment constants `"any app"`, `"off"`, `"seconds"`, `"device {index} (legacy index)"` — they are not sentences), `SOUND_SUBTITLE = "A short chime when a command fires"`, `COMMANDS_LEAD`, `ABOUT_HELP_*` + `HELP_URL`, `listening_label` ("Listening", header column 2 rowspan 2, switch → column 3), Commands lead line inside the existing header frame (scroller rows unchanged).
4. **F22:** `_update_recent_row` looks the row's phrase up in `snapshot()["commands"]` → chip `"84% · needs 90%"`; add the threshold to the `_rendered["recent"]` key; bind `<Button-1>` on frame+labels (`cursor="hand2"`) → `show_commands_tab()` + `edit_command_clicked(index)`; no command → keep today's chip, no binding.
5. **F26:** `controller._run_test_action` → `error_log.log_exception("action test")`, store `action_test_phrase` + a plain sentence (`launch`+`FileNotFoundError` → `"Could not start <basename>: file not found"`; other `OSError` → `"…Windows refused to run it"`; `ValueError` → `"Could not run the action: the saved value is not valid"`; else `"Could not run the action (details are in the log)"`); window paints it in a new label at card row 5 and clears it on the next Test.

**REGRESSION:** `test_V336_REG_copy_icons_help_and_local_test_error` in new `tests/test_v36_copy_icons.py` — `py -3 -m pytest -q tests/test_v36_copy_icons.py` — **Level B** (real `StatusWindow` on `shared_root` + `windows` fixture + real `AppController`, injected `action_runner`/`open_url`; no own root → **no** `MAPPED_ROOT_MODULES` entry). Every new name is reached through `getattr`/`app_helpers.tray_module` in a `pytest.fail("… is not built yet")` guard (repo precedent `test_ui_shell.require_shell`), so the pre-fix run fails by **assertion**, never by a load error: Edit/Delete `cget("text")` ≠ `"Edit"/"Delete"`, `cget("image") is None`, meta `"90% min"`, `"Auto-refire: 1.5s silence"`, `"Only in: "`, `"A short click…"`, `THEME_NOT_SAVED` lowercase, `listening_label is None`, chip `"Low confidence"`, no `<Button-1>` binding, and a failing Test still painting the tab notice.
**Must change in the same diff (they pin old copy/behaviour):** `tests/test_commands_cards.py:98`, `tests/test_window.py:116`, `tests/test_commands_v33_ui.py:142`, `tests/test_app_filter_ui.py:147,200`, `tests/test_settings_tab.py:115`, `tests/test_mic_picker.py:395,544,678,724`, `tests/test_import_export_settings.py:414`, `tests/test_commands_editor.py:320,661`, `tests/test_activity.py:558-575`, `tests/test_actions_ui.py:317-351`, `tests/test_actions_core.py:519-537`, `tests/test_v36_editor_keyboard.py:46-47`.
**Must stay green:** full suite (`py -3 -m pytest -q`) — window.py radius is the full suite (L71); specifically `test_v36_editor_keyboard` (focus rings on the new labelled buttons), `test_v36_layout`, `test_v36_state_cues`, `test_v36_contrast`, `test_activity`, `test_logo_mark` (I66 guard).

## ALTERNATIVES CONSIDERED
1. Bundle a symbol/icon TTF or use Segoe UI Symbol explicitly — Tk has no per-widget fallback control and a bundled font is a new asset + licence + PyInstaller data entry; the PIL path already exists in `icons.py`.
2. Keep the glyphs, add text labels only — leaves the measured F18 defect (emoji/symbol font, mixed weight) in place, and `listener.py`-free icon rendering costs nothing extra here.
3. Carry `min_confidence` in the history entry (controller `_remember` + listener event) — rejected: `listener.py` is frozen/out of scope and the current commands are already in `snapshot()`.

## RISK / BLAST RADIUS
Card width: three labelled action buttons + the toggle in one column squeeze the 480 px card — measure `phrase.winfo_width()` vs `winfo_reqwidth()`; header: the new switch label costs ~55 px, so re-measure `header_subtitle` (`wraplength=300` > free width ~279) and lower the wraplength if it clips. Hover on `CTkButton` fires `<Enter>/<Leave>` per part (canvas/label) — pin the guarded handler, not the raw event count. `error_log.log_exception` must stay inside the `except` (it reads `sys.exc_info()`); `action_test_error` changing from raw to plain text is a real behaviour change (two tests above). **Must NOT change:** `icons.py` output, the V→bars frames/morph, `listener.py`/`settings.py`/`ui_theme` token values, recognition, v3-31..v3-34 behaviour (focus rings, layout pins, accelerators, scrollbar), and the `Test` button's current action.

## QUESTION FOR ARCHITECT
The Help link target has no target: **no README has ever been committed** (`git ls-files` has none; `git log --all --diff-filter=A -- "README*"` is empty over 406 commits), so `https://github.com/LRGEX/Voice-Commands#readme` opens a repo page with an empty README. Should this item also add a minimal `README.md` (a docs path, no test), or should the Help row link somewhere else?

## LESSONS PROPOSED
- Segoe UI contains no icon glyphs: measured absent from `segoeui.ttf`/`segoeuib.ttf` (present in `seguiemj.ttf`, the colour emoji font): U+270E ✎, U+1F5D1 🗑, U+21BB ↻, U+25B8/U+25BE ▸▾, U+2713 ✓, U+2715 ✕. Any Tk text glyph from that set silently changes font — check `getBestCmap` before calling it an icon.
- This repo has never had a README (`git log --all --diff-filter=A -- "README*"` empty), so any in-app "help/readme" URL needs a shipped doc first.
- `CTkButton.bind()` binds its canvas **and** `_text_label`/`_image_label` (`ctk_button.py:572-581`), so one `<Enter>`/`<Leave>` pair reaches every part — and fires once per part, so a hover recolour needs an inside-the-button guard rather than a per-event toggle.

## Gate 1 decision (Architect)

APPROVE — plan covers all F18/F22/F24–F29/F34 requirements cleanly within scope and guards.

Notes for builder:
- **Help URL (answering Question for Architect):** Keep `https://github.com/LRGEX/Voice-Commands#readme` as specified in EXPECTED #7, and do not add `README.md` in this item (out of scope; the Architect will handle `README.md` before the next release). Use an injectable `open_url` seam defaulting to `actions._open_default_browser` so `tests/conftest.py`'s `no_real_action` guard covers it automatically.
- **`ui_icons.py` icon set:** Include `check` and `close` alongside `pencil`, `trash`, `refresh`, `chevron_right`, and `chevron_down` so the banner `✓`/`✕` glyphs (plan step 2) are also drawn icons.
- **Recent row pooling (F22):** Look up `entry["phrase"]` across both `cmd.phrase` and `cmd.aliases` (case-insensitive). Because Recent rows are updated in place, explicitly unbind `<Button-1>` and reset `cursor=""` whenever a row switches to a non-clickable state (fired or deleted command).
- **Card-local test error (F26):** Collapse the card row-5 error label with `grid_remove()` when empty so it takes no vertical space (consistent with v3-33 F11).
- **Tooltip lifecycle:** Cancel any pending `after` job and hide/clean up on `<Destroy>` as well as leave/click/`hide()`/`<Unmap>` so no `Toplevel` leaks on `shared_root` during tests.
- **Regression test name:** Prefer `test_V335_REG_copy_icons_help_and_local_test_error` to match item `v3-35`.