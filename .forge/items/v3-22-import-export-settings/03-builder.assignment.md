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

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Users cannot back up, share, or restore their Voice Commands configuration from the app; there is no Export or Import settings JSON workflow.
REPRO: Open the Settings tab in `window.StatusWindow`. There are no Export or Import buttons, and `settings.py` / `controller.py` provide no validated `export_settings` / `import_settings` helpers that refuse corrupt or invalid JSON files without touching active settings.
SCOPE: settings.py, controller.py, window.py, tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. `settings.py` export & import helpers:
   - `export_settings(config, path)` validates `config` (refusing invalid `Settings` with `ValueError`, matching `save()`) and writes it atomically to `path` via `save(config, path)` (temp file + `os.replace`, UTF-8 JSON).
   - `import_settings(path)` reads and validates the file strictly:
     - Missing file, unreadable file, invalid JSON, non-object JSON, or any settings/command validation error returns `(None, errors)` where `errors` is a non-empty list of human-readable strings (note: `settings.load()` returns defaults when a file does not exist — `import_settings()` MUST treat a missing file as an error, NOT silently import defaults!).
     - Valid file returns `(Settings, [])` with every field preserved (`commands` including `enabled`, `aliases`, `apps`, `action_type`/`action_value`/`action_args`, `refire_on_silence`, `silence_delay_sec`; plus `mic_device`, `model_path`, `theme`, `sound_on_trigger`, `pause_hotkey`, `version`).
2. `controller.py` export & import methods:
   - `controller.export_settings(path) -> tuple[bool, str]`: loads current settings if needed; if current settings have load errors (`self.settings_errors`), refuses with `(False, ...)` instead of exporting broken defaults; otherwise writes atomically to `path` via `settings.export_settings(...)` and returns `(True, "")` (or `(False, error_message)` on OS/write failure).
   - `controller.import_settings(path) -> tuple[bool, str]`: validates `path` via `settings.import_settings(path)` FIRST; on any error, leaves active in-memory settings, the active `settings.json`, and the running listener completely untouched and returns `(False, error_message)`. On success, applies the imported `Settings` through `self.apply_settings(imported)` (atomic save to `self.settings_path`, updates theme/sound/pause_hotkey, restarts listener if listening, stays paused if paused) and returns `(ok, message)`.
3. `window.py` Settings tab UI:
   - Add **Export…** and **Import…** buttons (and an inline status/error notice label) in the Settings tab's About card (near Settings file / Open folder, without disturbing existing About rows or the LRGEX developer logo).
   - Add optional injectable seams `browse_export_path=None` and `browse_import_path=None` on `StatusWindow.__init__`, resolved AT CLICK TIME (never bound in `__init__`, matching `action_browse_clicked` / L67) to `tkinter.filedialog.asksaveasfilename` (defaultextension `.json`, filetypes JSON) and `tkinter.filedialog.askopenfilename` (filetypes JSON).
   - Cancelling the dialog (`""` or `None`) is a clean no-op (no file written, no error).
   - Export and Import run off the Tk main thread (worker thread → `requests` queue, like `_start_apply`) so Tk never blocks on disk I/O or listener restart; buttons disable while an operation is in flight; completion shows a clear success or error message in the notice label and refreshes theme / Commands / Settings state on Import.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_import_export_settings.py`, cover core round-trip, missing/corrupt/invalid JSON refusal (active `settings.json` byte-identical after failed import), controller pause-stays-paused / listening-restarts behavior, and UI Export/Import + cancel + error notice using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and injected `browse_export_path` / `browse_import_path` seams (NEVER open real OS dialogs, real mic streams, or touch real `%APPDATA%`).
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_import_export_settings.py` includes a `V322_REG` test that calls `controller.import_settings(bad_path)` on both a missing file and a corrupt/invalid JSON file, asserting `(False, msg)` is returned and the active `settings.json` is byte-identical afterward, AND calls `export_settings` + `import_settings` round-trip preserving all v3.3 command fields (`enabled`, `aliases`, `refire_on_silence`, `silence_delay_sec`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`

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
v3-22-import-export-settings · TIER 1 · KIND code · single investigator

SYMPTOM            MEASURED (py -3 -c on HEAD a7a49e7, repo read-only):
  hasattr(settings,'export_settings')/('import_settings') -> False, False
  hasattr(AppController,'export_settings')/('import_settings') -> False, False
  StatusWindow.__init__ params: (controller, root, on_exit, drain_ms, open_settings,
    list_running_apps, browse_executable, read_modifiers)  -> no export/import seams
  grep: zero Export/Import widgets in the About card (window.py:1345-1362), zero
    `asksaveasfilename` anywhere. Baseline green: 47 passed
    (tests/test_settings.py + tests/test_suite_hygiene.py, 1.26 s).

ROOT CAUSE         MEASURED: the feature does not exist (no helper, no controller method, no
  UI, no seam). Three traps that decide the fix:
  (a) settings.load() WRITES defaults when the path is missing — settings.py:430-437
      `if not os.path.exists(target): settings = Settings(); save(settings, target)`.
      Measured: load(<missing>) -> errors=[] and `file created= True`. A naive
      import_settings built on load() therefore "imports" defaults and creates the
      user's chosen file at the bad path.
  (b) load() returns a PARTIAL Settings plus errors on a bad entry. Measured: a 2-command
      file with one bad phrase -> commands ['ok phrase'], errors ['commands[1]: phrase
      may only use…']. Any non-empty error list must reject the import.
  (c) settings.save() does NOT validate (settings.py:510 `def save(settings, path=None)`,
      body is makedirs/temp/os.replace only; no ValueError in settings.py). So the
      item's "refusing invalid Settings with ValueError, matching save()" has no
      referent — export_settings must define its rule (see QUESTION).
  HYPOTHESIS (from code, not run): export/import on the Tk thread would freeze the UI —
  apply_settings joins the listener stop (controller.py:391-417, JOIN_TIMEOUT 2 s).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- settings.py: `export_settings(config, path)` -> ValueError when config is not a
  `Settings` / any command or scalar rule fails (reuse validate_command + the load()
  field rules), then `save(config, path)` (already atomic, 510-528). `import_settings(path)`
  -> `os.path.exists(path)` FIRST (else `(None, [f"{path}: no such file"])`, nothing
  created), then `load(path)`; any `errors` or empty command list -> `(None, errors)`;
  else `(config, [])`.
- controller.py: `export_settings(path)`: `ensure_settings_ready()` (559, no model) when
  `self.settings is None`; refuse on `self.settings_errors`; call settings.export_settings;
  catch OSError -> `(False, ...)`; else `(True, "")`. `import_settings(path)`: settings.
  import_settings FIRST, no state touched on failure; on success `self.apply_settings(
  imported)` (719-778 already saves atomically, sets sound_on_trigger, restarts only when
  listening, stays paused) and return that pair with None normalised to "".
- window.py: seams `browse_export_path=None, browse_import_path=None` stored raw and
  resolved in the click handlers as `self._browse_export_path or tkinter.filedialog.
  asksaveasfilename` (asksaveasfilename needs `defaultextension=".json"` + JSON
  filetypes; stdlib https://docs.python.org/3/library/dialog.html#tkinter.filedialog.asksaveasfilename),
  exactly like action_browse_clicked (2408-2419, L67). About card rows 5/6: Export…,
  Import…, one notice label (leave rows 1-4 and the LRGEX row untouched). New worker
  thread per click + NEW tuple kinds in `drain` (407-412 / 731-737) — an unknown kind is
  silently dropped there, so without a branch the buttons stay disabled forever.
  Disable both buttons while in flight; on completion set the notice, `apply_theme(
  controller.theme)` (else `_render_theme` 3633-3637 prints "the theme was not saved"
  on the adoption), `self._editor_key = None`, repaint; cancel ("",None) = no-op.
- tests/test_import_export_settings.py: module-scoped StatusWindow on `shared_root` +
  `app_helpers.make_controller(path, model)` + `close_controller`/`discard_window` (L68;
  no CTk()/tk_root() call — test_suite_hygiene pins that), injected seams, no real dialog.
REGRESSION: `test_V322_REG_import_refuses_and_roundtrip` in tests/test_import_export_settings.py.
  Start it with `assert callable(getattr(controller,"import_settings",None))` (+ settings
  module pair): pre-fix that is a plain AssertionError, never AttributeError/load text
  (RL10). Then: missing path and corrupt/invalid JSON -> (False, msg), `settings.json`
  bytes identical, missing path still absent; export+import round-trip keeps enabled,
  aliases, apps, action_type/value/args, refire_on_silence, silence_delay_sec, mic_device,
  model_path, theme, sound_on_trigger, pause_hotkey, version.
RUN: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`
Stay green: tests/test_settings.py, test_settings_tab.py, test_controller.py,
  test_window.py, test_app.py, test_suite_hygiene.py, test_packaging.py.

ALTERNATIVES CONSIDERED
- Write the imported file into `settings_path` first, then `load()` it: rejected — it
  mutates the active file before validation, so a corrupt import is not byte-identical
  (acceptance 2) and a missing path would be created (trap a).
- Put the validation into `save()`: rejected — every existing save path (controller apply,
  load's default creation) would start refusing inputs load() still accepts; large
  blast radius for no gain.
- Synchronous export/import in the click handler: rejected — the import restarts a
  listener (≤2 s join) on the Tk thread.

RISK / BLAST RADIUS
  Things that could change behaviour: (1) `_render_theme`'s "theme was not saved" line on
  import adoption — fix by calling apply_theme explicitly; (2) a new worker kind without a
  `drain` branch; (3) `apply_settings` clears `settings_errors` (749) — an export right
  after a failed import would then succeed (correct, but pin it); (4) import while paused
  with a stale `_restart_pending` run can start a listener — keep the paused test on a
  cleanly paused controller; (5) tests/conftest.py:107-126 guards only
  `tkinter.filedialog.askopenfilename`, so a forgotten `browse_export_path` seam would
  open a REAL save dialog — either inject it in every UI test or extend that guard.
  Must NOT change: load()/save() semantics, listener.py, apply_settings' restart rules,
  About rows 1-4 and the LRGEX logo, the byte-identity of settings.json on a refused import.

QUESTION FOR ARCHITECT
  settings.save() validates nothing (settings.py:510), so "invalid Settings -> ValueError,
  matching save()" is undefined. Is the intended rule: not a `Settings` instance, OR any
  `settings.validate_command` problem on any command (including duplicate phrases/aliases
  across commands), OR a bad theme / sound_on_trigger / mic_device / model_path /
  pause_hotkey per load()'s field rules?

## LESSONS PROPOSED
- settings.load() CREATES the target with defaults when it is missing (settings.py:430-437; measured:
  errors=[] and file created). Any "open a file the user picked" helper must os.path.exists first.
- window.drain silently drops tuple request kinds it does not know (window.py:731-737): a new worker's
  completion must add its own branch or the UI never re-enables.
- tests/conftest.py's no_real_filedialog rails only `askopenfilename` (:111-121); `asksaveasfilename`
  has no safety net yet.
```

## Gate 1 decision (Architect)

APPROVE — plan is solid; export validation rule defined below and `tests/conftest.py` added to scope for the `asksaveasfilename` guard.

AMENDED SCOPE: settings.py, controller.py, window.py, tests/conftest.py (extend `no_real_filedialog` to also guard `tkinter.filedialog.asksaveasfilename`), tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.

Builder notes:
- **Answer to `export_settings` validation question**: Raise `ValueError` (without writing `path`) if:
  1. `config` is not a `Settings` instance, OR
  2. `config.commands` is not a non-empty sequence of `Command` instances, or any command fails `validate_command` (including duplicate phrases/aliases across commands), OR
  3. any scalar field fails `load()`'s field rules (`_theme_problem`, `_sound_problem`, `_mic_problem`, non-empty `str` `model_path`, or `validate_pause_hotkey`).
  Then write atomically via `save(config, path)`. Keep `save()` and `load()` semantics unchanged.
- **`controller.export_settings` / `import_settings`**:
  - `export_settings(path)`: call `ensure_settings_ready()` when `self.settings is None`; if `self.settings_errors` is non-empty, return `(False, ...)` without writing; catch `(OSError, ValueError)` from `settings.export_settings` and return `(False, str(exc))`; on success return `(True, "")`.
  - `import_settings(path)`: call `settings.import_settings(path)` first; on failure return `(False, "; ".join(errors))` without touching `self.settings`, `self.settings_path`, or the listener. On success, delegate to `self.apply_settings(imported)` and return `(ok, message or "")`.
- **`window.py`**:
  - On successful Import completion in `drain`, adopt `self.controller.theme` via `self.apply_theme(...)` before `_render()` (avoiding the false `THEME_NOT_SAVED` notice), clear `self._editor_key = None`, and ensure Settings controls (mic, sound, pause hotkey, theme) and Commands cards refresh from the imported settings.
  - Ensure both Export… and Import… buttons disable while an export/import worker is in flight and always re-enable when the worker posts its completion tuple to `requests`.
- **`tests/conftest.py`**: Add `monkeypatch.setattr(tkinter.filedialog, "asksaveasfilename", forbidden)` inside `no_real_filedialog` so no test can ever open a real OS Save dialog.
- **Test hygiene (L68)**: Use ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and `discard_window()` in `tests/test_import_export_settings.py`, and cite stdlib docs for `tkinter.filedialog.asksaveasfilename`.