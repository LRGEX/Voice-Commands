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

ITEM: v3-20 Per-command "Fire again after silence" core (frame-counted silence refire on 0.1 s RMS stream)
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked): per-command optional `refire_on_silence: bool = False` and `silence_delay_sec: float = 2.0` (0.5–10.0 s). When enabled on a command, after the command fires by voice, once the microphone RMS stays below a quiet threshold for `silence_delay_sec`, Voice Commands automatically fires that command's action ONE more time (e.g. stopping dictation without repeating the trigger phrase) and disarms. Cancelled if the user speaks the phrase/alias again manually before the timer expires, or if the listener stops/pauses.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
For toggle workflows like dictation ("listen now"), the user must say the trigger phrase both at the start AND at the end (which leaks the trigger phrase into the dictated text). There is no per-command automatic re-fire after a period of silence.

WANTED:
1. `listener.py`:
   - Constants: `DEFAULT_SILENCE_DELAY_SEC = 2.0`, `MIN_SILENCE_DELAY_SEC = 0.5`, `MAX_SILENCE_DELAY_SEC = 10.0`, `SILENCE_RMS_THRESHOLD = 0.02` (tunable via optional `silence_threshold=SILENCE_RMS_THRESHOLD` on `Listener.__init__` so tests stay deterministic).
   - Extend `Command` with `refire_on_silence: bool = False` and `silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC` (defaults preserve all existing callers).
   - **Frame-counted silence state machine inside `Listener.run()`** (count `0.1 s` `LEVEL_BYTES` blocks — NEVER wall-clock `time.time()` — so WAV fixtures running 46× faster than real time are 100% deterministic, L49!):
     - When a command with `command.refire_on_silence is True` fires normally in `_accept(...)`:
       - If the SAME command ALREADY had a pending silence re-fire armed (user manually spoke the phrase/alias again before the silence timer expired): **cancel** the pending silence re-fire (do NOT re-arm it, so manual toggle-off never double-toggles back ON!).
       - Otherwise: arm a single-shot pending silence re-fire for `command`, recording `quiet_blocks = 0` and `target_blocks = max(1, round(command.silence_delay_sec / 0.1))`.
     - On each `0.1 s` `LEVEL_BYTES` block in `Listener.run()` (right after `rms = input_level(block)`):
       - If a silence re-fire is armed:
         - If `rms < self._silence_threshold`: increment `quiet_blocks += 1`.
         - Else (speech/audio above threshold): reset `quiet_blocks = 0`.
         - Once `quiet_blocks >= target_blocks`: disarm FIRST (single-shot — never loops!), run `self._run_action(armed_cmd)` (with the same try/except warning handling as `_accept`, and checking `armed_cmd.apps` if needed — wait: for stopping dictation/toggles, fire the action even if user clicked another window? Actually check: firing the action unconditionally once armed ensures dictation always stops cleanly even if you switched windows; note that clearly in code/docstring!), update `last_fire[armed_cmd.phrase] = time.time()`, and emit `{"type": "triggered", "phrase": armed_cmd.phrase, "hotkey": armed_cmd.hotkey, "action_type": armed_cmd.action_type, "action_label": actions.action_summary(armed_cmd), "confidence": 1.0, "auto_refire": True}`.
     - On `stop_event` or `END_OF_AUDIO` (run ends / user pauses / exits): clear/discard any pending silence re-fire without firing!
2. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"refire_on_silence"` / `"silence_delay_sec"` load cleanly as `False` / `2.0` (update the 3 `ONE_COMMAND` exact-JSON pins per L63!).
   - Validation in `_parse_command`, `validate_command`, and reusable `validate_silence_refire(refire_on_silence, silence_delay_sec)`:
     - `refire_on_silence` must be a `bool` (reject ints/strings).
     - `silence_delay_sec` must be a finite number (`int | float`, not `bool`) in `[0.5, 10.0]`.
3. `controller.py`:
   - Include `"refire_on_silence": command.refire_on_silence` and `"silence_delay_sec": command.silence_delay_sec` in `_command_rows(commands)`.
   - In `_remember` / history for `"triggered"` events: carry `"auto_refire": bool(event.get("auto_refire", False))` (so `v3-21` or Activity can distinguish it if needed, while existing history tests stay green).
   - Note for `v3-21-commands-v33-ui` in `DOCS FOR ARCHITECT`: `window.py` `_form_command` and `_update_form` `by_field` will wire `refire_on_silence`/`silence_delay_sec` in `v3-21` (L67).

SCOPE: `listener.py`, `settings.py`, `controller.py`, tests (incl. `ONE_COMMAND` JSON pins). No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + synthetic PCM audio blocks: phrase WAV + loud sine blocks + silent zero blocks; no mic, no real keys, no visible window; use `close_controller` per L68):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with `refire_on_silence=True, silence_delay_sec=1.0` fed `[phrase WAV] + [0.5 s loud speech] + [1.2 s silence] + [1.0 s more silence]` fires the action TWICE (once on phrase, once after 1.0 s of silence with `auto_refire=True`), and does NOT fire a third time (single-shot) (fails pre-fix: `settings.load` drops `refire_on_silence`/`silence_delay_sec`).
- Speech resets the quiet counter: `[phrase WAV] + [0.6 s silence] + [0.3 s loud speech] + [0.6 s silence]` with `silence_delay_sec=1.0` fires ONLY ONCE (never reaches 1.0 s consecutive silence).
- Manual repeat cancels pending re-fire: `[phrase WAV] + [0.3 s silence] + [phrase WAV (cooldown=0)] + [2.0 s silence]` fires TWICE (the two manual utterances) and does NOT fire a 3rd time on silence.
- Stop/pause before delay expires cancels pending re-fire without firing a second time.
- `refire_on_silence=False` (default) fires only once even with 3 s of trailing silence.
- `settings.py` validation: rejects non-bool `refire_on_silence`, rejects `silence_delay_sec` `< 0.5`, `> 10.0`, `NaN`/`inf`, bool, or string; legacy JSON loads as `False` / `2.0`.
- `controller.py`: `_command_rows` carries `refire_on_silence` and `silence_delay_sec`.

OUT OF SCOPE: `v3-21` Commands UI (`window.py`), `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; use `close_controller` for teardown (L68); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
v3-20 silence-refire-core · TIER 1 (code, risk high)

SYMPTOM
not-reproducible-as-a-bug — it is a missing feature. Pre-fix proof (scratch script in OS temp, real Vosk model, injected audio/sender, repo untouched):
  loaded: refire_on_silence='<absent>' errors=[]      <- settings.load silently drops both new keys
  fires=1 triggered=[('discord clip that', None)]     <- 2.2 s of silence after the phrase adds nothing
Same feed on a temp copy with the planned fix: fires=2, flags=[None, True]. No arm/count code exists anywhere (grep refire|silence in listener.py/settings.py/controller.py: no hits).

ROOT CAUSE
MEASURED (listener.py:301-372): the run loop already produces the exact 0.1 s RMS stream the feature needs — `level_tail`/`LEVEL_BYTES` (3200 B) at :356-361, `input_level(block)` at :360 — but it is used ONLY to emit the meter event; no state consumes it. `_accept` (:375) has one exit path that fires :405-421 and no notion of "again".
MEASURED: the fire decision is per 0.5 s recognizer chunk (:363-369) and the level blocks of a chunk are processed BEFORE that chunk's `_accept`, so a fire armed inside `_accept` starts counting from the next block group (up to 5 quiet blocks of its own chunk are already spent) → effective delay = silence_delay + 0..0.5 s, never a loss.
MEASURED (fixture profile, input_level per 0.1 s block of tests/fixtures/phrase.wav): speech blocks 1-12, silence 13-27; the trigger arrives at block 25 → Vosk finalizes ~1.3 s after speech ends. Consequence: at `silence_delay_sec=1.0` a manual repeat can never cancel in time (below).
MEASURED (temp copy with the planned fix, real model): phrase + 0.3 s + phrase + 2.0 s silence @ delay 1.0 → fires=4 [manual, auto, manual, auto] — the pending re-fire reaches 10 quiet blocks (block 52) BEFORE the second utterance's own result (block 55). @ delay 2.0 (and 1.5) → fires=2, no auto. So the item's manual-cancel scenario is only feasible above the ~1.3-1.5 s endpoint lag.
MEASURED with the fix, all other item scenarios behave: REG [phrase+0.5 s loud+2.2 s silence, delay 1.0] = 2 fires [None, True]; speech-resets = 1; END_OF_AUDIO before the delay = 1; default False + 3 s silence = 1; 5 s silence = 2 (single-shot, no loop); stop_event set by the injected action = 1.
Validation seam (settings.py:295 `_parse_command`, :350 `validate_command`, `_as_dict`→`asdict`) and rows (:controller.py:68 `_command_rows`) have no `refire_*` handling; `settings.load` ignores unknown keys, so today's JSON keys are silently discarded.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- listener.py: add `DEFAULT/MIN/MAX_SILENCE_DELAY_SEC` + `SILENCE_RMS_THRESHOLD=0.02` + `LEVEL_SEC=0.1` beside :78; append `refire_on_silence: bool = False`, `silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC` to `Command` (:159); `Listener.__init__(..., silence_threshold=SILENCE_RMS_THRESHOLD)` (:281).
- listener.py: one local `refire = {"command": None, "quiet_blocks": 0, "target_blocks": 0}` in `run()` (:329), passed to `_accept` at :351/:369 and mutated at :360 (`rms = input_level(block)` must become a variable); disarm-before-fire, `target_blocks = max(1, int(round(delay / LEVEL_SEC)))`, `_refire()` mirrors the :405-421 try/except-warning + `last_fire[...] = time.time()` + `{"type":"triggered", ..., "confidence":1.0, "auto_refire": True}`; arm/cancel in `_accept` after a normal fire (`refire["command"] is command` → cancel, else arm); state is run-local so stop/END_OF_AUDIO discards it for free. Docstring: the re-fire deliberately ignores `apps` and the cooldown (a toggle must stop after a window switch).
- settings.py: `validate_silence_refire(refire_on_silence, silence_delay_sec) -> [str]` (bool-only; finite int/float, not bool, 0.5-10.0) used by `_parse_command` (:295, `commands[i]: <field> <reason>`) and appended to `validate_command` (:350); absent keys → `False` / `2.0`; `save` writes both via `asdict`.
- controller.py: `_command_rows` (:68) adds `"refire_on_silence"`, `"silence_delay_sec"`; `_handle` "triggered" (:884) passes `auto_refire=bool(event.get("auto_refire", False))` into `_remember` (:1006) as one extra history key (no existing history test pins the whole dict).
- REGRESSION: `tests/test_silence_refire.py` — REG via `settings.load` + real `Listener` (phrase.wav + 0.5 s of other.wav + 2.2 s zeros, delay 1.0) asserts 2 triggers with `auto_refire` on the second and exactly 2 total; plus speech-reset, manual-cancel at `silence_delay_sec=2.0`, end-of-audio/stop_event discard, default-off, settings validation matrix and legacy JSON, `_command_rows` keys. Fail-before mode = assertion (`fires == 1`), module imports pre-existing names only.
  Run: `py -3 -m pytest -q tests/test_silence_refire.py -rf`; TEST-CMD `py -3 -m pytest -q`.
- Must stay green: tests/test_listener.py, test_settings.py, test_multi_command.py, test_command_aliases.py, test_smooth_meter.py, test_activity.py, test_controller.py, and the 3 exact-JSON pins that MUST gain `"refire_on_silence": false, "silence_delay_sec": 2.0` — tests/test_commands_cards.py:21, tests/test_commands_editor.py:28 (4 asserts: :321, :463), tests/test_mic_picker.py:44 (:756) — plus test_commands_editor.py/test_commands_cards.py/test_mic_picker.py/test_actions_ui.py/test_app_filter*.py in general (L63).

ALTERNATIVES CONSIDERED
- `threading.Timer`/wall-clock deadline armed in `_accept`: rejected — a WAV fixture runs 46x real time, a real timer either fires during the run or never, and the stop_event race is untestable (L49 was written for exactly this).
- Counting quiet frames per 0.5 s recognizer chunk: rejected — quantises the delay to 0.5 s (the 0.5 s minimum would become one whole chunk) and discards the 0.1 s RMS stream that already exists; the meter blocks are free.

RISK / BLAST RADIUS
Existing runs are untouched (both fields default to off/2.0; `_accept` keeps its fire path). Changes: every saved command gains 2 JSON keys (the 3 pins above) and `settings.load` can now return 2 new errors (`commands[i]: silence_delay_sec …`). One pending arm only: a second refire command firing replaces (and a same-command manual repeat cancels) it — single-shot per the spec. The re-fire bypasses the cooldown and the `apps` gate by design, and it is NOT a "wrong-app" ignore row. Must NOT change: recognition bytes/boundaries, the level event rate, the manual fire path's cooldown/apps/confidence rules, history rows' existing keys.
Separate measured gap (v3-21 scope, must not get worse): `window.py:2113 _form_command()` builds a Command without `enabled`/`aliases`, and `form_save_clicked` (:2529) replaces the row with it — editing any command today already drops v3-19 fields; v3-21 must carry enabled, aliases AND refire_on_silence/silence_delay_sec through `_form_command` + `_update_form` `by_field` (L67).

QUESTION FOR ARCHITECT
The item's manual-cancel scenario cannot pass as written: at `silence_delay_sec=1.0` the pending re-fire fires ~0.3 s before Vosk reports the repeated phrase (MEASURED 4 fires; Vosk endpoint lag ≈1.3-1.5 s + 0.5 s chunk quantisation). Accept the test at `silence_delay_sec=2.0` (the default; MEASURED 2 fires, no third) with a docstring note that cancellation needs a delay above the recogniser lag?

## LESSONS PROPOSED
- MEASURED: phrase.wav is speech for blocks 1-12 and silence 13-27, yet Vosk triggers at block 25 — a Vosk fire lands ~1.3-1.5 s AFTER the speech ends. Any "N seconds of silence after the fire" test must budget that lag, and any "manual repeat cancels a timer" test needs a delay > ~1.5 s.
- MEASURED: in `Listener.run()` the 0.1 s level blocks of a chunk are processed BEFORE that chunk's `_accept`, so a state machine armed inside `_accept` starts counting from the next block group (effective delay = setting + 0..0.5 s, never short).
- MEASURED: `window.py:2113 _form_command()` rebuilds a Command without `enabled`/`aliases`, and `form_save_clicked` (:2529) swaps the row for it — editing any command since v3-19 silently re-enables it. v3-21 must thread all per-command extras through `_form_command`/`_update_form` (L67).
```

## Gate 1 decision (Architect)

APPROVE — solid plan and strong real-model measurement; manual-cancel at `silence_delay_sec=2.0` accepted.

Notes for the builder:
1. **Manual-cancel test delay (`silence_delay_sec=2.0`)**: Approved. Use `silence_delay_sec=2.0` (the default) with a docstring noting Vosk's ~1.3–1.5 s endpointing lag requires a delay above that lag for manual repeat cancellation. Use at least `2.5 s` (e.g. `3.0 s`) of trailing silence after the second `phrase.wav` so that even with up to `0.5 s` chunk quantisation, a bug that re-armed on the second utterance would reliably trigger a 3rd fire.
2. **Guard arm/cancel in `_accept`**: Wrap the arm/cancel step in `if command.refire_on_silence:` so a normal command with `refire_on_silence=False` never arms re-fire and never clears another command's armed state (its speech already resets `quiet_blocks = 0`).
3. **`stop_event` check before `_refire()`**: Inside the `while len(level_tail) >= LEVEL_BYTES:` loop, check `if self.stop_event.is_set(): break` before invoking `_refire()` so a stop arriving mid-chunk (or set by an action) can never fire a pending re-fire.
4. **`validate_silence_refire` shape**: Follow `validate_action`'s field-prefixed list shape (`"refire_on_silence: ..."`, `"silence_delay_sec: ..."`) and validate `silence_delay_sec` unconditionally (even when `refire_on_silence` is `False`, using `math.isfinite` and rejecting `bool`), so `_parse_command`, `validate_command`, and future `v3-21` `by_field` stay consistent.
5. **Pre-fix import hygiene**: Keep `tests/test_silence_refire.py` top-level imports to pre-existing names only (access new symbols like `settings.validate_silence_refire` via module attributes inside test functions) so fail-before runs cleanly as an assertion failure.
6. **DOCS FOR ARCHITECT**: Include the `window.py` `_form_command` / `_update_form` `by_field` handoff note for `v3-21` (do not edit `window.py`, `CLAUDE.md`, or `.forge/`).