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

ITEM: v3-34-editor-keyboard — the command editor shows phrase + action first with the rest under "More options", every control has a visible keyboard focus ring, and the window has Esc/Enter/Ctrl+N/Ctrl+1-3 (Impeccable F4, F5, F23)
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; F4 "More options" confirmed with "Everything"; mockup design/ui-v3-refine.html scene 4 "Add command editor")
SYMPTOM (Impeccable critique 2026-12-12):
F4 (P1) The inline editor (window.py ~2226-2563) shows ~14 controls at once: phrase, action type, hotkey recorder + Clear
   + "Type it instead", confidence slider, cooldown stepper, only-in apps + "Pick running app", aliases, silence re-fire
   checkbox + delay, Cancel, Save. A first command needs only a phrase and an action.
F5 (P1) No visible focus ring on any CTk control (header switch, tab rail, card buttons/switches, editor fields); the
   hotkey recorders (editor and Settings › Pause hotkey) are CTkFrames bound only to <Button-1>, so Tab cannot reach or
   arm them.
F23 (P2) The window has no keyboard accelerators: no Esc to cancel the editor, no Enter to save, no Ctrl+N to add, no
   Ctrl+1/2/3 to switch tabs.
EXPECTED (match the mockup):
1. Editor order: Phrase (with its help/validation line) -> Action (type selector + its input: recorder / media / text /
   app + Browse / URL, with "Type it instead" for hotkeys) -> a "More options" disclosure button (chevron, ACCENT_TEXT)
   with a one-line summary of the hidden values when closed ("· fires at 90%+ · 3 s cooldown · any app") -> the hidden
   section: confidence, cooldown, only-in apps + "Pick running app", aliases, repeat-after-silence + delay ->
   right-aligned Cancel / Save.
2. "More options" starts OPEN when any hidden field differs from its default or has a validation error; otherwise
   CLOSED. Opening/closing never loses typed values, validation or the Save enabled state; a field error inside the
   hidden section opens it. Show/hide with grid()/grid_remove() (L64 pattern).
3. Focus: every focusable control (header switch, tab rail segments, card buttons and switches, editor fields and
   buttons, Settings controls) shows a visible 2 px ACCENT focus indicator on keyboard focus and removes it on focus out.
   The editor recorder and the Settings pause recorder get takefocus=1; Space or Enter on a focused recorder arms it
   exactly like a click (same code path, same Alt/F10 focus guard). Tab order follows the visual order.
4. Window keys (bound on the root, active only while the window is visible): Esc cancels an open editor (and disarms a
   recorder first if one is armed); Enter in an editor text entry = Save when Save is enabled (never while a recorder is
   armed — the key belongs to the recording); Ctrl+N opens a new command editor on the Commands tab; Ctrl+1/2/3 switch to
   Activity/Commands/Settings. None of these fire while a hotkey recorder is armed (it must record Ctrl+N etc. as a
   hotkey).
5. No global keyboard hook (CLAUDE.md, anti-cheat): only Tk bindings on the window. The global pause hotkey
   (RegisterHotKey) is unchanged.
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31..v3-33 behaviour,
  tokens and layout unchanged; the hotkey recorder's VK/modifier logic (v3-17) unchanged except the added keyboard
  arming; recognition logic frozen; the Tk thread never waits.
SCOPE: window.py, widgets.py, tests/test_v36_editor_keyboard.py (new). Existing tests only where they pin the old editor
  order or visibility. Do NOT touch icons.py, listener.py, controller.py, settings.py, global_hotkey.py, ui_theme.py token
  values, CLAUDE.md, or .forge/**.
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
- L73 Layout pins read LIVE geometry (`grid_bbox`, `winfo_x()+winfo_width()`), never configured `minsize`/`sticky`. A
  control column = widest control + the row's scaled padx; extra buttons go UNDER the control. Drive ScrollFrame's bar via
  `canvas.tk.call(canvas.cget("yscrollcommand"), a, b)`. "Every notice" = grep every *_notice/*message label writer. (v3-33)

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
v3-34-editor-keyboard — Tier 2, `risk: high`, GATE-EFFORT: high (F4, F5, F23)

SYMPTOM
Measured with a temp probe (real `StatusWindow` on the real `AppController`, injected Vosk model + listener seams, root withdrawn — the repo's own level-B harness; no listener, mic or key):
- F4 — open Add editor: **22 interactive descendants** (CTkEntry/Button/OptionMenu/Slider/CheckBox) on the card itself, **grid rows 0..30**: Phrase label/entry = rows 1-2, action = rows 4-5, then confidence slider row 12, cooldown stepper row 16, apps rows 18-21, aliases 23-25, re-fire 26-29 all gridded on open. `grep "More options"` over `*.py` → 0 hits.
- F5 — `cget -takefocus` = **'0'** on all 16 probed controls *and* on `listening_switch`, `tabs`, `sound_switch`, `theme_selector`; recorders are bare CTkFrames with only `<Button-1>` (window.py:3325, 3521) and `bind <space>/<Return>` = `''`. `grep "<FocusIn>"` in window.py + widgets.py → **0**; the only focus handlers in play are CustomTkinter's (`ctk_tk.py:81`, `ctk_entry.py:103`).
- F23 — `root.bind()` returns `''` for `<Escape>`, `<Return>`, `<Control-n>`, `<Control-Key-1/2/3>`; root keys today are only `<Map>/<Unmap>` (window.py:752-753) and the recorders' `<KeyPress>/<KeyRelease>` (3376-3382, 3553-3560).

ROOT CAUSE (all MEASURED)
1. **F4**: `_build_editor_card` (window.py:2370-2722) grids every field straight onto the card; there is no container and no disclosure state, so opening the editor always paints rows 0-30.
2. **F5, Tab**: Tk's `tk::FocusOK` returns 0 the moment `-takefocus` is 0, *before* any binding check (`tcl/tk8.6/focus.tcl:129-136`), and CTk leaves `-takefocus 0` on every outer Frame. Only `CTkEntry`'s inner `tkinter.Entry` (`_entry`, takefocus `''`) passes via its class Key bindings. After setting `-takefocus 1` on the targets, `tk_focusNext` walked **frame → inner entry → button label in creation order** (mapped off-screen root) — i.e. the fix is per-target takefocus, and `grid_remove`d fields drop out of Tab for free (`focus.tcl:143` requires `winfo viewable`).
3. **F5, ring**: no CTk class draws a focus cue (`ctk_entry.py:325-331` only touches the placeholder). Ring carriers measured: CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/Switch accept `border_width=2, border_color=ACCENT`; **CTkOptionMenu and CTkSegmentedButton reject `border_color` (ValueError)** — the type selector and the tab rail need another carrier (segment CTkButtons accept it, `SelectedTextSegmented._buttons_dict`).
4. **F23 trap**: keyboard bindings resolve **per bindtag, most specific sequence only**: with `root.bind("<Return>")` or `root.bind("<Control-Key-n>")` present, the recorder's `root.bind("<KeyPress>")` **never runs** for that key (measured on a mapped root) — so the accelerators must be unbound while a recorder is armed (both recorders already have symmetric `_bind_recorder`/`_unbind_recorder`). A binding on the focused widget's own tag runs *in addition* (entry `<Return>` then root `<Return>`, measured) — the clean route for "Enter in a text entry saves".
5. Measured for the ring dispatcher: a root-level `<FocusIn>/<FocusOut>` bound with `add="+"` **sees every focus change** in the window (inner entry, button label, frames) and keeps CTk's own handler (`ctk_tk.py:81`); a binding installed through `CTkFrame/CTkButton.bind` lands on the internal `_canvas`/label and never sees the frame's own focus event.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `window.py _build_editor_card`: move the 19 advanced widgets (confidence head/slider/problems/notice, cooldown label+stepper+problem, apps head/entry/picker/notice/problem, aliases+problem, re-fire checkbox + delay row + both problems) into **one** `self.more_frame`; add `self.more_options_button` (chevron + `ACCENT_TEXT`, summary `· fires at N%+ · X s cooldown · <apps|any app>`) between the action block and that frame; show/hide only the container via `grid()/grid_remove()` (L64), renumber rows inside it.
- Open state = instance attr (`self.more_open`), reset in `_close_form`/`_open_form` and in `_render_editor`'s attribute-nulling block (window.py:2065-2105, it rebuilds the card), re-applied in `_build_editor_card`; start CLOSED unless a hidden field ≠ its default (0.9 / 3 / "" / "" / False / 2) or a hidden problem label has text; `_update_form` (2993, already called after a build) recomputes the summary and forces open on a new hidden-field error, never auto-closes.
- `widgets.py`: one `focus_ring(...)` helper + one root `<FocusIn>/<FocusOut>` dispatcher (`add="+"`, registered per focus target) that applies `border_width=2/border_color=ACCENT` and restores the exact baseline; set `-takefocus 1` on the real target per class (`CTkEntry._entry`; `CTkButton/CTkOptionMenu/CTkCheckBox._text_label`; `CTkSlider/Switch._canvas`; the recorder frames and the segment CTkButtons' frames). Recorder frames: bind `<space>/<Return>` on their own path (base `tkinter.Frame.bind`) → `start_recording()`/`start_pause_recording()` (the click path, Alt/F10 guard untouched). CTkOptionMenu/tab rail: ring on the enclosing frame / segment button (border_color refused).
- `window.py`: bind Esc / Ctrl+N / Ctrl+1-3 on the root with `add="+"`, each guarded by `self._visible` (window.py:918/927); Esc = disarm an armed recorder and stop, else `form_cancel_clicked()`; Ctrl+N = `show_commands_tab()` + `add_command_clicked()` (Add's guard at 3183-3187 stands); Ctrl+1/2/3 = `tabs.set(label)` **then** `_on_tab_changed(name)` (the segmented `set()` does not run the command, window.py:1751-1752). Enter: bind `<Return>` on the editor's text entries only (`CTkEntry.bind` forwards to `_entry`, add enforced), save when `form_save_button` is `normal`. Unbind the four root accelerators in `_bind_recorder`/`_bind_pause_recorder`, rebind in `_unbind_recorder`/`_unbind_pause_recorder`.
- REGRESSION: `tests/test_v36_editor_keyboard.py::test_V336_REG_editor_more_options_focus_and_keys`, level B (real `StatusWindow` on `shared_root`, injected model/seams like `tests/test_v36_layout.py`); run `py -3 -m pytest -q tests/test_v36_editor_keyboard.py`. Fails pre-fix by assertion on pre-existing observables: `getattr(window, "more_options_button", None) is None`, `window.recorder_field.cget("takefocus") == "0"`, `window.root.bind("<Escape>") == ""`, hidden-field `grid_info()` non-empty on open.
- Keep green: the **full suite** (`py -3 -m pytest -q`; L71 — 41/49 files build the window), especially `test_v36_layout` (F12/F40 editor rows), `test_v36_state_cues` (F35 card border flash), `test_commands_recorder`, `test_pause_hotkey_recorder`, `test_hotkey_recorder_keys` (root `<KeyPress>` capture on a mapped root), `test_commands_editor`, `test_commands_cards`, `test_actions_ui`, `test_app_filter_ui`, `test_commands_v33_ui`, `test_window_switch_ring`, `test_logo_mark`.

ALTERNATIVES CONSIDERED
- Bind Ctrl+1-3/Esc on the editor's widgets instead of the root — rejected: they must fire with focus anywhere in the window, only the toplevel tag has that reach; kept for Enter only, where the item itself says "in an editor text entry" (measured: an entry-tag binding runs in addition, so it cannot shadow the recorder).
- Hide the advanced fields by not building them / rebuilding the card — rejected: `_render_editor` rebuilds destroy the focused entry mid-keystroke and drop typed values; L64's `grid_remove()` is the project pattern and free Tab-skipping.
- Draw every ring as a canvas rectangle — rejected: bigger per-class change; `border_width`/`border_color` covers 6 of 8 classes (measured), the two exceptions need one carrier each.

RISK / BLAST RADIUS
- The card is rebuilt on a structural-key change (window.py:2065): `more_open` and the new attributes must be reset there (a stale reference otherwise) and re-applied in the builder, or an open section collapses on a type-instead/apply rebuild.
- `test_window_switch_ring.py:183` asserts **no `border_parts` item** on the switch canvas: the switch ring must restore `border_width` 0 exactly on focus out (the new test is the only thing that focuses it).
- The F35 flash pin (`test_v36_state_cues.py:296-303`, `border_width` 1 + ACCENT → 0 + BORDER) must not be reused for card focus rings.
- `grid_info()` assertions on the picker frame / delay row (`test_app_filter_ui.py:273-339`, `test_commands_v33_ui.py:160-184`) keep passing because `grid_info` is parent-relative — a builder must not "fix" them to `winfo_ismapped`.
- Must NOT change: `icons.py`, the header mark frames/morph (`test_logo_mark`), the recorder VK/modifier logic (v3-17), recognition, the `RegisterHotKey` pause hotkey, token values, and the Tk thread must never wait.

QUESTION FOR ARCHITECT
Ctrl+N while an editor is already open: the Add button refuses (`form_open`, window.py:3184-3187) but the mockup's `openEditor()` closes the current editor first — which behaviour should the item (and its new test) pin?

## LESSONS PROPOSED
- Tk resolves keyboard bindings per bindtag and runs **only the most specific sequence**: a root `<Return>`/`<Control-Key-n>` makes a root `<KeyPress>` capture (the recorder) never fire — unbind accelerators while recording. (mapped-root measurement)
- Every CTk widget reports `-takefocus 0` on its outer Frame; `tk::FocusOK` (`tk8.6/focus.tcl:129`) returns before the binding check, so Tab only ever reaches `CTkEntry._entry` — reachability needs `-takefocus 1` on the specific inner target.
- A root `<FocusIn>/<FocusOut>` with `add="+"` sees every focus change in the window (inner entries, button labels, frames); `CTkFrame/CTkButton.bind` forwards to the internal `_canvas`/label and never sees the frame's own focus event.
- CTkOptionMenu and CTkSegmentedButton refuse `border_color` (ValueError); CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/Switch accept `border_width` + `border_color`.
- `grid_remove`d widgets are skipped by Tab for free (`focus.tcl:143` requires `winfo viewable`).

## Gate 1 decision (Architect)

APPROVE — solid measured plan and full-suite test radius; follow the notes below to avoid six Tk/CTk traps.

Notes for builder:
1. **Question (Ctrl+N while an editor is already open):** Keep `add_command_clicked()`'s existing `form_open` guard: `Ctrl+N` switches to Commands (`show_commands_tab()`) and calls `add_command_clicked()`, so an already-open editor is shown rather than silently discarding unsaved edits (matching the disabled Add button). Pin this behaviour in `tests/test_v36_editor_keyboard.py`.
2. **F4 `self.more_open` across rebuilds:** Do NOT reset `self.more_open` inside `_render_editor`'s attribute-nulling block (`window.py:2065-2105`). Null only the destroyed widget references (`self.more_frame`, `self.more_options_button`, summary label if separate) there; compute/set `self.more_open` in `_open_form()` and reset it to `False` in `_close_form()`. That way a structural rebuild while open (e.g., clicking "Type it instead" / "Record instead") preserves the user's open/closed state.
3. **F4 hidden-field error check (do NOT check label `.cget("text")`):** `cooldown_problem_label`, `confidence_problem_label`, `apps_problem_label`, and `aliases_problem_label` display `ui_theme.FAINT` help text even when valid (`window.py:3050-3074`). Check the actual error condition (non-empty validation/vocabulary error strings for hidden fields, or non-empty `_stored_confidence_note`), never non-empty label text. Hide the one-line summary text while `self.more_open` is True (show it only when closed, matching the spec/mockup).
4. **F23 `shared_root` binding cleanup (critical):** `tests/app_helpers.py:discard_window` destroys `root`'s children without calling `window.close()` and without clearing `root.bind(...)`. Unbind every root-level binding installed by this item (`<Escape>`, `<Control-n>`, `<Control-N>`, `<Control-Key-1/2/3>`, `<FocusIn>`, `<FocusOut>`) in BOTH `close()` AND a `<Destroy>` binding on `self.body` (the same pattern `self.recent_frame` uses at `window.py:1157`), and guard against rebinding accelerators when `self._closed` is True or while either recorder is armed. Otherwise a discarded test window's `<Control-n>`/`<Escape>` stays on `shared_root` and blocks the next window's recorder `<KeyPress>`.
5. **F5 recorder Space/Enter arming vs recording Space/Enter:** Bind `<space>` and `<Return>` on the recorder frame's own path (`tkinter.Frame.bind`). When the recorder is NOT armed (and no Ctrl/Alt modifier is held), call `start_recording()` / `start_pause_recording()` and return `"break"` so the arming keypress is not immediately captured as the hotkey. When the recorder IS already armed, return `None` (NOT `"break"`) so the keypress continues to `root`'s `<KeyPress>` binding and Space / Enter remain recordable as hotkeys.
6. **F5 dynamic segments & `widgets.Switch` ring safety:**
   - `self.tabs.configure(values=...)` (called by `_sync_commands_tab`) destroys and recreates every segment `CTkButton`. Re-apply `takefocus=1` and focus-ring registration whenever `SelectedTextSegmented` rebuilds its segments (e.g., inside `SelectedTextSegmented._create_button`), and prune/guard destroyed widgets on `<FocusOut>`.
   - Verify on the real `widgets.Switch` that after focusing and blurring a switch, `tests/test_window_switch_ring.py::assert_ring` (including `not canvas.find_withtag("border_parts")`) still passes; if CTk leaves `border_parts` behind on `border_width=0`, clear/avoid it cleanly.
   - Bind `<Control-n>` and `<Control-N>` (both cases), and bind `<Return>` + `<KP_Enter>` on all 10 editor text entries (`phrase_entry`, `hotkey_entry`, `action_text_entry`, `action_path_entry`, `action_args_entry`, `action_url_entry`, `cooldown_entry`, `apps_entry`, `aliases_entry`, `silence_delay_entry`), guarded by `self._visible and self.form_open and not self.recording and not self.pause_recording` and `form_save_button.cget("state") == "normal"`. Also add `aliases_entry` and `silence_delay_entry` to `_set_form_fields_enabled` so keys never leak into them while recording.
7. **Library citations & test hygiene:** Cite the installed `customtkinter` / `tkinter` paths for any new internal attributes/methods used (per standing anti-hallucination rule), reuse `shared_root` in `tests/test_v36_editor_keyboard.py` (L68), and pin every requirement (More options open/closed/summary/error-expand/preserve-on-toggle, focus ring on/off across controls incl. rebuilt tab segments and switch restore, Tab reachability + Space/Enter arming + recording Space/Enter + recording Ctrl+N/Esc, and Esc/Enter/Ctrl+N/Ctrl+1-3 visible-only & inactive while armed).

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — does it fix the item?

**F4 (editor order + "More options"): PASS at code level.** `window.py:2619-2634` builds the disclosure, summary and the one container; `2831-2892` computes defaults/summary and toggles with `grid()/grid_remove()`; `3271-3276` opens on any hidden-field problem (`confidence/cooldown/apps/alias/refire/delay` + stored-confidence note), never closes a user-opened section; `3332`/`3341` set `more_open` in `_open_form`/`_close_form` only, so `_render_editor` (`2117-2120`) keeps it across a rebuild; summary text hidden while open (`2884`). Order pinned by test (`test_v36_editor_keyboard.py:293-297`).

**F5 (focus ring + recorder keys): PASS at code level.** `widgets.py` `focus_target`/`FocusRings.register`/`register_tree`/`_entry_for` implement one root `<FocusIn>/<FocusOut>` dispatcher with baseline restore and stale-path/identity guard; `SelectedTextSegmented._create_button` re-registers rebuilt segments; `window.py:3699-3711` carrier for the CTk widgets that reject `border_color`; `3713-3750` arm keys bound on the recorder frame's own tag, returning `None` while armed (recordable). Recorder/pause recorder takefocus proven (`test:390`, `:535`).

**F23: PASS at code level.** `3754-3852`: Esc/Ctrl+n/Ctrl+N/Ctrl+1-3 on the root, gated by `_visible`; recorders unbind them on arm (`3557-3560`, `3893`) and rebind on disarm (`3575`); Enter on all 10 entries (`2806-2811`, `3840`); cleanup in `close()` (`968-970`) and `_on_body_destroy` (`784`, `3799-3811`). Guards untouched (only 3 files in the diff; icons/header/animation, recorder VK logic, tokens unchanged).

**But the deliverable is not shippable: the project's own suite fails.**

## Test commands + results
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **9 passed** (46.23 s).
- targeted neighbouring suites (`test_window_switch_ring, test_commands_editor, test_commands_recorder, test_commands_v33_ui, test_v36_layout, test_v36_state_cues`) → **48 passed** (130 s).
- **`py -3 -m pytest -q` (the item's TEST-CMD) → 1 failed, 632 passed, 2 skipped, 884.76 s.**
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → **1 failed** (0.69 s).

## Test-quality note
Fakes model real seams (`FakeHotkey` honours `start()->(bool, msg)`; `SilentPlayer`), no accept-anything external fake; the real `StatusWindow`/`AppController` + real Tk events are level B (not a level-C program run), so no `E2E because` is needed. Fail-before is per-test: all 9 tests fail at `df59e2c9` (`06-failbefore.result.md`), the REG test at the F4 assertion and the F5/F23 tests at their own observables. Coverage gaps (minor): the mic/media menu **carrier** rings and the pause recorder's Esc are untested; `more_open` across a tab switch (as opposed to a structural rebuild) is unpinned; Ctrl+Space on an idle recorder is a silent no-op (the modifier guard) with no test.

## Q2 — findings

**blocker — the full suite fails on the project's own static guard.** `tests/test_v36_editor_keyboard.py:57` calls `app_helpers.tk_root()`, i.e. it creates a **19th Tcl root**, which `tests/test_suite_hygiene.py:18-22,36-44` forbids for every module except the three documented recorder modules. The module is the only offender (`test_suite_hygiene.py` is unchanged by the diff; the file does not exist at `df59e2c9`, so the guard passed pre-fix). This is exactly the flake class the guard exists for, and it also contradicts gate note 7 ("reuse `shared_root` … (L68)"). Fix needs either the session `shared_root` or an explicit `MAPPED_ROOT_MODULES` entry with its reason — the latter edits an existing test outside the item's stated SCOPE, so the Architect must widen the note.

**minor — test-time cost.** 9 fresh windows/controllers (~46 s of the file's 46 s) instead of a module-scoped window (L68 / gate note 7); the suite is now 884.76 s against the 560 s budget (825 s was already recorded at `df59e2c9`).

**minor — unverified ring surfaces.** The two new carrier frames for `mic_menu` (`window.py:1390-1401`) and `media_key_menu` (`2536-2544`) are registered but no test focuses them, so "every control has a ring" is proven only for the action menu.

## LESSONS PROPOSED
- A new test module that genuinely needs a mapped root must also join `MAPPED_ROOT_MODULES` (tests/test_suite_hygiene.py:18), or the static guard turns the full suite red; reusing `shared_root` (L27/L56) is the alternative. Evidence: v3-34 `app_helpers.tk_root()` → `V3_18_SUITE_REG` fail.
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` alone passing is not evidence for a window.py item: L71's radius is the full suite, and this item's only red test lives outside its own file.

VERDICT: REJECT: new tests/test_v36_editor_keyboard.py creates its own Tk root, failing tests/test_suite_hygiene.py (full suite 1 failed, 632 passed) — needs shared_root or a documented MAPPED_ROOT_MODULES entry; also 46 s of fresh-window bloat.

Reason: audit REJECT: the item's TEST-CMD fails — new tests/test_v36_editor_keyboard.py builds its own CTk root and is missing from MAPPED_ROOT_MODULES (test_V3_18_SUITE_REG; full suite 1 failed / 632 passed)

## Continue

A previous builder attempt timed out or stalled. Its commits are already on the branch — read them, verify they work, and continue from there; do not redo them:

5b28dce fix(window): hand the keyboard to More options when the section collapses
db5e1df test(window): borrow the session root and reuse one window (v3-34 audit r1)

Its uncommitted leftovers were set aside by the runner; do not look for or use any git stash.