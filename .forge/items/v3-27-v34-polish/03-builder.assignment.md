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

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I60 (locked)
SYMPTOM: Four user-reported polish items during `v3.4.CP`:
1. The app only checks GitHub Releases once at startup; a long-running tray instance never checks periodically to surface the Activity update banner when a new release is published.
2. In Settings → GENERAL → Pause hotkey, `"Toggle listening from anywhere (empty = off)"` is horizontally clipped (`(empty = o`) next to the recorder box, and `"Type it instead"` drifts awkwardly to the right under Clear instead of aligning cleanly beneath the recorder box.
3. At the bottom of the Commands tab, `"Say the phrase exactly. Anything else, in any language, is ignored."` (`COMMANDS_FOOTER`) floats alone in empty space and is unneeded.
4. Toggling a single command's ON/OFF switch destroys and rebuilds all command cards on the Commands tab (visible full-page refresh/flash) because `enabled` is inside `_editor_key` and `_finish_apply` sets `self._editor_key = None`.
REPRO:
1. Inspect `controller.py` / `app.py`: there is no periodic update-check loop (`vcv-update-timer` / interval check).
2. Open Settings → GENERAL at default window width: `PAUSE_SUBTITLE` clips before `(empty = off)` and `pause_type_instead_button` spans columns 1–3 aligned right (`sticky="e"`).
3. Open the Commands tab: `COMMANDS_FOOTER` label is rendered at the bottom.
4. Toggle one command's ON/OFF switch on the Commands tab: `_rebuild_command_cards` destroys every card frame and constructs new card widgets instead of updating that card in place.
SCOPE: controller.py, app.py, window.py, tests/test_v34_polish.py (new), tests/test_settings_tab.py (if `PAUSE_SUBTITLE` text assertion updates), tests/test_commands_v33_ui.py / tests/test_window.py (only if a `COMMANDS_FOOTER` or rebuild assertion needs updating). Do NOT touch updater.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Periodic background update check (`controller.py`, `app.py`):
   - Add `UPDATE_CHECK_INTERVAL = 6 * 3600` (6 hours) and injectable `update_check_interval=UPDATE_CHECK_INTERVAL` on `AppController.__init__` (tests pass a small interval + `threading.Event` barriers — never fixed sleeps).
   - Add `controller.start_update_polling(interval=None)`: spawns at most ONE daemon thread (`vcv-update-poll`) that waits `interval` seconds on a cancel `threading.Event` (never blocking shutdown!), then calls `self.check_for_update(silent=True)` while not closed (skipping cleanly if a check/download/install is already in flight or if an update is already `"available"`).
   - `controller.exit()` sets the poll cancel event and joins `vcv-update-poll` (bounded by `JOIN_TIMEOUT`) so no thread leaks on exit.
   - `app.py`: calls `controller.start_update_polling()` after startup (never in `--self-test` or `--quit`, and keep `tests/test_app.py` / `tests/test_quit.py` safe with no real network hits).
   - When a periodic check finds a newer release, `snapshot()["update"]["status"]` becomes `"available"` and `window.py` automatically surfaces the Activity tab update banner (already wired in `v3-26`).
2. Pause hotkey row layout fix (`window.py`):
   - Shorten `PAUSE_SUBTITLE` to `"Toggle listening globally"` (unclipped at default window width, zero truncation).
   - Align `pause_type_instead_button` cleanly directly under the recorder / entry widget (`column=1`, `sticky="w"` or centered under `column=1`, NOT spanning across `Save`/`Clear` with `sticky="e"`).
3. Remove Commands tab bottom hint (`window.py`):
   - Remove the `COMMANDS_FOOTER` label (`"Say the phrase exactly. Anything else, in any language, is ignored."`) from the Commands tab so nothing floats at the bottom.
4. In-place command ON/OFF toggle (`window.py`):
   - Toggling a single command's ON/OFF switch MUST NOT destroy or recreate existing command card widgets (`entry["card"]` widget identities stay identical before and after the toggle!).
   - Exclude `enabled` from the structural rebuild key `_editor_key` (and when a command toggle completes via `_finish_apply`, do NOT force `self._editor_key = None` if only `enabled` changed!).
   - Instead, update each card's enabled presentation **in place** (`_sync_command_card_enabled` / in `_paint_editor` when the structural key matches): update phrase label color (`ui_theme.TEXT` vs `ui_theme.MUTED`), `"Off"` status label visibility (`grid()`/`grid_remove()`), and switch state (`select()`/`deselect()`, guarded by `.get()` so no redundant redraw).
   - Still rebuild cards normally when commands are added, deleted, edited (phrase/action/apps/aliases/refire changed), or imported.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v34_polish.py`:
     - Test periodic update polling with an injected `update_checker` + small `update_check_interval` + `threading.Event` barriers: verifies it polls more than once while up-to-date, transitions to `"available"` when a release appears, and `exit()` cancels & joins `vcv-update-poll` cleanly with zero leaked threads.
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`:
       - Assert `PAUSE_SUBTITLE == "Toggle listening globally"` and `pause_type_instead_button` is placed in `column=1` (directly under the recorder/entry).
       - Assert no widget on the Commands tab displays `"Say the phrase exactly"`.
       - Toggle a command's ON/OFF switch and assert `entry["card"]` widget objects are IDENTICAL (`is`) before and after the toggle (zero card rebuild!), while the phrase color, `"Off"` label, and saved `settings.json` `enabled` value all update properly.
   - Never hit the real network, open real microphones/dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v34_polish.py` includes a `V327_REG` test that toggles a command's ON/OFF switch on the Commands tab and asserts the card frame widget identity (`entry["card"]`) is UNCHANGED (`is`) after the apply completes (fails pre-fix because `_editor_key` includes `enabled` and `_finish_apply` sets `_editor_key = None`, destroying and rebuilding every card), AND verifies periodic update polling fires and cancels cleanly on `exit()`, AND verifies `COMMANDS_FOOTER` is absent from the Commands tab.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`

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
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)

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

```
ITEM / TIER
v3-27-v34-polish (I60) · TIER 1 · KIND code · single investigator

SYMPTOM            (1) No periodic update check: `grep -rn "start_update_polling|vcv-update-poll|UPDATE_CHECK_INTERVAL" --include=*.py .` → no output;
                   `py -3 -c "...hasattr(controller.AppController,'start_update_polling')"` → False. app.py:131-132 calls the check exactly once.
                   (2) Measurement on a real withdrawn window at GEOMETRY 480x660 (CTk ×1.25 → 600px): subtitle label reqwidth 303 px in a 286 px
                   column (row reqwidth 515 > actual 498) → text cut before `(empty = off)`; `pause_type_instead_button` grid row=2 column=1
                   columnspan=3 sticky="e" x=386, i.e. under Save/Clear, while the recorder/entry is at x=301.
                   (3) Walking `commands_tab` found a label with text "Say the phrase exactly. Anything else, in any language, is ignored.".
                   (4) Toggling card 0's switch and draining the apply: `[row["card"] for row in editor_rows]` before/after → "same cards: False"
                   (both cards new objects), saved `enabled` False, phrase color MUTED, "Off" shown.

ROOT CAUSE         (1) MEASURED: no poll loop exists; controller.py:53 has only UPDATE_THREAD, `check_for_update` (controller.py:572) is
                   called once by app.py:132 and never re-armed.
                   (2) MEASURED: window.py:401 `PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"`; the label has no wraplength
                   and column 0 gets 286 px (grid weight) while reqwidth is 303 px; window.py:1400-1401 puts the type-instead button at
                   row=2, column=1, columnspan=3, sticky="e".
                   (3) MEASURED: window.py:228 `COMMANDS_FOOTER` + window.py:1157-1161 render it at row=4 of the commands scroller.
                   (4) MEASURED: window.py:1886 `key = (state["commands"], ...)` — `enabled` is a Command field, so a toggle changes the key;
                   window.py:3681 `self._editor_key = None` in `_finish_apply` forces the rebuild even if the key matched. The rebuild path
                   (window.py:1892-1943) calls `_clear(self.editor_list)`, destroying every card frame.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS fix (≤5 bullets):
 1. controller.py: `UPDATE_CHECK_INTERVAL = 6 * 3600`, `UPDATE_POLL_THREAD = "vcv-update-poll"`; `__init__(..., update_check_interval=UPDATE_CHECK_INTERVAL)`
    storing `self.update_check_interval`, `_update_poll_thread=None`, `_update_poll_cancel=None`. `start_update_polling(interval=None)`: under
    `_update_lock`, refuse when `_closed` or a live poll exists, spawn ONE daemon thread that loops `while not cancel.wait(interval)`, skipping
    (under the lock, before calling) when `_closed` / `_update_busy_locked()` / `_update["status"] == "available"`, else `check_for_update(silent=True)`.
    `exit()` (controller.py:690): after the update-thread join, read `_update_poll_cancel`/`_update_poll_thread` under `_update_lock`, `cancel.set()`,
    `join(timeout=JOIN_TIMEOUT)` unless it is the current thread.
 2. app.py: one line after app.py:132 → `controller.start_update_polling()` (never reached by `--self-test`/`--quit`, which return above it).
 3. window.py:401 `PAUSE_SUBTITLE = "Toggle listening globally"`; window.py:1400-1401 → `grid(row=2, column=1, sticky="w", padx=(12, 0))`.
 4. window.py: delete `COMMANDS_FOOTER` (228) and its label (1157-1161); project `enabled` out of the structural key at 1886
    (`tuple(dataclasses.replace(c, enabled=True) for c in state["commands"])`); add `_apply_enabled_only` (init 576, set by
    `_start_apply(..., enabled_only=True)` at 3643, cleared/consumed in `_finish_apply` 3681 so `_editor_key = None` is skipped only for a switch
    apply — `command_switch_clicked` at 2164 passes it); add `_sync_command_card_enabled(entry, command)` (phrase `text_color` guarded by
    `cget("text_color") != ui_theme.TEXT/MUTED`, `status.grid()/grid_remove()` guarded by `grid_info()`, switch `select()/deselect()` guarded by
    `.get()`, refresh `entry["command"]`) and call it per entry in `_render_command_switches` (2139-2148), which runs on BOTH `_render_editor` paths.
 5. Tests: new `tests/test_v34_polish.py` (module-scoped `StatusWindow` on `shared_root` + `close_controller()`; polling test builds only a controller).
    Update `tests/test_settings_tab.py:117-118` subtitle string to `"Toggle listening globally"`.
 REGRESSION (KIND code → test file): three tests selected by `-k V327_REG` in `tests/test_v34_polish.py`
    `test_V327_REG_periodic_update_poll`: real AppController with injected `update_checker`/`is_installed` and `update_check_interval≈0.02`, two
    `threading.Event` barriers (first check done, release-to-available); asserts `start_update_polling()` True then False, ≥2 checks, status
    "available", no further checker calls while available, and after `exit()` no `vcv-update-poll` in `threading.enumerate()`.
    `test_V327_REG_command_toggle_keeps_cards`: `before=[row["card"]...]`, `switch.toggle()`, `editor_helpers.wait_for_apply`, `assert all(a is b)`,
    phrase color MUTED, `status.grid_info()` truthy, saved `enabled` False.
    `test_V327_REG_pause_row_layout_and_footer`: `PAUSE_SUBTITLE == "Toggle listening globally"`, `int(pause_type_instead_button.grid_info()["column"]) == 1`
    and its `winfo_x()` equals `pause_recorder_field.winfo_x()` (301 == 301 measured), and no `commands_tab` descendant label contains "Say the phrase exactly".
    Pre-fix all three fail by assertion (guarded `hasattr`→`pytest.fail`, differing text, differing widget identities).
 RUN CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`
 MEASURED the fix works (scratch copy of the tree in %TEMP%, repo untouched): same cards True; subtitle reqwidth 303→165 (fits 286), row reqwidth
 515→377; type-instead x 386→301 = recorder x; poll called twice → "available", no further calls while available, zero `vcv-update-poll` after exit().
 Must stay green: tests/test_settings_tab.py, test_pause_hotkey_ui.py, test_pause_hotkey_recorder.py, test_commands_v33_ui.py, test_commands_cards.py,
 test_commands_editor.py, test_actions_ui.py, test_self_update_ui.py, test_self_update_core.py, test_app.py, test_quit.py, test_window.py,
 test_window_polish.py, test_suite_hygiene.py; builder runs the full suite once.

ALTERNATIVES CONSIDERED  (a) Arm the check from the window's Tk `after` chain — rejected: the window can be hidden/destroyed and the tray-only
                   instance must still poll, plus it puts I/O scheduling on the Tk thread. (b) Delete `self._editor_key = None` in `_finish_apply`
                   outright and rely on the new structural key — works for the measured paths but silently drops the forced refresh for every other
                   apply (refused save, import) whose key coincides; the per-apply flag keeps all other paths byte-identical.

RISK / BLAST RADIUS  Every non-enabled apply (add/delete/edit/import/form save) must still rebuild (`_apply_enabled_only` false ⇒ unchanged); cards'
                   opinion of `entry["command"]` must not go stale (refreshed in the sync). The poll thread must never spawn in `--self-test`/`--quit`
                   and must not stretch the 5 s `--quit` budget (test_quit VC200_REG) — cancel event + bounded join. Update/download/install code
                   (updater.py) and the v3-26 banner wiring must NOT change; `--paused` must still not load settings.

QUESTION FOR ARCHITECT   The polling REG can only reach `start_update_polling` on the pre-fix tree via `hasattr`/`pytest.fail` (pre-fix it raises
                   AttributeError instead of an assertion) — confirm that guard style is acceptable per L18, or must the test drive polling through a
                   pre-existing observable (e.g. only the `snapshot()["update"]` transition)?

## LESSONS PROPOSED
- A Command field that is painted in place must be projected OUT of window.py's `_editor_key` (`(state["commands"], ...)`, window.py:1886) — otherwise
  one toggle rebuilds every card twice (key change + `_editor_key = None` at 3681). Measured: identities differ pre-fix, stable with the projection.
- `cget("text_color")` returns the raw `ui_theme` tuple (`("#1b1e24", "#e9ebf0")`), so in-place color guards compare against that tuple
  (precedent window.py:1802), never a hex string.
- [runner] On this machine `/tmp` is `C:\Users\<user>\AppData\Local\Temp`: a scratch copy must be added to `sys.path` with the Windows form, not `/tmp/...`.
```

## Gate 1 decision (Architect)

APPROVE — solid plan, proceed to build.

Notes for the builder:
1. **Answer to Question for Architect:** Yes, guarding the new `start_update_polling` method (and the new `update_check_interval` init parameter, if checked via `inspect.signature`) with `pytest.fail(...)` so the pre-fix run fails cleanly by assertion rather than `AttributeError`/`TypeError` is acceptable.
2. **Shutdown order in `controller.exit()`:** Set `self._update_poll_cancel` under `self._update_lock` right alongside `self._update_cancel` (before joining `_dispatcher` / `_update_thread`) so `vcv-update-poll` wakes immediately and exits in parallel, then join `poll_thread` with `timeout=JOIN_TIMEOUT` (skipping if `current is poll_thread`).
3. **In-place toggle safety:** Remember to check `phrase.winfo_exists()` / `status.winfo_exists()` in `_sync_command_card_enabled` just like `switch.winfo_exists()` in `_render_command_switches`.