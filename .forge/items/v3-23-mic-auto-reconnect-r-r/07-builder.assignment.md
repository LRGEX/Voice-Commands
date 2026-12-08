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
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: When a USB or wireless headset microphone disconnects (unplugged, turned off, or out of range) while Voice Commands is listening, the listener stops in an error state and never recovers automatically when the microphone comes back online — the user must manually click "Try again" or toggle Listening off and on.
REPRO: Start `AppController` listening with a configured microphone (or default input). Simulate a recoverable microphone/PortAudio disconnect (`sd.PortAudioError` on stream open/read, or stream unexpectedly stopping while `stop_event` is not set). Observe that `controller.snapshot()` stays in `STATE_ERROR` forever even after `reinitialize_audio()` sees the microphone return.
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new), tests/test_smooth_meter.py (allow-list kwarg only). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Recoverable microphone disconnect detection in `listener.py`:
   - Distinguish recoverable audio/microphone stream failures from permanent errors (missing Vosk model, no enabled commands, no known commands):
     - If opening or running the audio stream raises `sd.PortAudioError` (or the stream terminates unexpectedly while `self.stop_event` is not set, e.g. `finished_callback` / `stream.active` becoming False on real `RawInputStream`), `Listener.run()` emits `{"type": "error", "message": ..., "recoverable": True}` (always followed by `{"type": "stopped"}`).
     - Permanent errors (missing model, no enabled commands, no known phrases) emit `{"type": "error", "message": ...}` WITHOUT `"recoverable": True`.
   - Preserve all existing `Listener` behavior, chunking, level meter, silence re-fire, and `_IterableSource` tests.
2. Auto-reconnect loop in `controller.py`:
   - Add optional injectable constructor seams on `AppController.__init__` (defaulting to the real functions):
     - `reinitialize_audio=None` (defaults to `listener.reinitialize_audio`),
     - `list_input_devices=None` (defaults to `listener.input_device_names`),
     - `reconnect_interval=3.0` (seconds between reconnect polls; tests pass a small value like `0.02` + `threading.Event` barriers — never fixed sleeps).
   - When a listener run ends after a `"recoverable": True` audio error while the user has NOT explicitly paused (`stop_listener()` / `toggle()` / global pause hotkey) and the controller is NOT closing (`_closed`):
     - Enter a reconnecting state (`reconnecting=True`, `state=STATE_ERROR` or dedicated status with `message="Waiting for microphone\u2026"` — keep existing `STATE_ERROR` / `STATE_PAUSED` / `STATE_LISTENING` invariants intact, and expose `"reconnecting": bool` in `controller.snapshot()`).
     - Spawn at most ONE daemon thread (`vcv-reconnect`) that waits `reconnect_interval` on a cancel `threading.Event` (so cancellation wakes it immediately!), calls `reinitialize_audio()` (ONLY after confirming the previous listener thread has exited — NEVER while a stream is open!), checks if the configured `mic_device` is present (if `mic_device` is a string name: present in `list_input_devices()`; if `mic_device` is `None` or int: `bool(list_input_devices())`), and when available calls `start_listener()` to resume automatically.
     - If `reinitialize_audio()` or `list_input_devices()` raises, swallow the exception and keep polling until cancelled or device returns.
     - On successful restart, `reconnecting` becomes `False` and listening resumes normally (never spawning two listeners at once).
   - Cancellation & teardown (CRITICAL):
     - Calling `stop_listener()`, `toggle()` (to pause), `apply_settings(...)` when paused, or `exit()` MUST set the cancel event, set `reconnecting=False`, and join `vcv-reconnect` (bounded by `JOIN_TIMEOUT`) so a manual Pause never fights auto-reconnect and `exit()` never leaks threads.
     - Calling `apply_settings(...)` (including save-`OSError` failure path) or `refresh_input_devices()` (including raising seam path) while ALREADY reconnecting (`was_reconnecting=True`, user did NOT pause) MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers and `wait_until(...)` (never bare `assert len(app_helpers.listener_threads()) == 1` immediately after `controller.listening is True`, because `_start_locked()` sets `self.listening = True` just before `thread.start()`!) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only, full, and save-`OSError`) and `refresh_input_devices()` (success and raising seam) while reconnecting keep auto-reconnect armed; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes `V323_REG` tests covering recoverable disconnect → auto-restart → Pause cancellation, `apply_settings`/`refresh_input_devices` (incl. failures) while reconnecting, and the live-thread-exit invariant.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN: re-run of `v3-23-mic-auto-reconnect-r`, which escalated at `08-failbefore` ONLY because `tests/test_mic_auto_reconnect.py:240` asserted `len(app_helpers.listener_threads()) == 1` without `wait_until` right after `controller.listening is True` (before `thread.start()` ran in `controller._start_locked()`).
Record branch: `escalated/v3-23-mic-auto-reconnect-r` at `644a968f` (all 542 tests passed there and all 3 auditor majors from `06-auditor` were already fixed).
The builder should reuse `escalated/v3-23-mic-auto-reconnect-r` (`644a968f`) and fix the bare `assert len(app_helpers.listener_threads()) == 1` race (and any similar bare thread-count checks right after `controller.listening is True`) with `app_helpers.wait_until(...)`, verify 10 consecutive `-k V323_REG` runs pass cleanly; the auditors judge it fresh.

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
v3-23-mic-auto-reconnect-r-r · Tier 1 · KIND code · risk high · GATE-EFFORT high (re-run of v3-23-r @644a968f)

SYMPTOM
   Recorded (runner 08-failbefore, builder commit 644a968f):
     py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
     -> 1 failed, 6 passed;  tests\test_mic_auto_reconnect.py:240
        assert 0 == 1  where 0 = len(listener_threads())  where [] = ...
   NOT reproduced naturally on this machine: 32 local runs of that exact command on an OS-temp copy of
   644a968f (12 idle, 10 with 6 CPU burners, 10 with sys.setswitchinterval(1e-6)) = 0 failures.

ROOT CAUSE
   Test-side race only; product code is correct. MEASURED:
   - controller.py:386/400 publish `self.listening = True` / `self.reconnecting = False` inside the
     `_run_lock` block; `thread.start()` is only at controller.py:403 (thread built at :380). The
     observable flags precede the actual start by a few statements.
   - tests/test_mic_auto_reconnect.py:237 waits `controller.listening is True`, :239 waits
     `not snapshot_flag(controller)` (reconnecting is cleared in the same :386-400 block), then :240 is a
     BARE `assert len(app_helpers.listener_threads()) == 1` (tests/app_helpers.py:209-212 enumerates
     `vcv-listener`). Before `thread.start()` that list is empty -> `0 == 1`.
   - PROOF both ways (scratch copy in OS temp, not the repo): inserting `time.sleep(0.05)` between the
     locked flag block and `thread.start()` reproduces the recorded failure verbatim ("assert 0 == 1 ...
     tests\test_mic_auto_reconnect.py:240"); replacing :240 with
     `wait_until(lambda: len(app_helpers.listener_threads()) == 1)` passes under the same widened window,
     and 10/10 consecutive `-k V323_REG` runs pass on the unmodified controller.
   - The other bare counts (:553, :614, :651) are ordered by the preceding
     `wait_until(lambda: reconnect_threads() == [])`: `vcv-reconnect` only ends after `_start_locked()`
     returned, i.e. after `thread.start()`. Same for every other suite's count after a synchronous
     `start_listener()` (e.g. tests/test_controller.py:282). :240 is the only site that observes the flag
     from a DIFFERENT thread.

INVESTIGATOR AGREEMENT
   "single investigator"

PLAN + TEST RADIUS
   - Reuse `escalated/v3-23-mic-auto-reconnect-r` @644a968f unchanged: it already satisfies the item's
     product acceptance (listener recoverable classification incl. `finished_callback`/`active`;
     controller seams + `_arm_reconnect_locked`/`_reconnect_loop`/`_note_end` + apply/refresh re-arm;
     window banner+subtitle `RECONNECT_WAITING`; tray tooltip via `controller.tooltip`/`status_text`, so
     tray.py correctly needs NO edit — measured).
   - tests/test_mic_auto_reconnect.py:240 -> 
     `assert app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1), "the restarted listener thread never appeared"`
   - Recommended same-shape hardening (zero behaviour change): :553, :614, :651 -> wait_until.
   - No product file changes; a race-free assertion adds no observable state, so no new test — REGRESSION is
     the existing V323_REG set plus the 10-run stability loop (verified 10/10 green here).
   - Must stay green: tests/test_mic_auto_reconnect.py (whole file), tests/test_smooth_meter.py,
     tests/test_controller.py, tests/test_tray.py, tests/test_window.py, tests/test_mic_picker.py.

ALTERNATIVES CONSIDERED
   - Start the thread before publishing the flags in `_start_locked` — rejected: the run's first events must
     already see `listening`/state, and the ordering windows stay in a foreign thread; the test's
     assumption is what is wrong.
   - Keep the bare assert and poll `controller._listener_thread` — rejected: private coupling and still
     requires a wait; `wait_until(len(listener_threads()) == 1)` is the suite's own idiom
     (tests/test_mic_picker.py:425).

RISK / BLAST RADIUS
   Test-only; the only change is the timing of one assertion. Must NOT change: no product file, no other
   test semantics, and the exactly-one-listener invariant (the wait still fails on 2 threads). PRE-FIX note:
   the open finding is a test defect, so no per-test before/after assert can exist — the parent's
   04-failbefore run at a39e763 already gives the pre-fix evidence (7 failures).

QUESTION FOR ARCHITECT
   Confirm this re-run needs no PRE-FIX (parent's 04-failbefore at a39e763 is the pre-fix evidence; the fix
   touches tests only)?

## LESSONS PROPOSED
- Waiting on a flag set BEFORE `thread.start()` (controller.py:386-403) is not waiting on the thread: assert
  the thread list itself with `wait_until`. When such a flake is rare (0/32 idle+loaded+1µs-switch runs),
  a widened-window probe (`time.sleep` before start in an OS-temp copy) reproduces it deterministically.
- [runner] A micro-race fail-before failure can be unreproducible on the investigator's machine; the
  recorded 08-failbefore output is the only evidence, so reason from it instead of re-flaking.
```

## Gate 1 decision (Architect)

APPROVE — reuse `escalated/v3-23-mic-auto-reconnect-r` (`644a968f`) unchanged on product code and fix the bare `listener_threads()` race in `tests/test_mic_auto_reconnect.py`.

Notes for the builder:
- **No `PRE-FIX` (answering the investigator's question):** Confirmed — `item.md` intentionally omits `PRE-FIX` per Architect re-run rule (1). The runner's `fail-before` runs against the `dev` base (where auto-reconnect does not exist yet), so `V323_REG` fails cleanly before and passes after; setting `PRE-FIX` to `644a968f` would falsely trigger "test cannot fail".
- **Race fix + hardening:** Apply `app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1)` at `tests/test_mic_auto_reconnect.py:240` AND include the investigator's recommended same-shape hardening at `:553`, `:614`, and `:651` (plus verify no other bare `listener_threads()` checks exist in that file after an async state transition). Keep `controller._start_locked()` unchanged so state/flags remain published before `thread.start()`.
- **Stability verification:** Run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` 10 consecutive times and confirm 10/10 green, alongside the full test radius (`test_mic_auto_reconnect.py`, `test_smooth_meter.py`, `test_controller.py`, `test_tray.py`, `test_window.py`, `test_mic_picker.py`).
- **Fresh audit readiness (`risk: high`):** Auditors will review the full `dev..HEAD` diff from `644a968f` + this fix. Include the installed-package/docs citations for any new external API calls introduced in `644a968f` (e.g., `sounddevice.RawInputStream` `finished_callback` / `active`) in the builder report so fresh auditors have complete evidence without an extra round, and keep any documentation notes under `DOCS FOR ARCHITECT` (never edit `CLAUDE.md` or `.forge/**`).

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item?

Claim: recoverable mic loss detected, controller polls until mic returns, cancel on pause/exit, UI/tray show the waiting line.

Core classification and poll: PASS.
- `listener.py:428-437` marks only `sd.PortAudioError` recoverable and only while `stop_event` is unset; the permanent paths (missing model, no enabled command, no known phrase) stay on the plain `except Exception`. `listener.py:376-383` + `_stream_dead` (`:444-456`) cover an unexpected stream end; `finished_callback` is wired at `:578-585`. The installed sounddevice 0.5.6 contract checks out (`sounddevice.py:936-948`, `:1022-1038`).
- The one-poll loop, single-thread guard, cancel+join on `start_listener`/`stop_listener`/`toggle`/`exit`, and UI strings (`window.py:3704`, `:4024-4035`; tray via `status_text`/`tooltip`, `controller.py:224-226,235-245`) are present. Scope is clean: only `controller.py`, `listener.py`, `window.py`, the new test, and the one allow-list/assert edit in `test_smooth_meter.py`; `tray.py` needs no change because it renders `controller.tooltip`.

A recoverable error + `apply_settings` window is NOT fixed (major, see Q2): `controller.py:889-891` clears `_recoverable_error` when `listening` is still true, and `:897-902` restores it only for `was_reconnecting`; `_cancel_reconnect_locked` (`:1075-1077`) already cleared it. A run whose error event was dispatched but whose `_note_end` has not yet run is therefore disarmed and never re-armed.

Tests run (independent):
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 7 passed; 10 consecutive runs → 10/10 green (4.70–5.14 s).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 34 passed.
- `py -3 -m pytest -q tests/test_controller.py tests/test_tray.py tests/test_mic_picker.py` → 53 passed.

Fail-before (`04-failbefore.result.md`): 7 `V323_REG` failures at `1f798bcc`, all assertion failures; the base listener genuinely never notices the killed fake stream (`test...:683`), so it fails for this defect. The four `listener_threads()` races are fixed with `wait_until` at `:240/:554/:616/:654`; remaining bare checks (`:233,:252,:443,:460`) are absence assertions after a completed wait/join, not the same race.

Deterministic probe (`/tmp` script, repo untouched) that reproduces the remaining hole:
- start a listener that emits `{"type":"error",...,"recoverable":True}` then blocks before returning (models "error dispatched, `_note_end` not run yet" — the same thread-scheduling window the builder's own comment calls racy);
- `controller.apply_settings(ui-only)` in that window; then release.
- Result: `state='error' reconnecting=False listening=False reinit=0`, no `vcv-reconnect`/`vcv-listener` thread, and the device seam is never called even after the mic is reported back.

Test quality: no real mic/`reinitialize_audio`; `FakeStream`/`FinishedStream`/`MicSeams` model the measured contract (active/finished_callback, injected seams); module-scoped `StatusWindow` on `shared_root`, `close_controller()` teardown. Minor: the `04-failbefore` file has no `NEW-TESTS-CMD` section, so the 8 non-`V323_REG` tests were never fail-before-checked (their pre-fix mode is feature absence, but that is unverified evidence, not a defect of the code). `FinishedStream` accepts any kwargs, but `test_smooth_meter.py`'s allow-list + callable pin plus the verified installed API cover the real contract.

## Q2 — Findings

- **major** `controller.py:889-902` + `:1075-1077` — if a recoverable error is dispatched while the listener thread is still winding down and `apply_settings` runs in that window, the policy flags are cleared and never restored (the `if self.listening` branch even sets `_recoverable_error = False`); the controller stays `state=error, reconnecting=False` forever with no poll. Reproduced deterministically (probe above). Violates AC2's "recoverable end while not paused enters reconnecting" and the item symptom.
- **minor** same root: `start_listener()` ("Try again") in that window is refused on the still-live previous thread (`:323-330,352-355`) and also leaves the retry disarmed (the earlier auditor's edge; unchanged).
- **minor** auto-restart uses `_start_locked()` (`:1138`) without `_apply_hotkey`; acceptable since a restart does not change the registration.
- **minor** the re-init seam runs under `_toggle_lock` (`:1124-1136`, `refresh_input_devices :985`), briefly blocking start/stop; same order as the existing refresh path.

No scope creep, no weakened/deleted tests, no new deps, no protection violations.

## LESSONS PROPOSED
- Cancel-then-rearm helpers must not clear `_recoverable_error` without remembering it: an error event dispatched just before the cancel is never re-delivered, so `apply_settings` in that window leaves `state=error` forever (`controller.py:1075-1077,889-902`; deterministic probe).
- Blanket fail-before (`-k V323_REG`) leaves a file's other new tests unchecked: record a NEW-TESTS-CMD run for them or state explicitly that their before-mode is feature absence (`04-failbefore.result.md` has no such section).

VERDICT: REJECT: major — a recoverable error dispatched before `_note_end` plus `apply_settings` permanently disarms auto-reconnect (state=error, no poll), reproduced deterministically

Reason: audit REJECT: major — a recoverable error dispatched before `_note_end` plus `apply_settings` permanently disarms auto-reconnect (state=error, no poll), reproduced deterministically