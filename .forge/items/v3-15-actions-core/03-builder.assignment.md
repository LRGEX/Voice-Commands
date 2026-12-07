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

ITEM: v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command)
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I51 (locked): support 5 action types per command — `hotkey` (default, backward compatible), `media` (6 Win32 media VKs), `type` (Win32 Unicode `SendInput`), `launch` (executable path + optional args via `subprocess.Popen(..., shell=False)`, path-exists check on save), and `url` (`http://`/`https://` opened in default browser) — plus `controller.test_command(command)` so v3-16 can wire a "Test" button on each command card.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Every command currently executes only `keyboard.press_and_release(command.hotkey)` (`listener.py:367`). Users cannot trigger media controls, type text, launch applications, or open URLs by voice, and there is no controller entry point to test-fire a command's action on demand.

WANTED:
1. New stdlib-only (+ existing `keyboard` for `hotkey`) module `actions.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - Action type constants: `ACTION_HOTKEY = "hotkey"`, `ACTION_MEDIA = "media"`, `ACTION_TYPE = "type"`, `ACTION_LAUNCH = "launch"`, `ACTION_URL = "url"`, `ACTION_TYPES = (ACTION_HOTKEY, ACTION_MEDIA, ACTION_TYPE, ACTION_LAUNCH, ACTION_URL)`.
   - `MEDIA_KEYS` mapping the 6 supported media actions to Win32 virtual-key codes (MSDN URL cited):
     - `"play_pause"` (`VK_MEDIA_PLAY_PAUSE = 0xB3`)
     - `"next_track"` (`VK_MEDIA_NEXT_TRACK = 0xB0`)
     - `"prev_track"` (`VK_MEDIA_PREV_TRACK = 0xB1`)
     - `"mute"` (`VK_VOLUME_MUTE = 0xAD`)
     - `"volume_up"` (`VK_VOLUME_UP = 0xAF`)
     - `"volume_down"` (`VK_VOLUME_DOWN = 0xAE`)
   - `execute(command, *, send_key=None, send_media=None, send_text=None, launch_proc=None, open_url=None)`:
     - `hotkey`: calls `send_key(command.hotkey)` (default `keyboard.press_and_release`).
     - `media`: calls `send_media(vk)` — default uses Win32 `user32.SendInput` with `INPUT_KEYBOARD` keydown + `KEYEVENTF_KEYUP` (explicit `ctypes` structs + `argtypes`/`restype`, MSDN URLs cited).
     - `type`: calls `send_text(command.action_value)` — default uses Win32 `user32.SendInput` with `KEYEVENTF_UNICODE` (`0x0004`) keydown + keyup per UTF-16 code unit (layout-independent, no keyboard hook).
     - `launch`: parses `command.action_value` (executable path + optional args via `shlex.split(..., posix=False)` or explicit `action_value` + `action_args` — keep ONE simple clean schema: e.g. `action_value` = executable path and optional `action_args: str = ""` or `shlex` split; pick the cleanest unambiguous representation and validate that the executable path exists and is a file!) and calls `launch_proc(argv)` — default `subprocess.Popen(argv, shell=False)` (NEVER `shell=True`, non-blocking).
     - `url`: validates `http://` or `https://` scheme with non-empty netloc (`urllib.parse.urlparse`), calls `open_url(url)` — default `webbrowser.open(url)` (non-blocking).
   - `action_summary(command) -> str`: short human-readable label for Activity/cards (e.g. `hotkey` → `command.hotkey`, `media` → `"Play / Pause"`, `type` → `'Type "…"'`, `launch` → `"Launch <basename>"`, `url` → `"Open <host>"`).
   - Safety guard: add an `autouse` guard in `tests/conftest.py` (like `no_real_hotkey`, F117/L42) so tests NEVER call real Win32 `SendInput`, real `subprocess.Popen` for launch actions, or real `webbrowser.open`!
2. `listener.py`:
   - Extend `Command` with `action_type: str = "hotkey"` and `action_value: str = ""` (plus `action_args: str = ""` if launch args are a separate field — keeping defaults so ALL existing `Command(phrase, hotkey, min_confidence, cooldown_sec, apps=...)` callers stay 100% backward compatible!).
   - For `action_type == "hotkey"`, `command.hotkey` continues to hold the hotkey string (and `action_value` stays `""`, or mirrors it cleanly); for non-hotkey actions, `command.hotkey` may be `""` while `command.action_value` holds the media key / text / exe path / URL.
   - Add injectable `run_action=None` seam on `Listener.__init__` (defaults to `lambda cmd: actions.execute(cmd, send_key=self._send_key)` so every existing test injecting `send_key` continues working untouched!).
   - In `Listener._accept`, call `self._run_action(command)` instead of `self._send_key(command.hotkey)`, and include `"action_type": command.action_type` and `"action_label": actions.action_summary(command)` in the `"triggered"` event (keeping `"hotkey": command.hotkey` intact for backward compatibility).
   - If `self._run_action(command)` raises (e.g. a deleted exe at runtime), emit `{"type": "warning", "phrase": command.phrase, "message": ...}` instead of killing the listener loop!
3. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"action_type"` / `"action_value"` load cleanly as `action_type="hotkey"`, `action_value=""` (update `ONE_COMMAND` exact-JSON test pins per L63!).
   - Validate per `action_type` in both `_parse_command` and `validate_command` (and expose reusable `validate_action(action_type, hotkey, action_value, ...)` for `v3-16-actions-ui`):
     - `hotkey`: existing `_hotkey_problem(hotkey)`.
     - `media`: `action_value` must be one of `MEDIA_KEYS`.
     - `type`: `action_value` must be a non-empty string (`<= 500` chars, no NUL `\x00`).
     - `launch`: `action_value` must be a non-empty path; in `validate_action(..., check_exists=True)` (used on Save/UI validation) verify `os.path.isfile(path)` (in `settings.load`, keep a missing exe loadable or warn cleanly — let's check existing pattern: `_parse_command` validates syntax/non-empty string, and `validate_command(..., check_exists=True)` or explicit check validates `isfile` on Save!).
     - `url`: `action_value` must parse with `urllib.parse.urlparse` as scheme in `("http", "https")` with non-empty `netloc` and no whitespace/control chars.
   - Note for `v3-16-actions-ui`: `window.py:_form_command` must NOT drop `action_type`/`action_value` when editing an existing command (check if `_form_command` needs a 1-line preserve or flag in `DOCS FOR ARCHITECT` for `v3-16`).
4. `controller.py`:
   - Include `"action_type"`, `"action_value"`, `"action_label"` (and `"action_args"` if used) in `_command_rows(commands)` and in history entries for `"triggered"` events.
   - Add `AppController.test_command(command)` (runs `self._run_action(command)` on a short daemon thread `vcv-action-test`, catching any error and reporting via callback or return/error state, never blocking Tk, using an injectable `action_runner` seam on `AppController.__init__` so tests never fire real actions).

SCOPE: `actions.py`, `listener.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, `tests/conftest.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `settings.py` + real `actions.py` validation/parsing; injected action seams + `conftest.py` autouse guard so NO real keys, media keys, subprocesses, or browser tabs ever fire!):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with a `media` (`"play_pause"`), `type` (`"hello world"`), `launch` (temp dummy file path), and `url` (`"https://example.com"`) command dispatches the right action via injected seams and emits `"triggered"` with `action_type` and `action_label` (fails pre-fix: `settings.load` drops `action_type`/`action_value` and requires a hotkey).
- Backward compatibility: legacy `settings.json` without `action_type`/`action_value` loads cleanly as `hotkey` and fires `send_key` unchanged.
- Validation tests for all 5 action types (valid + invalid cases: unknown `action_type`, invalid media key, empty/NUL/too-long `type` text, missing/non-file `launch` path on `check_exists=True`, `file://`/`javascript:`/missing-host `url` rejected).
- `actions.execute` unit tests with allow-list fakes verifying `shell=False` on `launch`, exact VK codes on `media`, UTF-16 `KEYEVENTF_UNICODE` units on `type`, and `open_url` on `url`.
- `Listener` resilience: a failing `run_action` emits `warning` and keeps the listener alive for the next phrase.
- `AppController.test_command(command)` invokes the injected action runner off-thread without restarting the listener; `snapshot()["commands"]` and `history` carry `action_type`/`action_label`.

OUT OF SCOPE: Commands tab UI (`v3-16-actions-ui`), `window.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER fire real `SendInput`, real `subprocess.Popen` for launch actions, or real `webbrowser.open` in tests (F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)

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
v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command) — Tier 1, code, risk high.

SYMPTOM
MEASURED (probe in %TEMP%, real project imports; no repo write):
  ASDICT_KEYS ['phrase','hotkey','min_confidence','cooldown_sec','apps']
  PARSE_HOTKEY_EMPTY ValueError Can only normalize non-empty string names. Unexpected ''
  settings.load() of a JSON with 3 non-hotkey entries (media/type/url, hotkey ""):
  LOAD_ERRORS ["commands[0]: hotkey '' is not a keyboard shortcut", …(x3),
               "commands: no usable command left, using the default"]
  LOADED_PHRASES ['discord clip that']   LOADED_HAS_ACTION_ATTR [False]
  The only execution path is `self._send_key(command.hotkey)` (listener.py:367); `_send_key` is the
  sole writer (grep `_send_key`: listener.py:264, 367 only) → no media/type/launch/url is reachable.

ROOT CAUSE
MEASURED: the command model has no action dimension.
- listener.py:145-156 `Command` = (phrase, hotkey, min_confidence, cooldown_sec, apps) only; no action_type/action_value.
- settings.py:216-232 `_parse_command` hard-requires a parseable `hotkey` for EVERY entry, so a hotkey-less
  (media/type/launch/url) entry is dropped and all-actions files fall back to the default command (probe above).
- settings.py:236-259 `validate_command` has the same hard hotkey rule, and no per-type rule exists.
- controller.py:65-73 `_command_rows` and controller.py:930-937 `_remember` carry no action fields; there is no
  `test_command` entry point (grep `test_command`: none).
- tests/conftest.py:29-41 guards `keyboard.press_and_release`/`sd.RawInputStream` only; nothing guards
  Win32 `SendInput`, `subprocess.Popen` or `webbrowser.open`, because no product code calls them yet.
HYPOTHESIS (not measurable without firing input): media/volume VKs 0xB0-0xB3/0xAD-0xAF need
`KEYEVENTF_EXTENDEDKEY` + `MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)`; MEASURED scan codes exist
(0xB3→0x22, 0xB0→0x19, 0xB1→0x10, 0xAD→0x20, 0xAF→0x30, 0xAE→0x2E, last_error 0).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `actions.py` (new, stdlib + `keyboard`): ACTION_* constants/ACTION_TYPES, MEDIA_KEYS (MSDN
  …/inputdev/virtual-key-codes), action_summary(). `execute(command, *, send_key=None, send_media=None,
  send_text=None, launch_proc=None, open_url=None)` must resolve every default INSIDE the body
  (`send_key or keyboard.press_and_release`) — a default in the signature binds at def time and conftest
  patching then has no effect. Module-level seams for the guard: `_win32_send_input(events)`,
  `_start_process(argv)` = `subprocess.Popen(argv, shell=False)`, `_open_default_browser(url)` =
  `webbrowser.open` (`webbrowser.get()` here = WindowsDefault → `os.startfile`, non-blocking — MEASURED).
  SendInput structs MUST put MOUSEINPUT in the union: MEASURED sizeof(KEYBDINPUT)=24, INPUT with a
  key-only union=32, with mi+ki=40 → a 32-byte INPUT makes SendInput return 0 silently
  (…/nf-winuser-sendinput, …/ns-winuser-keybdinput; KEYEVENTF_UNICODE=0x0004, KEYEVENTF_KEYUP=0x0002).
  `type` sends UTF-16 code units: `text.encode("utf-16-le")` in 2-byte steps (handles astral pairs).
  Launch schema: `action_value` = executable path, new `action_args: str = ""` split with
  `shlex.split(args, posix=False)` and tokens un-double-quoted. MEASURED: posix=True turns
  `--file C:\tmp\a.txt` into `['--file','C:tmpa.txt']` and a spaced path into `['C:Program','FilesMy',…]`.
- `listener.py`: append `action_type: str = "hotkey"`, `action_value: str = ""`, `action_args: str = ""`
  AFTER `apps` (tests build Command positionally with 4-5 args: test_listener.py:113, test_multi_command.py:66-67,
  test_app_filter.py:355/375). Append `run_action=None` to `Listener.__init__`, default
  `lambda cmd: actions.execute(cmd, send_key=self._send_key)`; `_accept` calls `self._run_action(command)`
  in try/except → `{"type":"warning","phrase":…,"message":…}`; triggered event gains
  `action_type`/`action_label`, keeps `hotkey`. Triggered-vs-warning and the cooldown write are one decision
  (see QUESTION).
- `settings.py`: `_parse_command` reads `action_type` (default "hotkey"), `action_value`/`action_args`
  (default ""), skips `_hotkey_problem` for non-hotkey types, then applies `validate_action(...)`;
  `validate_action(action_type, hotkey, value, args="", *, check_exists=False)` returns one field-sized
  reason; `validate_command(..., check_exists=True)` calls it (Save/UI), `load` uses check_exists=False
  (a moved exe must not delete the user's command — it warns at fire time via the Listener warning path).
  Media keys must be in MEDIA_KEYS; `type` non-empty/≤500/no "\x00"; `url` scheme in ("http","https") +
  non-empty netloc + no whitespace/control (MEASURED: urlparse accepts "https://" with netloc "" and
  "file:///c:/x"/"javascript:alert(1)" with netloc "" → the netloc+scheme+bad-char checks are load-bearing).
- `controller.py`: `_command_rows` + `_remember`/`last_trigger` gain action_type/action_value/action_args/
  action_label; `AppController.__init__(..., action_runner=None)`; `test_command(command)` clears
  `action_test_error`, starts daemon `vcv-action-test` running `self._action_runner(command)`, sets the
  error text and `_notify()` on failure, returns at once (precedent: `test_sound`/`sound_test_error`, controller.py:908-920).
- `self_test.py:63-66` + `tests/test_packaging.py:19-27` (PRODUCT_MODULES "actions.py", LOCAL_MODULES "actions")
  + `tests/conftest.py` autouse `no_real_action` guard patching the THREE `actions` seam names only
  (never `subprocess.Popen` globally: `subprocess.run` in test_installer/model_locator calls Popen).
  The guard MUST be `try: import actions / except ImportError: yield; return` like conftest.py:66-71 —
  `tests/conftest.py` is copied into the fail-before tree (its path contains "test") where actions.py does not exist.
- L63 blast radius, MEASURED by grep: 4 exact-JSON pins compare `written(path)["commands"] == ONE_COMMAND`
  and break once asdict emits the 3 new keys — test_commands_cards.py:148, test_commands_editor.py:319 and
  :461, test_mic_picker.py:754. (test_multi_command.py:172 pins the "listening" event list, unaffected.)
REGRESSION: `test_v315_REG_non_hotkey_commands_load_and_dispatch` in NEW `tests/test_actions_core.py`,
run `py -3 -m pytest -rf -q tests/test_actions_core.py`. First asserts must be PRE-EXISTING observables
(L62): after writing media/type/url/launch entries, `assert errors == []` and
`assert [c.phrase for c in config.commands] == [4 phrases]` — pre-fix this fails as an assertion
(measured errors text above), never on a missing attribute; `import actions` goes through a
`find_spec` helper used only after those asserts. Then two real-Vosk Listener runs (fixtures
phrase.wav "discord clip that", phrase_b.wav "play some music", other.wav "the weather is nice today";
second run only for the launch command) with a recording `run_action` seam, asserting the per-command
action_type/action_label and one call each — no SendInput/Popen/browser.
Suites that must stay green: test_settings, test_listener, test_multi_command, test_app_filter,
test_controller, test_activity, test_commands_cards, test_commands_editor, test_mic_picker,
test_packaging, test_self_test, test_app/test_quit (controller construction).

ALTERNATIVES CONSIDERED
- One `action_value` string for launch (shlex.split(posix=False) with quote stripping) instead of an
  `action_args` field: rejected — v3-16 gives launch a Browse button, so an unquoted path with spaces is the
  normal case and splitting it is ambiguous (MEASURED mangles above). Two fields are unambiguous.
- `keyboard.write()`/`keyboard.send()` for `type`/`media`: rejected — layout/scan-code dependent and it goes
  through a low-level hook the app deliberately avoids (v3-12); KEYEVENTF_UNICODE is layout-independent.
- A controller-level `run_action` only (no actions.py): rejected — settings validation needs MEDIA_KEYS/
  ACTION_TYPES, and `execute` is called by both the dispatcher and test_command.

RISK / BLAST RADIUS
Every save now writes 3 extra keys per command (L63: the 4 pins above; old files stay loadable, unknown keys
ignored). A non-hotkey entry no longer needs a valid hotkey — a HOTKEY entry still must (test_settings.py:137-143
pins `hotkey "" → dropped`; that stays true only while action_type defaults to "hotkey"). Must NOT change:
exact-phrase matching, confidence/cooldown order, wrong-app gate order (app filter before cooldown write),
`listening`/`ignored`/`triggered`/`stopped` event shapes minus the added keys, `snapshot()` only adding keys
(window's card rendering reads `editor_state()` Command objects, not the rows). Intermediate UI state (v3-16):
a media command shows blank keycaps and cannot be edited through the form — measured `window.py:1881-1885`
`_form_command` rebuilds `Command(...)` without action fields, i.e. editing any row resets that row to
`hotkey`/""; other rows pass through untouched (`window.py:2168-2173`, `_start_apply` at :2581 keeps the list).
That is a v3-16 deliverable, not a v3-15 fix.

QUESTION FOR ARCHITECT
When `run_action` raises, may I emit the `warning` AND still spend the command's cooldown (so a broken launch
command warns once per cooldown instead of on every utterance), and emit NO `triggered` event (no Last-trigger
card, no sound cue)? The alternative is "no cooldown spent" = a warning on every recognition of that phrase.

## LESSONS PROPOSED
- SendInput's `INPUT` union must include MOUSEINPUT: measured sizeof(KEYBDINPUT)=24, key-only union=32,
  mi+ki=40 — a 32-byte INPUT makes `SendInput` return 0 (cbSize mismatch) and silently send nothing.
- `shlex.split(..., posix=True)` mangles Windows paths (`C:\tmp\a.txt` → `C:tmpa.txt`); `posix=False` keeps
  backslashes but also keeps the surrounding quotes, which must be stripped per token.
- An injectable seam in a function SIGNATURE (`send_key=keyboard.press_and_release`) binds at def time and
  defeats a conftest `monkeypatch`: resolve defaults inside the body (`send_key or …`) — the existing
  `no_real_io` guard only works because listener.py:264 resolves inside `__init__`.
- `urllib.parse.urlparse` accepts `https://` (netloc ""), `file:///c:/x` and `javascript:alert(1)`, so an
  http/https URL rule needs the explicit scheme + non-empty-netloc + no-whitespace checks.
```

## Gate 1 decision (Architect)

APPROVE — solid plan, real Win32/shlex/conftest traps caught upfront, scope matches item.md.

Builder notes:
1. Answer to Investigator question: YES — when `self._run_action(command)` raises in `Listener._accept`, emit `{"type": "warning", "phrase": command.phrase, "message": str(exc)}`, spend cooldown (`last_fire[command.phrase] = now`) so a broken action warns at most once per cooldown window instead of spamming, and emit NO `"triggered"` event (no Last-trigger update, no `"fired"` history row, no sound cue), keeping the listener loop alive for subsequent phrases. In the resilience test, use a second phrase or `cooldown_sec=0` to prove the loop continues firing after the failure.
2. Win32 & security invariants in `actions.py`:
   - Put `MOUSEINPUT` in the `INPUT` union so `ctypes.sizeof(INPUT) == 40` on 64-bit Windows (`argtypes`/`restype` explicit on `user32.SendInput` and `user32.MapVirtualKeyW`, loaded via `ctypes.WinDLL("user32", use_last_error=True)`). Check `sent != len(inputs)` and raise `OSError` with `ctypes.get_last_error()` instead of silently ignoring a `0` return. Cite MSDN URLs for every Win32 API/struct/VK used.
   - In `execute()`, enforce the URL rule (`http`/`https`, non-empty `netloc`, no whitespace/control chars) before calling `open_url`, reject unknown `action_type` / unknown media key / empty or NUL `type` text, and check `os.path.isfile(path)` before spawning (or inside `_start_process`) so missing files or directories fail cleanly with `FileNotFoundError`/`OSError` rather than passing bad input to `Popen` or `webbrowser.open`.
   - Resolve all default seams inside function bodies (never as default parameter values) in both `actions.execute` and `AppController.test_command` so `conftest.py` and per-test `monkeypatch` always intercept.
3. Validation & backward compatibility in `settings.py`:
   - Validate `action_args` inside `validate_action` (must be `str`, and `shlex.split(action_args, posix=False)` must not raise `ValueError` on unclosed quotes) so both `load()` and `validate_command()` reject malformed launch args.
   - Preserve exact `"commands[i]: hotkey <reason>"` (`_parse_command`) and `"hotkey: <reason>"` (`validate_command`) prefixes for `action_type == "hotkey"` (pinned by `test_settings.py:141` and parsed by `window.py:1954`). Keep `validate_command(command, others=(), *, check_exists=True)` compatible with existing 2-argument callers.
   - Non-hotkey JSON entries may omit `"hotkey"` (default `""`); reject non-string `hotkey` if provided.
4. Controller & test guards:
   - In `controller.py`, default missing `action_type`/`action_label` on incoming `"triggered"`/`"ignored"` events so existing tests injecting minimal event dicts remain green. Have `test_command(command)` guard `if self._closed: return`, run on `vcv-action-test`, clear `action_test_error`, record errors to `action_test_error` + `_notify()`, and neither restart the listener nor mutate `history`/`last_trigger`.
   - In `tests/conftest.py`, guard `import actions` with `try`/`except ImportError` (required for fail-before) and patch only `actions`'s three module seams (`_win32_send_input`, `_start_process`, `_open_default_browser`). Include unit tests verifying `sizeof(INPUT) == 40` (on 64-bit), exact `KEYBDINPUT` flags/VKs/UTF-16-LE surrogate pairs via a patched `_win32_send_input`, `shell=False` via a single-test `monkeypatch` on `actions.subprocess.Popen`, and a canary test proving un-injected default calls hit the `no_real_action` guard.
   - Keep `window.py` untouched; flag the `window.py:_form_command` action-field preservation note in `DOCS FOR ARCHITECT` for `v3-16-actions-ui`.