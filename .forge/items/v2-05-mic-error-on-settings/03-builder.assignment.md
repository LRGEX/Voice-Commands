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

ITEM: v2-05 A failed microphone save shows its error on the Settings tab and the picker reverts to the saved device
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings` (user I13: locked UI spec) + ledger HANDOFF step 3 (user 2026-12-05: "the minor backlog item")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, found by the v2-04 auditor, `.forge/items/v2-04-settings-tab/06-auditor.result.md` minor 1):
A microphone pick on the Settings tab saves through the ONE apply path (`window.py` `_on_mic_selected` ->
`mic_apply_clicked` -> `_start_apply(..., closes_form=False)`). When that save FAILS (e.g. `settings.save` raises
OSError), `_finish_apply` (~1935) puts the error only in `apply_message`, which is painted only on the Commands tab
(`_render_editor` ~1165, form label ~1559). On the Settings tab:
- `mic_message` stays "" -> the user sees no error;
- `_render_microphone` (~2015) early-returns on the unchanged `_mic_key` (the saved mic did not change), so the
  option menu keeps showing the UNSAVED device: the screen claims a device the file does not hold.
Repro from the auditor: monkeypatch `settings.save` -> OSError, pick "Microsoft Sound Mapper - Input" -> menu shows it,
file still `mic_device: null`, `mic_message == ""`.
The same gap applies to any other save started from the Settings tab through `_start_apply` (check: the sound switch and
theme already have their own messages `SOUND_NOT_SAVED` / `THEME_NOT_SAVED` — confirm they do not use this path).

WANTED (binding):
1. A failed save started by the microphone picker shows its error in the Settings tab's microphone notice
   (`mic_notice_label`, via `mic_message`), with the same text the controller returned.
2. After the failure the picker shows the SAVED device again (force a rebuild, e.g. reset `_mic_key`), never the
   unsaved pick.
3. A failed save from the Commands form keeps its current behaviour (error on the Commands tab; the form stays open).
   Decide by the origin of the apply (the `closes_form` flag or a new explicit origin flag — say which and why).
4. A successful mic save keeps its current behaviour (notice cleared, menu shows the new device).
5. Whether the Commands tab should ALSO show a mic-save error: keep the current behaviour unless the investigator
   finds it misleading there; say what you chose.

SCOPE: `window.py` (apply finish / mic render only), tests (extend `tests/test_mic_picker.py` or the Settings-tab tests).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; failure injected by
monkeypatching the save to raise OSError; no real mic, keys, sound, Explorer or window; all lessons):
- REGRESSION: failed mic pick -> `mic_message` holds the error text, `mic_notice_label` shows it, `mic_menu.get()` ==
  the label of the SAVED device, settings file unchanged. Must fail before the fix.
- failed Commands-form save -> error still on the Commands tab, form still open, `mic_message` unchanged.
- successful mic pick -> notice cleared, menu shows the new device, file holds it (existing tests may cover it: name them).
- the listener state after a failed mic save is unchanged (paused stays paused, listening stays listening) — state what
  `apply_settings` does on a save failure and pin it.

OUT OF SCOPE: recognition, the listener block size / level meter (open user question), the installer, every other tab,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, open Explorer, show a window,
or touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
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
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)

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
v2-05 A failed microphone save shows its error on the Settings tab and the picker reverts to the saved device · TIER 1 (code, risk high)

SYMPTOM            MEASURED (scratch script in %TEMP%, real CTk root + real AppController, tmp settings file, `settings.save` monkeypatched to raise OSError; repo untouched, HEAD fbabc99):
  `py -3 %TEMP%\vcv_repro_mic_error.py` →
    menu shows: 'Windows default'  saved mic_device: None  mic_message before: ''
    --- after the failed save ---
    menu shows: 'Microsoft Sound Mapper - Input'      <-- the UNSAVED pick
    mic_message: ''  mic_notice_label: ''
    apply_message: 'could not save the settings: disk full (injected)'
    file has mic_device? False                                                (exit 0)
  Matches the auditor's minor 1 exactly.

ROOT CAUSE         Two defects on the same failure path (both MEASURED above):
 1. window.py:1939 `self.apply_message = "" if ok else (message or "")` — the failure text goes to ONE sink,
    `apply_message`, which the picker never reads; it is painted only by `_render_editor` (window.py:1165-1166
    `lines.append(self.apply_message)` -> editor_notice_label) and `_update_form` (window.py:1559
    `form_message_label.configure(text=self.apply_message)`) — both on the Commands tab. `_render_microphone`
    (window.py:2022) paints only `self.mic_message`.
 2. window.py:2036 `if key == self._mic_key: return` — the key is `(state["mic_device"], names)` and a FAILED save
    leaves the saved device unchanged, so the picker is never rebuilt; `mic_menu.set(selected)` (window.py:2053)
    is never reached and the option menu keeps the label the user picked (CTk writes it on the pick itself,
    `_dropdown_callback`, ctk_optionmenu.py:365-395).
 Why `closes_form` cannot carry the origin: MEASURED (%TEMP%\vcv_repro_theme_sound.py) — the theme and the sound
 switch also apply with `closes_form=False` (window.py:2665, 2702) and produce their own notices
 (`theme_message: 'the theme was not saved'`, `sound_notice: 'the sound setting was not saved'`); a
 `closes_form=False` failure routed to `mic_message` would mislabel them.
 Controller side, MEASURED by source + repro: controller.py:552-555 returns `(False, "could not save the settings: …")`
 BEFORE any stop/start, so the listener state is untouched on a save failure ("paused stays paused"; and the
 prototype run showed "listening stays listening, same thread").
 Fix prototype (both scratch scripts, no repo edit) satisfies wanted 1-4: menu back to 'Windows default',
 mic_message == the controller's text, apply_message '', file byte-identical; and after a successful pick
 mic_message '' + menu/file hold the new device.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
 - window.py:__init__ (~:315): add `self._apply_mic = False` beside `_apply_closes_form`.
 - window.py:_start_apply (:1903): `self._apply_mic = mic_device is not _KEEP_MIC`. NO call-site change: only
   `mic_apply_clicked` (:2093) passes a mic choice; form/theme/sound all keep `_KEEP_MIC`, and `_KEEP_MIC` is module
   private so it is exactly "this apply carried a picker choice".
 - window.py:_finish_apply (:1935): read+clear the flag; on `ok` keep today's three lines; on `not ok and from_mic`:
   `apply_message = ""`, `mic_message = message or ""`, `_mic_key = None` (rebuilds from `state["mic_device"]`, so a
   RESTART_MESSAGE failure still shows the NEW saved device, never a stale label);
   otherwise (form or any other origin) today's `apply_message = message or ""`.
 - window.py:2015-2020 docstring: it still says the picker "Apply"s; one-line correction (auditor minor 3).
 - Commands tab after a mic failure: I choose "no error there" (`apply_message` stays "") — a bare
   "could not save the settings: …" on a tab where nothing was saved is misleading; the error appears once, on the
   tab that caused it. A Commands-form failure is unchanged (wanted 3).
 - REGRESSION (must fail pre-fix by assertion, MEASURED as the pre-fix values above):
   tests/test_mic_picker.py::test_a_failed_mic_save_shows_its_error_on_the_settings_tab_and_keeps_the_saved_device
   asserts mic_message == "could not save the settings: <injected>", mic_notice_label text == mic_message,
   mic_menu.get() == "Windows default", settings file bytes unchanged, apply_message == "", controller paused.
   A second, listening variant: test_a_failed_mic_save_while_listening_does_not_restart_the_run (one listener
   thread, same thread object, state "listening", menu reverted).
   Extend tests/test_commands_editor.py::test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab
   (:440) with `assert window.mic_message == ""` (guard, passes pre- and post-fix).
   Success side already pinned: test_a_pick_while_paused_saves_the_file_and_keeps_it_paused (file holds it, paused),
   test_apply_while_listening_restarts_one_listener_with_that_microphone (`mic_menu.get() == name`),
   test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it (`mic_message == ""` after a clean apply).
   RUN: `py -3 -m pytest -q tests/test_mic_picker.py -k failed_mic_save -rf`
   widen: `py -3 -m pytest -q tests/test_mic_picker.py tests/test_settings_tab.py tests/test_commands_editor.py -rf`
 - Must stay green (measured baseline: 37 passed in 22.8 s for test_mic_picker.py + test_settings_tab.py):
   test_mic_picker, test_settings_tab, test_commands_editor (shares `_finish_apply`), test_window, test_ui_shell
   (theme apply, shares `_finish_apply`-driven `_render_theme`). Full suite not required (not cross-cutting).

ALTERNATIVES CONSIDERED
 - Explicit `origin="form"|"mic"|"theme"|"sound"` parameter on `_start_apply`: 4 call sites churn for no gain — the
   theme/sound notices already come from their own renderers (window.py:2169-2178, 2705-2717), and only the mic
   origin needs the new sink. Rejected (bigger diff, one more value to keep in sync at 4 places).
 - Have the Settings tab paint `apply_message` (route the error by reading it in `_render_microphone`): rejected —
   one widget with two channels breaks wanted 3 (a failed form save would then paint the mic notice) and still
   leaves `_mic_key` stale, so the menu would keep the unsaved device.
 - `mic_menu.set(<previous label>)` instead of `_mic_key = None`: rejected — the picker must show what the file
   holds; on a restart failure the file already holds the NEW device, so restoring the old label would be a fresh lie.

RISK / BLAST RADIUS
 `_finish_apply` also serves the form Save/Delete, the theme and the sound switch: their branches (`apply_message`,
 `_close_form`, `_paint_editor`, `_dirty = True`) must stay exactly as today. Must NOT change: the no-op guards
 (`_on_mic_selected` :2071-2084), the label->value map (`_mic_values`), the success path (notice cleared, form
 closes on form saves), `mic_message` from a Refresh (`_finish_refresh` :2128). `_mic_key = None` costs one option-menu
 rebuild (<= ~10 values) on the failure path only. No settings/listener code touched; the save failure never stops the run.

QUESTION FOR ARCHITECT
 A theme or sound save that fails also leaves its text in `apply_message` (MEASURED: the Commands tab then shows
 "could not save the settings: …" although nothing was edited there — window.py:1939 with :2665/:2702). Cleaning that
 up is the same one-line rule for two more origins: in scope for this item, or a separate backlog line?

## LESSONS PROPOSED
- A control that moved tabs must carry its ERROR sink with it: `apply_message` is the Commands form's channel and
  only the Commands tab paints it (window.py:1166, 1559), so a mic pick on Settings fails silently
  (measured: `mic_message: ''`, `apply_message: 'could not save the settings: …'`). (v2-05)
- A `_mic_key`-style cache keyed on the SAVED value cannot repaint a REFUSED pick: the key didn't change, so the
  option menu keeps the label CTk already wrote (window.py:2036 vs :2053). A revert must clear the cache key, not
  guess the old label. (v2-05)
- `closes_form=False` does not identify the microphone origin: the theme and the sound switch pass it too and have
  their own notices (window.py:2665, 2702). Use the presence of `mic_device is not _KEEP_MIC` instead. (v2-05)
```

## Gate 1 decision (Architect)

APPROVE — the plan meets wanted 1-5 inside the item scope; the theme/sound question goes to the backlog.

Notes for the builder:
1. **Origin flag:** Use `mic_device is not _KEEP_MIC` as the origin flag. Set it in `_start_apply` and read and clear it in `_finish_apply`. Do not use `closes_form`, because the theme and sound switch also pass `closes_form=False`.
2. **Success path:** Keep the `ok` branch byte-for-byte as today: clear `mic_message`, close the form only when `_apply_closes_form` is set, then `_editor_key = None`, `_paint_editor()` and `_dirty = True`.
3. **Mic failure:** On a failed mic apply, set `mic_message = message or ""`, `apply_message = ""` and `_mic_key = None`. Do not set a remembered label. The rebuild from `state["mic_device"]` must show what the file holds.
4. **Commands tab:** The Commands tab shows no mic-save error. The investigator's reason is accepted: nothing was saved from that tab.
5. **Theme/sound question:** This is out of scope for v2-05. The item scope is "apply finish / mic render only". The Architect adds a backlog line: "a failed theme or sound save also leaves `apply_message` on the Commands tab."
6. **Listening test:** Start the listener the same way `test_apply_while_listening_restarts_one_listener_with_that_microphone` does. Use no real mic and no real keys. Assert one listener thread, the same thread object, and state `"listening"`.
7. **Fail-before proof:** Report the regression test's fail-before by assertion, with the measured pre-fix values. An import or attribute error is not a valid fail-before.
8. **Test runs:** Run the widened radius, then the full suite `py -3 -m pytest -q -rf`. Report any failing test by name. The suite baseline is 262 passed and 2 slow skipped.
9. **Docs:** Put the docstring fix for `_render_microphone` in `window.py`. Put any `CLAUDE.md` wording under "DOCS FOR ARCHITECT". Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Proceed to the builder with notes 1-9. Add the theme/sound line to the ledger backlog at wrap-up.