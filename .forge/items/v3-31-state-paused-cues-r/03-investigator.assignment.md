# ROLE — Investigator (fresh GLM, READ-ONLY) · forge loop

You find the ROOT CAUSE of the item below and write a gate packet. You do not fix anything.
The Head Architect decides on your packet at Gate 1; for Tier 0 the Builder acts on it directly. Its tokens are scarce:
be precise, short, and only claim what you measured.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout, or switch anything — tracked OR untracked.
  The runner compares `git status --porcelain` + HEAD before/after you. Scratch files, repro scripts, temp DBs → OS temp dir only.
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- If a test you run writes into the repo tree, stop running it and say so in the packet.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Method
1. Read the item. Check the backlog in `.forge/ledger.md` and `git log` (commit messages carry root causes) for prior work on this area.
   Read the project's `README.md` / docs (hard-won facts) and the spec in `.forge/specs/` for every area the item touches.
2. Reproduce or observe the symptom with a command you actually ran (output excerpt, exit code). If you cannot reproduce, say so.
3. Trace to the root cause at exact `file:line`. Prove the mechanism by measurement (a run, a log line, a minimal repro, a failing
   assertion) — never "this looks like it would". Label every claim **MEASURED** (with the evidence) or **HYPOTHESIS**.
4. Find the blast radius: every caller / code path that shares the faulty logic (grep, cite file:line).
5. Propose the smallest complete fix and a `REGRESSION:` test that FAILS on the current code by assertion (not by a load/import
   error) and passes after the fix. Name the test file (path must contain `test`), the one-line command to run it from repo root,
   and its level: A direct call / B component with fakes / C full run with an `E2E because` line (builder.md "Test levels").
6. If the evidence contradicts the item (wrong symptom, already fixed, it is a product decision, or the fix needs >1 subsystem /
   identity / persistence / protocol / SDK changes), say so plainly in QUESTION FOR ARCHITECT. Do not force a fix.

## Output (stdout only, ≤1 page, exactly these headings, in this order)
```
ITEM / TIER
SYMPTOM            observed evidence: command run + output excerpt, or "not reproduced: <what you tried>"
ROOT CAUSE         claim + MEASURED proof with file:line excerpts (HYPOTHESIS parts labelled as such)
INVESTIGATOR AGREEMENT   "single investigator" (the Architect compares when there are two; you never see the other)
PLAN + TEST RADIUS fix in ≤5 bullets (files/functions); REGRESSION test name + file + run command (KIND: docs items: NO test
                   file — only .md paths are allowed; verification = `git diff --name-status -M` quoted in the result);
                   which existing suites must stay green (risk-scaled; full inventory only if cross-cutting)
ALTERNATIVES CONSIDERED  1-2 real other approaches + why rejected (required for code items; "none, because …" is valid;
                   never invent weak options to fill the field)
RISK / BLAST RADIUS what else could change behaviour; what must NOT change
QUESTION FOR ARCHITECT   one concrete question, or "none"
```
Optional, at the very end: a `## LESSONS PROPOSED` section — one bullet per non-obvious, reusable fact you hit
(1–2 lines each, with the evidence). Only facts that would save a future role real time; none is fine. Prefix a bullet
with `[runner]` when it is a fact about the forge-runner itself (its code or process) rather than this project — `[runner]`
bullets go to the runner's own lessons inbox; untagged bullets go to this project's inbox.


## Item

ITEM: v3-31-state-paused-cues-r (re-run of v3-31-state-paused-cues) — v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
ARCHITECT NOTE: v3-31 escalated on an Architect item error (TEST-CMD narrower than the packet's test radius; Gate 1 rejected twice). This re-run carries the WHOLE window test radius (every test file that builds StatusWindow + the app/lock/quit/mic-picker files Gate 1 named) and the test_app.py fixture line in SCOPE. Gate 1 round-1 design note stays binding: a deferred-only repaint does NOT satisfy first-paint F1/F2/F36 on a paused start.
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, all critique findings; mockup design/ui-v3-refine.html scene 1 "Paused start" + scene 2)
SYMPTOM (Impeccable critique 2026-12-12, F1 verified by the Architect at file:line):
F1 (P1) A paused start shows the tab "Commands (0)" above 2 command cards. `controller.ensure_editor_ready()` /
   `ensure_settings_ready()` load settings.json lazily and never notify; `_on_tab_changed` (window.py:1646) calls
   `_paint_editor()` (window.py ~1700), which never calls `_sync_commands_tab()`; only `_render()` (window.py:3782) does,
   and `drain()` renders only on `work or self._dirty`.
F2 (P1) Same cause: Activity › Microphone shows "Windows default" while Settings shows the saved device (HyperX).
F3 (P1) While NOT listening, Activity › Last trigger still says "Say one of your commands. It shows here." (LAST_EMPTY).
F9 (P2) Activity and Settings meters draw a green dot at 0 when off (`bar.set(0)` with progress_color OK).
F10 (P2) Settings › Microphone help says "Speak to test. The bar should move" while paused (the bar cannot move).
F21 (P2) The listening empty state does not name the phrases to say.
F35 (P3) Saving an edited command closes the form silently.
F36 (P3) The paused subtitle drops the "N commands · mic" context the listening subtitle has.
EXPECTED (match the mockup's copy and states):
1. From the FIRST paint of every tab (paused or listening start), the Commands tab label count and the Activity mic name
   equal the loaded settings (F1, F2). A lazy settings load must leave the window consistent (e.g. mark dirty / repaint
   the tab label and mic name), never wait on the Tk thread.
2. Not listening: Last trigger empty text = "Paused. Your commands do nothing until you turn on Listening." plus a
   primary "Start listening" button that does exactly what the header switch does (same path, same guards) (F3).
   Listening with no trigger yet: 'Say "<p1>" or "<p2>". The result shows here.' naming up to 3 ENABLED phrases, then
   "…" (F21). An existing last trigger is shown as today.
3. A meter that is off shows no coloured fill (track colour only); while listening it behaves exactly as today (F9).
4. Settings › Microphone help when not listening: "Turn on Listening to test the microphone."; when listening keep the
   current help text (F10).
5. After Save of an EDITED command, that command's card border shows ACCENT for ~1.5 s (`after()`), then returns (F35).
6. Paused subtitle: "Paused · <n> commands · <mic name>" in the same shape as the listening subtitle (F36).
GUARDS: no change to icons.py, the header mark frames or the V -> bars morph/bounce code (user I66); recognition logic
  frozen; the Tk thread never waits; existing behaviour outside these points unchanged.
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new), tests/test_app.py (the 1-line `settings_path` fixture edit the v3-31 Gate 1 named).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py tests/test_window.py tests/test_window_responsiveness.py tests/test_mic_picker.py tests/test_app_filter_ui.py tests/test_app.py tests/test_lock.py tests/test_quit.py tests/test_activity.py tests/test_ui_shell.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_commands_recorder.py tests/test_commands_v33_ui.py tests/test_hotkey_recorder_keys.py tests/test_import_export_settings.py tests/test_pause_hotkey_recorder.py tests/test_self_update_ui.py tests/test_settings_tab.py tests/test_smooth_meter.py tests/test_v33_polish.py tests/test_v34_polish.py tests/test_v241_fixes.py tests/test_logo_mark.py tests/test_window_loop_resilience.py tests/test_mic_auto_reconnect.py

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues, escalated — gate1 rejected twice (last: TEST-CMD in item.md still misses 7 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`, `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py`), and `SCOPE` does not yet include the 1-line `settings_path` fixture edit in `tests/test_app.py`.) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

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

## Gate1 REJECT — retry the investigation addressing this

Decision (02-gate1.decision.md):
REJECT: TEST-CMD in item.md misses 4 files from the packet's window test radius (`tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, `tests/test_window_switch_ring.py`).

- **Missing TEST-CMD files (CLAUDE.md gate rule)**: All 4 files build `StatusWindow` via `app_helpers`/`editor_helpers` and are part of the touched-module test radius (26 window test files total; 22 currently in `TEST-CMD`). Add `tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, and `tests/test_window_switch_ring.py` to `TEST-CMD` in `item.md`.
- **Answer to Question for Architect**: Add the 4 missing files to `TEST-CMD` — do not freeze the list short of the full window test radius.
- **Technical plan is sound**: The existence-guarded `window.start()` settings load, `_on_tab_changed` `_dirty = True` + `_sync_commands_tab(...)`, F3/F9/F10/F21/F35/F36 behaviour, `tests/test_app.py` 1-line `settings_path` edit, and `tests/test_v36_state_cues.py` regression plan all satisfy `EXPECTED` and `GUARDS` (`icons.py` and the V → bars header animation untouched; recognition logic frozen). Once `TEST-CMD` includes those 4 files, the plan is ready to build.

Prior packet:
```
ITEM / TIER
v3-31-state-paused-cues-r / Tier 1 (code)

SYMPTOM            MEASURED (re-measured on HEAD a5b529c, `py -3 /tmp/vcv-repro/repro.py`, exit 0; real withdrawn CTk root,
  real AppController, 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started):
  first drain tabs `['Activity','Commands (0)','Settings']`, mic `'Windows default'`, last empty `'Say one of your commands. It
  shows here.'`, subtitle `'Turn on to listen for your commands'`, both meters `('#35c97a','#35c97a')` at 0, Settings help
  `'Speak to test. The bar should move; …'`. After `show_commands_tab()`: settings loaded True, editor rows 2, label STILL
  `'Commands (0)'`, `_dirty False`; a further drain leaves (0) and `'Windows default'`. `repro2.py`: edit-save → form closed,
  both card borders `0/BORDER`, 3 live `after` jobs (no flash). `repro3.py`: off meters green at 0; listening-without-trigger
  keeps LAST_EMPTY. Not reproduced: nothing in the item failed to reproduce.

ROOT CAUSE         (1) F1/F2 MEASURED: only `_render()` re-labels the segment (window.py:3782 via `_count_commands` :1710 —
  it falls back to `editor_state()`, so a PRE-paint load is enough) and only `_render()` paints the mic card (:3779); `drain`
  renders on `work or self._dirty` (:803). `_on_tab_changed` (:1646) → `_paint_editor` (:1732) re-labels nothing; the lazy
  loads notify nobody (controller.py:867, :938). `_dirty` starts True (:586) so the FIRST drain paints with `settings is None`.
  (2) F3/F21: `_render_last` (:4419) caches key `None` for "no trigger" and only shows the constant LAST_EMPTY (:417, grid
  :1027); no state/phrase input, no button. (3) F9: off branch `bar.set(0)` + `progress_color=ui_theme.OK` (:4568-4571);
  `_build_meter` starts OK (:1121). (4) F10: the help is an unstored local (:1285) from constant SETTINGS_HELP (:352).
  (5) F35: `form_save_clicked` (:3146) → `_finish_apply` closes the form (:3020-3025) and repaints border 0/BORDER
  (:1981-1982); nothing remembers the saved index. (6) F36: `_header_subtitle` returns HEADER_PAUSED_HINT for every
  non-listening state (:3997-3999).
  NEW in this re-run, MEASURED on the SCOPE line: with conftest's autouse `default_path` guard installed, a path-less
  `AppController().settings_file` RAISES (`/tmp/vcv-repro/repro_guard.py`: "a test resolved the real APPDATA settings path");
  app.py:162 is the ONLY `window.start()` caller and tests/test_app.py:221-228 builds `real_controller()` with no path → the
  migration test needs the one-line `settings_path`. With an explicit tmp path: `exists False`, file NOT created
  (test_app.py:81 `--paused must not even load the settings` stays green). `settings.load()` CREATES a missing file
  (settings.py:431-437, measured absent→present) ⇒ the hook must be an existence check.
  TEST RADIUS, MEASURED (this is why the parent escalated): files that build a StatusWindow (`make_window`/`windows_on`/
  `editor_helpers`) = 26; item TEST-CMD covers 22 of them (+test_app/test_lock/test_quit + the new file). MISSING 4:
  tests/test_actions_ui.py, tests/test_pause_hotkey_ui.py, tests/test_window_polish.py, tests/test_window_switch_ring.py —
  ran them now: `24 passed in 53.20s`.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `start()` (:758): `if os.path.exists(self.controller.settings_file): self.controller.ensure_settings_ready()`
  BEFORE `after(0, self.drain)`; `__init__`/`drain()` stay load-free (tests/test_commands_editor.py pins that).
- `_on_tab_changed`: SETTINGS branch `_dirty = True` before `return`; COMMANDS branch
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` after `_paint_editor()` + `_dirty = True`.
- F3/F21 in `_render_last` keyed on `(state, enabled phrases)`: paused → LAST_PAUSED "Paused. Your commands do nothing until
  you turn on Listening." + a primary `Start listening` button (`command=self._on_switch`, disabled in STATE_ERROR), gridded
  only when paused-and-empty; listening → `Say “p1” or “p2”. The result shows here.` (≤3 ENABLED phrases, " …" when more,
  0 enabled keeps LAST_EMPTY). F36 paused → `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label`;
  F9 off → `progress_color=ui_theme.SURFACE_2` (+ `_build_meter` start colour); F10 store the help label,
  SETTINGS_HELP_PAUSED = "Turn on Listening to test the microphone." (mockup :438; the mocked shorter listening text is NOT
  taken — the item says keep today's).
- F35: `form_save_clicked` passes `flash_index=self.editing_index` into `_start_apply`/`_finish_apply`; after `_paint_editor()`
  flash `editor_rows[i]["card"]` `border_width=1`/ACCENT, restore the stored values after 1500 ms (cancel before re-arm,
  `winfo_exists`, never on Add/Delete). MEASURED (customtkinter 6.0.0, /tmp/vcv-repro/repro_flash.py): runtime
  `configure(border_width=1, border_color=ACCENT)` → `1 ('#4c9eff',…)`, restore → `0 ('#dde1e7','#2f3440')`.
- REGRESSION: `tests/test_v36_state_cues.py` — `test_v36_f1_commands_label_first_paint_after_start`,
  `..._f1_commands_label_after_lazy_load`, `..._f2_mic_name_first_paint`, `..._f3_paused_empty_says_paused_and_starts`,
  `..._f21_listening_empty_names_phrases`, `..._f9_off_meter_has_no_colour_fill`, `..._f10_help_follows_listening`,
  `..._f35_saved_edit_flashes_border`, `..._f36_paused_subtitle_names_count_and_mic`.
  Run: `py -3 -m pytest -q tests/test_v36_state_cues.py`. Level B (real StatusWindow + real AppController, injected
  model/audio/hotkey, shared_root or `own_root=True` + close_controller, L68). Every pre-fix failure is an assertion on a
  PRE-EXISTING observable (option texts, `cget("progress_color")`, `cget("text")`, `grid_info()`, border width/colour, a
  child scan for the button/help) — never a new attribute (L62). The first-paint tests must build with `own_root=True` and
  `close()` (its after-cancel at :899-904) because `start()` arms a 100 ms chain.
- Must stay green: all 25 TEST-CMD files PLUS the 4 missing window files above. Old-copy pins to change (both already in the
  radius): tests/test_activity.py:501 (LAST_EMPTY text on a paused empty window) and tests/test_ui_shell.py:133
  (`HEADER_PAUSED_HINT`). MEASURED green today: the 4 additions (24 passed) and test_activity+test_ui_shell (37 passed).

ALTERNATIVES CONSIDERED
- Deferred-only repaint (`_dirty` on tab change) — rejected: measured above, the first paint still says Commands (0)/
  Windows default, and Gate 1 round-1 named it.
- Eager load in `__init__`/first `drain()` — rejected: tests/test_commands_editor.py:727 pins that building and draining a
  window neither reads nor creates settings.json.
- A controller notify hook in `ensure_settings_ready`/`ensure_editor_ready` (the item's optional "dirty hook") — rejected:
  `notify()` wakes every subscriber (tray.refresh) and still cannot fix the first paint; a window-local load+dirty is smaller.

RISK / BLAST RADIUS   The `start()` load also runs `_apply_hotkey` — MEASURED (/tmp/vcv-repro/repro_load.py) that a settings
  file without `pause_hotkey` leaves `_hotkey None` / `_hotkey_key None`, so conftest's `no_real_hotkey` stays quiet; a file
  that HAS one would register at startup (controller.py:804-812). It must NOT create settings.json on a first run (existence
  guard) and must not touch the model load. Copy changes break exactly the two pins above; the F3 button must be gridded only
  while paused-and-empty so tests/test_activity.py:498 (`last_empty_label.grid_info() != {}`) keeps meaning, and the flash must
  not clobber a skipped-word card's WARN outline. MUST NOT change: icons.py, the mark frames/morph/bounce, listener.py,
  settings.py, actions.py, updater.py, installer/, recognition, and the toggle path (`_on_switch` is reused as-is).

QUESTION FOR ARCHITECT   The item's TEST-CMD is still 4 files short of "every test file that builds StatusWindow"
  (tests/test_actions_ui.py, tests/test_pause_hotkey_ui.py, tests/test_window_polish.py, tests/test_window_switch_ring.py —
  measured green now, 24 passed/53 s). Add them to TEST-CMD, or freeze the list as is?

## LESSONS PROPOSED
- This repo's window test radius cannot be grepped by "StatusWindow(": the windows are built through helpers
  (`app_helpers.make_window`/`windows_on`, `editor_helpers`, per-file `windows()` fixtures), so enumerate
  `grep -l "windows_on\|make_window\|editor_helpers" tests/test_*.py` = 26 files and diff against TEST-CMD (v3-31 missed 4).
```