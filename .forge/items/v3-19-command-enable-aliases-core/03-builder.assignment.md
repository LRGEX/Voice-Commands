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

ITEM: v3-19 Per-command enabled flag and phrase aliases (core: Command, settings, listener, controller)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked): each command gains an optional `enabled: bool = True` toggle (disabled commands are excluded from the Vosk grammar without deleting them) and optional `aliases: tuple[str, ...] = ()` (extra trigger phrases for the same command sharing its action, confidence, app filter, and cooldown).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot temporarily disable a command without deleting it, and cannot bind multiple trigger phrasings (e.g. `"discord clip that"` and `"clip that"`) to one command without duplicating the entire command entry.

WANTED:
1. `listener.py`:
   - Extend `Command` with `enabled: bool = True` and `aliases: tuple[str, ...] = ()` (defaults preserve all existing callers and frozen/hashable dataclass semantics).
   - Add helper `command_phrases(command) -> tuple[str, ...]` returning `(command.phrase, *command.aliases)`.
   - In `Listener.run()` / `_known_commands(model)`:
     - Skip commands where `command.enabled is False` (do NOT add their phrases to the Vosk grammar, do NOT emit vocabulary warnings for disabled commands).
     - If NO enabled commands remain (e.g. every command is disabled), emit a clear `{"type": "error", "message": "no enabled command: enable at least one command to listen"}` and return cleanly (same shape as "no command left").
     - For each enabled command, check vocabulary (`vosk_model_find_word`) on `command.phrase` AND each alias individually: drop any phrase/alias containing an unknown word with a `warning` event naming that phrase, while keeping the command active as long as at least one of its phrases/aliases is known!
     - Register every known phrase and alias in the Vosk grammar (`json.dumps([*all_known_phrases, "[unk]"])`), mapping each spoken text in `by_phrase[spoken] = command` and sharing `last_fire[command.phrase]` across the primary phrase AND all its aliases (so saying the primary phrase and immediately saying an alias obeys the command's single cooldown!).
     - In `"triggered"` / `"ignored"` events, report `"phrase": spoken_text` (or `command.phrase` — pick one consistent rule: `"phrase": command.phrase` keeps Activity/cooldown tracking unified, and optionally `"matched_phrase": spoken` if useful; keep `"phrase": command.phrase` so all existing tests stay 100% consistent!).
2. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"enabled"` or `"aliases"` load cleanly as `enabled=True`, `aliases=()` (update `ONE_COMMAND` exact-JSON pins per L63!).
   - Validation in `_parse_command`, `validate_command`, and reusable `validate_aliases(aliases, primary_phrase=None)`:
     - `enabled` must be a `bool` (reject ints/strings).
     - `aliases` must be a JSON list (or `list | tuple` in `validate_aliases`) of valid phrases obeying the exact same `_phrase_problem` rule (lowercase letters, single spaces, apostrophes, at least two words).
     - Reject duplicates: an alias cannot duplicate `command.phrase`, another alias on the same command, OR any primary phrase / alias of another command (checked across the full command list in `load()` and `validate_command()`).
   - Saving writes `"enabled"` and `"aliases"` via `dataclasses.asdict` and round-trips cleanly.
3. `controller.py`:
   - Expose `"enabled": command.enabled` and `"aliases": command.aliases` in `_command_rows(commands)`.
   - Add `AppController.set_command_enabled(index, enabled)` (atomic `apply_settings` updating only `commands[index]`'s `enabled` flag and restarting the listener if listening; returns `(ok, message)`).
   - Note for `v3-21-commands-v33-ui` in `DOCS FOR ARCHITECT`: `window.py` `_form_command` and `_update_form` `by_field` will wire `enabled`/`aliases` in `v3-21` (L67).

SCOPE: `listener.py`, `settings.py`, `controller.py`, tests (incl. updating `ONE_COMMAND` JSON pins). No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `settings.py` + real `controller.py`; no mic, no real keys, no visible window; reuse `shared_root` / `close_controller` per L68):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with a disabled command (`enabled=False`) does NOT fire when its WAV is played, while an enabled command with `aliases=("discord clip that",)` fires when `"discord clip that"` is spoken and shares cooldown with its primary phrase (fails pre-fix: `settings.load` drops `enabled`/`aliases`).
- All commands disabled → `Listener` emits clear error event and stops cleanly without crashing.
- Vocabulary check: an alias with an unknown word emits a `warning` and is dropped while the known primary phrase still fires (and vice versa).
- `settings.py` validation: rejects non-bool `enabled`, invalid alias syntax (1 word, uppercase, double space), alias duplicating its own primary phrase, duplicate aliases within a command, and alias colliding with another command's phrase/alias. Legacy JSON without `enabled`/`aliases` loads as `enabled=True, aliases=()`.
- `controller.py`: `_command_rows` / `snapshot()["commands"]` carry `enabled` and `aliases`; `set_command_enabled(0, False)` persists to `settings.json` and restarts the listener.

OUT OF SCOPE: `v3-20` silence refire, `v3-21` Commands UI (`window.py`), `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; use `close_controller` for controller teardown (L68); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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

**ITEM / TIER**
`v3-19-command-enable-aliases-core` · Tier 1 · KIND code.

**SYMPTOM**
MEASURED (read-only, scratch settings JSON in OS temp, real model, injected sender/audio):
```
errors: []            # settings.load accepts "enabled": false and "aliases": [...] silently
{'phrase': 'discord clip that', ..., 'apps': (), 'action_type': 'hotkey', 'action_value': '', 'action_args': ''}
{'phrase': 'play some music', ..., 'aliases' gone}
has enabled attr: False   has aliases attr: False   has command_phrases: False
phrase.wav      -> [listening, triggered 'discord clip that']  calls: ['alt+c']   <- disabled command FIRED
phrase_b.wav    -> [listening]                                 calls: []          <- spoken alias fired nothing
```

**ROOT CAUSE**
1. `Command` (listener.py:158-176) has no `enabled`/`aliases`; `_parse_command` (settings.py:283-303) reads a fixed key set and builds `Command(...)` from it, so `entry.get("enabled")`/`("aliases")` are never consulted and no error is raised. MEASURED above.
2. The grammar and the match map are phrase-only: `run()` builds `json.dumps([*(c.phrase for c in active), "[unk]"])` (listener.py:305-307) and `by_phrase = {command.phrase: command ...}` (:309-310); `_known_commands` (listener.py:394-408) vocabulary-checks only `command.phrase` and drops the whole command. MEASURED: alias speech decodes to `[unk]`, no warning, no fire.
3. No `command_phrases()` helper; `controller._command_rows` (controller.py:72-80) carries no `enabled`/`aliases`; `AppController` has no `set_command_enabled`.

**INVESTIGATOR AGREEMENT**
single investigator

**PLAN + TEST RADIUS**
- listener.py: add `enabled: bool = True`, `aliases: tuple[str, ...] = ()` to the frozen `Command`; add `command_phrases(command)`; rework `_known_commands` to (a) drop `enabled is False` *before* the word check (no warnings for disabled), (b) check phrase + each alias, warning + dropping only the bad text, keeping the command if ≥1 text is known; in `run()` emit `no enabled command: enable at least one command to listen` when no command is enabled (else keep the existing "no command left" message, which tests/test_controller.py:77, test_activity.py:449, test_window.py:287 pin), build the grammar from every known phrase+alias, `by_phrase[spoken] = command`, `last_fire[command.phrase]` shared; events keep `"phrase": command.phrase`.
- settings.py: `_parse_command` reads `entry.get("enabled", True)` (must be a real `bool`, else `commands[i]: enabled must be true or false`) and `entry.get("aliases", [])`; new `validate_aliases(aliases, primary_phrase=None)` → problems list (list/tuple, each `_phrase_problem`, no duplicate of primary or of another alias); cross-command collisions (this phrase vs another's aliases AND this alias vs another's phrase/aliases) checked in `load()` (extend the `first_index` map to phrases+aliases) and in `validate_command(others=...)`; save unchanged (`asdict` now emits both keys).
- controller.py: `_command_rows` gains `"enabled": command.enabled`, `"aliases": tuple(command.aliases)`; add `set_command_enabled(index, enabled)` = build `dataclasses.replace(command, enabled=bool(enabled))` inside a copy of `Settings` and hand it to the existing atomic `apply_settings` (returns `(ok, message)`; refuses a bad index; restarts only because `_restart_fields` compares the command tuple).
- REGRESSION: `test_v3_19_aliases_REG_disabled_command_never_fires_and_alias_fires` in **tests/test_command_aliases.py**, run `py -3 -m pytest -q tests/test_command_aliases.py -rf` from repo root. Commands come from a scratch `settings.json` (never `Command(..., enabled=...)`, so the pre-fix failure is an assertion, not a TypeError): disabled `"discord clip that"` + enabled `"the weather is nice today"` with alias `"play some music"`, audio = phrase.wav + phrase_b.wav → assert `sender.calls == ["ctrl+f1"]` and no `triggered` for the disabled phrase (pre-fix: `["alt+c"]`). Second REG: primary `"play some music"`, `aliases: ["discord clip that"]`, audio = phrase_then_b.wav → 1 triggered + 1 `ignored`/`cooldown` (pre-fix: alias not in grammar → no `ignored` row).
- Also pin (same file): all-disabled config → `["error","stopped"]` with the new message; unknown-word alias warns and drops while the primary fires, and unknown primary + known alias keeps the command alive; settings validation (non-bool `enabled`, 1-word/uppercase/double-space alias, alias = own phrase, duplicate alias, alias colliding with another command); legacy JSON loads as `enabled=True, aliases=()`; `_command_rows`/`snapshot()` + `set_command_enabled(0, False)` persists and restarts.
- Must stay green: `tests/test_settings.py`, `tests/test_listener.py`, `tests/test_multi_command.py`, `tests/test_controller.py`, `tests/test_activity.py`, `tests/test_window.py`, `tests/test_actions_core.py`, `tests/test_app_filter*.py`, and the three exact-JSON pin modules that MUST be updated (L63): `tests/test_commands_cards.py:21+150`, `tests/test_commands_editor.py:28+320+462`, `tests/test_mic_picker.py:44+755` (`settings._as_dict` at settings.py:445 emits every `Command` field — MEASURED: `asdict` prints all 8 fields today, so both new keys land in every saved entry). Builder runs the full `py -3 -m pytest -q -rf` once.

**ALTERNATIVES CONSIDERED**
- Keep `last_fire` per spoken phrase (alias = own cooldown): rejected — the user spec requires one shared cooldown; a per-phrase map lets an alias re-fire 0.1 s after the primary.
- Expand aliases into extra `Command` rows at `load()` time: rejected — duplicates rows in the UI/Activity history, breaks "one command" identity and the "last command cannot be deleted" invariant, and re-saves the duplicated entries into the file.

**RISK / BLAST RADIUS**
`window.py:2113 _form_command` builds a `Command` without the new fields, so saving any command through the current editor resets `enabled=True, aliases=()` (v3-21 owns the wiring — DOCS FOR ARCHITECT). `self_test._check_grammar` (self_test.py:87) still counts primary phrases only (no crash, but it no longer equals the listener grammar). The listener's `listening` event lists only enabled+known commands, so `controller.command_count` can differ from `len(settings.commands)`; `status_text` therefore reports active commands. Must NOT change: `"phrase": command.phrase` in `triggered`/`ignored`, the `listening` event shape, the existing "no command left" message, and any file written by an old build (legacy keys load as defaults).

**QUESTION FOR ARCHITECT**
May `set_command_enabled` disable the LAST enabled command (the run then restarts into the new `error: no enabled command…` state, cleared only by re-enabling or a pause), or must it refuse with a message and leave the file untouched?

## LESSONS PROPOSED
- A new `Command` field breaks the exact-JSON pins in THREE modules, not one: tests/test_commands_cards.py:21+150, tests/test_commands_editor.py:28+320+462, tests/test_mic_picker.py:44+755 (module-local `ONE_COMMAND` copies; `tests/app_helpers.py:62` is an input fixture, leave it bare as the legacy-JSON case).
- Fixtures for alias/cooldown proof already exist: primary `"play some music"` + alias `"discord clip that"` over `phrase_then_b.wav` gives fire-then-cooldown in one file, so no new TTS WAV is needed.

## Gate 1 decision (Architect)

APPROVE — plan matches spec; allow disabling the last enabled command.

Notes for the builder:
- **Answer to Question for Architect**: Yes, `set_command_enabled` MAY disable the last enabled command. Persist `enabled=False` and let `apply_settings` restart the listener (if listening) into the new `"no enabled command: enable at least one command to listen"` error state cleanly; do not refuse disabling the last command.
- **`load()` collision check atomicity**: Check `command.phrase` and every alias in `command.aliases` against `first_index` before inserting any of that command's phrases into `first_index`, so a rejected command never pollutes `first_index` for later entries.
- **`validate_command()` completeness**: Validate `enabled` (strict `bool`), `validate_aliases(command.aliases, command.phrase)`, and cross-command collisions of both `command.phrase` and each alias against every phrase and alias of `others`.
- **`set_command_enabled(index, enabled)`**: Ensure settings are loaded (if `self.settings is None`, load via `ensure_editor_ready()` or return `(False, ...)` consistently with other mutators) and reject invalid/non-int/bool indices cleanly.
- **DOCS FOR ARCHITECT**: Include the note that `window.py` `_form_command` / `_update_form` will wire `enabled`/`aliases` in `v3-21` (and that `self_test._check_grammar` still counts primary phrases only).