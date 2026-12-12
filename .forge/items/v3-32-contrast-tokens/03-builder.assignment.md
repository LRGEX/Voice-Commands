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

ITEM: v3-32-contrast-tokens — every text and button label meets WCAG AA in both themes, and the selected tab/segment reads by text, not only by fill (Impeccable F6, F7, F19, F20, F37)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; values from the mockup design/ui-v3-refine.html, measured by the Architect)
SYMPTOM (measured with the WCAG 2.x relative-luminance formula from ui_theme.py, 2026-12-12):
F6 (P1) FAINT text fails AA in both themes: light #8a919c on SURFACE #ffffff = 3.18:1; dark #6b7280 on #1c1f26 = 3.41:1.
   FAINT is a text_color in 18 places (window.py/widgets.py: empty states, captions, field help, Recent time, counts).
F7 (P1) Light theme semantic colours used as TEXT fail: OK #35c97a on #ffffff = 2.15:1, WARN #f2b13e = 1.89:1,
   BAD #ef5d5d = 3.28:1, ACCENT #4c9eff = 2.75:1 (OK/WARN/BAD/ACCENT used as text_color 2/3/7/3 times). Dark passes.
F20 (P2) Primary buttons (Add command, form Save, Update, Start listening) draw white text on ACCENT #4c9eff = 2.75:1.
F19 (P2) The tab rail's selected tab uses the same MUTED text as the others; selection shows only by a ~1.4:1 fill.
F37 (P3) The Appearance segmented selector has the same selected-state problem.
EXPECTED (values measured; keep them unless a measurement shows a better one):
1. FAINT becomes ("#646a77", "#8b93a1"): >= 4.5:1 on WIN, SURFACE and SURFACE_2 in its theme (light 5.3 / 4.9 / 4.6;
   dark 5.33 / 5.79 / 4.76 measured on SURFACE / WIN / SURFACE_2).
2. New text tokens in ui_theme.py, (light, dark): OK_TEXT ("#187a43", "#35c97a"), WARN_TEXT ("#8f5c00", "#f2b13e"),
   BAD_TEXT ("#c0392b", "#ef5d5d"), ACCENT_TEXT ("#1f6fd6", "#4c9eff"). Every place that uses OK/WARN/BAD/ACCENT as a
   TEXT colour (CTkLabel/CTkButton text_color, link-style buttons) uses the *_TEXT token instead. Fills, meters, chips'
   backgrounds, switch tracks, banners' borders and the mark keep the bright values.
3. New PRIMARY ("#2f6fd1", "#2f6fd1") with hover PRIMARY_HOVER ("#2a66c4", ...): white text 4.87:1. Every primary
   CTkButton fg_color that is ACCENT today uses PRIMARY (hover PRIMARY_HOVER). Sliders/progress keep ACCENT.
4. The selected tab (tab rail) and the selected Appearance segment show TEXT colour at semibold weight; unselected stay
   MUTED. It follows every selection change, the theme switch, and the stale-label rebuild of "Commands (n)".
5. A test computes the contrast of the shipped token pairs (the formula, not hard-coded results) and pins >= 4.5:1 for
   every text token on WIN/SURFACE/SURFACE_2 in both themes, and >= 4.5:1 white-on-PRIMARY.
GUARDS: no change to icons.py, the header mark frames/colours (MARK_*) or the V -> bars animation (user I66); switch
  colours (SWITCH_*) unchanged (v3-01/v3-04 measured them); recognition logic frozen.
SCOPE: ui_theme.py, window.py, widgets.py, tests/test_v36_contrast.py (new). Existing tests only where they pin an old
  token value. Do NOT touch icons.py, listener.py, controller.py, settings.py, CLAUDE.md, or .forge/**.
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
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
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

Baseline measured, mechanisms proven. Here is the packet.

---

ITEM / TIER
`v3-32-contrast-tokens` — Tier 1, KIND: code (F6, F7, F19, F20, F37; user I66).

SYMPTOM
Reproduced, all five, with the WCAG formula (temp script `cmeasure.py`, `py -3`):
- F6: FAINT light `#8a919c` on SURFACE `#ffffff` **3.18**, WIN **2.96**, SURFACE_2 **2.83**; dark `#6b7280` on SURFACE **3.41**, WIN **3.71**, SURFACE_2 **3.05**.
- F7 (light, on SURFACE): OK **2.15**, WARN **1.89**, BAD **3.28**, ACCENT **2.75**, ACCENT_2 **3.65**; dark all pass (OK 7.69 / WARN 8.74 / BAD 5.02 / ACCENT 6.00).
- F20: white on ACCENT `#4c9eff` = **2.75** (both themes).
- F19/F37: the selected segment's **drawn text is the same MUTED as the others** — measured on a real CTkSegmentedButton built with window.py:1006-1018's exact arguments: `after set: 'Activity' drawn=#5d6573 ... 'Commands (2)' drawn=#5d6573`; only fill differs, SURFACE_3/SURFACE = **1.22** light / **1.27** dark (item said ~1.4).
Extra sites in the same class, measured: Recent-row chip text (widgets.py:355/376 via `ui_theme.TOKENS`) light ok **1.92**, warn **1.73**, bad **2.80**, dark bad **4.20**; banner "Try again" link ACCENT_2 on `BANNER_*_BG` **3.19-3.39**. Out of the stated token rule but AA-failing: white on the ok badge `#ffffff`/OK **2.15** (window.py:4514), white on the delete confirm fill BAD **3.28** (window.py:2179).
Baseline green, repo untouched: `py -3 -m pytest -q -p no:cacheprovider tests/test_ui_shell.py tests/test_commands_cards.py tests/test_app_filter_ui.py` → **29 passed**; `… tests/test_activity.py tests/test_pause_hotkey_ui.py tests/test_pause_hotkey_recorder.py tests/test_v36_state_cues.py` → **48 passed**; `… tests/test_window.py` → **20 passed**. `git status --porcelain` unchanged, HEAD `f14a202`.

ROOT CAUSE
1. **MEASURED** — `ui_theme.py:36` `FAINT = ("#8a919c", "#6b7280")`, `:38-40` OK/WARN/BAD/ACCENT are single hexes used for fills **and** `text_color`; there is no text variant. 17 `text_color=ui_theme.FAINT` + 2 Recent-row `_recent_colour(ui_theme.FAINT)` (window.py:4817, 4860) + widgets.py:118 all inherit the one tuple, so the token, not the sites, is the fix.
2. **MEASURED** — semantic text sites: OK window.py:1079, 2907; WARN :2110, 2382, 2504; BAD :2903, 2966, 2976, 2999, 3015, 3402, 3629; ACCENT :1564, 2076, 4650; ACCENT_2 link :4540 — counts match the item exactly (2/3/7/3).
3. **MEASURED** — white-on-ACCENT primaries: window.py:1066, 1203, 1543, 2626, 4531 (`fg_color=ui_theme.ACCENT`, `text_color="#ffffff"`).
4. **MEASURED (mechanism)** — CTkSegmentedButton has ONE `text_color` for all segments (customtkinter 6.0.0 `ctk_segmented_button.py:57,176`); window.py:1017 and :1404 pass `text_color=ui_theme.MUTED`. Per-segment styling is only reachable through `_buttons_dict` (`:220`), each value a CTkButton whose drawn text is a `tkinter.Label` (`ctk_button.py:225,242`). `configure(values=…)` **destroys and recreates every segment** (`ctk_segmented_button.py:298-318`) — the stale-label rebuild at window.py:1785 — and `set()` early-returns when the value is unchanged (`:378-380`), so build-time styling alone cannot survive it.
5. **MEASURED (fix feasibility)** — a 12-line subclass overriding `_select_button_by_value`/`_unselect_button_by_value` (the two places that change the selected fill, `:154-166`, also reached by the `values` rebuild at `:318`) holds on every path: `1 light after set {'Activity': ('#1b1e24','…bold…'), 'Commands (2)': ('#5d6573','…normal…')}` / `2 dark #e9ebf0` / `3 after values rebuild: Activity #1b1e24 bold` / `4 after click` / `5 after set` / `6 repeat set (early return)` unchanged; widget-level `cget("text_color")` stays MUTED.
6. **MEASURED (token arithmetic — two of the item's values are wrong)**: `ACCENT_TEXT` light `#1f6fd6` = **4.35** on SURFACE_2 (mockup claims "4.5:1+ on every light surface"); `BAD_TEXT` dark `#ef5d5d` = **4.49** on SURFACE_2 (4.20 on CHIP_BAD dark), and BAD text **does** sit on SURFACE_2 — the armed-recorder line, window.py:3402 on `recorder_field` `fg_color=SURFACE_2` (:2362) and :3629 (:1421). With `#1c66c8` / `#f26a6a`: ACCENT_TEXT 5.18/5.55/**4.95**, BAD_TEXT 6.02/5.53/**4.95**, chips 4.81/5.20/4.63, banner link ≥4.86.

INVESTIGATOR AGREEMENT
"single investigator".

PLAN + TEST RADIUS
- `ui_theme.py`: FAINT `("#646a77","#8b93a1")`; new `OK_TEXT/WARN_TEXT/BAD_TEXT/ACCENT_TEXT` = `("#187a43","#35c97a")`, `("#8f5c00","#f2b13e")`, **`("#c0392b","#f26a6a")`**, **`("#1c66c8","#4c9eff")`**; `TEXT_TOKENS = {"ok":OK_TEXT,"warn":WARN_TEXT,"bad":BAD_TEXT}` (`TOKENS` keeps the bright values — it is the tint mix source, test_activity.py:689); `PRIMARY ("#2f6fd1",…)` + `PRIMARY_HOVER ("#2a66c4",…)`.
- `widgets.py`: chip text reads `TEXT_TOKENS` (line 300 label, 355 `recolour`, 376 `_draw`); new `SelectedTextSegmented(ctk.CTkSegmentedButton)` = selected segment `TEXT` + bold font, others `MUTED` + given font, painted in both overrides.
- `window.py`: text swaps (OK/WARN/BAD/ACCENT→`*_TEXT` at the 15 sites above, ACCENT_2→ACCENT_TEXT at :4540); primaries :1066/1203/1543/2626/4531 → `PRIMARY` + `PRIMARY_HOVER`; tabs :1006 and theme_selector :1395 become `widgets.SelectedTextSegmented` (same colours/radius/font; slider 2497, progress 1528, meter 4748/4754, checkbox 2594, badge 4516/4518, border 3848, SWITCH_* and MARK_* untouched).
- REGRESSION: **`tests/test_v36_contrast.py`** (new) — `py -3 -m pytest -q tests/test_v36_contrast.py`, KIND: code, **level B** (real CTk widgets on the shared withdrawn `shared_root` + `controller`/`windows` fakes, L68). Tests: (a) pure-arithmetic pin of every text token on WIN/SURFACE/SURFACE_2 ≥4.5 in both themes + white on PRIMARY/PRIMARY_HOVER; (b) real window: add/form-Save/Update/Start-listening `fg_color==PRIMARY`, `hover_color==PRIMARY_HOVER`; (c) `*_TEXT` read back from the real labels (last_pct, warn, field messages, action badge, link); (d) selected tab/segment drawn `_text_label.cget("fg")==TEXT[mode]` + `font weight=="bold"`, unselected `==MUTED[mode]`, re-checked after a click, after `apply_theme`, and after the `_sync_commands_tab` rebuild. Pre-fix each fails by **assertion** (FAINT 3.18/3.41; selected draws MUTED); new token names are guarded `pytest.fail(..., pytrace=False)` (L18).
- Existing files that pin an old value and must be updated (7): `tests/test_ui_shell.py:334` (hover→PRIMARY_HOVER), `test_activity.py:525` (OK→OK_TEXT) and `:579` (TOKENS→TEXT_TOKENS), `test_window_polish.py:375` (same), `test_commands_cards.py:128,365`, `test_app_filter_ui.py:229,235`, `test_pause_hotkey_recorder.py:264`, `test_pause_hotkey_ui.py:236,257`, `test_window.py:206,235`. Everything else must stay green — TEST-CMD stays the **full suite** (`py -3 -m pytest -q`, L71).

ALTERNATIVES CONSIDERED
- Give the segmented buttons a custom look by dropping CTkSegmentedButton for hand-built CTkButtons (no private API): rejected — it re-implements `set()/values/state`, breaks 12 test files that call `window.tabs.set(...)`, and loses the rail's corner geometry.
- Keep the item's `#1f6fd6`/`#ef5d5d` and pin the test on WIN/SURFACE only: rejected — BAD_TEXT really is painted on SURFACE_2 (window.py:3402), so the test would pass while an AA fail ships.
- A hand-painted underline/marker instead of text colour (no private API): rejected — the mockup locks `color: var(--text); font-weight: 600` (design/ui-v3-refine.html:72,200) and the item asks for text, not a fill.

RISK / BLAST RADIUS
Selected-bold slightly changes segment metrics (no test pins geometry; `.tabs` columns are weight-1 thirds). Private API use is now pinned in tests: a customtkinter upgrade that renames `_buttons_dict`/`_text_label` breaks `test_v36_contrast.py` loudly (document it like v3-04's `_draw` override). `TOKENS` must keep the bright values or the banner/chip tint mixes (test_activity.py:689) drift. Must NOT change: icons.py, MARK_*/V→bars, SWITCH_*, meters/chips' fills, `test_logo_mark.py`. Not fixed here unless the Architect says so: white on the ok banner badge 2.15 and white on the red Delete confirm 3.28 (the mockup gives `.btn.danger #c0392b`, white 5.44). Note FAINT light `#646a77` now sits close to MUTED `#5d6573` (5.43 vs 5.88 on SURFACE) — hierarchy preserved but tighter.

QUESTION FOR ARCHITECT
Rule 5 as written cannot hold with the mockup's two hexes (measurements above): may `BAD_TEXT` dark become `#f26a6a` and `ACCENT_TEXT` light become `#1c66c8` (all pins then pass), and do the ok-badge glyph (2.15) and the Delete confirm fill (3.28) belong to this item or a follow-up?

## LESSONS PROPOSED
- `[runner]` A read-only role's `pytest` run needs `-p no:cacheprovider` (plus `__pycache__` already ignored) to leave `git status --porcelain` byte-identical to the pre-run list.
- In customtkinter 6.0.0 a CTkButton's text is a real `tkinter.Label` (`ctk_button.py:225,242`) — read the DRAWN text colour with `button._text_label.cget("fg")`, not `canvas.itemcget` (that raises "invalid boolean operator in tag search").
- `CTkSegmentedButton.configure(values=[...])` destroys and re-creates every segment button (`ctk_segmented_button.py:298-318`), and `set()` early-returns on the same value (`:378-380`): per-segment styling written at build time is lost on every label rebuild — override `_select_button_by_value`/`_unselect_button_by_value` (the only fill setters, also called by the rebuild at `:318`).
- CTkFont has only `weight="normal"|"bold"` (`font/ctk_font.py:30`); a mockup's `font-weight: 600` maps to `bold`.

## Gate 1 decision (Architect)

APPROVE — plan is grounded in real measurements, stays within item scope, and preserves all guards.

Notes for the builder:
- **Token adjustments approved:** use `ACCENT_TEXT = ("#1c66c8", "#4c9eff")` and `BAD_TEXT = ("#c0392b", "#f26a6a")` so every text token meets >= 4.5:1 on `WIN`, `SURFACE`, and `SURFACE_2` in both themes (per `item.md`'s "keep them unless a measurement shows a better one" and Rule 5). Keep `TOKENS` at the bright values for tint mixes and add `TEXT_TOKENS` for chip text (`widgets.py`).
- **Out-of-scope contrast finds:** leave the ok-banner badge glyph (`window.py:4514`) and the Delete confirm button fill (`window.py:2179`) untouched in this item; the Architect will track them separately if needed.
- **Private CTk API:** document the `customtkinter 6.0.0` `SelectedTextSegmented` overrides (`_select_button_by_value`, `_unselect_button_by_value`, `_buttons_dict`, `_text_label`) with the installed-package path/lines in a comment, and pin the drawn text colour + weight in `tests/test_v36_contrast.py` across initial render, click/selection change, `apply_theme`, and `_sync_commands_tab` rebuild.
- **Guards:** do not touch `icons.py`, `MARK_*`, the V -> bars animation, `SWITCH_*`, `listener.py`, `controller.py`, `settings.py`, `CLAUDE.md`, or `.forge/**`. Keep `tests/test_v36_contrast.py` on the shared Tk root / module-scoped window (L68).
- **Test command:** run the full suite `py -3 -m pytest -q` (includes `tests/test_v36_contrast.py`, `tests/test_logo_mark.py`, and all guard/importers' tests).