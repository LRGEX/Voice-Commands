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

TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Commands tab UI cannot toggle individual commands on/off, cannot view or edit command aliases or "Fire again after silence" settings, and editing+saving a command in the inline editor currently drops `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` back to defaults.
REPRO: Open the Commands tab in `window.StatusWindow` with a command that has `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`. Click Edit, then click Save without changing anything. Inspect saved `settings.json`: all 4 v3.3 fields were silently reset to defaults (`enabled=True`, `aliases=()`, `refire_on_silence=False`, `silence_delay_sec=2.0`) because `window._form_command()` does not carry them. There is also no per-command ON/OFF switch on cards and no editor inputs for aliases or silence re-fire.
SCOPE: window.py, tests/test_commands_v33_ui.py (new), existing window tests only if a card/editor contract needs updating. Do NOT touch settings.py, listener.py, controller.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Per-command ON/OFF switch on each command card:
   - Each command card in `window.py` has a `widgets.Switch` (same high-contrast styling as the master Listening switch: `ui_theme.SWITCH_OFF` / `ui_theme.SWITCH_ON`, `border_width=0`, track-coloured ring) bound to `cmd.enabled`.
   - Toggling the switch calls `controller.set_command_enabled(index, enabled)` on the Tk main thread, persisting `enabled` atomically and restarting the listener if listening (disabled when `broken` settings).
   - A disabled command card shows a muted/dimmed appearance (e.g., `ui_theme.MUTED` phrase text color and an `"Off"` / `"Disabled"` status badge or visual cue) so disabled commands are unmistakably distinct from enabled ones in both Dark and Light themes.
2. Card badges for aliases and silence re-fire:
   - When `cmd.aliases` is non-empty, the card shows a compact aliases summary (e.g. `Also: "clip that"` or `Also: "a", "b"` — truncated cleanly if long) so the user can see extra phrases at a glance.
   - When `cmd.refire_on_silence` is `True`, the card shows a compact badge (e.g. `Auto-refire: 2s silence` or `Re-fire after 2s silence`, formatting integer seconds cleanly like `2s` and decimals like `1.5s`).
   - When `aliases` is empty and `refire_on_silence` is `False`, neither badge is shown (no extra clutter on existing commands).
3. Inline editor controls for Aliases and "Fire again after silence":
   - **Aliases (optional)**: `CTkEntry` (comma-separated phrases, e.g. `clip that, save clip`) with live inline problem label (wired through `_update_form` `by_field["aliases"]`) and vocabulary warning if any alias word is unknown to the loaded Vosk model (`unknown_words(model, alias)`).
   - **Fire again after silence**: `CTkCheckBox` (or `widgets.Switch`) bound to `refire_on_silence_var` + **Silence delay (s)** `CTkEntry` bound to `silence_delay_var` (default `"2.0"` / `"2"`), with live inline problem label (wired through `_update_form` `by_field["silence_delay_sec"]` / `by_field["refire_on_silence"]`). When the checkbox is unchecked, the delay entry is disabled (or hidden via `grid_remove()`/`grid()`, never rebuilding the editor card per L64) and does not block Save.
   - Editing a command populates `aliases_var`, `refire_on_silence_var`, `silence_delay_var`, and preserves the command's current `enabled` state (editing a disabled command does NOT re-enable it; adding a new command defaults `enabled=True`).
4. Round-trip preservation (`_form_command` + `_update_form` + `_editor_key`):
   - `_form_command()` carries `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` onto `settings.Command(...)`.
   - `_update_form()` maps `settings.validate_command` / `settings.validate_commands` problems for `"aliases"`, `"refire_on_silence"`, and `"silence_delay_sec"` to their inline problem labels (including cross-command duplicate phrase/alias errors) and disables Save while any error exists.
   - `_editor_key` (card rebuild key) includes `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` so toggling or saving immediately updates cards without stale display.
   - Activity tab `refire` triggers (if `event.get("refire")` or normal `triggered` event) still render cleanly in Recent/Last trigger without crashing.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_commands_v33_ui.py`, create ONE module-scoped `StatusWindow` fixture (using `shared_root` from `conftest.py` and `close_controller()` in teardown), resetting controller settings/state between tests instead of constructing a fresh `StatusWindow` per test. Keep total runtime of `tests/test_commands_v33_ui.py` under ~5 seconds.
   - Never open real OS dialogs, real mic streams, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_commands_v33_ui.py` includes a `V321_REG` test that opens the inline editor on a command with `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`, saves it without modification, and asserts all 4 fields are preserved in `settings.json` (fails pre-fix because `_form_command()` drops them back to defaults).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG`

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
v3-21-commands-v33-ui · TIER 2 · code · single investigator

SYMPTOM
Reproduced, read-only, on the pre-fix tree (scratch script in %TEMP%\v321_repro, never in the repo):
`py -3 %TEMP%\v321_repro\repro.py` → exit 0, output:
  LOADED    Command(... enabled=False, aliases=('clip that',), refire_on_silence=True, silence_delay_sec=3.0)
  FORM OPEN True editing 0
  FORM CMD enabled=True aliases=() refire=False delay=2.0
  SAVE BTN  normal
  ON DISK  enabled=True aliases=[] refire=False delay=2.0
  EDITOR VARS [False, False, False]      # aliases_var / refire_on_silence_var / silence_delay_var
  CARD KEYS ['action','apps','card','command','confidence','cooldown','confirm','delete',...,'index','keys','phrase','test_button','warn']
(The script builds the real StatusWindow on a withdrawn CTk root, real controller/settings file in temp, injected listener seams; nothing was started or clicked outside Tk.)

ROOT CAUSE  (all MEASURED)
1. `_form_command()` window.py:2089-2117 builds `settings.Command(phrase, hotkey, min_confidence, cooldown_sec, apps, action_type, action_value, action_args)` and nothing else; the four v3.3 fields fall back to their dataclass defaults (listener.py:169-175: enabled=True, aliases=(), refire_on_silence=False, silence_delay_sec=2.0). It is called from `_update_form` (window.py:2276) and `form_save_clicked` (window.py:2529), so every Edit+Save rewrites them.
2. Nothing on a card is bound to them: `_build_command_card` window.py:1640-1767 only builds phrase/meta keycaps/action badge/"Only in"/warn/Edit/Delete/Test; `_render_editor` window.py:1571-1638 reads only phrase/hotkey/confidence/cooldown/apps/action. Measured: the role dict has no `switch`/`status`/`aliases`/`refire` key.
3. No editor controls exist: var block window.py:1088-1102 has none of the three vars (measured False), `by_field` window.py:2278-2286 has no aliases/refire keys, `add_command_clicked`/`edit_command_clicked` (window.py:2422-2490) never touch `enabled` → a disabled command would be re-enabled by any edit even after fixing (1).
4. Requirement 4's `_editor_key` half needs NO code: the key already holds `state["commands"]` (window.py:1585) and `Command` equality compares all 12 fields — MEASURED `(Command(...),) != (Command(... enabled=False ...),)` is True. Only a pin is needed.
5. Trap for the delay field (MEASURED): `settings.validate_silence_refire(False, "")` → `['silence_delay_sec: must be a number of seconds']` — settings.py:174-192 validates the delay even when re-fire is off, so a hidden/disabled delay entry with unparseable text WOULD block Save unless `_form_command` substitutes a valid value when the box is unchecked.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `_build_command_card` (window.py:1640-1767): add `widgets.Switch` in `actions_row` (36x20 r10 — `widgets.Switch.__init__` asserts `switch_height == 2*corner_radius`, widgets.py:63-66; SWITCH_OFF/SWITCH_ON/SWITCH_KNOB, `border_width=0`), an "Off" `CTkLabel`, phrase `text_color=MUTED` when `not command.enabled`, and one badges frame at card **row 4** (rows 0-3 are used; the actions row spans 0-3). Do NOT put badges at row 2/3 — `tests/test_app_filter_ui.py:149-155,189-199` pin apps=row 2, warn=row 3. New entry keys `switch`/`status`/`aliases`/`refire`; alias text `Also: "a", "b"` (`_ellipsis`, CARD_ALIAS_MAX), re-fire text `Auto-refire: {delay:g}s silence` (measured `f"{2.0:g}s"`→"2s", `1.5`→"1.5s").
- `command_switch_clicked(index)` + `_render_command_switches(state)` (run on EVERY `_render_editor`, both the rebuild and the early-return path): guard `state["errors"]`/`apply_running`, `select()`/`deselect()` only on change (never `toggle()`, window.py:22), then `import dataclasses` + `dataclasses.replace(cmd, enabled=…)` handed to the ONE apply path `_start_apply(..., closes_form=False)` (window.py:3049-3076 → controller.apply_settings → settings.save os.replace settings.py:510-523, restart only when `_restart_fields` changed, controller.py:708-717,746-761) — non-blocking on Tk.
- Vars: `aliases_var` (StringVar), `refire_on_silence_var` (BooleanVar), `silence_delay_var` (StringVar) beside window.py:1088-1102 with traces → `_field_changed`; `self._editing_enabled` beside `_stored_confidence` (window.py:518, reset 2412, set 2459); `add_command_clicked`/`edit_command_clicked` populate them (`", ".join(aliases)`, `f"{delay:g}"`, add → True/""/False/"2").
- `_build_editor_card` (window.py:1778-2087): after `apps_problem_label` (row 22) add Aliases head/entry/label (23/24/25) and "Fire again after silence" `CTkCheckBox(variable=…, onvalue=True, offvalue=False)` + "Silence delay (s)" entry + its label (26-28), renumbering only buttons 23→29 and message 24→30. Delay row toggled with `grid_remove()`/`grid()` in a `_paint_silence_delay()` called from `_build_editor_card` and the checkbox trace (L64 — never a rebuild). ctk_checkbox.py:39-41 (onvalue/offvalue), :118-119 (variable trace), :414-426 (`set()` writes the variable, echo blocked).
- `_form_command` (window.py:2089-2117): add `enabled=self._editing_enabled`, `aliases=self._parsed_aliases()` (split/strip/drop empties, invalid kept like `_parsed_apps` 2124-2133), `refire_on_silence=bool(var.get())`, `silence_delay_sec=` parsed number when the box is on, else the parsed number or `DEFAULT_SILENCE_DELAY_SEC` (trap 5). `_update_form`: `by_field` += "aliases"/"refire_on_silence"/"silence_delay_sec" (2280-2286) + their `_form_message_label`s + a per-alias `_vocabulary_problem` (unknown_words over each alias, blocks Save like the phrase rule).
REGRESSION: `test_V321_REG_edit_save_keeps_v33_fields` in `tests/test_commands_v33_ui.py` — opens Edit on `enabled=False, aliases=("clip that",), refire_on_silence=True, silence_delay_sec=3.0`, saves untouched, asserts the four on-disk JSON values (pre-fix Save is enabled — measured "SAVE BTN normal" — so it fails on the file assertion, not a load error). Run: `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG`.
Must stay green: test_commands_cards.py, test_commands_editor.py, test_commands_recorder.py, test_app_filter_ui.py, test_actions_ui.py, test_ui_shell.py, test_window.py, test_window_polish.py, test_window_switch_ring.py, test_window_responsiveness.py, plus test_command_aliases.py / test_silence_refire.py (core contracts the UI must not bypass).

ALTERNATIVES CONSIDERED
1. `controller.set_command_enabled(index, enabled)` on a new worker thread (`_switch_worker` → existing `REQUEST_APPLIED` handshake): the literal acceptance call, but duplicates the apply bookkeeping (`apply_running`, `_apply_closes_form`, `_apply_mic`, repaint) that `_start_apply` already owns — rejected as the smaller-risk plan, offered in the question.
2. Calling `controller.set_command_enabled` directly on the Tk thread: rejected — apply_settings may join a stop/start (up to ~2 s, window.py:3049-3051), the v3-01/v3-18 responsiveness contract.
3. Editing `Command` defaults / settings.py to tolerate missing fields: rejected — out of scope (settings.py/listener.py frozen) and it would hide, not fix, the window's data loss.

RISK / BLAST RADIUS
- `len(CTkSwitch) == 3` is pinned in test_window_responsiveness.py:661,693, test_window_polish.py:147, test_window_switch_ring.py:200-202; those windows use an UNLOADED controller (no cards), so a card switch is safe — but the switch must live on cards only, never in a header/settings card.
- Any card-row renumbering breaks the apps/warn grid pins (test_app_filter_ui.py:155,191-199) and their CTk `pady` scaling — hence badges at row 4.
- The card switch must be `widgets.Switch` (the `switch_height == 2*corner_radius` assert raises at build otherwise) and allow 3:1 contrast on SURFACE in both themes (already the measured ui_theme values).
- Must NOT change: settings.py / listener.py / controller.py / the apply+restart contract; the editor card must never be rebuilt while typing (L64); a click must never turn into a second apply while one runs. Activity rendering needs no change (it ignores unknown keys; events carry `auto_refire`, not `refire`) — only a pin.

QUESTION FOR ARCHITECT
Acceptance 1 names `controller.set_command_enabled(...)`; on the Tk thread it blocks up to ~2 s while listening. May the switch reuse `_start_apply` + `dataclasses.replace` (identical save/restart/non-blocking behaviour, no duplicate apply path), or do you require the literal controller call on a worker thread with the `REQUEST_APPLIED` handshake?

## LESSONS PROPOSED
- The Commands card's row layout is pinned by tests: apps badge = card row 2, warn line = row 3, `pady` measured through `_apply_widget_scaling` (tests/test_app_filter_ui.py:149-199). New card rows must go at row 4 — the actions column is `rowspan=4` (window.py:1715).
- `settings.validate_silence_refire` checks the delay even when re-fire is OFF (measured `(False, "")` → "silence_delay_sec: must be a number of seconds"), so any UI that hides/disables the delay entry must still hand Save a parseable value.
```

## Gate 1 decision (Architect)

APPROVE — solid root-cause analysis and plan; reuse `_start_apply(..., closes_form=False)` for the card switch (off the Tk thread) and apply the edge-case guards below.

Notes for Builder and Auditor:
1. **Answer to Question (Acceptance 1 — card switch apply path)**: Reuse `_start_apply(commands, state, closes_form=False)` with `dataclasses.replace(cmd, enabled=wanted)` instead of calling `controller.set_command_enabled(...)` synchronously on the Tk main thread. Calling `set_command_enabled` directly on Tk would block up to ~2 s while stopping/starting the listener, violating the non-blocking Tk invariant (`window.py:3050`). `_start_apply(..., closes_form=False)` runs on `APPLY_THREAD` through the single `controller.apply_settings` path (atomic `settings.save()` + restart if listening + `REQUEST_APPLIED` repaint) without closing an unrelated open editor form. In `command_switch_clicked(index)`: guard `state["errors"]`, `self.apply_running`, index bounds, and no-op (`wanted == cmd.enabled`), and revert the switch widget via `_render_command_switches(state)` whenever a click is refused. Run `_render_command_switches(state)` on both the rebuild and early-return paths of `_render_editor`, and guard `entry.get("switch") is not None` (e.g., while `pending_delete` replaces `actions_row`).
2. **`silence_delay_sec` guard when `refire_on_silence` is unchecked (Trap 5 extension)**: `settings.validate_silence_refire(False, 0.1)` also rejects out-of-range finite numbers, not just unparseable strings. In `_form_command()`, when the checkbox is unchecked, keep the parsed finite float only if `settings.MIN_SILENCE_DELAY_SEC <= delay <= settings.MAX_SILENCE_DELAY_SEC` (so a stored valid delay like `3.0` round-trips untouched); otherwise fall back to the command's stored valid delay (or `settings.DEFAULT_SILENCE_DELAY_SEC`) so an unchecked box never blocks Save. When checked, pass the parsed/raw value straight through to `settings.validate_command` so invalid/out-of-range delays show inline and block Save. Hide/clear the delay error when unchecked.
3. **Alias vocabulary check in both `_update_form()` and `form_save_clicked()`**: Put the per-alias `unknown_words(model, alias)` check in one helper and call it in both `_update_form()` and `form_save_clicked()` (so a direct Save call cannot bypass it). Skip the alias vocabulary check when `command.aliases` is empty, when `by_field["aliases"]` already has a validation error, or when `model is None` (avoid duplicating `CHECKING_MODEL`/`MODEL_FAILED` onto `aliases_problem_label` since `phrase_problem_label` already carries it and blocks Save). When editing an existing command (`editing_index is not None`) that already has a stored alias/delay problem, show the error immediately rather than leaving Save silently disabled until the field is touched (matching `action_problem` at `window.py:2308`).
4. **Card layout & existing test pins**:
   - Keep `row["phrase"]` at `row=0` (`tests/test_app_filter_ui.py:155`) with `text` equal to the quoted phrase only (`tests/test_commands_cards.py:96`); place the `"Off"` status label separately (e.g., beside `phrase` inside a row-0 frame or in `meta`/`actions_row`).
   - Keep `apps` at card `row=2` and `warn` at `row=3` (or `2` without `apps`) with their exact existing `pady` whenever `aliases` is empty and `refire_on_silence` is `False` (`tests/test_app_filter_ui.py:149-155, 189-199`). Place the aliases/re-fire badges frame at card `row=4` only when at least one badge is active.
   - Keep `widgets.Switch` on cards only (with `switch_height == 2 * corner_radius`, e.g. `36x20 r10`, `border_width=0`, `SWITCH_OFF`/`SWITCH_ON`/`SWITCH_KNOB`, `>= 3:1` contrast in both Dark and Light themes) so existing `len(CTkSwitch) == 3` tests on unloaded controllers remain green.
5. **Widget lifecycle & test hygiene (L68)**: Reset all new editor-card widget attributes (`aliases_entry`, `aliases_problem_label`, `refire_checkbox`, `silence_delay_row`, `silence_delay_entry`, `silence_delay_problem_label`) to `None` in `_render_editor()` alongside the existing resets (`window.py:1595-1615`). In `tests/test_commands_v33_ui.py`, use one module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` teardown (target `< 5 s` total), pin Activity rendering of an `auto_refire=True` trigger event, and cite installed `customtkinter` paths for any new widget API used (e.g. `CTkCheckBox`).