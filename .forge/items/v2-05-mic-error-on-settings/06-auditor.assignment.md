# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (fbabc99c0f74e4783891a03c8d008797f1637f10..2f55ddae1263b12464190f62de1a2e5c0b97535c)

```
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 995ba59..e2155b4 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -457,6 +457,7 @@ def test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab(tmp_path, mod
         assert path.read_bytes() == before
         assert list(tmp_path.glob("*.tmp")) == []
         assert window.form_open is True                    # the form keeps its values
+        assert window.mic_message == ""                     # not the mic's notice
         assert controller.listening is False
         assert written(path)["commands"] == ONE_COMMAND
     finally:
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index ce271a4..837bb8b 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -112,6 +112,12 @@ def require_picker(window):
     return window
 
 
+def open_settings_tab(window):
+    """Click the Settings segment the way a real click does (v2-04)."""
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    return window
+
+
 def pick(window, value):
     """A real dropdown pick (v2-04: the pick IS the apply).
 
@@ -825,3 +831,91 @@ def test_a_pick_while_paused_saves_the_file_and_keeps_it_paused(tmp_path, model,
         assert app_helpers.listener_threads() == []
     finally:
         controller.exit()
+
+
+def test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab(
+        tmp_path, model, windows, monkeypatch):
+    """REGRESSION: MICERR_REG - a refused pick reports ON THE SETTINGS TAB.
+
+    The pick applies through the ONE path with `closes_form=False`, so a save
+    failure used to put its text in `apply_message` -- painted only on the
+    Commands tab -- while `_mic_key` stayed the saved value (unchanged by a
+    failed save), leaving the option menu on the UNSAVED pick: the screen
+    claimed a device the file does not hold.
+    """
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json")          # mic_device: null
+    before = path.read_bytes()
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings_tab(window)
+        require_picker(window)
+        assert window.mic_menu.get() == MIC_DEFAULT
+        assert window.mic_message == ""
+
+        def boom(*args, **kwargs):
+            raise OSError("disk full (injected)")
+
+        monkeypatch.setattr(settings, "save", boom)
+        pick(window, name)                       # the save really runs and fails
+        editor_helpers.wait_for_apply(window, controller)
+
+        expected = "could not save the settings: disk full (injected)"
+        assert window.mic_message == expected
+        assert window.mic_notice_label.cget("text") == expected
+        assert window.mic_menu.get() == MIC_DEFAULT   # the SAVED device, not the pick
+        assert window.apply_message == ""            # nothing was saved on Commands
+        assert path.read_bytes() == before
+        assert controller.listening is False
+        assert controller.snapshot()["state"] == "paused"
+        assert app_helpers.listener_threads() == []
+    finally:
+        controller.exit()
+
+
+def test_a_failed_mic_save_while_listening_does_not_restart_the_run(
+        tmp_path, model, windows, monkeypatch):
+    """A refused pick leaves the one running listener exactly as it was.
+
+    `apply_settings` returns before any stop/start (controller.py:552-555), so
+    the same thread object keeps running and the picker still shows the saved
+    device.
+    """
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json")
+    before = path.read_bytes()
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: len(app_helpers.listener_threads()) == 1)
+        running = app_helpers.listener_threads()[0]
+        open_settings_tab(window)
+        require_picker(window)
+
+        def boom(*args, **kwargs):
+            raise OSError("disk full (injected)")
+
+        monkeypatch.setattr(settings, "save", boom)
+        pick(window, name)
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert window.mic_message == (
+            "could not save the settings: disk full (injected)")
+        assert window.mic_menu.get() == MIC_DEFAULT
+        assert path.read_bytes() == before
+        assert controller.listening is True
+        assert controller.snapshot()["state"] == "listening"
+        threads = app_helpers.listener_threads()
+        assert len(threads) == 1
+        assert threads[0] is running               # never restarted
+    finally:
+        controller.exit()
diff --git a/window.py b/window.py
index f520ef0..087cf1c 100644
--- a/window.py
+++ b/window.py
@@ -313,6 +313,7 @@ class StatusWindow:
         self.mic_message = ""
         self.refreshing = False
         self._apply_closes_form = True   # the form's own Save/Delete closes it
+        self._apply_mic = False          # this apply carried a picker choice
         self._mic_values = {}
         self._mic_key = None
         self._mic_notice = None
@@ -1919,6 +1920,10 @@ class StatusWindow:
                                          sound_on_trigger=state["sound_on_trigger"])
         self.apply_running = True
         self._apply_closes_form = closes_form
+        # Only `mic_apply_clicked` passes a choice (`_KEEP_MIC` is module private),
+        # and the theme/sound switch also apply with closes_form=False, so this
+        # is what tells a picker save's failure apart from theirs (v2-05).
+        self._apply_mic = mic_device is not _KEEP_MIC
         self.apply_message = ""
         self._paint_editor()
         threading.Thread(target=self._apply_worker, args=(new_settings,),
@@ -1936,7 +1941,17 @@ class StatusWindow:
         """On the main thread: show the outcome and repaint the rows."""
         self._assert_main_thread()
         self.apply_running = False
+        from_mic = self._apply_mic
+        self._apply_mic = False
         self.apply_message = "" if ok else (message or "")
+        if not ok and from_mic:
+            # A refused pick reports in the Microphone card, never on the
+            # Commands tab (nothing was saved there); and the pick is NOT in
+            # the file, so clearing the key rebuilds the menu from the SAVED
+            # device (v2-05).
+            self.apply_message = ""
+            self.mic_message = message or ""
+            self._mic_key = None
         if ok:
             self.mic_message = ""          # the previous mic notice is stale now
             if self._apply_closes_form:
@@ -2017,7 +2032,7 @@ class StatusWindow:
 
         A repaint on every drain must NOT rebuild it: that would silently reset a
         half-made choice. The labels that are not device names map back to the
-        setting they display, so Apply can never save a label as a device name.
+        setting they display, so a pick can never save a label as a device name.
         """
         self._assert_main_thread()
         self._set_mic_notice(self.mic_message)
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

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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