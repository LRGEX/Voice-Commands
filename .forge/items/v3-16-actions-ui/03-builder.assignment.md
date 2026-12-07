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

ITEM: v3-16 Non-hotkey actions UI (Commands editor Action Type selector + card/Activity display + Command Test button)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I51 (locked): Commands tab inline editor has an Action Type selector (`Hotkey` / `Media key` / `Type text` / `Launch app` / `Open URL`) that swaps the input control per type (hotkey recorder, media dropdown, text entry, executable path + optional arguments + Browse button, URL entry), command cards and Activity Last Trigger / Recent display the action cleanly, and each command card has a "Test" button that runs `controller.test_command()`.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-15-actions-core-r` added `actions.py`, `Command.action_type`/`action_value`/`action_args`, `settings.validate_action`, and `controller.test_command()`, but `window.py` has no UI for non-hotkey actions:
1. `window.py` `_form_command()` rebuilds `settings.Command(...)` without `action_type`/`action_value`/`action_args`, so editing and saving a non-hotkey command silently resets it to `hotkey` and wipes `action_value` (L67).
2. Command cards show empty keycaps for non-hotkey commands, have no "Test" button, and Activity Last Trigger / Recent show empty keycaps for non-hotkey triggers.

WANTED:
1. Inline command editor (`window.py`):
   - Add an **Action type** selector (`self.action_type_menu` / `CTkOptionMenu` or `CTkSegmentedButton`, bound to `self.action_type_var`) with the 5 choices: `Hotkey`, `Media key`, `Type text`, `Launch app`, `Open URL` (mapped to `actions.ACTION_HOTKEY`..`ACTION_URL`).
   - Swap the action input area cleanly via `grid_remove()` / `grid()` (L64) when the action type changes:
     - `hotkey`: existing hotkey recorder + "Type it instead" + entry (unchanged behaviour).
     - `media`: `CTkOptionMenu` (`self.media_key_menu`, bound to `self.media_key_var`) listing the 6 `actions.MEDIA_KEYS` with human-readable labels (`Play / Pause`, `Next track`, `Previous track`, `Mute`, `Volume up`, `Volume down`).
     - `type`: `CTkEntry` (`self.action_text_entry`, bound to `self.action_value_var`) for the text to type.
     - `launch`: `CTkEntry` (`self.action_path_entry`, bound to `self.action_value_var`) + `"Browse…"` button (`self.action_browse_button`, calling an injectable `browse_executable` seam on `StatusWindow.__init__` defaulting to `tkinter.filedialog.askopenfilename`, so tests NEVER open a real OS file dialog!) + optional `"Arguments (optional)"` `CTkEntry` (`self.action_args_entry`, bound to `self.action_args_var`).
     - `url`: `CTkEntry` (`self.action_url_entry`, bound to `self.action_value_var`) for `https://...` / `http://...`.
   - Switching away from `hotkey` disarms the hotkey recorder cleanly.
   - Update BOTH `_form_command()` AND `_update_form()` `by_field` (L67) so `action_type`, `action_value`, and `action_args` are populated on Edit, validated live via `settings.validate_command` / `settings.validate_action(..., check_exists=True)` (showing problems on an `action_problem_label` / `hotkey_problem_label` and disabling Save when invalid), and preserved on Save.
2. Command cards (`window.py`):
   - For `action_type == "hotkey"`: keep today's keycaps display byte-for-byte identical.
   - For non-hotkey actions (`media`, `type`, `launch`, `url`): display `command["action_label"]` (or `actions.action_summary(...)`) in a clean styled badge/label instead of empty keycaps.
   - Add a **"Test"** button (`entry["test_button"]`) in the card's `actions` row alongside Edit and Delete: clicking it calls `self.controller.test_command(command)` (with a clean non-blocking status/error notice if `controller.snapshot()["action_test_error"]` is set, never blocking Tk).
3. Activity tab (`window.py`):
   - In Last Trigger card and Recent rows: when `entry.get("action_type", "hotkey") == "hotkey"`, render keycaps as today; for non-hotkey entries, display `entry.get("action_label") or entry.get("hotkey", "")` cleanly (no empty keycaps).

SCOPE: `window.py`, tests. No changes to `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_command` + injected `action_runner` and `browse_executable`; NEVER open real OS dialogs, NEVER fire real actions, NEVER show a visible window):
- **REGRESSION**: editing and saving an existing non-hotkey command (e.g. `action_type="media"`, `action_value="play_pause"`, `hotkey=""`) preserves `action_type="media"` and `action_value="play_pause"` in `settings.json` (fails pre-fix: `_form_command` resets it to `hotkey` / `""`).
- Editor type switching: selecting each of the 5 types shows the right input control and hides the others; switching away from `hotkey` disarms the recorder; saving a `media`, `type`, `launch` (existing tmp file + args), and `url` command persists cleanly to `settings.json`.
- Live validation: invalid URL (`javascript:alert(1)`), missing launch file path, and empty `type` text show an error and disable `form_save_button`; `browse_executable` seam populates `action_value_var` without opening a real dialog.
- Command card display + Test button: non-hotkey card displays `action_label` instead of empty keycaps; clicking the card's Test button invokes the controller's injected `action_runner` with that command without restarting the listener.
- Activity tab: a triggered non-hotkey event renders its `action_label` in Last Trigger and Recent rows.
- Existing `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_activity.py`, and `tests/test_app_filter_ui.py` stay green.

OUT OF SCOPE: hotkey recorder VK fix (`v3-17`), `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER open real file dialogs or fire real actions in tests (use injected seams + conftest guards, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)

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

## ITEM / TIER
`v3-16-actions-ui` — Non-hotkey actions UI (editor Action Type selector + card/Activity display + Command Test button) · **TIER 2** · KIND code.

## SYMPTOM
Reproduced (OS-temp pytest probes driving the REAL window + REAL `settings.validate_command`; repo untouched):
```
CARDS [(0, 'media', 'play_pause', 'empty')]        # keycaps frame has 0 children
CARD_KEYS [... 'edit','index','keys','phrase','warn']   # no 'test_button'
form_open True / save_state disabled / form_command hotkey '' ''
PRE hotkey problem "'' is not a keyboard shortcut"
WRITTEN [{'phrase':'discord clip that','hotkey':'alt+c',...,
          'action_type':'hotkey','action_value':'','action_args':''}]   # media action LOST
LAST keys_holder children []      RECENT chip 'Pressed'
SNAPSHOT_KEYS [... 'warnings']    # no 'action_test_error'
RUNNER CALLS ['play some music']  # controller.test_command works today
```
Probes: `PYTHONPATH=<repo> py -3 -m pytest <temp>/test_v316_probe{,2,3}.py -p vcv_tests_conftest -q -s` (probe conftest loads the real `tests/conftest.py` by file path; all 3 exit 0 after fixes to the probe itself).

## ROOT CAUSE
All MEASURED (probe output + source read):
1. `window.py:1870-1885` `_form_command()` builds `settings.Command(phrase, hotkey, min_confidence, cooldown_sec, apps=…)` — the three action fields are never passed, so `Command`'s defaults (`listener.py:153-155`) make every form command a `hotkey` command with `action_value=""`. Probe 3 shows the written JSON.
2. `window.py:1949-1965` `_update_form()`'s `by_field` has only `phrase/hotkey/min_confidence/cooldown_sec/apps`, so `validate_action`'s `action_value: …` problems reach `problems` (Save blocked at `:1995-1998`) but are never displayed; `settings.py:319-322` already applies `validate_action(..., check_exists=True)`.
3. Card: `window.py:1572` `keys = widgets.keycaps(meta, command.hotkey)` with `hotkey=""` draws an empty frame (probe: 0 children); `window.py:1615-1651` builds only Edit/Delete, no Test.
4. Activity: `window.py:3281` `_set_keycaps(last.get("hotkey"))` → `:3284-3295` clears `keys_holder` and draws nothing for `""`; `_row_outcome` `:3532-3538` → chip `"Pressed"` (probe). History/last-trigger dicts DO carry `action_type`/`action_label` (`controller.py:855-868`, `:889-893`).
5. Data-shape facts for the fix: `editor_state()["commands"]` are `Command` objects (`controller.py:634`) — **no `action_label` attribute**; only `snapshot()["commands"]` dicts have it (`controller.py:67-76`). `snapshot()` has **no** `action_test_error` key (measured); the controller exposes the plain attribute (`controller.py:180`, set at `:966-972`).
6. `import tkinter` does not expose `filedialog` (measured `hasattr(tkinter,'filedialog') == False`) — the Browse seam needs an explicit `import tkinter.filedialog`.

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
- `StatusWindow.__init__` (`window.py:398`): add `browse_executable=None`, resolved in the body to `tkinter.filedialog.askopenfilename` (+ explicit `import tkinter.filedialog`); `_build_editor` (`:1018-1037`) gains `action_type_var`, `media_key_var`, `action_value_var`, `action_args_var` with `_field_changed` traces.
- `_build_editor_card` (`:1660`): "Action type" `CTkOptionMenu` (5 labels → `actions.ACTION_*`), wrap the existing hotkey block in `self.hotkey_panel`, add one panel frame per type in `self.action_panels = {"media"|"type"|"launch"|"url"}` with `media_key_menu`/`action_text_entry`/`action_path_entry`+`action_browse_button`+`action_args_entry`/`action_url_entry`, plus `action_problem_label`; show/hide with `grid_remove()`/`grid()` in `_paint_action_panel()` (L64), initial state read from `action_type_var` (a repaint rebuilds the card), and call `_stop_recording()` when leaving `hotkey`. Add new entries to `_set_form_fields_enabled` (`:2221`).
- `_form_command` (`:1870`) passes `action_type`/`action_value`/`action_args` (hotkey → `""`, `""`); `_update_form` (`:1949`) adds those three names to `by_field`, feeds `action_problem_label` (value/args) and leaves hotkey problems on `hotkey_problem_label`; Save stays disabled while any problem exists.
- Cards: hotkey path untouched (`:1572`); non-hotkey → badge label with `actions.action_summary(command)` in the same meta row; add `entry["test_button"]` → `controller.test_command(command)`; put `controller.action_test_error` into the `_render_editor` key (`:1505-1509`) and show it on `editor_notice_label` (never blocking).
- Activity: `_render_last`/`_set_keycaps` and `_render_recent`/`_update_recent_row`/`_row_outcome` branch on `entry.get("action_type","hotkey")`; hotkey rendering byte-identical (`Pressed Alt+C` is pinned), non-hotkey shows `entry["action_label"]`; `_render_recent`'s key (`:3406`) also includes the action fields.

REGRESSION: `test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action` in **`tests/test_actions_ui.py`**
`py -3 -m pytest -q -rf tests/test_actions_ui.py -k V3_16_ACTION_REG`
Pre-fix fails by assertion twice (MEASURED): `_form_command().action_type` is `hotkey`, and `form_save_button` is `disabled`; then Save and assert `settings.json` keeps `action_type="media"`, `action_value="play_pause"`.
Stay green: `tests/test_commands_cards.py`, `test_commands_editor.py`, `test_commands_recorder.py`, `test_app_filter_ui.py`, `test_activity.py`, `test_window.py` (chip `Pressed Alt+C` at `:204`, keycaps at `:235`), `test_multi_command.py`, `test_pause_hotkey_*`, `test_ui_shell.py`; builder runs the full suite once.

## ALTERNATIVES CONSIDERED
- Rebuild `Command` from a per-type dict of widgets instead of one panel per type: more branching in `_form_command`, no clean `grid_remove()` swap or testable visibility → rejected.
- Make `controller.snapshot()` carry `action_test_error` (as the item's snippet implies): `controller.py` is out of scope and the attribute already exists → rejected.

## RISK / BLAST RADIUS
`_build_editor_card`'s hard-coded rows 4–23 must be re-laid out for the new panels (no test pins form row numbers, but `recorder_field`/`hotkey_entry` visibility pins at `test_commands_recorder.py:288-301` and `confidence_notice_label` at `test_commands_cards.py:397` must keep working); `_render_editor`'s key must include the action type indirectly (a model-load repaint must not snap back to the hotkey panel) and `controller.action_test_error` (else the Test failure never paints). Must NOT change: hotkey card keycaps and rows 2/3 (apps badge/warn, `test_app_filter_ui.py:191-196`), `Pressed Alt+C`, keys without action keys in `history` (default `hotkey`), and any `actions.py`/`settings.py`/`controller.py`/`listener.py`/`tray.py` behaviour.

## QUESTION FOR ARCHITECT
`controller.snapshot()` has no `actor_test_error` key and `controller.py` is out of scope — approve reading the `controller.action_test_error` attribute directly (my plan), or do you want the item to allow a one-line `snapshot()` addition instead?

## LESSONS PROPOSED
- A probe outside the repo cannot reuse `tests/conftest.py` via `-p conftest`/`conftest.py` (root conftest wins / `ImportPathMismatchError` on `tests/conftest.py`); load it by file path in a uniquely named plugin module (`-p vcv_tests_conftest`) and add `-p`-only fixtures.
- `import tkinter` alone does NOT provide `tkinter.filedialog` (measured `hasattr == False`) — an injected Browse seam must import the submodule.
- `editor_state()["commands"]` are `Command` objects while `snapshot()["commands"]` are dicts with `action_label` (`controller.py:634` vs `:67-76`); cards must use `actions.action_summary(command)`.

## Gate 1 decision (Architect)

APPROVE — read `controller.action_test_error` directly (`controller.py` stays untouched and out of scope); follow the notes below.

Notes for the builder:

1. **Answer to Question (`controller.action_test_error`)**: Read `controller.action_test_error` directly rather than modifying `controller.py`. Follow the existing `sound_test_error` read-and-clear pattern ([window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py#L3706-L3712), [controller.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/controller.py#L177-L180)):
   - Do **not** put `controller.action_test_error` into `_render_editor`'s rebuild `key` (that would destroy/rebuild every card on a Test failure and leave the error stuck on the controller).
   - Instead, adopt and clear `self.controller.action_test_error` into a window attribute (e.g. `self.action_test_message`) and update `editor_notice_label` in place before the `if key == self._editor_key: return` early exit.
   - Clear `self.action_test_message = ""` when clicking a card's Test button (before calling `self.controller.test_command(command)`), and on form open/save/delete so stale test errors do not linger.
   - Pin both the success path (injected `action_runner` called without restarting the listener) and the failure path (raising `action_runner` populates `editor_notice_label` non-blockingly and clears on the next Test click).

2. **`browse_executable` seam and `conftest.py` guard (F117/L42)**:
   - Add `browse_executable=None` to `StatusWindow.__init__`, add an explicit `import tkinter.filedialog`, and resolve `(self._browse_executable or tkinter.filedialog.askopenfilename)` inside the Browse click handler so both injected seams and monkeypatches intercept.
   - If `browse_executable()` returns `""` or `None` (cancelled dialog), leave `action_value_var` untouched (do not wipe an existing path).
   - Add an autouse `no_real_filedialog` guard in [tests/conftest.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/conftest.py) blocking `tkinter.filedialog.askopenfilename` so no test can ever pop an OS file dialog.
   - Cite stdlib `tkinter/filedialog.py` (`askopenfilename`) per standing rule 3.

3. **Editor state, panel swap, widget cleanup, and live validation**:
   - On `add_command_clicked()`: initialize `action_type_var` to `"Hotkey"`, `media_key_var` to `"Play / Pause"` (valid default), `action_value_var` to `""`, and `action_args_var` to `""`.
   - On `edit_command_clicked(index)`: populate `action_type_var` from `command.action_type`; for `media`, set `media_key_var` via `actions.MEDIA_LABELS` (and `action_value_var`/`action_args_var` to `""`); for `type`/`launch`/`url`, set `action_value_var` to `command.action_value` and `action_args_var` to `command.action_args` (and `media_key_var` to `"Play / Pause"`).
   - Call `_paint_action_panel()` at the end of `_build_editor_card()` so a background model-load repaint preserves the currently selected non-hotkey panel; switching away from `hotkey` must call `_stop_recording()` and unbind `<KeyPress>`.
   - Reset all new editor widget references (`action_type_menu`, `hotkey_panel`, `action_panels`, `media_key_menu`, `action_text_entry`, `action_path_entry`, `action_browse_button`, `action_args_entry`, `action_url_entry`, `action_problem_label`) in `_render_editor`'s cleanup block before rebuilding `editor_list`, and include the new input controls in `_set_form_fields_enabled`.
   - In `_update_form`: add `"action_type"`, `"action_value"`, `"action_args"` to `by_field`. Keep `hotkey` errors on `hotkey_problem_label` (and hide/clear `action_problem_label` in `hotkey` mode); for non-hotkey modes, show `action_type`/`action_value`/`action_args` problems on `action_problem_label`. If an edited existing command already has an invalid stored `action_value` or `action_args` (e.g. a moved `launch` executable), display the problem immediately without waiting for `touched`, mirroring `cooldown_extra`.

4. **Cards and Activity cache keys**:
   - Keep `entry["keys"]` present on every card (for `editor_helpers.CARD_KEYS` compatibility) and keep hotkey cards byte-for-byte unchanged; place `entry["test_button"]` in the card's `actions` row alongside Edit/Delete (and `None` while inline delete confirm is active).
   - In `_render_last`: include `action_type` and `action_label` in `_rendered["last"]`, and key `_set_keycaps` on `(action_type, hotkey, action_label)` (not `hotkey` alone, since consecutive non-hotkey triggers both have `hotkey=""` and would otherwise skip repainting `keys_holder`).
   - In `_render_recent`: include `action_type` and `action_label` in `_rendered["recent"]`; in `_row_outcome`, keep hotkey `"Pressed " + keys` byte-identical and return `entry.get("action_label") or entry.get("hotkey") or ""` for non-hotkey fired entries.