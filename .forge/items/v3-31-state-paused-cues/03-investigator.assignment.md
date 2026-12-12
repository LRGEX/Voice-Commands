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

ITEM: v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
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
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py tests/test_activity.py tests/test_ui_shell.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_settings_tab.py tests/test_smooth_meter.py tests/test_v33_polish.py tests/test_v34_polish.py tests/test_v241_fixes.py tests/test_logo_mark.py tests/test_window_loop_resilience.py tests/test_mic_auto_reconnect.py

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
REJECT: TEST-CMD misses 4 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`), and the deferred-only repaint does not satisfy first-paint F1/F2/F36 on a paused start.

- **TEST-CMD radius (CLAUDE.md gate rule)**: Add the 4 missing files the packet itself identified as reading the changed labels: `tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`.
- **Answer to Question for Architect (F1/F2/F36 first paint)**: Deferred repaint alone is not enough — on a paused start (`app.py --paused --show`), the first paint of Activity would still show `"Commands (0)"`, `"Windows default"`, and `"Paused · 0 commands · Windows default"` until the user clicked another tab, violating EXPECTED #1 and scene 1 of the mockup. Have `StatusWindow.start()` call `self.controller.ensure_settings_ready()` (1 ms, no model load) before scheduling the first `drain()`, while keeping `__init__` and `drain()` free of settings loads so `tests/test_commands_editor.py:727` (`test_building_the_window_does_not_read_or_create_the_settings_file`) stays green. Registering a saved pause/resume hotkey on a `--paused` start is desired so the user can resume with it.
- **Keep lazy-load consistency too**: Retain the `_on_tab_changed` `self._dirty = True` and `_sync_commands_tab(...)` repaint so callers that skip `start()` (such as unit tests calling `drain()` directly) also leave every tab consistent after a lazy load. Cover both paths (first paint after `start()` and lazy load via `_on_tab_changed`) in `tests/test_v36_state_cues.py`.
- **Rest of plan looks solid**: F3 (`Start listening` reusing `_on_switch`, disabled in `STATE_ERROR`, hidden unless paused-and-empty), F21 (up to 3 enabled phrases), F9 (`SURFACE_2` off-meter without touching listening/decay), F10 (cached paused help label), and F35 (1500 ms `ACCENT` border flash on edited save only, with job cancel, `winfo_exists` guard, and no clobbering of skipped-word outline) are all sound and stay within scope and guards (`icons.py` and mark animation untouched).

Prior packet:
```
ITEM / TIER
v3-31-state-paused-cues / Tier 1 (code)

SYMPTOM            MEASURED. `py -3 /tmp/vcv-repro/repro.py` (exit 0; real CTk root withdrawn, real AppController,
  settings.json = 2 commands + `mic_device: "HyperX QuadCast S"`, real Vosk model injected, never started):
    A settings loaded before paint: False
    B after first drain tabs: ['Activity', 'Commands (0)', 'Settings']
    B mic card: 'Windows default'    B last empty: 'Say one of your commands. It shows here.'
    B subtitle: 'Turn on to listen for your commands'
    B activity/settings meter progress_color: ('#35c97a','#35c97a') value 0   (green, off)
    B settings help: 'Speak to test. The bar should move; the app listens only for your phrases.'
    C after Commands click: tabs 'Commands (0)', editor rows: 2, _dirty: False
    E back on Activity, two more drains: mic 'Windows default', subtitle unchanged
  `repro2.py`: after an EDIT save → `form_open False`, card0 `border_width 0` / BORDER, no new after job.
  `repro3.py`: `_visible=True` drains keep both off meters OK-green; listening with no trigger keeps LAST_EMPTY.
  Not reproduced: nothing in this item failed to reproduce.

ROOT CAUSE         (1) F1/F2 MEASURED: the only `_sync_commands_tab` caller is `_render()` (window.py:3782) and
  `drain()` renders only on `work or self._dirty` (window.py:803). The lazy loads `ensure_editor_ready`
  (window.py:1663) and `ensure_settings_ready` (:1657) notify nobody (controller.py:938/867 never notify), and
  `_paint_editor` (:1732) does not re-label the segment. `_render_mic_card` (:4504) is called only from `_render`
  (:3779), so a Settings-tab load never repaints the Activity mic name. Proof: C/E/F above (dirty False; the same
  data paints correctly after a forced render — repro2 shows "Commands (2)" after the save's `_dirty`).
  (2) F3/F21 MEASURED: `_render_last` (:4419) caches key `None` for "no trigger" (:4426-4432) and only ever shows
  the constant `LAST_EMPTY` (:417, grid at :1027); no button, no state/phrase input.
  (3) F9 MEASURED: the off branch draws `bar.set(0)` + `progress_color=ui_theme.OK` (window.py:4570-4571) and the
  builder starts every meter OK (:1121).
  (4) F10 MEASURED: the Settings help label is a LOCAL variable at :1285 with the constant `SETTINGS_HELP` (:352) —
  no attribute, no listening state.
  (5) F35 MEASURED: an edited save closes the form (`_apply_closes_form` → `_close_form`, window.py:3734-3735,
  :3020) and repaints cards with border 0/BORDER (:1981-1982); nothing remembers the saved index.
  (6) F36 MEASURED: `_header_subtitle` returns `HEADER_PAUSED_HINT` for every non-listening state (:3997-3999,
  :236) instead of "Paused · n commands · mic".
  HYPOTHESIS (only the trigger list is unmeasured): after the F3 button starts a listener, no other render site is
  needed — the start's REQUEST_REFRESH already repaints (window.py:799-803, controller.py:384-392).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `_on_tab_changed`: after either ensure call set `self._dirty = True`; in the COMMANDS branch call
  `_sync_commands_tab(self._count_commands(self.controller.snapshot()))` right after `ensure_editor_ready()` so that
  tab's own paint is already right (no controller change needed — no notify hook).
- window.py `_render_last`: key on `(state, enabled phrases)`; paused → `LAST_PAUSED = "Paused. Your commands do
  nothing until you turn on Listening."` + a primary `Start listening` button (command `self._on_switch`, state
  `disabled` in STATE_ERROR, hidden unless paused-and-empty); listening → `Say “p1” or “p2”. The result shows here.`
  (≤3 ENABLED phrases, “”, " or " before the last, " …" when more; 0 enabled → keep LAST_EMPTY).
- window.py `_render_meter`: off → `progress_color=ui_theme.SURFACE_2` (track), still `set(0)`; listening keeps OK.
  `_build_meter` starts on SURFACE_2. `_render_settings` gains `SETTINGS_HELP_PAUSED = "Turn on Listening to test the
  microphone."` on a stored label (cache by state). `_header_subtitle` paused branch →
  `f"Paused · {n} command(s) · {mic}"` reusing `_count_commands`/`_mic_label`.
- window.py `_start_apply(flash_index=…)`: `form_save_clicked` passes the EDITED index; `_finish_apply` flashes that
  card (`border_width=1`, `border_color=ui_theme.ACCENT`) after `_paint_editor()`, then restores the stored values
  after 1500 ms (`root.after`, job stored and cancelled before re-arming, `winfo_exists` guard; never on Add/Delete).
- REGRESSION: tests/test_v36_state_cues.py — `test_v36_f1_commands_label_after_lazy_load`,
  `test_v36_f2_activity_mic_after_settings_load`, `test_v36_f3_paused_empty_says_paused_and_starts`,
  `test_v36_f21_listening_empty_names_phrases`, `test_v36_f9_off_meter_has_no_colour_fill`,
  `test_v36_f10_help_follows_listening`, `test_v36_f35_saved_edit_flashes_border`,
  `test_v36_f36_paused_subtitle_names_count_and_mic`. Run: `py -3 -m pytest -q tests/test_v36_state_cues.py`.
  Level B (real StatusWindow + real AppController, injected Vosk model/audio/hotkey; shared_root + close_controller,
  L68). Pre-fix each fails by assertion on a pre-existing observable (label text/count, cget colours, subtitle text,
  `getattr(..., None) is not None`, border_width).
- Must stay green: the 13 TEST-CMD files, plus (they read the changed labels) tests/test_window.py,
  tests/test_window_responsiveness.py, tests/test_mic_picker.py, tests/test_app_filter_ui.py. Old-copy pins expected
  to change: tests/test_activity.py:500 (LAST_EMPTY text), tests/test_ui_shell.py:133 (HEADER_PAUSED_HINT).

ALTERNATIVES CONSIDERED
- Eager load in `StatusWindow.__init__`/first drain — rejected: tests/test_commands_editor.py:732 pins that building
  and draining a window must NOT read or create settings.json; also it would register a saved pause hotkey earlier.
- `_notify()` from `ensure_settings_ready`/`ensure_editor_ready` — rejected: wakes every subscriber (tray.refresh)
  and duplicates what the window already knows; a window-local `_dirty` is smaller and cannot disturb the tray.

RISK / BLAST RADIUS   The F36/F3/F21 copy changes break the two old pins above; `_sync_commands_tab` must keep the
  segment selection (`configure(values=…)` leaves it stale); one extra full `_render` per tab click only (the idle
  drain must keep reading no state); the off-meter change must not touch rise/fall, the 10/s poll or the listening
  path; the flash must not appear on Add/Delete nor clobber the skipped-word WARN outline and must not raise if the
  card is rebuilt/destroyed. MUST NOT change: icons.py, the mark frames/morph, listener.py, settings.py, actions.py,
  updater.py, installer, recognition, the toggle path (reuse `_on_switch`).

QUESTION FOR ARCHITECT   Is the deferred repaint enough (a paused start shows "Commands (0)"/"Windows default" until
  the first tab visit loads settings, then the dirty repaint fixes every tab), or must `window.start()` call
  `controller.ensure_settings_ready()` (1 ms, no model) before the first drain so the mockup's paused start is exact —
  which would also register a saved pause hotkey on a `--paused` start (today it does not)?

## LESSONS PROPOSED
- A lazy controller load has no UI notification by design: the window's `_dirty` flag is the only repaint request
  (`drain` renders on `work or _dirty`, window.py:803), so a lazy load is fixed window-side, not in the controller.
- tests/test_commands_editor.py:732 pins "building the window does not read or create settings.json": an eager
  first-paint fix must hook `StatusWindow.start()`, never `__init__`/`drain()`.
```