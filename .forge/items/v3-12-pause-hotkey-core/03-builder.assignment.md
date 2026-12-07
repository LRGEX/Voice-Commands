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

ITEM: v3-12 Global pause/resume hotkey core (Win32 RegisterHotKey + settings + controller)
TIER: 1
KIND: code
risk: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): one global pause/resume keyboard hotkey (blank = off) that toggles Listening ON/OFF from anywhere (including in-game), implemented via Win32 `RegisterHotKey` (official OS API, NO global `WH_KEYBOARD_LL` keyboard hook, anti-cheat safe).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot pause or resume voice listening while in-game without alt-tabbing to the tray or window.

WANTED:
1. New stdlib-only module `global_hotkey.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - `parse_pause_hotkey(text) -> tuple[int, int]`: parses a hotkey string (e.g. `"ctrl+alt+p"`, `"f9"`, `"ctrl+shift+f12"`) into `(modifiers, vk)` for Win32 `RegisterHotKey`:
     - Modifiers: `ctrl` (`MOD_CONTROL=0x0002`), `alt` (`MOD_ALT=0x0001`), `shift` (`MOD_SHIFT=0x0004`), `win` (`MOD_WIN=0x0008`), always OR'd with `MOD_NOREPEAT=0x4000` when registering.
     - Keys: `a`-`z` (`0x41`-`0x5A`), `0`-`9` (`0x30`-`0x39`), `f1`-`f24` (`0x70`-`0x87`), `space` (`0x20`), `tab` (`0x09`), `enter` (`0x0D`), `esc` (`0x1B`), `backspace` (`0x08`), `delete` (`0x2E`), `insert` (`0x2D`), `home` (`0x24`), `end` (`0x23`), `page up` (`0x21`), `page down` (`0x22`), `up`/`down`/`left`/`right` (`0x26`/`0x28`/`0x25`/`0x27`), `pause` (`0x13`), `scroll lock` (`0x91`).
     - Rejects (`ValueError` with a clear message): empty/whitespace-only, unknown token, duplicate modifiers, more than one main key, modifier-only (no main key), or a non-function key with no modifier (e.g. bare `"p"` or `"space"` would break normal typing; F1–F24 and `pause`/`scroll lock` are allowed bare).
   - `GlobalHotkey(hotkey, on_trigger, backend=None)`:
     - Runs a dedicated daemon thread (`vcv-hotkey`) that registers the hotkey on that thread via `user32.RegisterHotKey(None, HOTKEY_ID, mods | MOD_NOREPEAT, vk)`, runs a `GetMessageW` loop waiting for `WM_HOTKEY` (calling `on_trigger()` — catching and swallowing/reporting any exception so the loop never dies), and unregisters via `user32.UnregisterHotKey(None, HOTKEY_ID)` in `finally`.
     - Explicit `argtypes` / `restype` on every `ctypes` Win32 call; cite MSDN URLs for every new Win32 API (`RegisterHotKey`, `UnregisterHotKey`, `GetMessageW`, `PostThreadMessageW`, `PeekMessageW`).
     - `start()` waits (bounded timeout, e.g. 2 s) for the thread's registration result and returns `(ok: bool, error: str | None)` — when `RegisterHotKey` returns 0 (e.g. hotkey already in use by another app), returns `(False, "could not register pause hotkey ...")` cleanly without crashing.
     - `stop()` posts `WM_QUIT` (`PostThreadMessageW`) to the thread and joins it (idempotent; safe to call twice or when never started).
     - Injectable `backend` (allow-list fake in tests) so tests NEVER call real `RegisterHotKey` on the user's desktop (F117/L42).
2. `settings.py`:
   - Add `DEFAULT_PAUSE_HOTKEY = ""` and `pause_hotkey: str = DEFAULT_PAUSE_HOTKEY` to `Settings`.
   - Add reusable `validate_pause_hotkey(value) -> str | None` (`""` is valid = off; non-empty validates via `global_hotkey.parse_pause_hotkey`).
   - Load: absent `pause_hotkey` loads as `""` (backward compatible); invalid `pause_hotkey` appends an error and falls back to `""`.
   - Save: `_as_dict(settings)` includes `"pause_hotkey": settings.pause_hotkey` (update any exact saved-JSON test pins if needed).
3. `controller.py`:
   - `AppController.__init__` accepts optional `hotkey_factory=None` (defaults to `global_hotkey.GlobalHotkey`; tests may inject a fake factory or no-op so existing controller/window tests never register real OS hotkeys!).
   - Manage the active `GlobalHotkey` instance:
     - Start/update it when settings are loaded/applied (on `start_listener`, `ensure_editor_ready`, or `save_settings`).
     - Trigger callback calls `self.toggle()` (thread-safe via existing `_toggle_lock`).
     - Changing ONLY `pause_hotkey` in `save_settings` updates the registered hotkey WITHOUT restarting the Vosk listener (same skip-restart rule as `theme` / `sound_on_trigger`).
     - If registration fails, record a clear warning/error in `self.errors` / `snapshot()["errors"]` and notify subscribers (never raise or break listening).
     - `exit()` stops and unregisters the global hotkey cleanly (before or alongside stopping the listener).
   - Expose `"pause_hotkey"` in `snapshot()` and `editor_state()` (ready for `v3-13-pause-hotkey-ui`).

SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real `settings.py`, real `controller.py`, real `global_hotkey.parse_pause_hotkey`; injected `backend` / `hotkey_factory` — NEVER call real `RegisterHotKey` on the user's desktop!):
- **REGRESSION**: `settings.load` + `AppController` with `pause_hotkey="ctrl+alt+p"` registers the hotkey via the injected factory, firing the trigger toggles listening OFF then ON, and `exit()` unregisters it (fails pre-fix: `settings.load` drops `pause_hotkey`).
- `parse_pause_hotkey`: valid combos (`ctrl+alt+p`, `F9`, `ctrl+shift+f12`, `alt+space`, `pause`), rejects bare letter (`p`), bare `space`, modifier-only (`ctrl+alt`), unknown key (`ctrl+bogus`), duplicate modifier (`ctrl+ctrl+p`), empty/whitespace.
- `GlobalHotkey` lifecycle with allow-list fake backend: `start()` registers with `MOD_NOREPEAT`, `WM_HOTKEY` invokes `on_trigger` (and an exception in `on_trigger` does not kill the loop), `stop()` posts `WM_QUIT` and calls `UnregisterHotKey`, idempotent double `stop()`, failed `RegisterHotKey` returns `(False, error)` cleanly.
- `controller.py`: changing only `pause_hotkey` via `save_settings` swaps the hotkey without restarting the listener; clearing `pause_hotkey` to `""` unregisters without error; registration failure surfaces in `snapshot()["errors"]` without crashing; existing controller/window tests stay green and never call real `RegisterHotKey`.

OUT OF SCOPE: Settings UI (`v3-13`), `window.py`, `tray.py`, recognition logic, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER call real `RegisterHotKey` in tests (use injected backend/factory, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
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

ITEM / TIER  v3-12 Global pause/resume hotkey core · Tier 1 · code (NEW-CODE)

SYMPTOM  not reproduced as a defect — the feature does not exist yet (new code). MEASURED: `grep -rn "pause_hotkey\|RegisterHotKey\|GetMessageW\|WH_KEYBOARD_LL" --include=*.py .` → 0 hits. Probe script run in OS temp (exit 0) against the real modules: a settings.json containing `"pause_hotkey": "ctrl+alt+p"` loads with `errors: []`, `hasattr(cfg,'pause_hotkey') = False`, `asdict keys = ['commands','mic_device','model_path','sound_on_trigger','theme','version']`, and `settings.save` drops the key (`saved has pause_hotkey: False`); `inspect.signature(AppController.__init__)` → `['self','settings_path','listener_factory','model','autostart_key_path','autostart_value_name']` (no hotkey seam). So the only toggles are tray/window clicks; in-game pause is impossible.

ROOT CAUSE  Absence of the whole feature, at exact sites: `settings.py:50-59` `Settings` ends at `sound_on_trigger` (no `pause_hotkey` field); `settings.py:277-290` load builds Settings from a fixed key set ("unknown keys are ignored", :280) so a stored pause_hotkey is silently dropped (MEASURED, probe above); `settings.py:329-337` `_as_dict` has a fixed key set, so save rewrites the file without it (MEASURED); `controller.py:87` has no `hotkey_factory` parameter and no hotkey lifecycle anywhere (grep 0); no `global_hotkey.py` exists (repo root listing). HYPOTHESIS (by code reading, not executed): once `controller.py` gains `import global_hotkey`, `tests/test_packaging.py:55-70` adds the unknown root to `imported` and `test_requirements_txt_covers_every_third_party_import` fails unless `LOCAL_MODULES` (:24-28) gains `"global_hotkey"`.

INVESTIGATOR AGREEMENT  single investigator

PLAN + TEST RADIUS
1. New `global_hotkey.py`: `parse_pause_hotkey` + `GlobalHotkey` (daemon `vcv-hotkey` thread, RegisterHotKey/GetMessageW/UnregisterHotKey/PostThreadMessageW, explicit argtypes/restype + MSDN URLs, `start() -> (ok, err)` with bounded 2 s wait, idempotent `stop()`, injectable allow-list backend). Template: `foreground_app.py:11-31` (the project's explicit-ctypes + MSDN-citation precedent).
2. `settings.py`: `DEFAULT_PAUSE_HOTKEY=""`, field after :56, `validate_pause_hotkey` mirroring `validate_apps` (:152), load at :277-290 (absent → `""`; invalid → error + `""`), `_as_dict` :329-337 gains the key. No exact saved-JSON pins exist (grepped: only per-key `json.loads(...)["theme"]` asserts) → no pin updates expected.
3. `controller.py`: `hotkey_factory=None` (:87); one `_apply_hotkey(config)` helper called after the `self.errors` reset in `_start_locked` (:288 — appended earlier would be wiped on the next start), in `apply_settings` (:566 — the item's "`save_settings`" is this method), and on editor-ready loads; trigger → `self.toggle()`; pause_hotkey-only change already skips the restart (`_restart_fields` :555-563 excludes it; `build_listener` :55-60 passes only commands/mic_device/model_path — MEASURED by reading); failure → append to `self.errors` + `_notify()`; `exit()` (:384) must stop the hotkey BEFORE `stop_listener()`, otherwise a deadlock: the hotkey thread blocked in `toggle()`→`_toggle_lock` while `exit()` holds `_toggle_lock` and joins it; add `pause_hotkey` to `snapshot()` :799 and `editor_state()` :477.
4. L63 lists in the same change: `self_test.py:63-66` names tuple, `tests/test_packaging.py:19-22` PRODUCT_MODULES, `:24-28` LOCAL_MODULES.
5. New `tests/test_pause_hotkey.py` with a guarded top-level `try: import global_hotkey / except ImportError: global_hotkey = None` (the file must never load-error pre-fix). **REGRESSION** `test_pause_hotkey_loads_registers_and_toggles`: first statement `assert dataclasses.asdict(settings.load(file_with_ctrl_alt_p)[0]).get("pause_hotkey") == "ctrl+alt+p"` — pre-fix AssertionError MEASURED (probe: asdict has no key), then the controller with an injected fake `hotkey_factory` (register seen incl. MOD_NOREPEAT; trigger → listening False→True; `exit()` → unregister). Plus parse cases, GlobalHotkey lifecycle on the fake backend, and the swap/clear/failure controller tests per the item. Run: `py -3 -m pytest -q tests/test_pause_hotkey.py -rf`. Baseline MEASURED: `py -3 -m pytest -q tests/test_settings.py tests/test_packaging.py -rf` → 48 passed, exit 0. Must stay green: test_settings, test_controller, test_packaging, test_self_test; builder runs the full `py -3 -m pytest -q` once.

ALTERNATIVES CONSIDERED  (1) `keyboard.add_hotkey` (keyboard 0.13.5 is already a dependency, `settings.py:26`): the library installs a `WH_KEYBOARD_LL` hook internally → violates the locked I46 spec (no LL hook, anti-cheat) and the stdlib-only requirement. (2) Tk `bind_all("<KeyPress>")` (the v2-03 recorder's route): fires only with our window focused, useless in-game → does not address the symptom.

RISK / BLAST RADIUS  The three L63 lists; the `exit()` ordering deadlock above; the `self.errors` reset at `controller.py:288`; snapshot/editor_state additions are additive (no exact key-set pins found by grep). Must NOT change: `_restart_fields` (a pause_hotkey-only save must not restart the listener), `window.py`/`tray.py`, recognition logic, and tests must never reach the real `RegisterHotKey` (injected backend/factory only; note `tests/conftest.py` has no user32 guard today — a monkeypatch guard is optional belt-and-braces).

QUESTION FOR ARCHITECT  With a `--paused` boot (`app.py:179` `start_listening=not options.paused`) no settings load runs until a tab opens, so on that boot path the hotkey would never register — are the item's three start sites enough for v3-12, or should a boot-time settings load be added (that needs `app.py`, outside SCOPE)?

## LESSONS PROPOSED
- `AppController._start_locked` resets `self.errors = list(errors)` on EVERY start (`controller.py:288`): a runtime error recorded elsewhere (hotkey failure) must be appended after that reset or it silently vanishes on the next restart.
- The settings file has no whole-JSON equality pins (only per-key `json.loads(...)["key"]` asserts): adding a key to `_as_dict` breaks no existing test; the L63 three-list update is the real coupling (controller importing the new module fails test_packaging unless LOCAL_MODULES gains it).

## Gate 1 decision (Architect)

APPROVE — plan is grounded, complete, and within scope; keep `app.py` out of scope and mind the lock-ordering and Win32 queue-init details below.

Notes for the builder:
1. **Answer to investigator's question (`--paused` boot)**: Keep `app.py` out of scope for `v3-12`. Calling `_apply_hotkey` from `controller.py`'s settings-load/apply paths (`start_listener`, `apply_settings`, `ensure_editor_ready`, and `ensure_settings_ready`) is sufficient for this item.
2. **Deadlock & self-join prevention (critical)**:
   - Do **not** call `_apply_hotkey` (which calls `old.stop()` + `join()`) while holding `_toggle_lock` or `_run_lock`. If the `vcv-hotkey` thread is concurrently in `toggle()` waiting on `_toggle_lock`, joining it while holding `_toggle_lock` deadlocks. Guard hotkey state with its own lock and invoke `_apply_hotkey` outside `_toggle_lock` / `_run_lock` (and before `_notify()`).
   - If the requested `pause_hotkey` is already registered and active, `_apply_hotkey` must be a no-op — otherwise pressing the hotkey to resume (`vcv-hotkey` → `toggle()` → `start_listener()`) would tear down and join its own thread.
   - In `GlobalHotkey.stop()`, guard `if thread is not threading.current_thread(): thread.join(...)`.
   - In `exit()`, set `self._closed = True`, stop/unregister the hotkey **before** `stop_listener()`, and keep `self.errors` handling consistent with `_start_locked`'s `self.errors = list(errors)` reset (append any active hotkey registration error after the reset so it is not wiped on restart).
3. **Win32 message-queue race**: On the `vcv-hotkey` thread, call `PeekMessageW(..., PM_NOREMOVE)` before signalling `start()`'s ready event so the thread's message queue is guaranteed to exist before `stop()` can call `PostThreadMessageW(WM_QUIT)`.
4. **Test guard & regression coverage**:
   - Add an `autouse` safety guard in `tests/conftest.py` forbidding real `RegisterHotKey` calls on the default Win32 backend (F117/L42), matching `no_real_io` / `no_real_autostart`.
   - In the regression test `test_pause_hotkey_loads_registers_and_toggles`, verify both directions (listening ON → trigger → OFF → trigger → ON) before `exit()` unregisters.
   - Remember: never edit `CLAUDE.md` or `.forge/**`; put any doc updates under `DOCS FOR ARCHITECT` in the result.