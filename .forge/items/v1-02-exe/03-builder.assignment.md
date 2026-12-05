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

ITEM: v1-02 exe — a PyInstaller one-folder build of the tray app (`VoiceCommands.exe`, no console) with the Vosk model beside it, a build script, and a `--self-test` that proves the frozen app loads every part without opening the mic or showing a window
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.2 + Design intake I8 ("also do the exe you have approval"), I9 ("everything moves to the exe"), I10 (model bundled, per-user app layout, "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only through Python (`Start.bat` → `pyw -3 app.py`) and needs Python + 6 pip packages on the PC. The user
approved an .exe build (roadmap v1.2, one-folder).

FACTS (measured by the Architect, 2026-12-05):
- PyInstaller 6.22.3 is installed --user: run it as `py -3 -m PyInstaller` (its Scripts folder is not on PATH).
- vosk ships native DLLs in its package folder: `libvosk.dll`, `libgcc_s_seh-1.dll`, `libstdc++-6.dll`,
  `libwinpthread-1.dll` (`%APPDATA%\Python\Python312\site-packages\vosk\`), loaded through `vosk_cffi.py`.
- sounddevice loads PortAudio from `site-packages\_sounddevice_data\`.
- customtkinter needs its theme/asset data files at runtime.
- The model folder `vosk-model-small-en-us-0.15/` is 68 MB, gitignored, and protected (never modified).
- `MODEL_PATH = "vosk-model-small-en-us-0.15"` is RELATIVE to the current working directory (listener.py, settings.py);
  Start.bat `cd`s to the repo, but an .exe started from a shortcut or autostart may have another cwd.

SCOPE:
1. Model path base: a relative `model_path` resolves against the APP folder — the folder of the .exe when frozen
   (`sys.frozen` / `sys.executable`), else the folder of the source files — never the cwd. One small public helper
   (e.g. `listener.app_dir()` / `resolve_model_path(path)`); absolute paths are used as they are. Behaviour from
   source with Start.bat stays identical.
2. `app.py --self-test [--settings <path>]`: imports every module, loads settings (from the given path, else the
   default; never writes the real APPDATA file when a path is given), loads the Vosk model through the resolver,
   builds a KaldiRecognizer with the command grammar, lists input devices with `sounddevice.query_devices()` (opens NO
   stream), creates and destroys a WITHDRAWN CustomTkinter root (nothing appears on screen), imports pystray and builds
   an icon image (no `run()`), then exits 0 and writes a short report (each check OK/FAIL + error) to stdout AND to a
   file given by `--report <path>` (a windowed .exe has no console). It runs BEFORE the single-instance lock, so it
   works while the user's tray app holds the lock. Any failure → exit 1.
3. Build: `build_exe.py` (or a `.spec` file + a tiny `build_exe.bat`) that runs PyInstaller one-folder, windowed (no
   console), name `VoiceCommands`, collecting the vosk DLLs, `_sounddevice_data`, customtkinter data, and copying the
   model folder next to the .exe in `dist/VoiceCommands/` (copy, never move or modify the source model). Cite the
   PyInstaller docs for every option used (`--onedir`, `--windowed`/`--noconsole`, `--collect-all` / `--add-binary` /
   `--add-data`, `--name`).
4. `.gitignore`: `build/`, `dist/`, `*.spec` only if the spec is generated (a hand-written spec is committed).
5. README section in `BUILD.md` (new file): how to build, where the output is, size, how to run the self-test.

TESTS (fast suite stays fast):
- model path resolver: relative path from source → repo folder; frozen (monkeypatch `sys.frozen` + a fake
  `sys.executable` path in tmp_path) → that folder; absolute path unchanged; cwd elsewhere (monkeypatch.chdir to
  tmp_path) still finds the repo model from source;
- `py -3 app.py --self-test --settings <tmp> --report <tmp>` from source → exit 0, every check OK, no window shown,
  no real APPDATA write, works while another process holds the lock (take the lock in the test with a unique name or
  rely on the user's running app — do not assume either: test both orders with a test-unique lock name if the lock
  name is injectable, else state why);
- a slow BUILD test, marked `@pytest.mark.slow` and skipped by default (`-m "not slow"` default via pytest.ini, or an
  env switch `VCV_BUILD_TEST=1`): runs the build into a tmp dist folder, then runs the built
  `VoiceCommands.exe --self-test --settings <tmp> --report <tmp>` → exit 0, all checks OK. The builder RUNS this slow
  test once and pastes its output + build size + time into the result;
- REGRESSION: the "cwd elsewhere still finds the model" test (pre-fix resolves against the cwd).

OUT OF SCOPE: switching the autostart VBS or Start.bat to the .exe (the user decides later), an installer, code
signing, one-file mode, icons beyond the generated tray image, recognition changes, `vosk-model-small-en-us-0.15/`
(protected: copy only).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (PyInstaller is
installed).

RULES (L27–L30): never show a window or dialog on the user's desktop (the self-test root stays withdrawn; never start
the built .exe without `--self-test`); never open the real mic or send real keys; never touch the real APPDATA
settings; the user's tray app runs and holds the lock — never start app.py or the .exe in normal mode; delete every
tmp build folder the tests create; the repo's `dist/` and `build/` may exist only if gitignored.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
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
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L32 `AppController._toggle_lock` is non-reentrant: compose start/stop with `_stop_locked`/`_start_locked`, never
  nest the public methods (deadlock). `settings.save()` uses one fixed `.tmp` name: serialise saves. (v1-01a)
- L33 Tk finalizers: `tkinter.font.Font.__del__` makes a Tcl call on whichever thread runs GC — collect widget garbage
  on the main thread after destroying widgets. `CTkSlider.set()` does not run its command. (v1-01a)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)
- L36 A measured number in a result names its conditions (model loaded? listening? cold/warm). Never use
  `start`/GUI or a real Start.bat run in a role (old L27/L29, archived). (spot check v0-05)
- L37 Audio on this PC: only MME (and DirectSound) accept 16000 Hz/1 ch/int16; WASAPI and WDM-KS refuse. MME cuts
  device names to 31 chars; one mic appears on 4 host APIs, so look names up on MME only. `import sounddevice` costs
  ~237 ms (Pa_Initialize) — never import it lazily in a Tk callback. Hot-plug needs `sd._terminate()`+`_initialize()`
  with no open stream. (v1-01b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)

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

Investigation complete (repo untouched — `git status --porcelain` identical before/after; all builds in OS temp).

ITEM / TIER
v1-02-exe — PyInstaller one-folder tray build, bundled model, `--self-test`. KIND code. TIER 1.

SYMPTOM
Not a defect; capability gap, as stated. Three measured pieces of the gap:
- `cd /tmp/vcv-cwd-probe && py -3 -c "Model('vosk-model-small-en-us-0.15')"` → `ERROR (VoskAPI:Model():model.cc:122) Folder 'vosk-model-small-en-us-0.15' does not contain model files` + `FAILED Exception Failed to create a model`. A foreign cwd cannot find the repo model.
- `py -3 app.py --self-test --settings … --report …` → `app.py: error: unrecognized arguments`, **exit 2** (measured in the repo).
- No `build_exe.py`, no `BUILD.md`, no `build/`/`dist/` in `.gitignore` (`cat .gitignore`), no `pytest.ini`.

ROOT CAUSE
Claim A — the model folder is resolved against the **cwd**, at two Model() call sites (MEASURED):
- `listener.py:203` `self.model_path = model_path` → `listener.py:210` `Model(self.model_path)` (console wrapper `discord_clip_voice.py:32` and any production start reach this);
- `controller.py:359` `model = Model(model_path)` (`_load_model_in_background`, the tray app's shared model).
  `Listener(MODEL_PATH).model_path` is the literal `'vosk-model-small-en-us-0.15'`, `os.path.isdir(...)` False from a tmp cwd (measured). `MODEL_PATH` is `listener.py:56`; `settings.py:49/209` keep it relative (and `window.py:724` writes `state["model_path"]` back on Save — so resolution must NOT happen in `settings.load()`).
Claim B — no self-test surface: `app.py:96-102` has `--paused`/`--show` only; `app.py:40-42` takes `InstanceLock` as its first act (self-test must branch above it).
Claim C — the build is feasible and its size/needs are now known (MEASURED, scratch probe in temp, real Vosk model + DLLs, `--onedir --console --collect-all vosk`): frozen run → `import vosk`, `Model` 0.46 s, KaldiRecognizer grammar, `sd.query_devices()` 39, withdrawn CTk root `mapped=0`, pystray icon image → **ALL OK, exit 0**. `--add-data "marker.txt;."` lands in `_internal/marker.txt` (NOT next to the exe), so the model must be copy-tree'd after the build. `pyinstaller-hooks-contrib` already ships `hook-sounddevice.py` (collects `_sounddevice_data/portaudio-binaries`, 2.0 MB frozen), `hook-customtkinter.py`, `hook-pystray.py`. Untrimmed dist 267 MB (`vosk/` 52 MB: `libvosk.dll` 26 MB + `libstdc++-6.dll` 26 MB), cold build 2 m 18 s, because `vosk/__init__.py` imports `tqdm` → `tqdm.std → pandas` (graph edge measured) → scipy/matplotlib/fsspec/pydantic. With `--exclude-module pandas numpy scipy matplotlib pytest _pytest fsspec pydantic pydantic_core jinja2 pygments`: **112 MB**, 25 s warm, frozen probe still ALL OK; +68 MB model = 179 MB. A windowed exe has `sys.stdout = None`, and `print()` with stdout None is a silent no-op (measured: no output, no exception).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: add `os`/`sys`; public `app_dir()` (frozen via `getattr(sys,"frozen",False)` → `dirname(abspath(sys.executable))`, else `dirname(abspath(__file__))`) and `resolve_model_path(path)` (`isabs` → unchanged, else join with `app_dir()`). Call it at `listener.py:203` (assign `self.model_path = resolve_model_path(model_path)`) **and** `controller.py:359` (`Model(resolve_model_path(model_path))`). Leave `settings.load()`/`Settings.model_path` as stored.
- New `self_test.py`: `run_self_test(settings_path=None, report_path=None) -> int`; checks imports, `settings.load` (given path only), model via the resolver, `KaldiRecognizer` with `<active phrases> + ["[unk]"]`, `sd.query_devices()` (no stream), withdrawn `customtkinter.CTk` (`winfo_ismapped()` 0, then `destroy()` + `gc.collect()` — L33), `pystray` icon from `tray.icon_image` (never `run()`); one `OK <name>` / `FAIL <name>: <err>` line each, final `RESULT: ok|failed`, report written to the file even on failure, `print` guarded by `sys.stdout is not None`, exit 1 on any failure.
- `app.py`: `main(..., self_test=False, settings_path=None, report_path=None)` with the branch **above** `app.py:42` (`InstanceLock`), `--self-test/--settings/--report` in `_parse_args`; import `self_test` lazily inside the branch (avoid the `app`↔`self_test` cycle). PyInstaller options to cite in `build_exe.py`: `--onedir`, `--windowed`, `--name`, `--collect-all`, `--exclude-module`, `--distpath/--workpath/--specpath` (all `https://pyinstaller.org/en/stable/usage.html#cmdoption-*`), `sys.frozen`/`sys.executable` (`https://pyinstaller.org/en/stable/runtime-information.html`), docs note that onedir content lives in `_internal/` in 6.x.
- `build_exe.py` (new): `subprocess.run([sys.executable, "-m", "PyInstaller", …])` (`--noconfirm --clean --onedir --windowed --name VoiceCommands --collect-all vosk` + the measured `--exclude-module` list + `--dist`/`--work` overrides for the tmp build), then `shutil.copytree` the model into `dist/VoiceCommands/` (copy only). `.gitignore` += `build/`, `dist/`; `pytest.ini` registers `slow`.
- REGRESSION: `tests/test_model_path.py::test_listener_model_path_is_the_app_folder_REG` — `monkeypatch.chdir(tmp_path)`; `Listener(model_path=MODEL_PATH).model_path == str(REPO_ROOT/MODEL_PATH)` (pre-fix returns the relative string → plain assertion failure, no model load, worktree-safe). Functional proof of "finds it": `tests/test_self_test.py::test_cli_self_test_runs_from_a_foreign_cwd` (`sys.executable app.py --self-test --settings <tmp> --report <tmp>`, `cwd=tmp_path`, `env APPDATA=<tmp>` → exit 0, no `FAIL`, model check OK, no `VoiceCommands` dir under the tmp APPDATA). Lock ordering: `test_self_test_runs_before_the_lock` — both orders with `unique_lock_name` (free, then held): `assert "self_test" in inspect.signature(app.main).parameters` first, then `app.main(self_test=True, lock_name=…, settings_path=…, report_path=…)` → 0, report exists, no "already running". `test_frozen_self_test` marked `slow` + `skipif(os.environ.get("VCV_BUILD_TEST")!="1")`, plain `skip` pre-fix. Run: `py -3 -m pytest -q` (builder also once with `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`).
- Must stay green: `tests/test_model_path.py tests/test_listener.py tests/test_controller.py tests/test_commands_editor.py` (patches `controller.Model`, asserts call COUNT only), `tests/test_app.py tests/test_lock.py tests/test_settings.py`, then the full 152.

ALTERNATIVES CONSIDERED
- Resolve once in `settings.load()`: rejected — the editor's Save (`window.py:724`) round-trips `state["model_path"]`, so settings.json would gain an absolute path (exe folder frozen into the user's file, and the source checkout and the exe would fight over it).
- Resolve only at the Model() call sites, leaving `Listener.model_path` raw: rejected — the only fail-before-safe proof would be a real model load, and the runner's worktree has no model (the test would skip ⇒ vacuous).
- Ship the model with `--add-data "vosk-model-small-en-us-0.15;vosk-model-small-en-us-0.15"`: rejected by measurement — it lands in `_internal/`, not beside the .exe (`dist4/Probe4/_internal/marker.txt`).

RISK / BLAST RADIUS
`Listener.model_path` becomes absolute (only `run()` reads it; the controller's cache keys on `config.model_path`, unaffected). `app.main`/`_parse_args` gain defaulted kwargs/flags only — `test_app.py`/`test_lock.py` call sites stay valid. Settings must keep the relative `model_path` on disk. New `pytest.ini` changes nothing in default collection (the slow test is env-gated). Must NOT change: recognition (grammar/confidence/cooldown/cooldown-per-command), `vosk-model-small-en-us-0.15/` (copy only), the mutex name, Start.bat/the VBS (out of scope), one-file mode.

QUESTION FOR ARCHITECT
Ship the trimmed build (measured 179 MB total, frozen probe ALL OK) or the plain one (measured 335 MB, same behaviour)? My recommendation: trimmed, because the builder's slow build test re-verifies the frozen exe end-to-end; if any check fails there, drop the exclusion list.

## LESSONS PROPOSED
- PyInstaller 6 onedir: `--add-data "src;."` lands in `_internal/`, never beside the .exe (measured `dist4/Probe4/_internal/marker.txt`) — the Vosk model needs a post-build `copytree`.
- `--collect-all vosk` alone gives 267 MB because `vosk/__init__.py` imports `tqdm`, whose `std` imports pandas (graph edge `tqdm.std -> pandas`), dragging scipy/matplotlib/fsspec/pydantic; excluding pandas/numpy/scipy/matplotlib → 112 MB and the frozen probe still loads the model, builds the grammar, lists devices, creates a withdrawn CTk root and a pystray image.
- No flags are needed for sounddevice/customtkinter/pystray: pyinstaller-hooks-contrib ships `hook-sounddevice.py` (collects `_sounddevice_data/portaudio-binaries`, 2.0 MB frozen), `hook-customtkinter.py`, `hook-pystray.py` (measured paths).
- vosk's native DLLs work frozen because `open_dll()` loads from `dirname(vosk.__file__)` (vosk/__init__.py:22-31) and `--collect-all vosk` puts `libvosk.dll` + libstdc++/libgcc/libwinpthread in `_internal/vosk/`.
- A `--windowed` exe has `sys.stdout = None` and `print()` is a silent no-op there (measured): the self-test's only real evidence is its `--report` file.
- `[runner]` A new test file that imports a NEW product module fails collection (a load error) in the fail-before worktree; assert `inspect.signature`/`getattr` inside the test body instead, so the pre-fix failure stays an assertion.

## Gate 1 decision (Architect)

APPROVE — ship the trimmed build (179 MB). If the slow frozen self-test fails with the exclusion list, remove the list and report the size.

Notes for the builder (the scope does not change):
- Write `BUILD.md` (scope item 5). The plan section leaves it out. Include the build steps, output path, measured size and build time, and how to run the self-test.
- Add all the resolver tests from the item, not only the regression test:
  - relative path from source → repo folder
  - frozen (monkeypatch `sys.frozen` and a fake `sys.executable` in tmp_path) → that folder
  - absolute path → unchanged
- In the self-test import check, import each product module explicitly: `listener`, `settings`, `controller`, `tray`, `window`, `instance_lock`, `keyboard`. A lazy import that PyInstaller misses then fails the self-test, not the user's app. Do not install keyboard hooks and do not send keys.
- The self-test must not write settings when no `--settings` path is given. Load only; never create `%APPDATA%\VoiceCommands`.
- Keep `settings.json` `model_path` relative on disk. Resolve only in `Listener.__init__` and `controller._load_model_in_background`, as planned.
- Copy the model into the tmp dist with `copytree`. Never move or change the source model. Delete every tmp build and dist folder in a `finally` block.
- Run the slow test once: `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`. Paste the output, dist size and build time into the result.
- Cite the PyInstaller docs URL for each option in `build_exe.py`, as the plan lists.
- Put the CLAUDE.md wording (files list: `build_exe.py`, `self_test.py`, `BUILD.md`, `--self-test`) under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder now with these notes, and check the slow-test output and `BUILD.md` at gate 2.