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
     - Calling `apply_settings(...)` (e.g. changing theme or saving commands/mic) or `refresh_input_devices()` while ALREADY reconnecting (`was_reconnecting=True`, user did NOT pause) MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers (never `time.sleep` timing assumptions) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only and full) and `refresh_input_devices()` while reconnecting keep auto-reconnect armed so listening still resumes when the mic returns; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes a `V323_REG` test that simulates a recoverable mic disconnect while listening, verifies `snapshot()["reconnecting"] is True`, then makes the mic reappear in the injected `list_input_devices` seam and asserts `controller` automatically restarts listening (`listening is True`, `reconnecting is False`) without manual intervention, AND asserts that a subsequent disconnect followed by `stop_listener()` cancels reconnect permanently.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN (created by `run.ts rerun`): re-run of v3-23-mic-auto-reconnect, escalated — 3 audit REJECTs (last: major — apply_settings/refresh_input_devices while reconnecting permanently disarms auto-reconnect, leaving state=error until a manual click (AC2 violated; reproduced in a temp copy))
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-23-mic-auto-reconnect/05-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/06-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/09-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/10-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/13-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-23-mic-auto-reconnect/02-gate1.decision.md
The builder should reuse commit `73d2da6a` from `escalated/v3-23-mic-auto-reconnect` (which already passed all other checks in 13-auditor and 14-auditor) and apply ONLY the `was_reconnecting` re-arm fix in `apply_settings()` and `refresh_input_devices()` plus its test; the auditors judge it fresh.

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
v3-23-mic-auto-reconnect-r · TIER 1 · code · risk high (re-run; reuse 73d2da6, fix only the apply/refresh disarm)

SYMPTOM
MEASURED on a `git archive` copy of `escalated/v3-23-mic-auto-reconnect` (= 73d2da6) in OS temp (removed), the suite's own seams (FakeStream/DropListener/MicSeams, `reconnect_interval=0.02`, threading.Event barriers):
- disconnect → waiting → `apply_settings(UI-only)`: `APPLY RESULT: (True, None) listening=False reconnecting=False`; after the mic reappears (`list_devices` returns the name) 1.5 s later: `listening=False reconnecting=False state='error' msg='audio input stream stopped unexpectedly' reinit_calls=0` → never polls again (`AssertionError: no auto-restart after apply`).
- disconnect → waiting → `refresh_input_devices()`: `([], None) listening=False reconnecting=False`; mic back → `state='error' reconnecting=False listening=False reinit_calls=1` (its own re-init) → `AssertionError: no auto-restart after refresh`.
The rest of AC1/AC2/AC3 passes on that commit (`py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 28 passed; V323_REG passed).

ROOT CAUSE
`controller.py:822-823` (73d2da6): `was_listening = self.listening` then `pending = self._cancel_reconnect_locked()` — while reconnecting `listening is False`, and `_cancel_reconnect_locked` (1006-1017) clears `_allow_reconnect`/`_recoverable_error`. The re-arm block only covers live/paused-during-apply runs: `if self.listening:` (870) / `elif was_listening and not self._closed:` (877), and the nested `if self._recoverable_error` (884) is already cleared. `refresh_input_devices` (920-951) cancels at 933 and has no re-arm at all. MEASURED: the probe above shows the poll permanently disarmed though the user never paused (AC2 violated).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `apply_settings` (controller.py:820-885): capture `was_reconnecting = self.reconnecting` beside `was_listening` BEFORE the cancel; widen the branch to `elif (was_listening or was_reconnecting) and not self._closed:` and, when `was_reconnecting`, restore `_recoverable_error = True` before `_arm_reconnect_locked()`.
- `refresh_input_devices` (controller.py:920-951): capture `was_reconnecting` before the cancel; after `names`/`failed` (still inside `_toggle_lock`) do `if was_reconnecting and not self._closed and not self.listening: _allow_reconnect = True; _recoverable_error = True; _arm_reconnect_locked()`.
- Do NOT touch `start_listener`/`stop_listener`/`toggle`/`exit`/`_arm`/`_reconnect_loop`/`listener.py` — they already cancel or re-arm correctly.
- REGRESSION: add to `tests/test_mic_auto_reconnect.py` and name it to match the required selector, e.g. `test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed` (parametrized UI-only / full apply + one refresh case): after the disconnect wait `reconnecting is True`, call apply/refresh, assert `reconnecting is True` and `listening is False`, then `seams.present.set()` and assert `listening is True` / `reconnecting is False` / exactly one new start. Run: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`.
- Fail-before is against 73d2da6 (dev has none of the reconnect code): my probe fails there by assertion (`no auto-restart after apply/refresh`), not by load error. Files: `controller.py`, `tests/test_mic_auto_reconnect.py` only.
- Suites that must stay green: the new file + `tests/test_smooth_meter.py` (28), plus `tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` (measured 73 passed with the fix applied in temp).

ALTERNATIVES CONSIDERED
- Skip the cancel on entry when no stop/restart is needed: rejected — `refresh_input_devices` always re-inits PortAudio and must not race the poll's own `reinitialize_audio`; `apply_settings` can stop/start, so the poll must be parked first.
- Let the poll re-arm itself after a cancel (retry loop watching `_allow_reconnect`): rejected — cancellation must be final for pause/exit/Try again; a self-resuming poll would fight the user.
- Reuse `_recoverable_error` alone (no `was_reconnecting`): rejected — `_cancel_reconnect_locked` clears it moments earlier, so the flag is always False in the re-arm block (measured: this is exactly why the 73d2da6 `if self._recoverable_error` never fires).

RISK / BLAST RADIUS
Re-arm only fires when the controller WAS reconnecting and is not closed and not listening, so: user Pause (`toggle`/`stop_listener`/hotkey) clears `reconnecting` before any apply → still final; `exit()` sets `_closed` first → no new thread; "Try again" (`start_listener`) cancels and wins. `set_command_enabled` routes through `apply_settings`, so it inherits the re-arm (desired). Must NOT change: permanent errors never arm (flag stays False), one `vcv-reconnect` max (`_arm` idempotent), `reinitialize_audio` never under an open stream (poll still joins `prior`), STATE_* invariants and the UI/tray strings.

QUESTION FOR ARCHITECT
Should the new was_reconnecting test be named with the `V323_REG` prefix (as proposed) so the mandated REGRESSION-CMD `-k V323_REG` actually proves this fix, instead of only the NEW-TESTS-CMD fail-before run?

## LESSONS PROPOSED
- A re-arm after `_cancel_reconnect_locked()` must capture `was_reconnecting` BEFORE the cancel and restore `_recoverable_error`: the cancel clears both flags, so a re-arm keyed on them (controller.py:822-884, 933) silently never fires (measured stuck `state=error` in a temp copy).
```

## Gate 1 decision (Architect)

APPROVE — root cause verified against `73d2da6a` and both auditor reproductions; proceed with the targeted `was_reconnecting` re-arm fix and concurrency notes below.

Notes for the builder:
1. **Answer to investigator question (`V323_REG` naming)**: Yes — name the new parametrized test with the `V323_REG` prefix (e.g., `test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed`) while keeping the existing `test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels` intact. That way `REGRESSION-CMD` (`-k V323_REG`) proves both the core reconnect/pause contract against `dev` (failing cleanly on assertion, not a load error) and the `was_reconnecting` fix against `73d2da6a`.
2. **Join `pending` before spawning the replacement `vcv-reconnect` thread (single-thread & deadlock invariant)**: In both `apply_settings()` and `refresh_input_devices()`, never join `pending` while holding `_toggle_lock` (deadlock risk with `_reconnect_loop`), and do not spawn a replacement `vcv-reconnect` thread before `pending` has exited:
   - Inside `_toggle_lock` (under `_run_lock` at the end of the critical section), if re-arming is needed (`(was_listening or was_reconnecting) and not self._closed and not self.listening` in `apply_settings`; `was_reconnecting and not self._closed and not self.listening` in `refresh_input_devices`), restore `self._allow_reconnect = True` (and `self._recoverable_error = True` when `was_reconnecting`).
   - Release `_toggle_lock`, join `pending` bounded by `JOIN_TIMEOUT` (never joining `threading.current_thread()`).
   - Re-acquire `_run_lock`, re-check `self._allow_reconnect and self._recoverable_error and not self._closed and not self.listening` (so a concurrent `stop_listener()`, `toggle()`, `start_listener()`, or `exit()` during the join cancels cleanly and is never overridden), and call `self._arm_reconnect_locked()` (verifying `_arm_reconnect_locked()` guards on `_reconnect_thread` liveness rather than `self.reconnecting` if `self.reconnecting` is kept `True` across the join), then call `self._notify()` outside locks.
3. **Early-return safety (`settings.save` `OSError`)**: In `apply_settings()`, ensure an `OSError` from `settings.save()` cannot leave a `was_reconnecting` controller permanently disarmed or skip joining `pending` (either cancel after `settings.save()` succeeds if safe for the disconnect-during-save case, or run the same join/re-arm cleanup on the `OSError` return path).
4. **Tests**: Parametrize the new `V323_REG` test over UI-only `apply_settings`, full `apply_settings` (command/mic change), and `refresh_input_devices()` while reconnecting, asserting `reconnecting is True` and `listening is False` after the call, automatic restart (`listening is True`, `reconnecting is False`, exactly one new listener start) when the mic returns via `threading.Event` barriers (no fixed sleeps), and no leaked/duplicate `vcv-reconnect` threads. Keep the paused-apply negative case green (calling `apply_settings` / `refresh_input_devices` after explicit `stop_listener()` must NOT arm reconnect).
5. **Scope**: Reuse commit `73d2da6a` from `escalated/v3-23-mic-auto-reconnect` and touch ONLY `controller.py` and `tests/test_mic_auto_reconnect.py` (do not edit `requirements.txt`, `settings.py`, `actions.py`, `app.py`, `CLAUDE.md`, or `.forge/**`).

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
Q1 — does it fix the item?

Core reconnect classification: PASS. `listener.py:429-437` marks only `sd.PortAudioError` recoverable, and only while `stop_event` is unset; permanent paths (missing model / no enabled command / no known phrase) stay plain. `listener.py:376-384` + `_stream_dead` (`:451-467`) cover the unexpected stream end; `finished_callback` is wired at `:585-589`. Root cause is removed on both open-failure and mid-run paths.

Re-arm after `apply_settings`/`refresh_input_devices`: FAIL on the failure branches.
- `controller.py:826` clears `_allow_reconnect`/`_recoverable_error` via `_cancel_reconnect_locked()`; `apply_settings`'s `settings.save()` `OSError` early return (`:833-838`) sets only `rearm = was_reconnecting` and never restores those two flags, so the finally re-check at `:905-907` is false and no poll is armed. The controller is left `state=error, reconnecting=False` with no poll — exactly the escalated symptom — and `Gate 1 note 3` explicitly requires this path not to leave it disarmed.
- `refresh_input_devices()` has the same shape: `_reinitialize_audio_seam()` / `_input_device_names_seam()` at `:969-970` sit before the re-arm block (`:973-975`), so a raising seam leaves the poll cancelled and disarmed (`:981` never passes).
- AC2's thread invariant is also racy: `_note_end` clears `_listener_thread` at `:1001` while the thread is still running `_note_end` (it then calls `_notify()`), so `_reconnect_loop`'s busy check at `:1099-1101` can see "no listener" and call `reinitialize_audio` (`:1106`) with the previous `vcv-listener` thread still alive. AC2 says "ONLY after confirming the previous listener thread has exited".

Commands / results (all on `72f9cb1`):
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 4 passed (×3); in a longer sample of ~30 isolated runs it failed once (`test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels`) — the mechanism is the race above; a slow-subscriber probe in a temp worktree made it deterministic.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 31 passed.
- Temp worktree at `72f9cb1` (own probes): save `OSError` while reconnecting → `reconnecting=False, state=error`, mic return never restarts (FAIL); `refresh_input_devices` with a raising re-init seam → same permanent disarm (FAIL); slow `_notify` subscriber → `listener_alive_at_reinit == [True]` (FAIL).
- Temp worktree at `73d2da6` with this test file copied: `-k V323_REG` → 3 failed (all parametrized apply/refresh cases), 1 passed — so the new test does target the `was_reconnecting` fix for the right reason. (The runner's `04-failbefore` used base `a39e763`, where the whole feature is absent; it only proves the feature, not this fix.)

Test quality: fakes model the installed sounddevice contract (`active`, `finished_callback`, documented paths) and no real mic is opened; barriers are Events. Gap: no test covers the `settings.save` `OSError` early return or a raising refresh seam — the two paths that violate AC2/Gate 1 note 3. The shipped `listener_alive_at_reinit` assertion is load-sensitive (confirmed), so the suite is not fully deterministic.

Q2 findings
- **major** `controller.py:833-838` — `apply_settings` save failure disarms auto-reconnect permanently (AC2; Gate 1 note 3). Reproduced.
- **major** `controller.py:969-981` — `refresh_input_devices` raising seam disarms auto-reconnect permanently. Reproduced.
- **major** `controller.py:1001` vs `:1099-1106` — re-init can run while the previous listener thread is alive; the delivered regression is flaky because of it (AC2's "previous thread has exited" invariant).
- **minor** no test for either early-return path; `tray.py` untouched (behavior comes correctly from `status_text`, so no gap).
- No scope creep: only `controller.py`, `listener.py`, `window.py`, the new test, and the one allow-list/assert edit in `test_smooth_meter.py`.

## LESSONS PROPOSED
- Cancel-then-rearm helpers must restore the policy flags on EVERY exit (early `return`/exception included), not just the success path: `_cancel_reconnect_locked` cleared `_allow_reconnect`/`_recoverable_error`, and the `OSError`/seam-exception returns never restored them (`controller.py:826,837,969,905`).
- `_note_end` nulls `_listener_thread` before the thread is dead (it still calls `_notify`), so "previous listener has exited" cannot be inferred from that handle; a reconnect poll must join the thread it was armed for (`controller.py:1001,1099`) — the slow-subscriber probe makes the live-thread re-init deterministic.

VERDICT: REJECT: apply_settings save-OSError and refresh_input_devices seam-exception permanently disarm auto-reconnect (AC2/Gate 1 note 3), and reinitialize_audio can run while the previous listener thread is still alive (flaky regression).

Reason: audit REJECT: major — apply_settings() with settings.save() OSError while reconnecting leaves the controller permanently disarmed (state=error, no vcv-reconnect), violating AC2/Gate 1 note 3; no test covers it.