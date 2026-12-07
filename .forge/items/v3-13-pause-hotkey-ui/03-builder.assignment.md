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

ITEM: v3-13 Pause/resume hotkey UI (Settings → General row + preserve pause_hotkey on all window applies)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I46 (locked): Settings → General card has a row to record, type, or clear the global pause/resume hotkey (blank = off), reusing the window's hotkey input pattern.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-12-pause-hotkey-core` added `global_hotkey.py`, `Settings.pause_hotkey`, `settings.validate_pause_hotkey()`, and `controller.py` registration/snapshot/editor_state support, but `window.py` has two gaps:
1. `window.py:2320 _start_apply()` rebuilds `settings.Settings(...)` field-by-field WITHOUT `pause_hotkey`, so any window apply (saving a command, changing mic, toggling theme or sound) silently resets `pause_hotkey` to `""` and unregisters it.
2. The Settings → General card has no UI control for the user to view, set, or clear `pause_hotkey`.

WANTED:
1. Preserve `pause_hotkey` on EVERY window apply (`window.py` `_start_apply`):
   - Pass `pause_hotkey=state["pause_hotkey"]` into `settings.Settings(...)` inside `_start_apply()` (L65) so saving commands, mic, theme, or sound never wipes `pause_hotkey`.
2. Settings → General card (`window.py`):
   - Add a **Pause / resume hotkey** row inside the General card (after Sound on trigger or Appearance, with a divider `_setting_rule`):
     - Title `"Pause hotkey"`, subtitle `"Toggle listening from anywhere (empty = off)"`.
     - Compact input control on the row: a `CTkEntry` (`self.pause_hotkey_entry`, bound to `self.pause_hotkey_var`) or clickable recorder + `"Save"` (`self.pause_hotkey_save_button`) + `"Clear"` (`self.pause_hotkey_clear_button`) buttons, plus a message label (`self.pause_hotkey_message_label`) below the row.
     - Keep it simple and rock-solid: support typing (e.g. `ctrl+alt+p`, `f9`) AND optional one-click key capture (window-only Tk key event, no global hook) OR a clean `CTkEntry` + Save + Clear with live validation via `settings.validate_pause_hotkey()`.
     - Validate via `settings.validate_pause_hotkey()` before saving: invalid input shows the error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and does NOT save; valid input (or `""` via Clear) saves via `_start_apply` (`closes_form=False`, passing `dict(state, pause_hotkey=wanted)`), which updates the global hotkey WITHOUT restarting the Vosk listener.
     - Populate `pause_hotkey_var` from `editor_state()["pause_hotkey"]` (the saved value); if registration failed (error present in `snapshot()["errors"]` while `snapshot()["pause_hotkey"] == ""` and saved value is non-empty), surface the registration error on `self.pause_hotkey_message_label` (or existing error banner) so the user knows why it is not active.
   - Use existing `ui_theme` tokens; keep theme switching fast and clean.

SCOPE: `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_pause_hotkey` + injected `hotkey_factory` / `conftest.py` `no_real_hotkey` guard; no visible window, no real OS hotkeys, no mic, no real keys):
- **REGRESSION**: when `settings.json` has `pause_hotkey="ctrl+alt+p"`, toggling `sound_on_trigger` (or theme/command) in the window and applying preserves `pause_hotkey="ctrl+alt+p"` in `settings.json` (fails pre-fix: `_start_apply` resets it to `""`).
- Settings tab displays saved `pause_hotkey` in `pause_hotkey_var`.
- Saving a valid `pause_hotkey` (e.g. `"ctrl+alt+p"` or `"f9"`) persists to `settings.json`, registers via the controller's hotkey factory, and does NOT restart the listener.
- Clicking Clear sets `pause_hotkey` to `""`, persists it, and unregisters the hotkey.
- Invalid input (e.g. bare `"p"` or `"ctrl+bogus"`) shows an error on `pause_hotkey_message_label` and does NOT overwrite `settings.json`.
- Existing `tests/test_settings_tab.py` stays green.

OUT OF SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER call real `RegisterHotKey` in tests (use injected factory / autouse guard); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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

```
ITEM / TIER
v3-13-pause-hotkey-ui / Tier 1 / KIND: code

SYMPTOM
Reproduced (script in %TEMP%, hidden root, injected hotkey_factory, repo untouched):
`py -3 %TEMP%/v3-13-repro.py` → exit 0, output:
  loaded pause_hotkey: 'ctrl+alt+p' registered: 'ctrl+alt+p'
  on disk after apply:            <- ""
  editor_state after apply: ''
  snapshot after apply: ''
(a `_start_apply(..., dict(state, sound_on_trigger=True), closes_form=False)` = the
sound-switch path). Gap 2: `grep -c pause_hotkey window.py` → 0 (no UI control exists).
Baseline green: `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_pause_hotkey.py`
→ 46 passed in 14.53s.

ROOT CAUSE
MEASURED — window.py:2320-2327 `_start_apply` rebuilds the dataclass field-by-field and
never passes `pause_hotkey`, so `settings.Settings.pause_hotkey` falls back to
`DEFAULT_PAUSE_HOTKEY` (settings.py:65 → ""), settings.save writes "", and
`controller.apply_settings` → `_apply_hotkey(new_settings)` (controller.py:739) unregisters.
Every apply is affected: `_start_apply` call sites window.py:2049 (delete), 2071 (form save),
2515 (mic), 3392 (theme), 3429 (sound).
MEASURED — all five pass `state = self.controller.editor_state()`, and editor_state always
carries the key (controller.py:590-606, both None and loaded config), so
`state["pause_hotkey"]` is safe to use (no KeyError).
MEASURED — registration failure state the UI must surface already exists: with a factory whose
`start()` returns False, `editor_state()["pause_hotkey"]=="ctrl+alt+p"` while
`snapshot()["pause_hotkey"]==""` and `snapshot()["errors"]` holds
"could not register pause hotkey 'ctrl+alt+p' (it may be in use by another program)".
MEASURED — window.py never reads `snapshot()["errors"]` (grep: 0 hits; `_banner_specs`
window.py:2934-2952 only builds state-error/mic/warnings), so today a refused hotkey is
invisible in the whole UI.
MEASURED — settings.validate_pause_hotkey returns the parser's own text:
'p' → "key 'p' needs a modifier (ctrl, alt, shift or win)"; 'ctrl+bogus' → "unknown token
'bogus' in 'ctrl+bogus' (use ctrl, alt, shift, win or a key name)".

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. window.py:2320 `_start_apply`: add `pause_hotkey=state["pause_hotkey"]` to
   `settings.Settings(...)` — one line, fixes all five call sites.
2. Constants near window.py:305-330: `PAUSE_TITLE = "Pause hotkey"`,
   `PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"`, `PAUSE_SAVE`,
   `PAUSE_CLEAR`, and the three "not saved" reasons mirroring `SOUND_NOT_SAVED` /
   `SOUND_BROKEN_SETTINGS` / `SOUND_SAVE_RUNNING`.
3. General card (`_build_settings`, window.py:1112-1137, appended after Appearance so rows
   1-8 stay put): `_setting_rule(general, 9)`; `row = self._setting_row(general, 10,
   PAUSE_TITLE, PAUSE_SUBTITLE, key="pause_hotkey")`; inside `row` a `ctk.CTkEntry`
   (`self.pause_hotkey_entry`, textvariable `self.pause_hotkey_var`, width ~110, column 1),
   `self.pause_hotkey_save_button` (PAUSE_SAVE) and `self.pause_hotkey_clear_button`
   (PAUSE_CLEAR, transparent style like `mic_refresh_button`) at columns 2/3;
   `self.pause_hotkey_message_label` at row 11 (`pady=(0,12)`, MUTED default). Drop the theme
   notice's bottom pad (row 8) to `(0,4)` so the new rule matches rows 3/6. Build once —
   no per-drain widget creation (theme switch stays cheap).
4. Handlers: `_on_pause_hotkey_save()` — `wanted = self.pause_hotkey_var.get().strip()`;
   `problem = settings.validate_pause_hotkey(wanted)`; if problem → set the message label to
   it with `text_color=ui_theme.BAD` and RETURN (no save, file untouched). Else reset the
   label colour to MUTED, run the `_on_sound_switch` guards (state["errors"] → broken file,
   `apply_running`, no commands), then
   `self._start_apply(list(state["commands"]), dict(state, pause_hotkey=wanted), closes_form=False)`
   and record `self._pause_hotkey_requested` like `_sound_requested`.
   `_on_pause_hotkey_clear()` reuses the same path with `wanted=""` (clearing must persist ""
   and unregister: covered by tests/test_pause_hotkey.py:341-366).
5. `_render_settings` (window.py:1373-1382): add `_render_pause_hotkey(state)` — show the
   saved value in `pause_hotkey_var` (only when it changed, never while the entry has focus),
   revert a lost save via `_pause_hotkey_requested` with PAUSE_NOT_SAVED, and surface a
   registration error: if `state["pause_hotkey"]` and
   `self.controller.snapshot()["pause_hotkey"] != state["pause_hotkey"]`, show the matching
   `snapshot()["errors"]` line (or a fixed sentence) on `pause_hotkey_message_label` in
   `ui_theme.BAD`; reconfigure only on a text change.
REGRESSION: `test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG` in
  `tests/test_pause_hotkey_ui.py` (`py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py`):
  settings.json with `pause_hotkey="ctrl+alt+p"`, real window + injected `hotkey_factory`,
  flip `sound_switch`, drain until the apply finishes, assert
  `written(path)["pause_hotkey"] == "ctrl+alt+p"` and both
  `editor_state()`/`snapshot()["pause_hotkey"] == "ctrl+alt+p"` (PRE-EXISTING observables, per
  L62 — never a new-attribute assert). Fails today with "" (measured above).
Same file: saved value shown in the var; save "f9" → file + fake factory record +
listener-start count unchanged; Clear → file "" + `stop()` on the fake; throwaway invalid
input "p"/"ctrl+bogus" → message text non-empty and `text_color == ui_theme.BAD`, file bytes
unchanged; refused registration (factory `start_ok=False`) → error text on the message label.
Must stay green: tests/test_settings_tab.py (see question), tests/test_pause_hotkey.py,
tests/test_window.py, tests/test_controller.py, tests/test_sound.py,
tests/test_mic_picker.py, tests/test_commands_editor.py; full suite once at the end
(`py -3 -m pytest -q -rf`). NOTE: tests/test_settings_tab.py:24-29 `SETTINGS_API` and
:106-111 the exact `titles`/`subtitles` dicts must gain the new widget names and the
`"pause_hotkey"` row — both live in the same file, so it is an in-scope edit, not a
regression.

ALTERNATIVES CONSIDERED
- Recorder-style control (clickable field + Tk `<KeyPress>`, reusing `widgets.hotkey_from_event`
  as the Commands recorder does at window.py:2080-2185) for one-click capture: rejected as the
  primary fix because that recorder arms `root.bind("<KeyPress>")` window-wide with its own
  arm/cancel/hint state and a Clear link; a focused entry + Save + Clear is the smallest
  complete fix (the item explicitly allows it) and adds no new key-event surface. Good follow-up.
- Fix in `controller.apply_settings` by merging omitted fields from `self.settings`: rejected —
  controller.py is out of SCOPE, and a silent merge hides the window's dropped field (the same
  class of bug would survive the next new Settings field, contradicting L65).

RISK / BLAST RADIUS
Behaviour that changes: settings.json keeps `pause_hotkey` across every window apply (that is
the point); a save/clear now also re-registers the hotkey through the controller (no listener
restart — `_restart_fields` controller.py:670-679 excludes it, measured by
tests/test_pause_hotkey.py:302). A new General row shifts nothing else (appended rows 9-11).
Must NOT change: the exact theme/sound/mic/commands save semantics and their guard messages,
`_restart_fields`, the listener start/stop count on a pause-hotkey-only change, the ABOUT rows,
and `settings.Settings` defaults/field order. The new entry is main-thread only (Tk), the entry
never triggers a key capture, and no save path may run while `apply_running`.

QUESTION FOR ARCHITECT
tests/test_settings_tab.py:106-111 pins the General card's `setting_rows` to an EXACT dict of
three keys (autostart/sound/appearance); adding the new row makes that assertion fail unless
the builder extends it (and `SETTINGS_API` at :24-29). Confirm the builder may edit those two
spots in tests/test_settings_tab.py, i.e. "stays green" means "still passes after the
in-scope update", not "unmodified".

## LESSONS PROPOSED
- `window.py` reads `snapshot()` only for state/history/warnings: `snapshot()["errors"]` is
  never consulted (`_banner_specs`, window.py:2934-2952), so a refused global-hotkey
  registration is invisible in the whole UI — a new Settings row has to surface it itself.
- `settings.validate_pause_hotkey` returns the parser's own sentence ("key 'p' needs a
  modifier …"), so a UI can print it verbatim; no separate wording table is needed.
```

## Gate 1 decision (Architect)

APPROVE — solid plan; builder may update the two pinned structures in `tests/test_settings_tab.py`.

Notes for the builder:
- **Question answered**: Yes, update `tests/test_settings_tab.py` in those two spots — extend `SETTINGS_API` (lines 24-29) with the new pause-hotkey widgets and extend the exact `titles`/`subtitles` dicts (lines 106-111) with `"pause_hotkey"`. Keep all existing assertions in `tests/test_settings_tab.py` passing.
- **Clear + focus edge**: When `_on_pause_hotkey_clear()` completes (or is clicked), make sure `pause_hotkey_var` updates to `""` even if `pause_hotkey_entry` still holds focus; and when `_render_pause_hotkey(state)` runs on each drain, cache both message text and `text_color` so unchanged labels are never reconfigured, and avoid clobbering an active validation error before a new save/clear/saved-value change.
- **Guards**: Include `self.controller.ensure_settings_ready()` before reading `editor_state()` in the save/clear handler, matching `_on_sound_switch`.
- **Test safety**: Use an injected `hotkey_factory` (and `no_real_hotkey` guard) in `tests/test_pause_hotkey_ui.py`; never call real `RegisterHotKey`, never open the mic, and never show a visible window.