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
   error) and passes after the fix. Name the test file (path must contain `test`) and the one-line command to run it from repo root.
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

ITEM: v3-15-actions-core-r (re-run of v3-15-actions-core) — v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command)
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

RE-RUN (created by `run.ts rerun`): re-run of v3-15-actions-core, escalated — REGRESSION-CMD fails at the builder commit 710bac70 (exit 4: ERROR: usage: python -m pytest [options] [file_or_dir] [file_or_dir] [...] python -m pytest: error: unrecognized argumen)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-15-actions-core/02-gate1.decision.md
The builder may reuse the record code (`escalated/v3-15-actions-core`, commit `710bac70`, which passed all 469 tests); the ONLY cause of escalation was a typo `-t V315_REG` instead of `-k V315_REG` on `REGRESSION-CMD`. Emit `REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG`. The auditors judge it fresh.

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