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
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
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
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers (never `time.sleep` timing assumptions) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes a `V323_REG` test that simulates a recoverable mic disconnect while listening, verifies `snapshot()["reconnecting"] is True`, then makes the mic reappear in the injected `list_input_devices` seam and asserts `controller` automatically restarts listening (`listening is True`, `reconnecting is False`) without manual intervention, AND asserts that a subsequent disconnect followed by `stop_listener()` cancels reconnect permanently.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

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
v3-23-mic-auto-reconnect · TIER 1 · KIND code · risk high · investigator: fresh GLM (read-only)

SYMPTOM
Reproduced (scratch scripts in %TEMP%, repo untouched; HEAD 83de5df, `git status --porcelain` shows only the runner's
own .forge files before and after):
1) `DeadMicListener(Listener)` whose `_open_source` raises `sd.PortAudioError("Device unavailable [-9985]")`:
   `Listener.run()` events = `[{'type':'error','message':'...Device unavailable [-9985]'}, {'type':'stopped'}]`
   — no event carries `recoverable` (exit 0, `py -3 %TEMP%/vcv_repro_mic.py` §1).
2) Same listener through a real `AppController`: after the disconnect
   `state='error' listening=False message='…Device unavailable [-9985]' reconnecting_key=False`, and 1.5 s later
   BYTE-IDENTICAL; threads = ['MainThread','vcv-dispatch'] only. Nothing ever retries (§2).
3) A stream that stops delivering but does not end (yields one chunk then blocks): after 1.2 s
   `state='listening' listening=True message=None reconnecting=False` — the dead stream is not detected AT ALL (§4).
4) Instrumented `controller.reinitialize_audio` / `controller.input_device_names` with recording fakes: over a full
   disconnect + 1 s the controller called neither once (`calls == []`) — auto-recovery code does not exist (§5).

ROOT CAUSE
MEASURED — there is no reconnect mechanism at all; the item is a missing feature, not a wrong branch:
* `listener.py:414-417` `except Exception as exc: self.events.put({"type":"error","message":str(exc)})` + `finally`
  `{"type":"stopped"}`. Every failure (mic gone, model missing) is the same untyped error; the `sd.PortAudioError`
  raised by `sd.RawInputStream(...)` at `listener.py:539-543` reaches it unclassified.
* `controller.py:961-964` `elif kind == "error": self.state = STATE_ERROR; self.message = ...` and
  `_note_end` (`controller.py:877-897`) deliberately keeps STATE_ERROR (`if self.state == STATE_LISTENING` only).
  No code path ever leaves STATE_ERROR except a manual `start_listener()` — hence "Try again" or toggling.
* No `finished_callback` is passed at `listener.py:539`, and `stream.active` (sounddevice.py:1022-1035) is never read,
  so a stream that dies silently is invisible (measured §4).
* `reinitialize_audio()` (listener.py:290-300) exists but is only called by `refresh_input_devices`
  (controller.py:846) — a manual mic-Refresh. Nothing polls for a returning device.
* MEASURED (HYPOTHESIS-turned-measurement) the run-end/error ordering is RACY, so the trigger cannot live in one place:
  normally the dispatcher wins and the state is already `error` when `_note_end` runs; with the error dispatch delayed
  150 ms the notify sequence is `[('paused','listener ended'), ('error','Device unavailable [-9985]'), …]`
  (%TEMP%/vcv_repro_race.py). A hook only in `_note_end` would see "paused/ended" and never learn it was recoverable;
  a hook only in `_handle` would see `listening=True` (the run thread is still inside `finally`).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
* listener.py: classify failures. `_open_source` passes `finished_callback=<event>` to `RawInputStream`
  (sounddevice.py:936-948) and returns a holder exposing `finished` + `active`; `run()` gets a per-run
  `recoverable` flag: exceptions that are `sd.PortAudioError` (or, for the real stream only, `finished`/`active is False`
  while `not self.stop_event.is_set()`, checked on each READ_TIMEOUT tick, listener.py:355-359) →
  `{"type":"error","message":…,"recoverable":True}`; model/no-enabled/no-known-phrase stays plain (listener.py:326-338).
  `_IterableSource` path keeps today's exact event sequence.
* controller.py: seams in `__init__` (`reinitialize_audio=None`, `list_input_devices=None`, `reconnect_interval=3.0`,
  defaults resolved in the BODY via the module globals, L67), `self.reconnecting=False`, `snapshot()` gains
  `"reconnecting"` (controller.py:1068-1103). Arm in ONE place that sees both orders: `_handle` records
  `self._recoverable_error`/`_recoverable_message` under `_run_lock` and arms if `self._listener is None`; `_note_end`
  arms if that flag is set. Arming = `reconnecting=True`, spawn ONE daemon `vcv-reconnect` (guard on an existing live
  thread), keeping `state=STATE_ERROR` and `message=<PortAudio text>`.
* The `vcv-reconnect` body: `cancel.wait(reconnect_interval)` loop → join the captured prior listener thread → call
  `reinitialize_audio()` (ONLY then; never while a stream is open) → `list_input_devices()` presence check
  (str → name in list; None/int → non-empty list) → restart under `_toggle_lock` with the cancel event re-checked
  INSIDE the lock, then `reconnecting=False`. Seam exceptions are swallowed (one guarded try around the whole body).
* Cancellation: `stop_listener`, `toggle`, `apply_settings` (all paths, incl. while paused), `refresh_input_devices`
  and `exit` set the cancel event + `reconnecting=False` under `_run_lock` while they hold `_toggle_lock`, and JOIN
  `vcv-reconnect` only AFTER releasing `_toggle_lock` (JOIN_TIMEOUT). Joining under the toggle lock deadlocks against
  the reconnect thread's restart step, which waits for that same lock — this is the item's one real trap.
  `start_listener()` (the Try again path, window.py:4412-4418) must cancel+replace a pending poll the same way.
* Wording: keep `message` = the PortAudio text; render "Waiting for microphone…" from `reconnecting` in
  `AppController.status_text`/`tooltip` (controller.py:196-220), `window._header_subtitle` (window.py:3699-3709) and
  `window._banner_specs` (window.py:4018-4034, keep `retry: True`). tray.py needs NO edit: `TrayIcon.refresh`
  (tray.py:110-120) already titles from `controller.tooltip`.
* REGRESSION: `test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels` in
  `tests/test_mic_auto_reconnect.py`; run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`.
  Build the controller through a `try/except TypeError` seam helper and assert `snapshot().get("reconnecting") is True`
  so the pre-fix mode is an ASSERTION (L18), never a TypeError/load error. Drive the error with a `Listener` subclass whose
  `_open_source` raises `sd.PortAudioError` (no real stream, conftest guard intact), fake `reinitialize_audio`/
  `list_input_devices` (barrier `threading.Event`s, listener-thread-alive check inside the fake), `close_controller()`
  teardown; cases (a)–(e) of the item with ONE module-scoped `StatusWindow` on `shared_root` for (e).
  Existing suites that must stay green: tests/test_listener.py, test_controller.py, test_activity.py, test_tray.py,
  test_mic_picker.py, test_pause_hotkey.py, test_pause_hotkey_cue.py, test_quit.py, test_app.py, test_window.py,
  test_silence_refire.py (cross-cutting: 5 modules touched → run these by name, not the full suite, RL8).

ALTERNATIVES CONSIDERED
* An always-on monitor thread that polls devices regardless of errors: rejected — it would need a permanent thread plus
  `Pa_Terminate/Pa_Initialize` polling (the reinit is 57-262 ms, controller.py:838) and could run while a stream is open;
  it also cannot distinguish a user Pause from a disconnect without the same cancel flag, so it buys nothing.
* Retrying inside `Listener.run()` (loop on error inside the listener): rejected — `listening` would stay True while the
  stream is dead (the UI would lie), the single-run invariant and settings ownership live in the controller, and the
  existing tests pin one `stopped` per run and no second listener.
* Detecting death only from `CallbackFlags`/status in the stream callback: rejected — device removal is exactly the case
  PortAudio reports via stream finish (sounddevice.py:1022-1035), not reliably as an input-status flag.

RISK / BLAST RADIUS
Every Listener failure now carries or omits `recoverable` — a consumer that pins exact error dicts would break
(tests/test_listener.py pins kinds, not dicts: measured OK). `snapshot()` gains a key (additive). `_note_end` /
`_handle` gain arming logic on a shared lock, and the three pause paths gain a join — the deadlock trap above, and
`stop_listener` staying within its 2 s budget. Must NOT change: the one-listener invariant (a second `vcv-listener` may
never appear), the "state stays error when a run is stopped after an error" pins (test_controller.py:229-262), the
`_IterableSource` event sequence/chunking/level meter/silence re-fire, and `exit()`'s thread budget. Unverifiable
without hardware: the real `finished_callback`/`active` behaviour of an unplugged MME stream — a real mic unplug is the
only true proof (cost: none, but it needs the user; the code path is still pinned by a fake stream object).

QUESTION FOR ARCHITECT
When the user pauses (or Try again replaces the poll) during a reconnect, should the state stay `STATE_ERROR` with the
original PortAudio message (my plan: `reconnecting` just goes False and the banner keeps its Try again), or should it
fall back to `STATE_PAUSED` / "listener ended"? The first keeps every existing error pin green but leaves a red tray
after a deliberate pause.

## LESSONS PROPOSED
- A `Listener.run()` error and the run's end are delivered on TWO threads (dispatcher vs the listener's `finally`), so a
  feature keyed on "which error ended the run" must be armed from both sites; measured notify orders differ
  (`.forge/items/...`: %TEMP%/vcv_repro_race.py shows `paused/ended` before `error` when dispatch lags 150 ms).
- Joining a reconnect/poll thread that itself calls `start_listener()` while holding `_toggle_lock` deadlocks: cancel
  under the lock, join only after releasing it (controller.py:378-400 lock shape).
```

## Gate 1 decision (Architect)

APPROVE — solid root-cause analysis and race reproduction; build with the concurrency and toggle notes below.

Notes for the builder:
1. **Pause during reconnect (answer to question)**: Keep `STATE_ERROR` with the original PortAudio `message` and clear `reconnecting = False` (preserves `controller.py:400` and `test_controller.py:229-255`, and keeps the error banner with "Try again"). Because `self._listener` is already `None` while reconnecting, `stop_listener()` must call `self._notify()` (outside locks) whenever it cancelled an active reconnect (`was_reconnecting=True`), so the banner, header subtitle, and tray tooltip leave `"Waiting for microphone\u2026"` immediately.
2. **`toggle()` while reconnecting**: Check `if listening or reconnecting:` under `_run_lock` in `toggle()` (`controller.py:419-427`) and route to `self.stop_listener()`. While reconnecting, `self.listening` is `False`; without this, the global pause hotkey or tray "Listening" click would call `start_listener()` instead of cancelling reconnect (AC 2 / AC 4c).
3. **Mutual exclusion with `reinitialize_audio()` & race-free cancellation**:
   - In `vcv-reconnect`: after `cancel.wait(reconnect_interval)` returns `False`, join the captured `prior_thread` outside all locks (and never call `reinitialize_audio()` if `prior_thread.is_alive()`). Then acquire `self._toggle_lock` around `reinitialize_audio()`, `list_input_devices()`, and `_start_locked()` (same pattern as `refresh_input_devices()`), re-checking `cancel.is_set() or self._closed` and confirming no listener is running/alive before `reinitialize_audio()` AND re-checking `cancel.is_set() or self._closed` again before `_start_locked()`. Release `_toggle_lock` before `_apply_hotkey()`. This prevents `reinitialize_audio()` from ever overlapping a stream opened by a concurrent `start_listener()` ("Try again") or `apply_settings()`.
   - Track `_allow_reconnect` under `_run_lock` (`True` on `_start_locked()`, `False` on `_stop_locked()` / cancel / disarm) and check `self._allow_reconnect and not self._closed` under `_run_lock` in both `_handle`'s `"error"` branch and `_note_end`, so a stale queued `recoverable: True` error arriving after `stop_listener()` or `exit()` can never arm a reconnect.
   - In `stop_listener`, `start_listener`, `apply_settings`, `refresh_input_devices`, and `exit`: set `cancel.set()`, `reconnecting = False`, `_allow_reconnect = False`, `_recoverable_error = False` and capture/clear `_reconnect_thread` under `_run_lock` first; perform the `_toggle_lock` work; join the captured `vcv-reconnect` thread only after releasing `_toggle_lock` (and never join self). In `exit()`, set `self._closed = True` under `_run_lock` before disarming so no new `vcv-reconnect` can spawn after disarm.
   - Inside `_start_locked()` (under `_run_lock`, before `thread.start()`), clear `_reconnect_thread = None`, `_reconnect_cancel = None`, `reconnecting = False`, `_recoverable_error = False`, and set `_allow_reconnect = True` so a newly started listener that immediately fails cannot collide with the unwinding `vcv-reconnect` handle.
4. **Seam resolution (L67)**: Store `self._reinitialize_audio = reinitialize_audio` and `self._list_input_devices = list_input_devices` without shadowing module globals inside `__init__`, resolving to the module globals at call time when `None` (and use the same helpers in `refresh_input_devices()`) so both injected seams and existing monkeypatches work.
5. **`listener.py` unexpected stream stop**: On `queue.Empty` ticks, check stream `finished` / `active is False` (using safe `getattr` checks so `_IterableSource` and test subclasses overriding `_open_source` are untouched) while `not self.stop_event.is_set()`, and raise `sd.PortAudioError("audio input stream stopped unexpectedly")` so `except sd.PortAudioError` emits at most ONE error event per run (even if `__exit__` raises on an unplugged mic), with `"recoverable": True` set only when `not self.stop_event.is_set()`.
6. **Tests**: Cover both `sd.PortAudioError` on open and unexpected stream stop (`finished_callback` / `active=False` via an allow-list fake `RawInputStream`, keeping `conftest.py`'s `no_real_io` clean), plus both `stop_listener()` and `toggle()` cancellation, using `threading.Event` barriers, `close_controller()`, and one module-scoped `StatusWindow` on `shared_root` (L68). Cite installed `sounddevice.py` paths/lines for `finished_callback` and `active`.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
**Auditor 10 (adversarial) — v3-23-mic-auto-reconnect, diff 5cfcaa4..b340a1 (+ base 83de5df for the full item change)**

## Q1 — Does it fix the item?

**Main paths: PASS.** Root cause verified at file:line, not from messages.
- `listener.py:373-381` — a real PortAudio stream that dies mid-run (`finished_callback` set at `listener.py:580-586`, or `RawInputStream.active is False`) raises `sd.PortAudioError` on the next `queue.Empty` tick while `stop_event` is clear; `except sd.PortAudioError` at `listener.py:428-438` emits exactly one `{"type":"error", ..., "recoverable": True}` (only when the user did not stop) and `finally` still emits `stopped`. Permanent errors stay on the plain `except Exception` path.
- `controller.py:1151-1159` + `controller.py:948-967` arm the single `vcv-reconnect` poll; `_reconnect_loop` (`controller.py:1021-1080`) joins `prior` before `_reinitialize_audio_seam()`, holds `_toggle_lock` for re-init/`_start_locked`, re-checks `cancel/closed` before starting, and swallows seam exceptions. `_start_locked` (`controller.py:395-403`) resets the handle/flags so a fresh failing run re-arms. `toggle()` (`controller.py:463-474`), `stop_listener()` (`controller.py:418-436`) and `exit()` (`controller.py:496-511`) cancel under `_run_lock` before taking `_toggle_lock` and join after release; `_closed` is set under the lock before disarm.
- UI: `window.py:3704-3706` (subtitle) and `window.py:4027-4032` (banner, `retry: True` kept); tray tooltip follows `controller.status_text` (`controller.py:224-226`, `tray.py:116,132`). "Try again" → `start_listener()` cancels the poll first (`controller.py:323-331`).

**But AC2 is only partially closed — FAIL on one path.** `apply_settings()` disarms reconnect at entry (`controller.py:819`), and its final re-arm only runs `if self.listening` (`controller.py:866-872`). If the listener ends *during* the apply (the whole `_toggle_lock` body, incl. `settings.save`), `_handle` sets `_recoverable_error=True` while `_allow_reconnect` is False and the state goes `error`; `_note_end` then sees `_allow_reconnect` False and arms nothing; the final block sees `listening is False` and does not re-arm. Result: `state=error`, `reconnecting=False`, `_allow_reconnect=False`, `_recoverable_error=True` — exactly the old symptom (manual "Try again" needed), after a successful `apply_settings` return.

I confirmed this deterministically in a throwaway `git archive HEAD` copy under `%TEMP%` (removed): patched `controller.settings.save` to kill the stream and wait for the listener thread to exit, then a UI-only apply. Output:
`apply -> (True, None)` / `state error listening False reconnecting False allow False recoverable True started 1`; the wait for `snapshot()["reconnecting"]` failed after 3 s. Same window exists for a restart-field apply: the run dies during `save`, so `listening` reads False and no restart/new run is armed.

## Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **1 passed** (fail-before evidence in `08-failbefore.result.md`: fails at the first `snapshot()["reconnecting"]` assertion on 83de5df, passes after — a real assertion, not a load error; no tautology, the seam is not the thing under test).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py tests/test_listener.py` → **34 passed**.
- `py -3 -m pytest -q tests/test_controller.py tests/test_tray.py tests/test_activity.py` → **47 passed**.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → **8 passed**.

## Test-quality note
Fakes model the measured contract: `FakeStream.active` mirrors `sounddevice.py:1022-1035`; `FinishedStream` drives the real `finished_callback`; `OpenFailListener` raises the real `sd.PortAudioError` through the real `run()` classifier. `MicSeams` records listener liveness at re-init and the tests assert `not any(...)`. Barriers are `threading.Event`, teardown is `close_controller()`, UI uses one module-scoped `StatusWindow`/tray on `shared_root`. `NEW-TESTS-CMD` covers both copied test files; each new test fails pre-fix for its own reason (open failure, missing callback kwargs, missing re-arm). No coverage gap found here — the gap is product code, not tests.

## Q2 findings
- **major** — `apply_settings` still loses auto-reconnect when the run ends during the apply (`controller.py:819` + `controller.py:866-872`; probes above). Fix: in the final `_run_lock` block, when `not self.listening and self._recoverable_error and not self._closed`, re-arm (`_allow_reconnect = True` then `_arm_reconnect_locked()`) instead of silently clearing; add a barrier test for the disconnect-during-apply case.
- **minor** — `requirements.txt` leaves `sounddevice` unpinned; `finished_callback` is a 0.5.x API (installed 0.5.6, cited at `listener.py:578`). An older dev install raises `TypeError`, not `PortAudioError`, i.e. a permanent error and no listening. The frozen build is fine.
- **minor** — `tests/test_smooth_meter.py` is edited although not in the item's SCOPE list; needed for the new kwarg allow-list, test-only, no behaviour change.
- No protection violations, no destructive/git ops, no new deps, no edits to `CLAUDE.md`/`.forge/**`, no real-stream or paid calls in tests.

## LESSONS PROPOSED
- A settings apply cancels the reconnect poll first; re-arm must run even when the run ended during the apply, not only `if self.listening` (`controller.py:866-872`, reproduced: `reconnecting=False, recoverable=True` after a True/None apply).
- `finished_callback` requires sounddevice ≥ 0.5.x; an unpinned `requirements.txt` turns an old install into a permanent `TypeError` instead of a recoverable mic error.

VERDICT: REJECT: major — a mic disconnect during a settings apply leaves `state=error`, `reconnecting=False` forever (AC2 violated; reproduced in a temp copy)

Reason: audit REJECT: major — a mic disconnect during a settings apply leaves `state=error`, `reconnecting=False` forever (AC2 violated; reproduced in a temp copy)