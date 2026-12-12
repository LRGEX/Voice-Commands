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

ITEM: v3-30-window-loop-resilience — one exception in the window's drain loop must never stop the app from opening its window (or exiting); errors are logged; a second start shows the running window
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12: "window doesnt open anymore … even closing the app from task manager and opening it again" + "fix this problem period to not show again".
SYMPTOM (measured by the Architect, 2026-12-12, installed 2.4.1):
1. The installed app (PID 42848, started 2026-12-08 23:51) ran 3+ days, listening, but its window never opened again.
   `py-spy dump`: MainThread idle in `Misc.mainloop` (app.py:137), tray thread in pystray `_mainloop`, listener and
   dispatcher idle — nothing stuck. `VoiceCommands.exe --quit` was ignored (process still alive after 8 s).
2. Root mechanism: `StatusWindow.drain()` (window.py:766-823) is the ONLY consumer of `self.requests` (tray "open",
   "exit", `--quit`, refresh, worker results). It re-arms its 100 ms timer only at the END of a pass that did not raise
   (window.py:821-822, inside `try`; the `finally` only clears `_draining`). Any exception in one pass (in `_render`,
   `show`, `_finish_*`, `_render_level`, …) ends the chain forever: mainloop keeps running with no timer, so every
   later request is queued and never handled.
3. The exception is lost: the frozen exe is windowed (no stderr), Tk's `report_callback_exception` prints to stderr,
   and the app has no error log. The original exception of this incident is unknown.
4. A new start while the stuck instance runs prints "already running" and exits 0 (app.py:66-69): it does not ask the
   running instance to show its window, so the user sees nothing at all.
EXPECTED:
1. `drain()` ALWAYS re-arms its timer while `_running` and no exit was requested, even when a pass raises. The raising
   pass is logged (point 2); the queue item that raised is not retried forever; later requests ("open", "exit") are
   still handled. The one-re-arm-per-drain rule (the `_draining` guard) and the 100 ms cadence stay.
2. An error log at `%APPDATA%\VoiceCommands\error.log` (the settings folder; path injectable for tests): Tk callback
   exceptions (`report_callback_exception`), drain-pass exceptions, and uncaught thread exceptions (`threading.excepthook`)
   are appended with a timestamp and the traceback. Bounded (e.g. rotate or truncate above ~256 KB). A failure to write
   the log never raises into the app. The same traceback repeated every 100 ms must not flood the file (rate-limit or
   de-duplicate).
3. A second start while an instance holds the lock asks the running instance to SHOW its window (a named event like
   `quit_request.py`, e.g. `Local\VoiceCommands.Show`, test-only names injectable like `quit_event_name`), then exits 0.
   The running instance's watcher only queues `window.request("open")` (never Tk off the main thread). `--quit` and
   `--self-test` keep their current behaviour.
4. Tests run with no real mic, no real keys, no settings write outside tmp, and test-only event/lock names (L46).
   New modules must be registered in `self_test.py` and `tests/test_packaging.py` (L63).
SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if
  any), self_test.py + tests/test_packaging.py (registration only), tests/test_window_loop_resilience.py (new).
  Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py,
  actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py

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
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)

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
REJECT: TEST-CMD misses part of the packet's test radius (`tests/test_window_responsiveness.py`, `tests/test_lock.py`, `tests/test_logo_mark.py`, `tests/test_commands_editor.py`) and root `conftest.py` does not guard the new production show event.

Notes for updating [item.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/.forge/items/v3-30-window-loop-resilience/item.md) and the next investigation/plan pass:

1. **Missing `TEST-CMD` coverage (per [CLAUDE.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/CLAUDE.md#L32-L33))**:
   - Add [tests/test_window_responsiveness.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_window_responsiveness.py#L888-L924) (pins the one-re-arm-per-drain invariant on `StatusWindow.drain()`).
   - Add [tests/test_lock.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_lock.py#L65-L99) (directly tests `app.main()`'s lock-held branch and setup-failure cleanup, both modified by this item).
   - Add [tests/test_logo_mark.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_logo_mark.py#L92-L101) and [tests/test_commands_editor.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_commands_editor.py) (listed in the packet's own `Must stay green` radius because they inspect `after info` / drive `drain()`).

2. **Show-event safety guard gap (L42/L46)**:
   - The packet claims root [conftest.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/conftest.py#L21-L62) covers the show event transitively. That is false: `no_real_quit_event` only wraps `quit_request._kernel32` and only checks exact equality against `Local\VoiceCommands.Quit`. A new `show_request._kernel32` is completely unguarded, and in [app.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/app.py#L66-L69)'s lock-held branch `quit_request.create()` is never called, so calling `app.main(lock_name=...)` without `quit_event_name` or calling `show_request` directly would touch the user's running app.
   - Add `conftest.py` to `SCOPE` in `item.md`, add an autouse guard in `conftest.py` refusing the production show event name on `CreateEventW`/`OpenEventW` (using a `try: import show_request except ImportError:` guard so fail-before still loads, or extending `_GuardedKernel32` if show helpers live in `quit_request.py`), and add a canary test in `tests/test_window_loop_resilience.py` matching [tests/test_quit.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_quit.py#L170-L202). With that real guard in place, the production name can be `Local\VoiceCommands.Show` while still deriving `f"{quit_event_name}.Show"` when `quit_event_name` is passed so existing `app.main()` tests stay isolated without edits.

3. **Answer to `QUESTION FOR ARCHITECT`**:
   - Yes: when `self._exit_requested` is True and `self._shutdown()` raises inside `drain()`, log the exception via `error_log.log_exception("drain")` and issue a best-effort `self.root.quit()` (guarded against exceptions) so `mainloop()` terminates and `app.py`'s idempotent `finally` finishes teardown instead of stranding a headless process.

4. **Design details to lock in the revised plan**:
   - **Injectability & teardown for `error_log.py`**: give `app.main()` an optional `error_log_path=None` seam (matching `settings_path` / `quit_event_name`) passed to `error_log.install(path=error_log_path, root=window.root)`, and restore the prior `threading.excepthook` + reset module-global state in `app.main()`'s `finally` (like `previous_sigint`) so tests cannot leak hook/path state across the session. Guard dedup state and file append/truncation with a `threading.Lock`, and format via `traceback.format_exception` (never assuming `sys.stderr` is non-None).
   - **Show watcher & cleanup in `app.py`**: unlike `watch_quit`, `watch_show` must keep looping while `not stop_watching.is_set()` (auto-reset event) so repeated second starts after hiding to tray all show the window. Initialize `show_event = None` before `try` and close it via `show_request.close(show_event)` in `finally` after joining `vcv-show-watch` and before `quit_request.close(quit_event)`. In `request_show()`, return `False` on `ERROR_FILE_NOT_FOUND` / `OSError` (e.g. if `discord_clip_voice.py` holds the mutex), but never swallow `AssertionError` from the `conftest.py` guard.

Prior packet:
```
ITEM / TIER
v3-30-window-loop-resilience / Tier 1 (code, risk high, gate-effort high)

SYMPTOM            reproduced (mechanism, not the 3-day run): a script in the OS temp dir
                   (/tmp/vcf-repro/repro3.py, repo untouched — `git status --porcelain` + HEAD d94b8de
                   identical before/after) drove the REAL StatusWindow on a real CTk root:
                     A healthy pass re-arms: 1 drain job(s)
                     raising pass: simulated _render failure
                     B after the RAISING pass: 0 drain job(s); _running = True
                     C queued, unhandled: ['exit', 'open'] | exit_requested = False
                   (repro_drain.py shows the same after a raise: `drain jobs: []`, queue still holds
                   ['exit','open']). The 3-day installed instance itself was NOT touched (read-only role).
                   A `--quit` against a live, undrained event object returns 1 after 1.00 s
                   (quit_request.request_quit, timeout=1.0, unique test name) = "ignored"; it returns 0
                   only after the owner closes the handle — exactly the observed "--quit ignored, process
                   alive after 8 s" (wait loop is 10 s, quit_request.py:109-131).
                   Missing log: no `report_callback_exception`/`excepthook`/error-file anywhere
                   (grep: only controller.py:206 `_sound_error_logged`). `--windowed` at build_exe.py:118,
                   and measured: with sys.stdout=sys.stderr=None `traceback.print_exc()` writes nowhere
                   and does not raise → the original exception is unrecoverable for the same reason.

ROOT CAUSE         MEASURED. `StatusWindow.drain()` (window.py:766-824) is the only consumer of
                   `self.requests` (window.py:778 is the only get; the only producers are request()
                   :750, on_state_changed() :754, and worker threads :3694, :3893, :5122, :5130).
                   The 100 ms re-arm is the LAST statement of a pass that did not raise:
                     window.py:819-822   if self._exit_requested: self._shutdown()
                                         elif self._running: self.root.after(self.drain_ms, self.drain)
                     window.py:823-824   finally: self._draining = False
                   There is no `except`, so one raise anywhere in the pass (the queue loop, `_render`,
                   `show`, `_finish_apply/_finish_refresh/_finish_settings_transfer`, `_render_level`,
                   `_render_age`) unwinds out of drain; Tk catches it in `CallWrapper.__call__` →
                   `report_callback_exception` → `print(..., file=sys.stderr)` + `traceback.print_exception`
                   (tkinter/__init__.py, measured source), which in the windowed exe writes nowhere.
                   Result: `_running` True, `_draining` False, the after-chain gone (0 jobs, measured) —
                   mainloop stays idle forever, so tray "open", refresh, worker results, `--quit`'s
                   "exit" all queue and are never handled. Matches the Architect's `py-spy dump`
                   (MainThread idle in mainloop, nothing stuck).
                   Secondary, MEASURED by reading app.py:66-69: the lock is taken before any window
                   exists and a failed acquire only prints "Voice Commands: already running" + `return 0`
                   (pinned by tests/test_lock.py:66-79). A second start therefore never reaches the
                   running instance: nothing appears on screen.
                   Optional third cause I checked and cleared: nothing else re-arms drain — `start()`
                   (window.py:757-764) is the only other arming site.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `drain()` only (no new method, no cadence change): one `try/except Exception` around the
  whole pass (queue loop → `_render` → update poll → level/age polls) → `error_log.log_exception("drain")`;
  handle `_exit_requested` (`_shutdown()`) in its own guarded block, logging + best-effort `root.quit()`
  if it raises; then the ONE re-arm, moved out of the pass's try and guarded by
  `self._running and not self._exit_requested` (:819-822 keeps its place, `finally: _draining = False`
  unchanged). Items are already popped before handling (:778), so the raising item is never retried.
- New `error_log.py`: `default_path()` = `dirname(settings.default_path())` + `error.log` (so
  tests/conftest.py's autouse `no_real_appdata` keeps every `app.main()` test off the real file);
  `install(path=None, root=None)` resolves once into a module global (any failure → logging disabled),
  sets `threading.excepthook` and `root.report_callback_exception`; `record(...)`/`log_exception(where)`
  append `timestamp + where + traceback`, de-duplicate an unchanged traceback into a repeat count,
  truncate above ~256 KB, `makedirs(exist_ok=True)`, never raises, no-op until installed.
- New `show_request.py` (mirrors the measured quit_request.py:43-131 pattern): auto-reset
  `CreateEventW(None, False, False, name)` + `wait`/`close`/`request_show(name)` (SetEvent then
  CloseHandle, fire-and-forget, True/False); `EVENT_NAME = r"Local\VoiceCommands.Quit.Show"` and
  `name_for(quit_name) = quit_name + ".Show"` resolved in the body (L67), so every test-unique
  `quit_event_name` yields a test-unique show name and root conftest.py's production-quit guard covers
  the show event transitively — no edit to any conftest.py needed.
- app.py: create the show event next to the quit event (`quit_event_name`-derived name), start a
  `vcv-show-watch` daemon whose only act is `window.request("open")` on a signalled event (100 ms wait,
  cleared by `stop_watching`), stop + join it in the `finally` before `quit_request.close`; in the
  lock-failed branch call `show_request.request_show(name)` BEFORE printing "already running" and still
  `return 0`; `error_log.install(root=window.root)` after `StatusWindow(...)`. `--quit`/`--self-test`
  stay above the lock and untouched.
- Registration (L63): `self_test._check_imports` (:63-66), `tests/test_packaging.py` PRODUCT_MODULES
  (:19-24) and LOCAL_MODULES (:25-28) each gain `error_log` and `show_request`.
REGRESSION: file `tests/test_window_loop_resilience.py`; run `py -3 -m pytest -q tests/test_window_loop_resilience.py`
  - `test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG` — KIND B (real StatusWindow on
    `shared_root`, real controller/model; `_render` patched to raise; pending drain job cancelled first,
    then `after info` jobs whose script names `drain` counted — measured as `('1570909552896drain','timer')`).
    Pre-fix fails: 0 jobs != 1.
  - `test_later_requests_are_still_handled_after_a_raise_VC330B_REG` — B: after the raising pass, a
    queued "exit"/"open" is handled on the next drain (`_exit_requested`/`shown_from`) and the poisoned
    queue item was handled exactly once.
  - `test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG` — A (`error_log` via
    `app_helpers.tray_module`, tmp path): 200 × the same exception → one block; a different one → two
    blocks + a repeat count; size ≤ 256 KB after over-quota writes; an unwritable path does not raise.
  - `test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG` — B: real `app.main()` with
    a recording window/tray → `root.report_callback_exception` is replaced and one call writes a record;
    `threading.excepthook` likewise; no `%APPDATA%\VoiceCommands\error.log` appears.
  - `test_a_second_start_asks_the_running_window_to_show_VC330E_REG` — B: a real `InstanceLock` on a
    unique name is held, real `app.main(lock_name=…, quit_event_name=…)` returns 0 and the derived show
    event was signalled; with the real window/tray fakes the watcher queues exactly one "open" and
    `show()` ran on `MainThread` (`tk_violations == []`).
  All new modules are imported only through `tray_module`/`getattr`, never at module level (L18/RL10);
  pre-fix failures are plain assertions ("error_log.py is not built yet", 0 != 1, flags False).
  Must stay green: the item's TEST-CMD (tests/test_window.py, test_app.py, test_quit.py,
  test_self_test.py, test_packaging.py) plus tests/test_window_responsiveness.py (its
  `test_a_drain_inside_a_drain_keeps_exactly_one_100ms_rearm`, :889 — the one-re-arm pin),
  tests/test_lock.py (already-running message/exit 0), tests/test_logo_mark.py and
  tests/test_commands_editor.py (they scan `after info`).

ALTERNATIVES CONSIDERED
- Only move the re-arm into a `finally` (no `except`): chain survives, but the exception is still lost
  in the windowed build — the next incident would again have an unknown cause; rejected (the item's
  point 2 makes the log part of the fix).
- Catch per queue item only: the reported failure class (`_render`, `_render_level`) lives outside the
  loop, so the chain would still die; rejected.
- A file flag / named pipe / socket for "show" instead of a kernel event: more moving parts, no
  per-logon-session scoping, and quit_request.py's event pattern is audited and already test-shaped;
  rejected. (Windows Event Log for errors: new dependency + real system state; rejected.)

RISK / BLAST RADIUS
- Every window behaviour passes through drain: the wrapper must keep exactly one `after(100)` per pass
  and must not swallow exits. Covered by the responsiveness pin and test_window.py's drain-driven tests.
- After the change a `_render`/`_render_level` failure no longer reaches Tk's reporter: it is only in the
  log, so the bound + dedup are load-bearing (a 10 Hz failing render must not fill the disk).
- `error_log.install()` at startup resolves `settings.default_path`; under tests that call raises
  (tests/conftest.py `no_real_appdata`), so install must catch and disable — no real APPDATA write.
- A new named kernel object: it must be created/signalled only through names derived from the injected
  quit name (a real show name implies a real quit name, which root conftest.py already refuses).
- The show watcher must be a daemon, stopped and joined in `app.py`'s `finally` (test_quit.py:174 probes
  `vcv-quit-watch`; a stray wait would delay shutdown).
- Must NOT change: 100 ms cadence and one re-arm per drain; the single exit path (tray Exit and `--quit`
  both only queue "exit"); `_shutdown`'s `_running`/`_exit_requested`/`_teardown_done` contract;
  `--self-test`/`--quit` being above the lock; the settings file and `settings.py`.

QUESTION FOR ARCHITECT
A raising `on_exit` (`app.shutdown`) sets `window._running = False` first (window.py:5219-5220), so per
expected rule 1 no re-arm happens and the process would stay alive with no window and no timer (today,
and after a log-only fix). May the fix, in that one guarded block, log the failure and also issue a
best-effort `self.root.quit()` so `app.py`'s idempotent `finally` finishes the teardown — or is
logging alone the agreed contract for that edge?

## LESSONS PROPOSED
- A raising Tk `after` callback silently ends its chain: Tk catches it in `CallWrapper.__call__` →
  `report_callback_exception` → stderr, and a `--windowed` build has `sys.stdout/stderr = None`, where
  `traceback.print_exc()` writes nowhere and does not raise (measured). Pin a periodic chain by counting
  the armed `after` jobs (`after info <id>` scripts), never by "the loop looks fine".
- The 100 ms re-arm of `drain()` sits inside the `try` (window.py:821-822), so any raise in a pass kills
  the ONLY consumer of `requests` while `_running` stays True: every later request queues forever.
```