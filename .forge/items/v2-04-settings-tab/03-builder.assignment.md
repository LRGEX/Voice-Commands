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

## Investigator packet 1

```
ITEM / TIER
v2-04 Settings tab (Microphone / General / About cards + designed tray menu) — Tier 1, KIND code, risk high.

SYMPTOM
Needed, not a defect — measured from source + a green baseline (read-only; `git status --porcelain` unchanged apart from the runner's own files):
- `sed -n 743,828p window.py` → `_build_settings` still builds the v1-01b plain frame: 3 sections ("Microphone", "App", "Appearance"), no About card, no sound row, no meter; its own docstring says "Moved here from the v1 editor (v2-01 item 3)".
- `grep -rn "About\|VERSION\|version\." window.py` → no match; `grep -rn "winsound\|sound_on\|PlaySound" --include=*.py .` → no match.
- `sed -n 121,131p tray.py` → status, Listening, Start with Windows, Open window, Exit (no separators, wrong order vs design/ui-v2.html:506-512).
- `py -3 -m pytest -q tests/test_tray.py tests/test_settings.py` → `47 passed, 1 warning in 3.34s` (the current order/layout is pinned as-is; nothing fails today).

ROOT CAUSE
The Settings tab and the tray menu were never rebuilt for v2: v2-01 only reparented the v1 widgets (window.py:743-757) and tray.py kept the v0-04 order (tray.py:121-131). The gaps that block the design, all MEASURED by source read:
1. No sound path at all: `Settings` (settings.py:47-64) has no field, `_handle` "triggered" (controller.py:612-620) only records history, no sounds module. And the item's suggested call is impossible: winsound docs say "This module does not support playing from a memory image asynchronously, so a combination of this flag and SND_ASYNC will raise RuntimeError" (`C:\Program Files\Python312\Doc\html\library\winsound.html`, SND_MEMORY note; `winsound.SND_MEMORY == 4`, `SND_ASYNC == 1` measured). The blocking `SND_MEMORY` call must therefore run on a worker thread.
2. One meter only: `_render_level` (window.py:2207-2229) writes `self.level_bar`/`self.level_db_label` under the single cache key `"level"`, and `drain()` (window.py:387) polls only `ACTIVITY_TAB` — a Settings copy needs a second poll site and a per-tab cache key, or the copy stays at 0 when the level is unchanged.
3. Settings data is never loaded for the Settings tab: `_on_tab_changed` (window.py:835-846) returns unless `COMMANDS_TAB`, so `ensure_editor_ready` (controller.py:390-404, the only source of `theme`/`editor_state`) and `input_device_names()` never run for Settings; the About card and the picker would be empty.
4. About has no data source: production builds `AppController()` with `settings_path=None` (app.py:106), so there is no path to show; window.py imports neither `os` nor `version`; and CTk 6.0.0 has NO tooltip class (grep `ToolTip` in customtkinter → nothing), so "full path on hover" is impossible — the value must ellipsize by real pixel width (`ui_theme.font` returns a `CTkFont`, which subclasses `tkinter.font.Font` → `.measure`, ctk_font.py:12).
Separators are usable: MEASURED on a real `pystray.Menu` (no icon, no shell): iteration yields `paused, - - - -, Open window(default), Listening, Start with Windows, - - - -, Exit`; interior separators survive and compare by identity with `pystray.Menu.SEPARATOR` (_base.py:607, `_visible_items` :657-691); Windows renders MFT_SEPARATOR (_win32.py:301-305). Head/tail and consecutive separators are dropped.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- settings.py: `sound_on_trigger: bool = DEFAULT_SOUND` + `_sound_problem` (bool only; invalid → False + ONE error), `load` via `data.get("sound_on_trigger", False)` (:218-230), `_as_dict` (:261); a defaulted field keeps old files, the round-trip and the equality tests green.
- sounds.py (new, stdlib): `click_wav()` (wave+array; measured 1004 bytes / 480 frames @16 kHz, built in 0.36 ms), `SoundPlayer.play_click()` = blocking `winsound.PlaySound(wav, SND_MEMORY | SND_NODEFAULT)`. controller.py: `use_sound_player()` seam (tests inject; the default player is real), a `sound_on_trigger` bool set in `_start_locked`/`apply_settings`, and in "triggered" `Thread(target=self._sound.play_click, name="vcv-sound", daemon=True).start()` — never on vcv-listen/vcv-dispatch. self_test.py:43 add "sounds" to `_check_imports`; tests/test_packaging.py:22-30 add sounds.py/sounds (otherwise `import sounds` counts as third-party and that test fails).
- window.py `_build_settings` → the design's 3 cards (reuse `_card`/`_card_label` :647-660): MICROPHONE (option menu + ↻ icon button + a second meter pair via one shared `_build_meter` also used by the Activity card), GENERAL (Start with Windows, Sound on trigger, Appearance — title+subtitle rows with the control right), ABOUT (Version / Speech model / Settings file + Open). Keep `mic_menu`, `mic_refresh_button`, `mic_notice_label`; new: `settings_level_bar/_db_label`, `sound_switch`, `about_version_label/_model_label/_path_label`, `open_settings_button`, `settings_file`; `_on_tab_changed` loads settings (a new settings-only `controller.ensure_settings_ready()`, no 121 MB model) + the device list for SETTINGS_TAB; `_render_level` takes a (bar, label) pair and a `level:<tab>` key; drain polls ACTIVITY|SETTINGS.
- window.py behaviour: sound switch saves through the one serialised apply (`_start_apply` :1703, `dict(state, sound_on_trigger=wanted)`, revert + message on failure like the theme :2400-2430); `editor_state` carries the field; Open calls an injected opener (default `os.startfile(folder)` — https://docs.python.org/3/library/os.html#os.startfile); About path from a new `AppController.settings_file` (`settings_path or settings.default_path()`), version from `version.VERSION`, model from `basename(model_path) + " · offline"` (cannot lie); ellipsis by `.measure` against the real column width.
- tray.py `_menu`: status(disabled), `pystray.Menu.SEPARATOR`, "Open window"(default), Listening, Start with Windows, SEPARATOR, Exit; nothing else changes.
REGRESSION: `test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once` — tests/test_sound.py — `py -3 -m pytest -q tests/test_sound.py -rf` (the player is injected through a guarded `use_sound_player`, so pre-fix it fails as an assertion, not a load error). Must stay green: test_settings, test_tray, test_mic_picker, test_ui_shell, test_window, test_activity, test_packaging, test_self_test. Known edits: tests/test_tray.py:52-66 and :102-115 (menu order / index of "Listening"), tests/test_ui_shell.py:338 (ACCENT_2 pin moves to `window.add_button`).

ALTERNATIVES CONSIDERED
- Write the click to a temp WAV + `SND_ASYNC` (no thread): rejected — disk I/O, a stray file in %TEMP% per trigger and a cleanup path for a 30 ms sound.
- One long-lived sound thread with a queue: rejected — more state to stop/join on Exit than a per-click daemon thread, and the thread name is what the tests pin.
- A second, separate meter implementation in Settings: rejected — one `_build_meter` helper keeps the Activity meter's attributes and the level cap untouched instead of duplicating them.

RISK / BLAST RADIUS
settings.json gains one key (old files load false; a bad value → false + one error; a broken file is still never rewritten). The tray menu index test, test_packaging's module lists and self_test's import list must move with it. Opening Settings now reads settings.json + the device list on first open — it must not load the model, not read the real APPDATA in tests and not touch the Run key. The two meters need separate level keys, the Activity meter and the ≤10/s cap must not change, the apply path stays the one `_toggle_lock` section, Tk stays on the main thread, no global keyboard hook, no numpy, the model folder untouched.

QUESTION FOR ARCHITECT
The design's mic row is select + icon-only (no Apply), but 5 v1-01b tests drive `window.mic_apply_clicked()` and `MIC_COLUMNS`/test_ui_shell pin the `mic_apply_button` widget. Plan: a dropdown pick applies immediately through the kept `mic_apply_clicked()`, the button goes, and those two pins move. Accept — or keep a visible Apply button beside the meter?

## LESSONS PROPOSED
- `winsound.PlaySound(data, SND_ASYNC | SND_MEMORY)` is impossible: CPython's docs say that combination raises RuntimeError (memory-image playback is synchronous only). A click must be a blocking `SND_MEMORY` call on a worker thread (or a temp file + SND_ASYNC). (v2-04)
- pystray separators are testable without an icon: `pystray.Menu.SEPARATOR` is one shared `MenuItem('- - - -', None)` (_base.py:607) and `list(menu)` keeps interior separators, but drops head/tail ones and collapses consecutive ones (_visible_items :657-691). (v2-04)
- CTk 6.0.0 has no tooltip widget at all; a "full path on hover" is impossible, so a long path is ellipsized with `CTkFont.measure` (CTkFont subclasses tkinter.font.Font). (v2-04)
```

## Gate 1 decision (Architect)

APPROVE — the mic pick applies on change through `mic_apply_clicked()`, and the Apply button is removed per design/ui-v2.html.
Notes for the builder:
- Mic select: a pick of the device already in use does nothing (no apply, no listener restart). A pick of the "(not connected)" entry does nothing. A pick while paused keeps the app paused. Move the 5 v1-01b tests and the `MIC_COLUMNS`/`mic_apply_button` pins to drive the dropdown pick. Keep each assertion; do not weaken any.
- Sound: one daemon `vcv-sound` thread per FIRED event only. A player exception is caught, logged once, and never reaches vcv-dispatch. Test that a 2 s sleeping player does not delay the next recognition result (measure).
- Cite the CPython winsound doc lines (SND_MEMORY note) and the `os.startfile` doc in the result.
- `ensure_settings_ready()` never loads the model, never reads the real `%APPDATA%` in tests, and never touches the Run value. Assert all three in a test.
- The Settings meter uses its own `level:settings` key. The Activity meter's keys, attributes and ≤10/s cap stay byte-identical in behaviour. Poll count is 0 while the Settings tab is hidden.
- The About model label comes from `basename(resolve_model_path())`. The path label is ellipsized with `.measure` and shows no tooltip (CTk 6.0.0 has none).
- Tray: list each changed line in `tests/test_tray.py` in the result.
- Accept the 3 proposed lessons for the ledger after gate 2.

Recommendation: let the builder start now, and check the dropdown-apply no-op cases and the sound-thread isolation first at gate 2.