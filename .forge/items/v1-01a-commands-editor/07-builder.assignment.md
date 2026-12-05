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


## Item

ITEM: v1-01a commands editor — in the window: add, edit and delete voice commands (phrase, hotkey, confidence, cooldown) with live validation incl. the model vocabulary; Save writes settings.json atomically and restarts the listener
TIER: 2
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1a + Design intake I4 (general app: "add other phrases and hotkeys") + I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
Commands can be changed only by editing `%APPDATA%\VoiceCommands\settings.json` by hand and restarting the app. The
window (v0-05) shows them read-only. The user wants to manage commands in the window.

DESIGN (binding; lessons L16–L28 apply, especially L18, L19, L22–L24):
- Window layout: a `CTkTabview` with two tabs — "Status" (everything v0-05 shows, unchanged) and "Commands".
- Commands tab: one row per command (phrase → hotkey, confidence, cooldown) with Edit and Delete buttons, and an
  "Add command" button. Edit/Add opens an inline form (in the tab, not a new top-level window): phrase entry, hotkey
  entry, confidence slider 0.50–1.00 (step 0.01, value shown), cooldown entry (seconds). Buttons: Save, Cancel.
  Delete asks for a confirm inside the tab (no OS dialog). The list may not become empty: Delete on the last command
  is disabled with a short reason.
- Validation is LIVE (on every change) and reuses `settings.py`'s rules — expose ONE public function in settings.py,
  e.g. `validate_command(command, others) -> list[str]`, built from the existing `_phrase_problem`,
  `_hotkey_problem`, `_confidence_problem`, `_cooldown_problem` and the duplicate rule; `load()` keeps using the same
  rules (no behaviour change for load). Each problem shows under its field; Save is disabled while any problem exists.
- Vocabulary check in the editor: the SAME rule as `Listener._known_commands` — move the word check into one public
  function (e.g. `listener.unknown_words(model, phrase) -> list[str]`) used by both; Listener behaviour unchanged.
  The editor needs a loaded Vosk `Model`: the controller loads it ONCE (lazy, off the main thread or at startup before
  `mainloop`) and shares it with the listener factory and the editor. The main thread must never block > 100 ms on a
  model load (measure and write the number). Unknown words show as a warning under the phrase and disable Save.
- Save: build the new `Settings` (other fields unchanged), `settings.save()` (atomic, v0-02), then ask the controller to
  apply it: if listening → stop the listener (join, L18: a refused/unjoined stop keeps the old run registered and the
  apply reports "could not restart, try again" — never two listeners), start a new one with the saved settings; if
  paused → stay paused, the next start uses the new settings. A save error (disk) shows in the tab and changes nothing.
- Threads: unchanged rules — only the main thread touches Tk (L22); the restart runs in the controller (the dispatcher
  or a worker), never inside a Tk callback that blocks the main thread > 100 ms. Status tab, tray title and controller
  agree after every apply (L19).

SCOPE: `window.py`, `controller.py` (shared model, apply-settings), `settings.py` (public validate function, no rule
change), `listener.py` (public unknown-words function, no behaviour change), tests. `app.py`/`tray.py` only if wiring
needs it.

TESTS (real CustomTkinter on the pytest main thread, root withdrawn; real settings files under tmp_path; real Vosk
model; real Listener on WAV fixtures with an injected sender; L1–L28):
- add a valid second command through the form → Save → settings.json holds 2 commands → the listener restarted with
  both (a WAV of phrase B fires B's hotkey through the injected sender);
- edit: change A's hotkey → after Save a WAV of A fires the NEW hotkey;
- delete: delete B → file and listener have only A; Delete on the last command is disabled;
- validation: each bad field (phrase rules, bad hotkey, duplicate phrase, unknown word) shows its message and Save is
  disabled; fixing it enables Save;
- restart safety: Save while listening, 10 times in a row fast → never more than ONE live listener thread (count
  threads, L18 pattern: one run that refuses to stop → apply reports the failure, still one listener);
- paused: Save while paused → still paused, settings saved, next toggle-on uses them;
- thread rule: no Tk call off the main thread during apply (the v0-05 guard pattern + grep of `root.` call sites, L22);
- `load()` behaviour unchanged: the v0-02 settings tests pass unchanged;
- REGRESSION: the add-second-command test (pre-fix window has no editor).

MANUAL CHECK (builder): `py -3 app.py --paused --show` is NOT allowed while the user's tray app runs (it holds the
lock — a second start exits "already running"). Use the real `StatusWindow` in a test-like script with a tmp settings
path and listening OFF; take a screenshot of the Commands tab with the form open to the TEMP folder (not the repo).
Never show OS dialogs (L27).

OUT OF SCOPE: mic picker (v1-01b), hotkey recording by pressing keys, actions other than hotkeys, .exe, recognition
changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (CTkTabview, CTkSlider, CTkEntry trace/bind); test-only helpers live under `tests/` (L15); never open the
real mic, send real keys, show OS dialogs, touch the real APPDATA settings, or start app.py with listening ON.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L25 This PC's `_tkinter` intermittently reports an existing `init.tcl`/`tk.tcl` as unreadable ("Can't find a usable
  init.tcl"); plain `tkinter.Tk()` reproduces it. A one-off Tk start failure is environment, not the change. (v0-05)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L28 Start.bat launches `pyw app.py` with `start`; a caller that pipes Start.bat's output waits until the app exits
  (the app inherits the pipe). Start the real app via the Startup VBS or `Start-Process`, never through a pipe. (v0-06)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L30 Validate a dialog command without showing it: PowerShell `[Parser]::ParseFile` + reflection on the overload.
  Never call `MessageBox.Show` in a role run (L27). (v1-00)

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
ITEM / TIER        v1-01a commands editor — Tier 2 · KIND code · risk high
SYMPTOM            Not a defect (feature gap). `grep -n "CTkEntry\|CTkSlider\|CTkTabview" window.py` → no output: window.py:165-206 builds only labels, a switch and a scroll frame, so the command list is read-only. Measured gap: with 2 commands on disk, a never-started (`--paused`) controller reports `snapshot()["commands"] == ()` (probe1). Baseline green: `py -3 -m pytest -q tests/test_settings.py` → 38 passed, exit 0 (RL8: only that file run).
ROOT CAUSE         Missing seams + three measured traps the fix must not walk into.
  1 MEASURED no shared validation seam: `hasattr(settings, "validate_command") == False`; the duplicate rule lives only inside `load()` (settings.py:148-153); `hasattr(listener, "unknown_words") == False`, the word check is inline in `Listener._known_commands` (listener.py:166-176). Vocab probe: `vosk_model_find_word` → "zzqx" -1, "banana" 103343, "smoothie" 65902, "kitchen" 38274.
  2 MEASURED model cost: `Model(path)` 0.51–0.58 s and +121 MB working set (33→154 MB; a second load →271 MB). Reuse is proven: one Model ran two sequential `Listener.run()`s on phrase.wav (alt+c twice) and other.wav → ctrl+f1; 200 `find_word` calls from the main thread while a recognizer decoded: 0.000 s, exactly the expected 50 unknowns, no crash (probe3/probe5). ⇒ load once, share, never twice; never on the Tk thread (>100 ms rule).
  3 MEASURED restart cost: 10 sequential stop+start cycles with a real Listener = 0.68 s total, worst cycle 109 ms, peak 1 live `vcv-listener` thread (probe8) ⇒ apply must run off the main thread.
  4 MEASURED DEADLOCK: `_toggle_lock` (controller.py:71) is a plain `threading.Lock` and BOTH `_start_listener` (controller.py:131) and `stop_listener` (controller.py:171) take it. `with c._toggle_lock: c.stop_listener(); c.start_listener()` never returns — probe2: apply thread still alive after 5 s, its only blocker is itself. Apply needs `_stop_locked`/`_start_locked` + ONE acquisition, or the editor freezes the app.
  5 MEASURED save race: `save()` writes a FIXED temp name (settings.py:181 `temp = target + ".tmp"`); two threads saving the same path → 599/600 `PermissionError [WinError 32]` on `os.replace` (probe6). File stayed valid JSON, no .tmp left ⇒ the editor's save must never overlap an apply's save/restart.
  6 MEASURED pin conflict: the editor list cannot be `controller.commands` — it stays `()` until a run starts (controller.py:155) and tests/test_window.py:128-136 pins the `NO_COMMANDS` placeholder. Keep `commands` as is; add a separate controller-side loaded settings object.
INVESTIGATOR AGREEMENT   "single investigator"
PLAN + TEST RADIUS
  • settings.py: extract `_duplicate_problem(phrase, others)` (message text unchanged, test_settings.py:159 pins "duplicate phrase"); add `validate_command(command, others) -> list[str]` = the four existing rules + that duplicate rule, each string field-prefixed ("phrase: …", "hotkey: …", "min_confidence: …", "cooldown_sec: …") so the tab can place it under its field. `load()`/`_parse_command` behaviour and messages untouched.
  • listener.py: `unknown_words(model, phrase) -> list[str]`; `_known_commands` calls it (identical grammar, warning text and event order).
  • controller.py: `__init__(..., model=None)`; load settings ONCE at construction into `self.settings`/`self.settings_errors` (leave `self.commands` and `self.errors` semantics exactly as now); `preload_model()` on a `vcv-model` thread for app.py (tests inject the session model); pass the model to the factory as a 4th arg defaulting to `None` (all 5 existing factories take `model=None`, so they keep working pre- and post-fix); `apply_settings(new_settings) -> (ok, message)` = save + `_stop_locked` + (`_start_locked` only if it was listening) in ONE lock section, `_notify()` at the end (L19), a refused join ⇒ "could not restart, try again" and no second start.
  • window.py: `CTkTabview` with "Status" (today's widgets, same attribute names, same pins) + "Commands" (rows, inline form, per-field messages, confirm-in-tab, Delete disabled on the last row, "checking the model…" + Save disabled until the model is ready, re-checked by a main-thread `after` timer — NOT in `drain`, which tests/test_window.py:152 pins as snapshot-free when idle); Save/Delete run on a worker thread ("vcv-apply") and report back through `requests`; every new Tk method starts with `_assert_main_thread` (window.py:335).
  • REGRESSION: `test_add_a_second_command_through_the_form_REG` in `tests/test_commands_editor.py` (+ `tests/editor_helpers.py`); run `py -3 -m pytest -q tests/test_commands_editor.py` from repo root. Pre-fix it must fail AS AN ASSERTION: the file imports only pre-existing names at module level and its first touch goes through a helper that does `pytest.fail("the commands editor is not built yet", pytrace=False)` (the app_helpers pattern), never a module-level import of `validate_command`.
  • Must stay green: the full suite `py -3 -m pytest -q` (108 today) — cross-cutting: controller lock refactor + a window restructure. Named risks: test_settings.py (all load/save pins, 38), test_controller.py:263 (join budget / never doubled), :84 and :105 (self-ended run, warnings), test_window.py:105-168 and :392 (list, idle drain, thread REG), test_tray.py, test_multi_command.py, test_listener.py.
ALTERNATIVES CONSIDERED
  1 Editor loads settings itself on tab open and calls the four private rule functions: rejected — the design wants one public rule function so load() and the editor cannot drift, and it would create a second owner of the settings state.
  2 Literal design reading (Save calls `settings.save()` on the main thread, then the controller restarts): rejected only as "unserialised" — two overlapping saves raise PermissionError (measured); either the save moves inside the locked apply, or Save must be disabled while an apply is in flight.
  3 `listener.model = model` after the factory instead of a 4th factory arg: rejected — implicit attribute poking on test fakes; the defaulted 4th arg keeps all existing factories valid on both trees.
RISK / BLAST RADIUS   Refactoring `_toggle_lock` into `_start_locked`/`_stop_locked` touches the v0-04 guarantees: at most one listener thread, a refused join never starts another, `stop_listener`/`_note_end` notify themselves, `_note_end` keeps an error — none of that may change. Eager settings load at construction creates settings.json when absent (settings.py:126-131) before Listening was ever on (harmless, same bytes the first start writes) and surfaces a broken file's errors earlier — keep them OUT of `self.errors` (test_controller.py:126 pins that they come from a start). Status tab: identical widgets/pins, but wrapping in a tabview moves `grid_rowconfigure` from root (window.py:168) to the tab frame; no `root.after` from a worker thread (L22). Geometry `440x560` (window.py:43) has no room for rows + form — grow to ≤ ~720 px tall or make the Commands tab scrollable. Keep exactly ONE Model (+121 MB each). Must NOT change: recognition logic (grammar, exact-text equality, confidence, cooldown), settings.json shape/version, atomic-save semantics, tray/status agreement (L19), `.bat` files, `CLAUDE.md`, `.forge/`.
QUESTION FOR ARCHITECT   When the Vosk model cannot be loaded (missing folder / bad `model_path` ⇒ `Model(...)` raises), the vocabulary check cannot run: should the Commands tab (a) keep Save disabled with "the model could not be loaded" until a model exists, or (b) allow Save and show the phrase as "vocabulary unchecked" (the listener reports the model error anyway)?

## LESSONS PROPOSED
- customtkinter 6.0.0: `CTkSlider.set()` does NOT run its `command` (only `_update_value` does, ctk_slider.py:340 vs :382) and quantizes exactly to `number_of_steps` (0.5–1.0/50 → 0.90/0.95/0.53/0.99 measured); `CTkTabview.add(name)` returns the tab frame (ctk_tabview.py:384). Safe for a form reset loop.
- `settings.save()` uses ONE fixed `.tmp` name (settings.py:181): two concurrent saves on the same path raise `PermissionError [WinError 32]` (599/600 measured). Serialise saves; never save from two threads.
- One Vosk `Model` = 0.51 s + 121 MB WS, and it is safe to call `vosk_model_find_word` from the main thread while a recognizer decodes on the listener thread (200 calls 0.000 s, correct). Share one instance; a second copy doubles that memory.
- `AppController._toggle_lock` is non-reentrant and both `_start_listener` and `stop_listener` acquire it: nesting them (the obvious "apply settings" shape) deadlocks permanently (measured: still blocked after 5 s). Use `_start_locked`/`_stop_locked` helpers.
```

## Gate 1 decision (Architect)

APPROVE — corrections 1–3 change how the settings and the model load; the item scope stays the same.

1. Load the settings and the model lazily. Do not load or create `settings.json` while the controller is built.
   - Add `ensure_editor_ready()`. It runs `settings.load` and then gets the model on a `vcv-model` worker thread.
   - The window calls it the first time the user selects the Commands tab.
   - `_start_listener` gets its model from the same once-only loader, which a lock guards. The listener and the editor then share one `Model`.
   - `tests/test_app.py:71-79` stays unchanged and must pass.
   - Measure how long the main thread blocks, and write the number in the result.
2. When `load()` reports errors, show those errors in the Commands tab. Disable Add, Edit, Delete and Save, and show this reason: "fix settings.json by hand, then restart." Never save over a file that loaded with errors. Add a test that shows the broken file's bytes do not change.
3. Answer to the question: choose option (a). Keep Save disabled and show "the model could not be loaded: <reason>". The vocabulary check is a binding part of the design, and an unchecked phrase would be dropped without a message.
4. Run `apply_settings` exactly as planned:
   - Save, then stop with `_stop_locked`, then start with `_start_locked`, in ONE acquisition of `_toggle_lock`, on a `vcv-apply` thread.
   - If the save fails, return and change nothing.
   - If the stop is refused, report "could not restart, try again" and do not start a second listener.
   - Refuse the apply when `_closed` is set.
   - Disable Save while an apply runs.
5. After every apply (paused or listening), write the saved commands into `self.commands` under `_run_lock`. The Status tab then agrees with the file (L19).
   - The never-started `NO_COMMANDS` pin (`tests/test_window.py:128-136`) stays green.
   - Add a test: Save while paused, then the Status tab rows show the new commands.
6. The model is keyed by `model_path`. The editor never changes `model_path` or `mic_device`, and it keeps every other field of `Settings` as loaded.
7. Write the four lessons in the result as proposed. The Architect adds them to the ledger.

Recommendation: let the builder start, with corrections 1 and 2 as the most important. Without them, `test_app.py:79` fails and a broken `settings.json` can be lost.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — does it fix the item?

**Editor: PASS.** The feature is real and complete: `CTkTabview` with Status/Commands (`window.py:225`), inline form with Save/Cancel (`window.py:296-388`), live validation via variable traces (`window.py:380-388`, `_update_form` :494), one public `settings.validate_command` built from `_phrase_problem/_hotkey_problem/_confidence_problem/_cooldown_problem/_duplicate_problem` (`settings.py:123-145`) with `load()` unchanged (the duplicate message is byte-identical, `settings.py:180`), one public `unknown_words` used by both listener and editor (`listener.py:67`, `listener.py:185`, `window.py:63,489`), atomic save + stop/start under one `_toggle_lock` on `vcv-apply` (`controller.py:376-414`), refused stop → `RESTART_MESSAGE`, paused → save only, `_closed` refused, Save disabled while applying, `self.commands` updated after every apply. A real click on the segmented button does reach `_on_tab_changed` (verified by running the real widget: `tabs._segmented_button.set("Commands", from_button_callback=True)` → tab switched, `ensure_editor_ready` called, 1 row rendered; the CTk source and the `tabs.set()` docstring claim both hold).

**Thread budget: FAIL.** The binding design says "the main thread must never block > 100 ms on a model load". `_start_locked` loads the model itself via `_load_model` (`controller.py:188`) and never sets `_model_thread`; `_start_model_load` guards only on `_model_thread` and then takes `_model_lock` unconditionally (`controller.py:330-334`), while `_load_model` holds that lock across `Model(...)` (`controller.py:358-367`). The window calls `ensure_editor_ready()` on the Tk thread (`window.py:403`), so opening the Commands tab while the first start is loading the model blocks Tk and **also constructs a second Model** (the unconditional reset at `controller.py:335-339` makes the background thread load again; the listener keeps M1, the editor gets M2 — contradicting "ONE model shared").

Measured (real model, scratch scripts in OS temp, fake listener so no mic):
- clean, warm: **0.94 ms**; clean, cold (keyboard init): 149 ms
- start's load in flight when the tab opens: **421–517 ms** blocked on the caller thread (the Tk thread), and `Model(...)` constructed **2×**, `listener.model is controller.model` → **False**.

Repro is a 0.5 s window at startup (`--show`, or tray→Open→Commands fast) — narrow but real, and it is exactly the path the builder's own docstring (`controller.py:322-329`, "a caller must never WAIT") claims is impossible.

## Tests run
- `py -3 -m pytest -q` → **120 passed** (repeat runs; earlier two runs failed on an unchanged test, see below).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **12 passed**.
- `py -3 -m pytest -q tests/test_settings.py tests/test_window.py` → **53 passed** (v0-02 rules and the `NO_COMMANDS`/v0-05 pins unchanged).
- Pre-fix tree (`git worktree` at 47eceec, removed): `pytest -q` → **108 passed**.
- Fail-before file: the REG test fails pre-fix as a plain assertion ("the commands editor is not built yet") and passes after; it targets the item (real window, real file, real listener, asserts file contents and B's hotkey fires). All 12 new tests reach `require_editor`, so each has the same pre-fix mode — no vacuous pass.

Flake to watch (not blocking): 2 of 7 full-suite runs failed `tests/test_tray.py::test_tray_follows_a_listener_that_ends_on_its_own` (unchanged test, 5 s wall clock for a 2.76 s WAV; pre-fix suite green, not reproducible now — likely CPU load while the new module's ~20 s of extra decoding runs). Thin timeouts, not a logic break.

## Test-quality note
Tests drive real widgets/vars, the real model, real WAVs, real settings files; fakes are seams that model their contract (stuck run, sender, disk-error on `json.dump`). Gaps: no test covers the new `vcv-start` thread in `app.py` (both `test_app.py` cases use `start_listening=False`), and nothing pins the main-thread budget, which is why the race above slipped through. `show_commands_tab()` bypasses the real segmented-button callback (verified equivalent by hand, but not pinned). Tray/status agreement after a **listening** apply is only `window.status_text == controller.status_text`, no tray-title/chip assertion (L19).

## Q2 findings
- **major** — model-load race above: Tk blocked 421–517 ms (design: never >100 ms), second `Model` built, editor and listener use different model objects (`controller.py:188`, `330-339`, `358-367`; `window.py:403`).
- **minor** — `check_model` never cancels an existing `_poll_job` (`window.py:668-678`), and with a broken settings file no load ever starts (`controller.py:305-308`), so `model is None and model_error is None` forever: every Commands-tab select adds another 200 ms timer chain.
- **minor** — `editor_notice_label` can stay stale after Cancel following a failed apply: the notice is built after the early return at `window.py:417`, and `form_cancel_clicked` clears `apply_message` without resetting `_editor_key`.
- **minor** — a model-load failure is cached forever (`_model_loaded = True` in `finally`, `controller.py:372`); a later `Listener.run()` retry (model=None, `controller.py:189-194`) can succeed while the editor keeps "the model could not be loaded" and Save disabled until restart.
- **minor** — after a refused stop, a retry Save sees `listening is False` (set by `_stop_locked`) and reports success while the old run keeps firing the old commands.
- **minor** — `controller.py` docstring "no code takes [_model_lock] while holding another lock" is false (`_start_locked` holds `_toggle_lock` in `_load_model`); no deadlock (no cycle), doc only.
- Scope/deps: only the 8 declared files, no weakened tests, no CLAUDE.md/.forge edits, no new deps.

## LESSONS PROPOSED
- A lazy "load once" helper must register its in-flight work on EVERY entry path: `_start_model_load` keyed on `_model_thread`, but `_start_locked` loaded via `_load_model`, so the Tk thread waited 421 ms on `_model_lock` and a second `Model` was built. Pin a Tk-thread budget with the load already in flight, not only the idle path.
- [runner] Fail-before covered only `-k EDITOR_REG`; verify per test that a sibling test cannot pass pre-fix (here all 12 share `require_editor`, so it holds).

VERDICT: REJECT: major — model-load race blocks the Tk thread 421+ ms (design cap 100 ms) and builds a second Vosk Model, so editor and listener do not share the one model.

Reason: audit REJECT: controller.py:322-344 blocks the Tk thread 347-569 ms on a model load already running on vcv-start and loads the model twice (item requires <=100 ms and ONE model); no test covers it