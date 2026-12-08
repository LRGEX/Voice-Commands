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
USER-SPEC: user 2026-12-08 I62 (locked)
SYMPTOM: Three bugs observed during the live `v2.3.0` → `v2.4.0` self-update test:
1. Upgrading over an existing install leaves stale files inside `%LOCALAPPDATA%\Programs\VoiceCommands\_internal` (a leftover `_internal\backports\zstd` folder from a previous build crashed the upgraded `v2.4.0` on startup with `AttributeError: module 'backports.zstd' has no attribute 'ZstdError'`).
2. On startup/relaunch, the tray icon occasionally stays grey (paused) even while Listening is ON because `tray.refresh()` runs before `tray._setup()` makes the icon visible (`icon.visible = True`), caching `self._image = green` early so `_setup()` skips re-applying it after `NIM_ADD`.
3. On the Activity tab, when there are no active banners, `self.banners_frame` (`CTkFrame` with CTk's default `height=200`) remains gridded at row 0, leaving a ~200 px empty gap above the **LAST TRIGGER** card.
REPRO:
1. Inspect `installer/VoiceCommands.iss`: there is no `[InstallDelete]` section wiping `{app}\_internal` before installing new files.
2. In `tray.TrayIcon`: call `refresh()` with `controller.state == STATE_LISTENING` BEFORE `_setup(icon)` runs; observe that `_setup(icon)` calls `self.refresh()` (which skips setting `icon.icon` because `image is self._image`) BEFORE `icon.visible = True`.
3. Open `window.StatusWindow` on the Activity tab with no banners: `self.banners_frame.winfo_manager()` is `"grid"` (still mapped at CTk's default `200 px` height) instead of unmapped via `grid_remove()`.
SCOPE: installer/VoiceCommands.iss, tray.py, window.py, tests/test_v241_fixes.py (new), tests/test_installer.py / tests/test_tray.py / tests/test_activity.py (only if an existing assertion conflicts). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Clean upgrade in `installer/VoiceCommands.iss`:
   - Add an `[InstallDelete]` section that removes `{app}\_internal` (`Type: filesandordirs; Name: "{app}\_internal"`) before `[Files]` extracts the new build, so no stale Python packages or DLLs ever survive an upgrade.
   - `%APPDATA%\VoiceCommands\settings.json` (`{userappdata}\{#SettingsFolder}`) MUST NOT be touched by `[InstallDelete]`.
2. Fix tray icon startup race in `tray.py`:
   - Add a `threading.Lock` (`self._lock`) protecting `_image`, `_title`, `_stopped`, and icon updates in `refresh()` and `_setup()`.
   - In `_setup(self, icon)`: set `icon.visible = True` FIRST (so pystray registers the Win32 tray icon via `NIM_ADD`), THEN invalidate `self._image = None` and `self._title = None` and call `self.refresh()` so the current controller state (green V when Listening, grey V when Paused, red V on Error) and tooltip are ALWAYS pushed to Windows *after* the icon is visible.
3. Collapse empty `banners_frame` on Activity tab (`window.py`):
   - In `_build_activity_tab`: create `self.banners_frame` with `height=0` and hide it initially with `self.banners_frame.grid_remove()`.
   - In `_render_banners(self, snapshot)`: when `specs` is empty, clear children and call `self.banners_frame.grid_remove()` (so it occupies 0 px above **LAST TRIGGER**); when `specs` is non-empty, build the banner(s) and call `self.banners_frame.grid()`.
   - Ensure showing a banner (e.g. update available or error) and then dismissing/clearing it cleanly collapses the gap back to 0 px (`self.banners_frame.winfo_manager() == ""`).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v241_fixes.py`:
     - Verify `installer/VoiceCommands.iss` contains `[InstallDelete]` deleting `{app}\_internal` and does NOT delete `{userappdata}` / `SettingsFolder`.
     - Verify `tray.TrayIcon` startup race: simulate `controller.state = STATE_LISTENING` + `tray.refresh()` BEFORE `_setup(fake_icon)` runs, and assert `fake_icon` records `visible = True` BEFORE the final `icon = IMAGES[STATE_LISTENING]` assignment (fails pre-fix because `self._image` was cached before `_setup` and `visible = True` happened after!).
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`: verify `banners_frame.winfo_manager() == ""` when there are no banners, `banners_frame.winfo_manager() == "grid"` when an update/error banner appears, and `banners_frame.winfo_manager() == ""` again once dismissed/cleared.
   - Never open real microphones, real OS dialogs, real network connections, or spawn real installers in unit tests.
   - Cite Inno Setup `[InstallDelete]` docs (`https://jrsoftware.org/ishelp/index.php?topic=installdeletesection`) in `installer/VoiceCommands.iss`.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v241_fixes.py` includes `V328_REG` tests covering all three fixes: (1) `[InstallDelete]` `{app}\_internal` in `installer/VoiceCommands.iss`, (2) `tray._setup()` setting `visible = True` then re-applying `IMAGES[STATE_LISTENING]` even after an earlier pre-setup `refresh()`, and (3) `window.banners_frame.winfo_manager() == ""` when no banners exist (fails pre-fix because `banners_frame` stayed gridded at 200 px height).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG`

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
v3-28-v241-fixes (I62) · TIER 1 · KIND code — three independent bugs, all confirmed; one stated mechanism corrected.

SYMPTOM            All three reproduced with commands I ran (scratch scripts in $TEMP/v328, repo untouched):
1. Installer: `diff <(find %LOCALAPPDATA%\Programs\VoiceCommands\_internal -type f) <(find dist\VoiceCommands\_internal -type f)`
   → 58 files / 6 dirs exist ONLY in the live install: `setuptools/`, `tqdm-4.70.1.dist-info/`,
   `websockets-17.4.dist-info/`, 41 `api-ms-win-core-*` DLLs. The reported `_internal\backports\zstd`
   is no longer on this machine (a later clean install removed it) → that exact file not re-observed;
   the stale-file mechanism is measured.
2. Tray (real pystray 0.19.5 `Icon`, only `_message` stubbed so no shell call): after refresh→visible the
   recorded shell calls were `NIM_MODIFY`, `NIM_ADD` (handle built from the GREY image) and then NOTHING
   while `tray._image` and `icon.icon` were `IMAGES[listening]` → the tray stays grey forever.
3. Activity: CTk probe on a withdrawn root — the current `CTkFrame` (window.py:986-987) requests
   250 px (CTk default 200 × 1.25 DPI) and the row below sits at y=250; after `grid_remove()`
   `winfo_manager() == ""` and y=0.

ROOT CAUSE
1. `installer/VoiceCommands.iss`: no `[InstallDelete]` at all (grep → only `[UninstallDelete]` :147), and
   `[Files]` :127 is `ignoreversion recursesubdirs` = overwrite-only, so every file the new build no longer
   ships survives. MEASURED (diff above).
2. `tray.py:135-142` `_setup()` calls `self.refresh()` then `icon.visible = True`. MEASURED mechanism (pystray
   0.19.5): the image setter DROPS the shell update while hidden — `_base.py:127-138` "Setting this to an image
   while the icon is hidden has no effect until the icon is shown" — and `_visible` is assigned only AFTER
   `_show()` (`_base.py:174-189`). Any `refresh()` landing in that window (dispatcher notify,
   controller.py:1661) sets `_image`/`icon._icon` but never reaches NIM_ADD; every later refresh then
   short-circuits on `image is not self._image` (tray.py:113-119) → permanent grey. So the item's REPRO step 2
   ("cached before _setup") is NOT the trigger: a pre-setup refresh alone is harmless (measured: NIM_ADD uses
   the GREEN handle because `_show()` rebuilds the handle from `icon.icon`). The interleaving is what breaks it;
   the prescribed fix (visible FIRST, then invalidate `_image`/`_title`, then refresh) closes exactly that window.
   Same lost-update class applies to `_title`: `_base.py:146-153` also drops the title while hidden.
3. `window.py:986-987`: `CTkFrame(scroller)` with CTk's default `height=200` (`ctk_frame.py:20`) is always
   `grid()`ed at row 0, and `_render_banners` (window.py:4275-4283) only `_clear()`s children — it never
   unmaps the frame, so row 0 keeps its 200 px (250 px @125 %) request with zero children.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- installer/VoiceCommands.iss: new `[InstallDelete]` between `[Files]`/`[Setup]` and `[Files]`, entry
  `Type: filesandordirs; Name: "{app}\_internal"` only (+ comment citing
  https://jrsoftware.org/ishelp/index.php?topic=installdeletesection; Inno processes it before `[Files]`,
  after `PrepareToInstall`, so the quit request still runs first). Nothing else may be named.
- tray.py: `self._lock = threading.Lock()`; `refresh()`/`_setup()` hold it around `_image`/`_title`/`icon`
  setters; `stop()` reads/sets `_stopped` under the lock but must NOT hold it across `_ready.wait()` /
  `icon.stop()`; `_setup`: `icon.visible = True` FIRST, then clear `self._image = self._title = None`,
  then `self.refresh()`, `_ready.set()` stays in `finally` outside the lock.
- window.py: `_build_activity_tab`: `CTkFrame(scroller, height=0, ...)` + `.grid(...)` then
  `.grid_remove()`; `_render_banners`: at the top of the changed-key path, `grid_remove()` when `specs`
  is empty, `grid()` after building when non-empty.
- tests/test_v241_fixes.py (new): `V328_REG_install_delete_wipes_internal_only` (parse the section text:
  `{app}\_internal` present, no `{userappdata}`, no bare `{app}`; also assert `[InstallDelete]` index < `[Files]`
  index), `V328_REG_tray_setup_shows_then_repaints` (FakeIcon recorder, `tray.icon = fake`, listening +
  `tray.refresh()` BEFORE `tray._setup(fake)`, assert `visible=True` index < last `IMAGES[listening]` index and
  `fake.icon is IMAGES[listening]` — pre-fix measured order is `[icon, title, visible]` → fails by assertion),
  `V328_REG_activity_banners_collapse_when_empty` (ONE module-scoped `StatusWindow` on `shared_root` +
  `close_controller()`; `controller._set_update(status="available", latest_version="v9.9.9", ...)` + `drain()`
  → `"grid"`, `window.dismiss_update_clicked()` + `drain()` → `""`, initial → `""`; pin `winfo_manager()`, not px).
  Run: `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG`
- Must stay green: tests/test_tray.py (uses `tray._image`, `tray._stopped`), tests/test_installer.py
  (slow install uses `/DIR=<tmp>`, so [InstallDelete] only touches tmp; the model lives OUTSIDE `_internal`),
  tests/test_activity.py, tests/test_self_update_ui.py, tests/test_window.py. Full suite once, builder-side (RL8).

ALTERNATIVES CONSIDERED
- Installer: wipe the whole `{app}` in `[InstallDelete]` — rejected: re-extracts the ~1.9 GB Vosk model and
  overlaps with `[UninstallDelete]`; `_internal` is the only Python/DLL payload that can go stale.
- Tray: drop the `_image` cache and re-push the image on every `refresh()` — rejected: extra
  `NOTIFYICONDATA` round-trips on every controller notify and still leaves the same hidden-window hole
  between refresh and NIM_ADD; reordering after `visible = True` + invalidation fixes the cause.
- Banner: force the row's min-size to 0 / renumber Last-trigger to row 0 conditionally — rejected:
  `grid_remove()`/`grid()` is the project's established no-renumbering pattern (L64).

RISK / BLAST RADIUS
- `_title` has the same lost-update window (dropped while hidden) — the invalidation must cover both fields.
- `stop()` deadlock: holding `_lock` while waiting for `_ready` (which `_setup` sets under/after the lock)
  would hang Exit; keep the wait outside the lock.
- `[InstallDelete]` must never name `{userappdata}\{#SettingsFolder}`, `{app}` itself, or the bundled model /
  `assets`; first installs must stay a no-op (folders absent).
- Banner: the `key == self.banner_key` early return means the collapse only runs when the spec set changes —
  that is exactly the dismissal path, but the show branch needs `grid()` before the widgets, not after the loop.
- DPI: the empty gap is 200 px only at 100 %; 250 px here. The REG pins `winfo_manager()` so it stays DPI-safe.

QUESTION FOR ARCHITECT   none

## LESSONS PROPOSED
- Inno Setup: an upgrade only overwrites files the NEW build ships (`[Files] ignoreversion`), so removals need
  `[InstallDelete]`; measured 58 stale files (incl. 6 dirs) in the live 2.4.0 install vs `dist\VoiceCommands\_internal`.
- pystray 0.19.5 drops `icon.icon`/`icon.title` updates while `icon.visible` is False, and `_visible` is set
  AFTER `_show()` (`_base.py:127-138`, `174-189`): push state only after `visible = True`, and always invalidate
  the local image/title cache first.
- CTkFrame's default `height=200` request is scaled ×1.25 on this 125 % DPI PC (250 px); only `grid_remove()`
  reaches 0 px (a bare `height=0` frame still occupies 1 px).
```

## Gate 1 decision (Architect)

APPROVE — root causes are measured and the plan is in scope for all three fixes.

Notes for the builder:
- `tray.py` lock re-entrancy: `threading.Lock` is non-reentrant, so do not call `self.refresh()` from inside `with self._lock:` in `_setup()` if `refresh()` also acquires `self._lock`. Use an internal `_refresh_locked()` helper called under `self._lock` from both `refresh()` and `_setup()` (with `icon.visible = True`, `self._image = None`, `self._title = None`, and `self._refresh_locked()` inside the lock, and `self._ready.set()` in `finally:` outside the lock). Keep `_ready.wait()` and `icon.stop()` outside `self._lock` in `stop()`.
- `installer/VoiceCommands.iss`: keep `[InstallDelete]` scoped strictly to `{app}\_internal` (`Type: filesandordirs; Name: "{app}\_internal"`), placed before `[Files]`, with the Inno Setup `[InstallDelete]` doc URL in a comment.
- `window.py` & `tests/test_v241_fixes.py`: follow L68 with a single module-scoped `StatusWindow` on `shared_root` + `close_controller()`, and pin `winfo_manager()` (`""` vs `"grid"`) so the test is DPI-independent.