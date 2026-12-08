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

TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: `controller.py` and `updater.py` now support checking GitHub Releases and installing updates in place, but the UI (`window.py`) has no **UPDATES** card in Settings, no "Check for updates" or "Update now" button, no download progress display, and no update banner on the Activity tab.
REPRO: Open `window.StatusWindow` on the Settings tab and Activity tab while `controller.snapshot()["update"]["status"] == "available"`. Neither tab shows the available version, a Check for updates button, an Update button, or download progress.
SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order if updated). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Dedicated **UPDATES** card in Settings (`window.py`):
   - Add a dedicated **UPDATES** card in Settings between **BACKUP** and **ABOUT** (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **UPDATES** → **ABOUT**).
   - Shows the current version (`v<VERSION>`) and a live status label (`update_status_label`) driven by `snapshot["update"]`:
     - `"idle"` → neutral ready text (e.g. `"Current version: v2.3.0"`)
     - `"checking"` → `"Checking for updates\u2026"`
     - `"up_to_date"` → `"You're up to date"`
     - `"available"` → `"Update available: v<latest_version>"` (plus a clear note when `can_install` is `False`, e.g. dev/source copy cannot self-update)
     - `"downloading"` → `"Downloading v<latest_version>\u2026 <N>%"` (when `progress` is a float `0.0..1.0`) or `"Downloading v<latest_version>\u2026"` (when `progress is None`)
     - `"installing"` → `"Installing update\u2026"`
     - `"error"` → `update["message"]` in `ui_theme.BAD`
   - Buttons:
     - **Check for updates** (`check_updates_button`): calls `controller.check_for_update(silent=False)`; disabled while `status in ("checking", "downloading", "installing")`.
     - **Update to v<latest>** (`install_update_button`, accent styling): shown (via `grid()`/`grid_remove()`, never rebuilding the Settings tab!) ONLY when `status == "available"` and `can_install` is `True`; disabled while `status in ("downloading", "installing")`; clicking calls `controller.install_update(on_teardown=...)`.
   - Download progress bar (`update_progress_bar`, `CTkProgressBar`): shown (via `grid()`/`grid_remove()`) during `"downloading"` / `"installing"`, reflecting `update["progress"]`.
   - All widget updates guard against redundant `configure(...)` calls (L64 / no per-drain redraw churn when `snapshot["update"]` hasn't changed).
2. Dismissible update banner on the Activity tab (`window.py`):
   - When `snapshot["update"]["status"] == "available"` and not dismissed for that `latest_version`, display a clean banner on the Activity tab (`"Update available: v<latest_version>"`) with:
     - an **Update** button (when `can_install` is `True`, invoking the same `install_update_clicked` handler), and
     - a **Dismiss** button (hides the Activity banner for that `latest_version`; a subsequent manual Check for updates or a newer `latest_version` clears the dismissal).
   - While `status in ("downloading", "installing")`, the Activity banner (if visible) shows the download/install status without offering a second click.
3. Safe teardown on `install_update`:
   - Clicking **Update** invokes `controller.install_update(on_teardown=...)` cleanly off the Tk main thread (controller already runs on `vcv-update`); `on_teardown` never calls Tk widget methods from the worker thread (posts a quit/close request to Tk or stops the tray safely, matching `app.py`'s existing exit path).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_self_update_ui.py`, create ONE module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` and injected `update_checker` / `update_downloader` / `update_launcher` / `is_installed` seams (NEVER hit the real network or spawn a real installer).
   - Cover: Settings **UPDATES** card presence & order (`MICROPHONE → GENERAL → BACKUP → UPDATES → ABOUT`), Check for updates → `up_to_date`, Check for updates → `available` showing `install_update_button` + Activity banner, Dismiss hides Activity banner, clicking **Update** renders `downloading` (progress %) → `installing` → calls `update_launcher`, and `can_install=False` (source/dev build) hides/disables Update with clear notice.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_ui.py` includes a `V326_REG` test that triggers `check_updates_clicked()` with an injected checker returning a newer version, asserts the Settings **UPDATES** card and Activity banner display `"Update available: v9.9.9"` and the **Update** button, clicks **Update**, and verifies `downloading` progress renders and `update_launcher` is invoked cleanly (and verifies Dismiss hides the Activity banner).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`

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
v3-26-self-update-ui / Tier 2 (code)

SYMPTOM   MEASURED (OS-temp probe `/tmp/vcv_probe_ui.py`, real CTk root + real AppController on a temp settings.json, exit 0):
          has check_updates_button: False
          has install_update_button: False
          has update_status_label: False
          has update_progress_bar: False
          settings titles: ['MICROPHONE', 'GENERAL', 'BACKUP', 'ABOUT']
          controller has check_for_update/install_update: True True
          snapshot['update']: {'status':'available','current_version':'2.3.0','latest_version':'9.9.9',
                               'progress':None,'message':'','can_install':True,'release_url':None}
          activity banner specs (with status=='available'): []
          => controller state is reachable and carries "available"; the window simply never reads it.

ROOT CAUSE  The feature was never written on the UI side (absent code, not a defect):
          - window.py:1184 `_build_settings` docstring/body builds only rows 0..3: MICROPHONE (1201), GENERAL (1239),
            BACKUP (1374), ABOUT (1407); `_settings_card` (1483-1492) is the only card factory. No UPDATES card, no
            update attribute in `__init__` (window.py:614-620 ends at `settings_notice_label`).
          - The paint path has no update branch: `_render_settings` (1642-1652) calls sound/pause/about only, and
            `_render` (3495-3507) never passes `snapshot["update"]`.
          - The Activity banner engine ignores it: `_banner_specs` (4037-4056) returns error/mic/warning specs only
            (MEASURED [] above) and `_render_banners` (4020-4032) keys on kind/text/retry/dismiss only.
          - Data and actions exist: snapshot key at controller.py:1611, `check_for_update` 572, `install_update`
            616, progress at 657-659, teardown at 673-681, app-side silent startup check app.py:131-132.
          - Teardown contract: `install_update(on_teardown=...)` runs `on_teardown()` on `vcv-update-teardown`
            (updater.py:352-364, joined ≤8 s by the launcher BEFORE ResumeThread), so the callback must not call Tk
            (window.py:4925-4930 `_assert_main_thread`) but must still keep the app closing before the setup resumes
            (HYPOTHESIS, not measured: a fire-and-forget `request()` returns in µs and may let the suspended setup
            resume while the app is still alive; the installer sets `CloseApplications=no`, installer/VoiceCommands.iss:119).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
 1. window.py: add copy constants next to `SETTINGS_BACKUP_HELP` (~367); build the UPDATES card in `_build_settings`
    at scroller row 3 (`_settings_card(scroller, 3, "UPDATES")`), move ABOUT to row 4 — one-time build, later toggles
    via `grid()/grid_remove()` (L64). Widgets: `update_status_label`, `check_updates_button`,
    `install_update_button` (accent, hidden at build), `update_progress_bar` (CTkProgressBar, hidden at build);
    add the four attributes + `self._update_dismissed = None` to `__init__` next to `settings_notice_label`.
 2. New `_render_update(update)` called from `_render_settings` (1642): one cache key = the whole `update` dict in
    `self._rendered["update"]`; early return when unchanged, and per-widget "only configure what changed"
    (text/text_color/state/grid/grid_remove/bar.set) exactly like `_render_autostart` (3519-3533). Map the 7 statuses to
    the specified strings; `error` renders `update["message"]` in `ui_theme.BAD`; the `can_install is False` note when
    `available`; `check_updates_button` disabled while checking/downloading/installing; `install_update_button` shown
    only for `available` + `can_install` and disabled while downloading/installing.
 3. Handlers: `check_updates_clicked` clears the dismissal and calls `controller.check_for_update(silent=False)`;
    `install_update_clicked` calls `controller.install_update(on_teardown=self.teardown_for_update)`;
    `dismiss_update_clicked` stores `self._update_dismissed = latest_version`.
 4. Activity banner: add an update spec in `_banner_specs` when `status in ("available","downloading","installing")`
    and `latest_version != self._update_dismissed` (text per status, no action while downloading/installing); extend
    the `key` tuple in `_render_banners` (4024-4025) with the update text/action flags so the downloading→installing
    text change repaints; `_build_banner` gains an "Update" button (can_install) + "Dismiss" (available only).
 5. Teardown: `self._teardown_done = threading.Event()`; `_shutdown` (4916-4923) sets it in a `finally` (only after
    `on_exit()`/`close()` ran); `teardown_for_update()` posts the existing thread-safe `request(REQUEST_EXIT)`
    (window.py:722-724) then `self._teardown_done.wait(5.0)` — no Tk call on the worker thread, app.py's own exit path
    (app.py:99-105) does the closing, and the installer stays suspended until then (5 s < the launcher's 8 s join).
    No app.py change needed.
 REGRESSION: `test_V326_REG_...` in NEW `tests/test_self_update_ui.py`
   `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`
   One module-scoped `StatusWindow` on `shared_root` with `AppController(update_checker/update_downloader/
   update_launcher/is_installed=...)` + `close_controller()` in `finally` (L68/L57); fake downloader writes into tmp_path
   only (conftest already refuses urlopen/SuspendedProcess.create). The pre-fix-failing assertions must use PRE-EXISTING
   observables (L62): `[l.cget("text") for l in window.settings_titles]` and `window.banner_texts` — both exist today and
   both fail on the current code. Then: click Check (injected checker → newer) → assert Settings text and
   `"Update available: v9.9.9"` banner, click Update (fake downloader reports 0.5 then 1.0, fake launcher calls
   `teardown()`), drain until `downloading` progress is rendered → `installing`, assert launcher called + teardown ran
   and `window.tk_violations == []`; Dismiss hides the banner; `is_installed=False` hides Update + shows the note.
 Suites that must stay green: `tests/test_settings_tab.py` (its `SETTINGS_API` + card-order pin at
   tests/test_settings_tab.py:102-103 MUST be updated to the 5-card order), `tests/test_v33_polish.py`
   (V324_REG pins the same 4 titles at tests/test_v33_polish.py:234-235 — see the question),
   `tests/test_activity.py` + `tests/test_window.py` (empty-banner pins; idle status keeps them unchanged),
   `tests/test_self_update_core.py` (controller seams untouched), `tests/test_packaging.py` /
   `tests/test_suite_hygiene.py` (new test file hygiene).

ALTERNATIVES CONSIDERED
 - Rebuild the whole Settings tab on every update change: rejected — the item forbids it and it loses typed state in
   General/Commands (the reason `_settings_card` is build-once, and the reason `_render_microphone` caches).
 - Put Check/Update only in the Activity banner (no Settings card): rejected — the item and the tray/menu design keep
   the persistent controls in Settings; the banner is the ambient hint.
 - `on_teardown = self.on_exit` (reuse app.shutdown directly): rejected — it calls `window.close()`/`tray.stop()` from
   `vcv-update-teardown`, which trips `_assert_main_thread` (window.py:4925).

RISK / BLAST RADIUS
 - Adding a 5th card shifts ABOUT to scroller row 4 and appends to `settings_titles`; two existing order pins break
   (test_settings_tab.py:102-103, test_v33_polish.py:234-235).
 - `_render_settings` runs on every 100 ms drain: any un-cached configure would churn (L64); the single dict cache key
   must include progress, so a `downloading` tick repaints only the label/bar.
 - `_render_banners` key must cover the update text, else the banner freezes at "Update available" during download.
 - The dismissal must be cleared ONLY by a manual check or a newer `latest_version`, never by the silent startup check.
 - Must NOT change: controller.py/updater.py/settings.py/actions.py/tray.py/listener.py, installer, CLAUDE.md, .forge/**;
   no Tk call from `vcv-update*` threads; the existing error/mic banner behaviour and their texts.

QUESTION FOR ARCHITECT
May the builder also edit `tests/test_v33_polish.py:234-235` (V324_REG's exact 4-title Settings order pin, which the
mandated UPDATES card necessarily breaks)? SCOPE lists only `tests/test_settings_tab.py`, so without that permission the
suite cannot stay green.

DOCS FOR ARCHITECT: CLAUDE.md:17 names the Settings cards ("Microphone card … Backup card … About card") and needs the
UPDATES card sentence — left to you, the item forbids editing it.

## LESSONS PROPOSED
- A new Settings card breaks TWO order pins, not one: `tests/test_settings_tab.py:102` and `tests/test_v33_polish.py:235`
  both assert the exact `settings_titles` list, so every card-insertion item must budget both files.
- `AppController.exit()` deliberately skips joining the update thread while `status == "installing"` (controller.py:678-681),
  so an `on_teardown` that blocks on a main-thread shutdown Event cannot deadlock with it — reuse that wait instead of
  fire-and-forget (updater.py:352-364 resumes the setup as soon as the teardown callback returns).
```

## Gate 1 decision (Architect)

APPROVE — sound UI plan; amending scope to allow updating the second Settings card-order pin in `tests/test_v33_polish.py` and adding four binding implementation notes below.

AMENDED SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order), tests/test_v33_polish.py (update `V324_REG`'s Settings card-order list and `about` card index at lines 234–237). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, ui_theme.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.

Notes for the builder:
1. Live download progress & immediate state transitions (`controller.py` is read-only): `controller.check_for_update()`, `controller.install_update()`, and `on_progress()` update `self._update` without calling `self._notify()`, while `window.drain()` only calls `_render()` when `work or self._dirty`.
   - `check_updates_clicked()`, `install_update_clicked()`, and `dismiss_update_clicked()` must immediately repaint the update card and Activity banners (not wait for a future notify).
   - In `drain()`, when `not (work or self._dirty)` and `self._rendered.get("update", {}).get("status") in ("checking", "downloading", "installing")`, read `snapshot = self.controller.snapshot()` and if `snapshot["update"] != self._rendered.get("update")`, call only `_render_update(snapshot["update"])` and `_render_banners(snapshot)` — never full `_render()` (preserves `test_a_level_event_repaints_nothing` and costs zero snapshots while idle).
   - Guard `update_progress_bar.set(...)` when `progress is None` (set `0.0`, never pass `None`).
2. Activity update banner (`window.py`):
   - `ui_theme.py` is out of scope; use existing `"ok"` in `ui_theme.BANNER_BG`/`BANNER_BORDER` (with a non-warning icon badge rather than yellow `"!"`).
   - Do not collide **Update** and **Dismiss** in the same grid column in `_build_banner` (e.g. Update in `column=2`, Dismiss in `column=3`), and bind the update banner's Dismiss button to `self.dismiss_update_clicked` (not `self.dismiss_mic_warning_clicked`).
   - Include the update action/dismiss flags alongside `text` in `_render_banners`'s cache `key` tuple so transitions (`available` → `downloading` → `installing`) drop the buttons and repaint progress/install text cleanly.
3. `tests/test_v33_polish.py` (`V324_REG`): update both the expected title list at lines 234–235 (`["MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]`) and line 237 (`about = cards[4][0]` or lookup by title) so `V324_REG` keeps verifying Backup vs About widget containment.
4. Module-scoped window & teardown test isolation (`tests/test_self_update_ui.py`, L68):
   - Reset `self._exit_requested = False` in `_shutdown()` alongside setting `self._teardown_done` in `finally:`.
   - Remember `controller._install_update_worker`'s `teardown()` always calls `controller.exit()` (`controller._closed = True`). Keep ONE module-scoped `StatusWindow` on `shared_root` (with a non-destructive test `on_exit` stub when testing `teardown_for_update`), and ensure no test closes the shared controller before later tests in the same file run (either test `teardown_for_update()` via worker thread + `drain()` without invoking `controller.exit()` mid-module, or place the test that invokes `teardown()` last while ensuring `-k V326_REG` also passes standalone and fails pre-fix on pre-existing observables `window.settings_titles` / `window.banner_texts`).
   - Cite the installed CustomTkinter path/docs for `CTkProgressBar` (and any other new external API call) in your report.