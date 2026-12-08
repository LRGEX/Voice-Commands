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
     - Calling `apply_settings(...)` (including save-`OSError` failure path, both while `was_reconnecting=True` AND while a recoverable run is winding down with `was_recoverable=True`) or `refresh_input_devices()` (including raising seam path) while user did NOT pause MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers and `wait_until(...)` (never bare `assert len(app_helpers.listener_threads()) == 1` immediately after `controller.listening is True`, because `_start_locked()` sets `self.listening = True` just before `thread.start()`!) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error on the REAL `Listener` (no enabled commands, and bad `model_path`) emits `{"type": "error", ...}` WITHOUT `"recoverable"` (assert `"recoverable" not in event`), and permanent error does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only, full, save-`OSError` while reconnecting, AND save-`OSError` while a recoverable run is winding down) and `refresh_input_devices()` (success and raising seam) keep auto-reconnect armed; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes `V323_REG` tests covering recoverable disconnect → auto-restart → Pause cancellation, `apply_settings`/`refresh_input_devices` (incl. failures) while reconnecting, and the live-thread-exit invariant.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN (user-approved Option A): re-run of `v3-23-mic-auto-reconnect-r-r`, reusing record branch `escalated/v3-23-mic-auto-reconnect-r-r` (`6f86e14d`, where all 110 radius tests and 10/10 consecutive `V323_REG` runs already pass).
Apply ONLY the two remaining items from `.forge/items/v3-23-mic-auto-reconnect-r-r/14-auditor.result.md`:
1. `controller.py:857`: restore flags when `was_reconnecting or was_recoverable` (not only `was_reconnecting`) on the `apply_settings` save-`OSError` path, plus 1 deterministic barrier test covering wind-down + save-`OSError`.
2. Add a real-`Listener` test asserting `"recoverable" not in event` for permanent errors (no enabled commands, and bad `model_path`) so mutating `listener.py` to mark them recoverable fails the test.
Base branch: dev. The auditor judges it fresh.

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

ITEM / TIER
`v3-23-mic-auto-reconnect-r-r-r` — TIER 1, KIND code, GATE-EFFORT high (re-run; record branch `escalated/v3-23-mic-auto-reconnect-r-r` = `6f86e14d`).

SYMPTOM
Working tree is `dev` (`d4832b7`): the whole feature is absent (`grep -n "reconnect\|recoverable" controller.py listener.py window.py tray.py` → no hits; `tests/test_mic_auto_reconnect.py` missing), so the re-run must build on the record branch. On a pristine OS-temp copy of `6f86e14d`: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **10 passed**; full file → **18 passed**. Scratch repro of the audit's cell (temp copy, injected seams, no real mic):
`APPLY RESULT: (False, 'could not save the settings: disk full')` / `SNAPSHOT RIGHT AFTER: {... 'state': 'error', 'reconnecting': False ...}` / `ARMED WITHIN 1s: False` / `RECONNECT THREADS: []` → listener-in-error forever, only "Try again" recovers.

ROOT CAUSE
1. **MEASURED** — `controller.py:841` captures `was_recoverable = self._recoverable_error` before the entry cancel (`:843`), but the save-`OSError` early return restores the policy flags only `if was_reconnecting:` (`controller.py:857`). Repro above entered exactly that cell: recoverable event already dispatched (`reconnecting is False`), run still winding down, save raises. Patching only `controller.py:857` to `if was_reconnecting or was_recoverable:` in the temp copy made the same scratch repro pass (`ARMED WITHIN 1s: True`, `vcv-reconnect` live). The successful-save sibling already checks both (`controller.py:932`).
2. **MEASURED** — real `Listener` permanent errors are correctly plain: no enabled command → `listener.py:336-338`, missing/bad model → generic `except Exception` `listener.py:436-437`, both put `{"type":"error","message":...}` with no `recoverable` (scratch real-`Listener` run: 2 passed). But no test pins it: appending `"recoverable": True` to the no-enabled-command event left `tests/test_mic_auto_reconnect.py test_controller.py test_activity.py test_command_aliases.py` **70 passed**; the only candidate (`test_a_permanent_error_never_starts_the_reconnect_loop`) uses the `PermanentListener` fake (`tests/test_mic_auto_reconnect.py:66-77`) that hard-codes the answer. My scratch real-`Listener` assertion failed under that mutation, and failed the bad-model case when the generic handler was mutated — so the proposed test discriminates both.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `controller.py:857`: `if was_reconnecting or was_recoverable:` (one line; `was_recoverable` is already in scope from `:841`). No other code change.
- `tests/test_mic_auto_reconnect.py`: add `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed` using `make_wind_down_controller` (`:195-230`); monkeypatch `settings.save` to release the run, `wait_until(listener_threads() == [])` then `raise OSError`; assert `apply_settings(...) == (False, "could not save ...")`, `wait_until(snapshot_flag)`, set `seams.present`, assert restart (`len(calls) == 2`), `close_controller` in `finally`. Barrier-only, no sleeps.
- Add `test_V323_REG_real_listener_permanent_errors_are_not_recoverable`: real `Listener` (a) `commands=[]` with the `model` fixture, (b) `model_path=<tmp empty dir>`; drain `events` and assert `"recoverable" not in event` for each. Both return before any stream opens (no microphone touched); bad path fails at `Model(self.model_path)` (`listener.py:330`).
- Keep green: `-k V323_REG` (10 → 12), whole `test_mic_auto_reconnect.py`, and the 110-test radius used by the prior audits (`test_mic_auto_reconnect test_smooth_meter test_controller test_tray test_window test_mic_picker`); `test_controller`/`test_activity` for `apply_settings` behavior.
- REGRESSION: `tests/test_mic_auto_reconnect.py` (`V323_REG`); run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` from repo root.

ALTERNATIVES CONSIDERED
- Move the flag restore into the shared `finally`/final block instead of widening `:857`: an early `return` skips it and a later re-arm could override a concurrent Pause; rejected.
- Prove permanent errors with another injected fake (`PermanentListener`): it already passes under the `listener.py` mutation, i.e. it pins the fake not the classifier; rejected.
- Classify by exception type in `controller._handle` instead of the event flag: changes the event contract and duplicates `listener.py` knowledge; rejected.

RISK / BLAST RADIUS
Only the `apply_settings` save-`OSError` return changes: it now re-arms when a recoverable error was recorded before the user's apply. Pause/`toggle`/`exit` still clear `_recoverable_error` via `_cancel_reconnect_locked`, so `was_recoverable` is False for a real pause; `_closed` is re-checked under `_run_lock`, and the join-before-rearm in `finally` still guarantees at most one `vcv-reconnect`. Must NOT change: permanent errors never polling, single-listener/one-poll invariants, `STATE_ERROR`/`STATE_PAUSED` semantics, UI/tray text. The new permanent-error tests are test-only.

QUESTION FOR ARCHITECT
The checked-out tree is `dev` and has none of the feature — confirm the builder applies these two patches on top of `6f86e14d` (record branch), not on `dev`.

## LESSONS PROPOSED
- `apply_settings` restores the reconnect policy on its save-`OSError` early return for BOTH `was_reconnecting` and `was_recoverable`; the wind-down flag is captured at `controller.py:841`, and testing only the successful-save order leaves the OSError order silently disarmed.
- A permanent-error test must drive the REAL `Listener` (no enabled command / bad `model_path`); a fake that omits `recoverable` cannot catch a `listener.py` mutation that adds it (70 existing tests stayed green under that mutation).
- [runner] A re-run's fail-before against `dev` only proves the feature is absent; the two remaining defects live on the record branch, so regression evidence must be run against `6f86e14d`.

## Gate 1 decision (Architect)

APPROVE — minimal targeted fix on top of record branch `6f86e14d`

- **Answer to Question for Architect**: Yes — bring in the 5 scoped files from record branch `escalated/v3-23-mic-auto-reconnect-r-r` (`6f86e14d`) onto the working tree (`listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py`), do not re-implement from scratch on `dev`, and do not pull any `.forge/**` or `CLAUDE.md` changes. Apply only the two planned patches on top of `6f86e14d`.
- **Implementation notes for the builder**:
  - `controller.py:857`: widen `if was_reconnecting:` to `if was_reconnecting or was_recoverable:` on the `apply_settings` save-`OSError` early return, matching the successful-save path at `controller.py:932`.
  - In `test_V323_REG_real_listener_permanent_errors_are_not_recoverable`: assert explicitly that at least one `{"type": "error", ...}` event is emitted for each permanent-error case (no enabled commands, bad `model_path`, and optionally an unknown-word phrase so all three AC1 permanent paths are pinned) with `"recoverable" not in event` (not just a loop that could pass vacuously on zero error events), followed by `{"type": "stopped"}`.
  - In `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed`: keep it barrier-only (`wait_until`, no fixed sleeps) with `close_controller` in `finally`, and confirm the new test fails on unmodified `6f86e14d` before applying the 1-line fix.
  - Run the `V323_REG` regression command and the full 110+ test radius (`test_mic_auto_reconnect`, `test_smooth_meter`, `test_controller`, `test_tray`, `test_window`, `test_mic_picker`). Never edit `CLAUDE.md` or `.forge/**`.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item completely? **FAIL** (one reachable stuck-state race remains)

The two re-run targets are correct:
- `controller.py:857` now restores the policy flags when `was_reconnecting or was_recoverable` on the save-`OSError` return; the successful path at `:931-932` matches. The new wind-down + save-`OSError` test is deterministic (barrier-driven) and passes here.
- `listener.py:428-437` classifies `sd.PortAudioError` as recoverable only when `stop_event` is clear; `listener.py:376-382,443-456,575-585` use `finished_callback` / `.active` for an unexpected stream death. Permanent paths (no enabled command `:331-335`, no known phrase `:336-342`, model failure via the generic `except`) stay plain. Cited against installed sounddevice 0.5.6 (`sounddevice.py:936-948,1022-1038`, `RawInputStream.__init__` accepts `finished_callback`) — verified live.
- Reconnect loop (`controller.py:1128-1187`) is one thread, cancel-event wakeup, re-init only after `prior`/busy check, cancel re-checked under `_toggle_lock`; pause/exit join it.
- UI: `window.py:3701-3706` (subtitle), `:4024-4035` (banner, retry kept); tray needs no edit — `status_text` (`controller.py:224-226`) feeds `tooltip`, pinned by the tray test.

**Remaining defect — "Try again" during the wind-down window can still stick in `state=error, reconnecting=False` forever.** `start_listener()` disarms the poll at `controller.py:329-332`, calls `_start_locked()` under `_toggle_lock`, and only restores `_allow_reconnect/_recoverable_error` at `:333-342` **after** `_join_reconnect`. If the winding-down listener thread exits in that gap, `_note_end` (`controller.py:1066-1072`) runs **before** the restore, sees both flags already cleared, and does not arm the poll; the restore then sets the flags but never arms and never notifies an arm. The run is gone, no `vcv-reconnect` exists, and no later event re-arms. Deterministic repro (scratch script in OS temp, injected seams, no mic): a fake run emits `{"type":"error","recoverable":True}` then blocks; the controller's `_start_locked` is wrapped to release the run after its refusal check and before the restore returns; result: `started=False state=error reconnecting=False poll-threads=[] reinit_calls=0` and still so 0.5 s later. This is the item's own symptom surviving a manual "Try again" in the measured wind-down window (the existing try-again test releases only after `start_listener` returns, so it misses the ordering).

## Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **12 passed, 8 deselected** (6.5 s).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → **39 passed** (21.5 s).
- `py -3 -m pytest -q tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_mic_picker.py` → **60 passed** (36.5 s).
- `py -3 -m pytest -q tests/test_window.py` → **20 passed** (37.1 s).
- Read `04-failbefore.result.md`: before 11 failed / 1 passed (assertion mode on the save-`OSError` wind-down test), after 12 passed — fail-before is valid for the new fix.

## Test-quality note
- New tests use injected `reinitialize_audio`/`input_device_names`, fake streams modelling the real `RawInputStream` contract (`active`, `__enter__/__exit__`, `finished_callback`), `threading.Event` barriers, `wait_until`, and `close_controller`/module-scoped `StatusWindow`. No real mic/re-init is reached.
- `test_V323_REG_real_listener_permanent_errors_are_not_recoverable` now asserts a non-empty error event for each of no-enabled-command, bad `model_path`, and unknown phrase, with `"recoverable" not in event` and a trailing `stopped`. Marking any permanent path recoverable in `listener.py` fails it. Its pre-fix pass is expected (negative mutation pin), not a regression signal.
- No weakened/deleted tests; `test_smooth_meter.py` only extends the allow-list and pins `finished_callback` callable.

## Q2 findings
- **major** — `start_listener()` "Try again" race during the recoverable wind-down permanently disarms auto-reconnect (`controller.py:329-342` vs `_note_end` `:1066-1072`); reproduced deterministically as above. Fix shape: after restoring the flags, arm under `_run_lock` when no live listener remains (or join/observe the thread before deciding), exactly as `apply_settings` does in its `finally`.
- **minor** — `refresh_input_devices()` restores flags only for `was_reconnecting` (`:1016-1026`), not `was_recoverable`; a winding-down recoverable run plus a refusing `_stop_locked`/failed `_start_locked` can still lose the poll (same shape, not deterministically reproduced).
- **minor** — `test_a_permanent_error_never_starts_the_reconnect_loop` passes pre-fix vacuously (`snapshot` has no `reconnecting` key); acceptable only because the real-`Listener` pin above now covers the classification.
- No scope creep: diff touches only the five scoped files (the large controller/listener delta is the approved record-branch transplant). No new deps; no protection violations.

## LESSONS PROPOSED
- In `start_listener()`, after restoring the reconnect policy flags for a winding-down recoverable run, ARM the poll yourself if no live listener remains — relying on `_note_end` to see the restored flags races the thread's exit (controller.py:329-342 vs 1066-1072; deterministic repro).
- A try-again/wind-down test must release the run **after** `_start_locked` has decided but **before** the restore, or the lock ordering hole is invisible.
- [runner] A `RE-RUN` scoped to "only items N" still needs the auditor to re-check the whole touched behaviour: the approved one-line fix can leave an adjacent race in the same method.

VERDICT: REJECT: major — "Try again" during a recoverable run's wind-down can still leave `state=error, reconnecting=False` forever: `_note_end` runs before `start_listener` restores the flags (`controller.py:329-342`), so no `vcv-reconnect` is ever armed (deterministic temp repro; no re-init calls, no poll thread).

Reason: audit REJECT: major — "Try again" during a recoverable run's wind-down can still leave `state=error, reconnecting=False` forever: `_note_end` runs before `start_listener` restores the flags (`controller.py:329-342`), so no `vcv-reconnect` is ever armed (deterministic temp repro; no re-init calls, no poll thread).