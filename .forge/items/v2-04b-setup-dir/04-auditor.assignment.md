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

ITEM: v2-04b setup dir — `py -3 build_installer.py` with no options must write the setup to `dist\`, not into the app folder `dist\VoiceCommands\`
TIER: 0
KIND: code
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, at 680ad35):
`py -3 build_installer.py` printed `built: ...\dist\VoiceCommands\VoiceCommandsSetup-2.0.0.exe`. Spec (v2-00 item
DESIGN 3, `build_installer.py:2,11` docstring, `installer\VoiceCommands.iss:89` default OutputDir `..\dist`) says
`dist\VoiceCommandsSetup-<version>.exe`. Root cause: `build_installer.py` `main()`:
`setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir` — `exe` is
`dist\VoiceCommands\VoiceCommands.exe`, so its dirname is the APP folder; the `--setup-dir` help says "default: the
--dist folder". The slow test passes `--setup-dir`/`output_dir` explicitly, so the default path was never exercised.
Risk: a setup inside the folder ISCC packages (`Source: "{#SourceDir}\*"`) can be swept into a later setup.

SCOPE:
1. The default setup dir = the folder that CONTAINS the app folder (the `--dist` folder; `dist\` by default):
   `os.path.dirname(os.path.dirname(exe))`, or reuse build_exe's resolved dist dir — whichever is explicit and clear.
2. A fast test of `main()`'s argument wiring WITHOUT building: monkeypatch `build_exe.build` to return a fake exe path
   under tmp_path and `build_installer`/`find_iscc` to record their arguments; assert `output_dir` is the parent of the
   app folder and `source_dir` is the app folder, for both the default and an explicit `--dist`.
3. The slow test (if it can) also covers the default setup location; otherwise state why not.

REGRESSION: the main()-wiring test (pre-fix gives the app folder as output_dir).
OUT OF SCOPE: everything else. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install software, never run the
setup on the real system, never touch the user's running app. Run pytest with `-rf`; mutations print that they applied.

## Builder diff (a072f03f6442198c08d08ca99579b64b07c2739f..4af793674854e2e80089a00085fbc39ce184f3e0)

```
diff --git a/build_installer.py b/build_installer.py
index 49729d7..8b26cb3 100644
--- a/build_installer.py
+++ b/build_installer.py
@@ -121,9 +121,11 @@ def main(argv=None):
 
     exe = build_exe.build(options.dist, options.work, options.spec, options.model,
                           options.entry)
-    setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir
+    app_dir = os.path.dirname(exe)        # what ISCC packs (Source: {#SourceDir}\*)
+    setup_dir = (os.path.dirname(app_dir) if options.setup_dir is None
+                 else options.setup_dir)
     path = build_installer(exe=exe, iscc=find_iscc(options.iscc),
-                           source_dir=os.path.dirname(exe), output_dir=setup_dir)
+                           source_dir=app_dir, output_dir=setup_dir)
     size = os.path.getsize(path) / (1024 * 1024)
     print(f"built: {path}")
     print(f"size: {size:.0f} MB")
diff --git a/tests/test_installer.py b/tests/test_installer.py
index 46a636b..622129a 100644
--- a/tests/test_installer.py
+++ b/tests/test_installer.py
@@ -171,6 +171,67 @@ def test_one_version_in_version_py_the_iscc_call_and_the_report(tmp_path):
     assert "RESULT: ok" in report
 
 
+# ---- main()'s wiring, without a build ---------------------------------------
+def fake_main_builds(tmp_path, monkeypatch):
+    """Replace main()'s build + ISCC with recorders; returns (installer, calls).
+
+    `build_exe.build` is faked (a real one runs PyInstaller), `find_iscc` returns
+    a string (no Inno Setup needed) and `build_installer.build_installer` writes a
+    stub setup file, because main() calls os.path.getsize on its return value.
+    """
+    installer = app_helpers.tray_module("build_installer")
+    calls = []
+
+    def fake_build(dist=None, work=None, spec=None, model=None, entry=None):
+        root = Path(dist) if dist is not None else tmp_path / "dist"
+        app_dir = root / build_exe.NAME
+        app_dir.mkdir(parents=True, exist_ok=True)
+        exe = app_dir / (build_exe.NAME + ".exe")
+        exe.write_bytes(b"MZ")
+        return str(exe)
+
+    def fake_installer(exe=None, iscc=None, version=None, source_dir=None,
+                       output_dir=None, output_base=None, defines=None):
+        calls.append({"exe": exe, "source_dir": source_dir,
+                      "output_dir": output_dir})
+        base = (f"{build_exe.NAME}Setup-{version}" if output_base is None
+                else output_base)
+        os.makedirs(output_dir, exist_ok=True)
+        path = os.path.join(output_dir, base + ".exe")
+        Path(path).write_bytes(b"setup")
+        return path
+
+    monkeypatch.setattr(build_exe, "build", fake_build)
+    monkeypatch.setattr(installer, "build_installer", fake_installer)
+    monkeypatch.setattr(installer, "find_iscc", lambda explicit=None: "ISCC.exe")
+    return installer, calls
+
+
+# REGRESSION: v2-04b -- no-option main() put the setup in the app folder
+# (ISCC packs SourceDir\* recursively, so the next setup would sweep it in).
+def test_main_writes_the_setup_beside_the_app_folder_V204B_REG(tmp_path,
+                                                               monkeypatch):
+    """The setup goes into the --dist folder; the app folder stays the SOURCE."""
+    installer, calls = fake_main_builds(tmp_path, monkeypatch)
+
+    assert installer.main([]) == 0
+    default = calls[-1]
+    assert default["output_dir"] == str(tmp_path / "dist")
+    assert default["source_dir"] == str(tmp_path / "dist" / build_exe.NAME)
+
+    # An explicit --dist: the setup sits beside ITS app folder, not inside it.
+    assert installer.main(["--dist", str(tmp_path / "other")]) == 0
+    other = calls[-1]
+    assert other["output_dir"] == str(tmp_path / "other")
+    assert other["source_dir"] == str(tmp_path / "other" / build_exe.NAME)
+
+    # --setup-dir still wins outright; the source is untouched.
+    assert installer.main(["--setup-dir", str(tmp_path / "out")]) == 0
+    explicit = calls[-1]
+    assert explicit["output_dir"] == str(tmp_path / "out")
+    assert explicit["source_dir"] == str(tmp_path / "dist" / build_exe.NAME)
+
+
 # ---- the silent install / uninstall (slow) ---------------------------------
 def run_key_values():
     """The real HKCU Run key's (name, data) pairs -- READ only."""
```

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `03-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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