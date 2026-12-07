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

ITEM: v3-10 Per-command foreground app filter (core: Win32 foreground exe + settings + listener + controller)
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): per-command optional `apps` list of foreground executable names (e.g. `["Wow.exe"]`, empty = any app). When a phrase is recognised while the foreground window's exe is not in `command.apps` (case-insensitive), do not send the hotkey and do not consume cooldown; stay silent in Activity Recent. Recognition grammar, confidence cutoff, and cooldown logic are unchanged.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Every voice command currently fires regardless of which Windows application is in the foreground. Users who only want a clip hotkey (e.g. "discord clip that" → Alt+C) to fire while gaming (e.g. `Wow.exe`) get accidental triggers when browsing or chatting outside the game.

WANTED:
1. New stdlib-only module `foreground_app.py`:
   - `foreground_exe() -> str | None`: uses `ctypes.windll.user32.GetForegroundWindow`, `GetWindowThreadProcessId`, `ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)`, `QueryFullProcessImageNameW`, and `CloseHandle` (always closed in `finally`) to return the foreground window's executable basename (e.g. `"Wow.exe"`), or `None` when there is no foreground window, PID is 0, or access fails (never raises). Cite MSDN URLs for every new Win32 API call.
   - `running_app_names() -> list[str]`: enumerates visible top-level windows via `EnumWindows` + `IsWindowVisible` (skipping zero-title windows and this process's own PID) and returns a sorted, case-insensitively deduplicated list of executable basenames (for `v3-11-app-filter-ui` to reuse). Never raises.
2. `listener.py`:
   - Add `apps: tuple[str, ...] = ()` to `Command` (default empty tuple so existing callers and tests stay unchanged and `Command` stays frozen/hashable).
   - Add injectable `foreground_app=None` parameter to `Listener.__init__` (defaults to `foreground_app.foreground_exe`).
   - In `Listener._accept`, AFTER exact phrase match and `conf < command.min_confidence`, and BEFORE the cooldown check and `send_key`: if `command.apps` is non-empty, call `self._foreground_app()`. If the returned name is `None` or its `.lower()` is not in `{a.lower() for a in command.apps}`, emit `{"type": "ignored", "phrase": command.phrase, "hotkey": command.hotkey, "confidence": conf, "reason": "wrong-app"}` and return WITHOUT calling `send_key` and WITHOUT updating `last_fire[command.phrase]`.
   - When `command.apps` is empty, do NOT call `self._foreground_app()` and preserve today's exact behaviour.
3. `settings.py`:
   - Support optional `"apps"` per command in `settings.json`: absent or `[]` loads as `()`.
   - Validation: `"apps"` must be a JSON list of non-empty strings; each entry must be a plain executable basename (stripped, no leading/trailing whitespace, no `/` or `\` or `:`, no empty/whitespace-only string, max 128 chars). Reject duplicates (case-insensitive) or invalid entries cleanly with clear error messages (same style as `_phrase_problem` / `_hotkey_problem`), and provide a reusable `validate_apps(apps)` helper for `v3-11-app-filter-ui`.
   - Backward compatibility: existing `settings.json` files without `"apps"` load with zero errors and `apps=()`. Saving writes `"apps": [...]` via `dataclasses.asdict` and round-trips cleanly.
4. `controller.py`:
   - Include `"apps": command.apps` in `_command_rows(commands)` so `snapshot()["commands"]` exposes it for the UI.
   - Ensure changing a command's `apps` triggers a listener restart on Save (verify existing `config.commands != running_config.commands` comparison already covers `Command.apps` since it is a dataclass field; pin it with a test).
   - Confirm `ignored` events (`reason == "wrong-app"`) do NOT appear in `snapshot()["history"]` (stay silent in Activity Recent) and do NOT fire sound-on-trigger.

SCOPE: `foreground_app.py`, `listener.py`, `settings.py`, `controller.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `ctypes` Win32 calls; no fake catch-alls; no mic, no real keys, no visible window):
- `foreground_app.foreground_exe()` on live Windows returns `str | None` without raising; unit tests with injectable/mocked Win32 handle failure (`hwnd=0`, `OpenProcess` returning 0 / access denied, `CloseHandle` always called).
- `settings.py`: old `settings.json` without `apps` loads cleanly (`apps=()`), round-trip save/load with `apps=("Wow.exe", "Discord.exe")`, rejects non-list, non-string entry, path separator (`C:\Wow.exe`, `a/b.exe`), empty/whitespace entry, and case-insensitive duplicates.
- `listener.py` (real Vosk WAV fixture + injectable `foreground_app` + injectable `send_key`):
  - **REGRESSION**: command with `apps=("Wow.exe",)` spoken while `foreground_app` returns `"chrome.exe"` does NOT send hotkey, emits `ignored` with `reason="wrong-app"`, does NOT consume cooldown (speaking again immediately when `foreground_app` returns `"wow.exe"` — case-insensitive — fires the hotkey).
  - `foreground_app` returning `None` blocks a filtered command and does not consume cooldown.
  - Command with `apps=()` fires regardless of foreground app and does not call `foreground_app`.
- `controller.py`: `snapshot()["commands"][0]["apps"]` carries `apps`; `wrong-app` ignored event leaves `history` empty and plays no sound; changing only `apps` on save restarts the listener.

OUT OF SCOPE: UI (`window.py`, `tray.py`), pause hotkey (`v3-12`), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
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

ITEM / TIER
v3-10 Per-command foreground app filter (core) · TIER 1 · KIND code · NEW-CODE

SYMPTOM
`py -3 -m pytest tests/test_listener.py -q -rf` → `6 passed` (incl. `test_ITEM01_REG_trigger_on_tts_phrase`: phrase.wav → `sender.calls == ["alt+c"]`), while `grep -rn "foreground\|GetForegroundWindow" *.py tests/*.py` → no matches. MEASURED: no code path anywhere consults the foreground app; the fire path is unconditional. Not reproduced as a failure — the symptom is the absent gate itself.

ROOT CAUSE
New-code item; the gap is at exact sites (all MEASURED by reading + running):
1. `listener.py:324-346` `_accept`: confidence check `:336`, cooldown `:340`, then `self._send_key(command.hotkey)` `:343` — no app gate between them; `Command` (`listener.py:134-141`) has only 4 fields, no `apps`.
2. `settings.py:151-157` `_parse_command` checks only phrase/hotkey/confidence/cooldown. MEASURED script: a command entry carrying `"apps": ["Wow.exe"]` loads with `errors: []` and the key silently dropped (`asdict` keys = 4) → a hand-set filter is ignored today.
3. `controller.py:62-67` `_command_rows` omits `apps`. `controller.py:723-728` records **every** `ignored` event in history — MEASURED: calling `_handle({"type":"ignored",...,"reason":"wrong-app"})` on a bare controller yields `['ignored: wrong-app']`, so the item's "wrong-app stays silent in Activity Recent" requires a real `_handle` change, not just a confirming test.
4. Restart coverage: `controller.py:563` `_restart_fields` returns `tuple(config.commands)`; `Command` is a frozen dataclass → MEASURED `C("x") == C("x", ("Wow.exe",))` is `False`, tuple diff `True` → a new `apps` field is auto-covered; only a pin is missing (no existing test pins command-change restart; only theme-no-restart at `tests/test_window_responsiveness.py:825`).
5. ctypes trap for the new module: MEASURED `GetForegroundWindow.restype == c_long`, `OpenProcess.restype == c_long`, `argtypes is None` → 64-bit handle truncation unless restypes/argtypes are set explicitly.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `foreground_app.py` (new): `foreground_exe()` + `running_app_names()`; set restype/argtypes (item 5 above), `CloseHandle` in `finally`, never raise. MSDN (learn.microsoft.com/en-us/windows/win32/api/): `winuser/nf-winuser-getforegroundwindow`, `winuser/nf-winuser-getwindowthreadprocessid`, `processthreadsapi/nf-processthreadsapi-openprocess`, `psapi/nf-psapi-queryfullprocessimagenamew`, `handleapi/nf-handleapi-closehandle`, `winuser/nf-winuser-enumwindows`, `winuser/nf-winuser-iswindowvisible`.
- `listener.py`: `Command.apps: tuple[str, ...] = ()` (`:134-141`); `Listener.__init__` gains `foreground_app=None` — **the param name shadows the module of the same name inside `__init__`**: import it under an alias (e.g. `import foreground_app as foreground_app_module`); `_accept` gate after `:338`, before `:340`: only when `command.apps` non-empty, `None`/`.lower()` miss → `_ignore(command, conf, "wrong-app")`, return (no `send_key`, no `last_fire` write); `apps == ()` → never call the probe.
- `settings.py`: `_apps_problem` + reusable `validate_apps(apps)` (non-list, non-string, stripped, no `/ \ :`, non-empty, ≤128, case-insensitive dupes), wired into `_parse_command` (`absent`/`[]` → `()`); `_as_dict` unchanged (`asdict` includes the field automatically — MEASURED).
- `controller.py`: `_command_rows` adds `"apps": tuple(command.apps)`; `_handle:723` skips `_remember` only for `reason == "wrong-app"` (cooldown/low-confidence rows stay — pinned by `tests/test_window.py:226-227`, `tests/test_sound.py:136-158`); sound untouched (`:711` plays only on `triggered`); pin apps-only restart via factory-count.
- Tests: REGRESSION `test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown` in **`tests/test_listener.py`** (has `run_listener`/`wav_chunks`), plus `tests/test_app_filter.py` (foreground unit, settings, controller). Fail-before trick (measured): build commands via `settings.load` from JSON with `apps`, and put `assert dataclasses.asdict(cmd).get("apps") == ("Wow.exe",)` **before** the `foreground_app=` kwarg line — pre-fix that assert fails (asdict has no `apps` → `None`) so no TypeError/load error is ever reached; post-fix the whole behavioral test runs (deterministic fake: `"chrome.exe"` then `"wow.exe"` over `phrase_twice.wav` → 1 wrong-app ignored, 1 fired). New-module tests import `foreground_app` through a `tray_module`-style guard (`tests/app_helpers.py:26-36`) so a pre-fix run reads as an assertion. REG run command: `py -3 -m pytest tests/test_listener.py -q -rf` (item TEST-CMD: `py -3 -m pytest -q -rf`). Suites that must stay green: `test_listener`, `test_settings`, `test_controller`, `test_multi_command`, `test_activity`, `test_sound`, `test_window`, `test_commands_editor`, `test_commands_cards`, `test_mic_picker` — and the full suite once (cross-cutting: core dataclass + save format).

ALTERNATIVES CONSIDERED
1. Gate at the controller/send side (drop `triggered` events carrying a wrong app) — rejected: cooldown is already consumed in `Listener._accept` (`last_fire` write `:344`) and a `triggered` event would still exist; spec requires the gate before cooldown with no hotkey.
2. A cached/polling foreground watcher thread (one Win32 call per recognition is ~2/s) — rejected: adds staleness (an alt-tab between poll and fire sends the hotkey to the wrong app), a thread lifecycle to stop, and contradicts the item's "call `self._foreground_app()` in `_accept`".

RISK / BLAST RADIUS
- `save()` will start writing `"apps": []` → breaks 4 exact-equality pins: `tests/test_commands_cards.py:147`, `tests/test_commands_editor.py:318` & `:460`, `tests/test_mic_picker.py:754` — `ONE_COMMAND` fixtures must gain `"apps": []`. Must NOT change: `tests/test_window.py:226` (`["fired", "ignored: cooldown"]`).
- `window.py:1955` `_form_command` rebuilds a `Command` from form vars → an editor save drops an existing command's `apps` until v3-11 (window.py out of scope here; flag for v3-11).
- `window.py:1753/1958` call `settings.validate_command`, which (as specified now) won't check `apps`.
- Must NOT change: grammar/`listening` event, confidence-then-cooldown order, cooldown/low-confidence history rows, sound only on `triggered`, `Command` frozen/hashable (4-positional-arg constructions in `tests/test_listener.py:110`, `test_multi_command.py:66-67` keep working via the default).
- Positional-`Command` and `editor_state()` (`controller.py:486`, returns `Command` objects) need no change.

QUESTION FOR ARCHITECT
Should v3-10 also add the `apps` check to `settings.validate_command` (the editor save path, `window.py:1753/1958`) — harmless today since `_form_command` always sends `apps=()` — or leave that to v3-11?

## LESSONS PROPOSED
- [project] Any new key in a `Command` field breaks the 4 exact-equality saved-JSON pins (`written(path)["commands"] == ONE_COMMAND`) — `dataclasses.asdict` emits it automatically; update `ONE_COMMAND` in test_commands_cards/editor/mic_picker in the same change.
- [project] Fail-before-safe REG pattern for a new field: drive it through `settings.load` (unknown keys are silently ignored pre-fix, measured) and assert `.get("<newkey>")` **before** any line using the new API, so the pre-fix failure is an AssertionError, never a TypeError/ModuleNotFoundError.
- [runner] NEW-CODE waives a load-error before-run (`failbefore.ts` R16 → `fail-before ok (NEW-CODE: before did not build …)`) but an assertion fail before is still the stronger, preferred proof.

## Gate 1 decision (Architect)

APPROVE — solid, measured plan covering all four modules, 64-bit ctypes handle safety, and fail-before-safe tests.

Notes for the builder:
- **Architect answer (`validate_command`)**: Yes, wire `apps` into `settings.validate_command` in v3-10 so `validate_command` and `load()` stay consistent. Keep JSON `"apps"` strictly requiring a `list` in `_parse_command` (rejecting strings/dicts/ints/bools), while allowing `list | tuple` in `validate_apps` / `validate_command` since `Command.apps` is a `tuple[str, ...]`.
- **Win32 API citations & `running_app_names()`**: Cite MSDN URLs for every Win32 API used, including `GetWindowTextLengthW` (or `GetWindowTextW`) used to skip zero-title windows in `running_app_names()`, and set explicit `argtypes`/`restype` on every Win32 function called. Add unit tests for `running_app_names()` (skip invisible, zero-title, and own-PID windows; case-insensitive dedup + sort; never raises on live Windows).
- **Saved-JSON pins**: Update `ONE_COMMAND` in `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, and `tests/test_mic_picker.py` to include `"apps": []`; do not alter `tests/test_window.py` (`["fired", "ignored: cooldown"]`).
- **Reminder**: Do not edit `CLAUDE.md` or anything under `.forge/`; include any doc updates under `DOCS FOR ARCHITECT` in your result. Flag the `window.py` `_form_command` `apps`-preservation note for `v3-11-app-filter-ui` there as well.

## Continue

A previous builder attempt timed out or stalled. Its commits are already on the branch — read them, verify they work, and continue from there; do not redo them:

(no commits yet)

Its uncommitted leftovers were set aside by the runner; do not look for or use any git stash.