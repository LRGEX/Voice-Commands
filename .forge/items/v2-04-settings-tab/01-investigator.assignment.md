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

ITEM: v2-04 Settings tab — the designed Settings tab: Microphone card (device select + refresh + test level meter), General card (Start with Windows, Sound on trigger, Appearance Dark/Light/System), About card (version, speech model, settings file + Open), and the tray menu in the designed order
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings`, `.set`, `.seg`, `.kv` and the tray menu mock `renderTray` (user: "everything approved", ledger I13) + Roadmap v2.4 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Settings frame (window.py `_build_settings` ~743) holds the v1-01b microphone section, the Start with Windows
switch and the v2-01 theme control, laid out plainly. The design adds a test meter, "Sound on trigger", an About card,
and orders the tray menu: status line, separator, Open window (default, bold), Listening ✓, Start with Windows ✓,
separator, Exit (tray.py `_menu` ~121 has a different order and no separators).

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`):
1. Microphone card ("MICROPHONE"): a device `CTkOptionMenu` (the existing MME list + "Windows default", the saved-but-
   missing "(not connected)" entry, Apply on change through the existing ONE apply path, L18/L32) + a refresh icon
   button (the existing Refresh path); below it the SAME level meter as the Activity tab (v2-02 latest-level read,
   polled only while this tab is visible) and the help "Speak to test. The bar should move; the app listens only for
   your phrases."
2. General card ("GENERAL"), rows with a title + subtitle and a switch/segmented control on the right:
   - "Start with Windows" / "Runs in the tray after you sign in" — the existing autostart switch (disabled from source
     with its reason, v1-03).
   - "Sound on trigger" / "A short click when a command fires" — NEW setting `sound_on_trigger: bool` in settings.json
     (default false; invalid → default + error, the settings.py pattern; old files load as false). When on, a FIRED
     command plays a short click ASYNCHRONOUSLY — the listener thread must never wait for sound (use `winsound.PlaySound`
     with `SND_ASYNC | SND_MEMORY` and an in-memory WAV of ~30 ms generated once with the stdlib `wave`/`array`, or an
     equally non-blocking stdlib call; cite the docs; numpy is excluded from the build, L49). Playing happens in the
     controller's event handling for `triggered`, never in the listener's recognition path; ignored events play nothing.
   - "Appearance" — the existing Dark/Light/System segmented control.
3. About card ("ABOUT"): Version (`version.VERSION`), Speech model ("vosk-model-small-en-us-0.15 · offline"), Settings
   file (the real path, ellipsized, full path on hover if CTk allows) + an "Open" link that opens the settings FOLDER
   in Explorer via an INJECTED opener (default `os.startfile(folder)`; cite the docs). Tests never open Explorer (L27).
4. Tray menu (tray.py): status line (disabled), separator, "Open window" (default), "Listening" ✓, "Start with Windows"
   ✓ (enabled only when available), separator, "Exit" — `pystray.Menu.SEPARATOR` (cite the source). Keep every existing
   tray behaviour and test (state which lines changed).

SCOPE: `window.py` (Settings frame), `tray.py` (menu order/separators), `settings.py` (sound_on_trigger),
`controller.py` (play on triggered), a small `sounds.py` if useful, tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; real Listener on WAV
fixtures with an injected sender; an INJECTED sound player that records calls — no real sound in tests; test-only
lock/quit names; all lessons):
- settings: `sound_on_trigger` default false, round trip, invalid value → false + one error, old file → false;
- sound: switch on → a fired WAV calls the player exactly once; cooldown/low-confidence → no call; switch off → no
  call; the player is called off the listener thread's recognition path and never blocks it (a player that sleeps
  2 s does not delay the next recognition result — measure); the generated click is a valid WAV (parse with `wave`);
- Settings tab: the 3 cards with the designed titles/subtitles; version text == `version.VERSION`; the settings path
  shown == the controller's settings path; Open calls the injected opener with the FOLDER;
- level meter in Settings moves only while the Settings tab is visible (poll count);
- mic select/refresh/apply keep their v1-01b behaviour (existing tests pass, moved not weakened);
- tray: the menu items in the designed order with 2 separators; Open window is the default; checks follow the
  controller;
- REGRESSION: the sound-on-fired test (pre-fix has no sound setting).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: Activity and Commands tabs, the level-meter block size (open question to the user), recognition
changes, the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player and Explorer opener (both are the user's
desktop: L27); cite docs or installed source lines for every NEW external API call; only the main thread touches Tk
(L22); never open the real mic, send real keys, play real sound, open Explorer, show a window, or touch the user's real
app, settings, Run value or install (L42, L46); mutations print that they applied; run pytest with `-rf` and report
any failing test BY NAME.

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