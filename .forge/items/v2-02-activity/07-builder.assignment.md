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

ITEM: v2-02 Activity tab — the designed Activity tab: banners (listener error with "Try again", missing microphone, skipped phrase), a "Last trigger" card with keycaps and a big confidence %, a live microphone level meter, and Recent rows with coloured chips and Clear
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-activity` (user: "everything approved", ledger I13) + Roadmap v2.2 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
v2-01 built the shell; the Activity frame still holds the v1 content (window.py `_build_status` ~460,
`_render_history` ~1372, `_render_notice` ~1391): a status line, a plain command list and plain history labels. The
approved design (design/ui-v2.html, the `#p-activity` section, `.banner`, `.last`, `.meter`, `.rows`/`.row`/`.chip`,
`.kbd` CSS and the `renderBanners`/`renderLast`/`renderRecent` JS) defines the new tab.

DESIGN (binding; the HTML is the reference; colours/sizes from `ui_theme.py`, L47):
1. Banners (top of the tab, only when needed), from controller state: the listener error ("Listening stopped.
   <message>" + a "Try again" link → `controller.start_listener()`); a phrase-less microphone warning (the v1-01b mic
   fallback) with a dismiss ✕; one banner per skipped phrase (unknown words). Warn = `warn` tint, error = `bad` tint.
2. "Last trigger" card: label row "LAST TRIGGER" + age ("just now" / "N s ago" / "N min ago", refreshed ≤ 1/s while
   shown); the phrase (16 px semibold), keycaps for the hotkey, "pressed at HH:MM:SS", and the confidence as a big
   "93%" in `ok` with "confidence" under it. Empty state: "Say one of your commands. It shows here."
3. Keycaps: one reusable helper (`keycaps(parent, "alt+c")`) that draws each key as a small rounded label
   (surface-2 fill, border, 11.5 px semibold; Ctrl/Alt/Shift/Win/Space/Enter/F1… pretty names, single letters
   uppercased) with "+" between. v2-03 reuses it.
4. Microphone card: "MICROPHONE" + the device name in use; a level bar (CTkProgressBar, `ok`, `warn` above 85 %) and
   the level in dB ("-23 dB"), "off" when not listening.
   - The listener measures the input level of each audio chunk it already reads (RMS of the int16 samples, no second
     stream, no extra mic access) and emits `{"type": "level", "rms": float 0..1}` at most 10 times per second.
     Recognition must not change: the same chunk still goes to `AcceptWaveform` unchanged, and level work must cost
     < 1 ms per chunk (measure). Cite the docs for any numpy/array call (or use the stdlib `array`/`audioop`
     replacement — `audioop` is removed in Python 3.13, so do not use it).
   - The controller keeps only the LATEST level (no history, no notify storm: level updates must not re-render the
     whole window; the window polls the latest level in its drain loop only while the Activity tab is visible).
5. Recent card: "RECENT" + a "Clear" link (clears the controller history); up to 20 rows: time (HH:MM:SS, faint),
   phrase (ellipsized), confidence %, and a chip: "Pressed Alt+C" (`ok`), "Cooldown" (`warn`), "Low confidence"
   (`bad`); ignored rows show the phrase muted. Empty state "No activity yet".
6. Rendering performance: rebuild only the changed card; Recent rows are reused (no destroy/create of 20 rows on
   every event); the Tk thread never blocks > 100 ms (L31). Only the main thread touches Tk (L22).

SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state),
`window.py` (Activity tab), a small `widgets.py` if useful (keycaps, chip), tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real Listener on WAV fixtures with an injected sender;
tmp settings; test-only lock/quit names L46; all lessons):
- level: feeding phrase.wav emits level events, ≤ 10/s (count over the fixture's duration), values in 0..1, silence
  → near 0, speech → clearly higher; the recognition results of every existing listener test are unchanged;
- the controller keeps only the latest level; level events do NOT call subscribers' full refresh (count renders);
- banners: error → banner with Try again (click restarts the listener); mic warning → banner, dismiss hides it;
  unknown-word command → one banner naming the word; none when all is fine;
- last trigger: a fired WAV → phrase, keycaps texts ["Alt", "C"], "93%"-style text, age text; empty state before;
- recent: fired / cooldown / low-confidence rows show the right chip text and colour token; Clear empties it;
  21 events → 20 rows; rows are reused (same widget ids after a new event);
- keycaps helper: "ctrl+shift+f1" → ["Ctrl", "Shift", "F1"];
- REGRESSION: the level-event test (pre-fix emits no level events).

OUT OF SCOPE: the Commands tab (v2-03), Settings tab (v2-04), sound on trigger, hotkey recorder, tray changes,
recognition changes (the grammar, thresholds and cooldown logic stay byte-identical), the installer,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; never open the real mic, send real keys, show a window (L27), or touch the user's real app,
settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf` and report
any failing test BY NAME, even an intermittent one.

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
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L48 A mutation prints that it APPLIED before its test result is read (a CRLF mismatch silently skipped one). The
  Architect cannot screenshot CTk off-screen (PrintWindow shows stale/white canvases) or on a locked screen. (spot v1-02)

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

ITEM / TIER
v2-02 Activity tab — the designed Activity tab (banners, Last trigger, live mic level, Recent + Clear). TIER 2, KIND code, risk high.

SYMPTOM
Not a defect; the frame still holds v1, confirmed by measurement (temp script, withdrawn CTk root, tmp settings, test-only Run key — repo untouched: `git status` unchanged, HEAD d8279a1):
- `activity_tab` has 6 direct children; all descendant label texts are `['●','paused','Commands','Recent']`; `has 'LAST TRIGGER'/'MICROPHONE'/'confidence' → False`. Those come from `window.py:460 _build_status` (status dot+line, plain command list, plain history labels, `notice_label`).
- `grep -n "level\|rms" listener.py controller.py` → no match; `window.py`: 0 × `keycap`, `chip`, `CTkProgressBar`, `LAST TRIGGER`, `level`.

ROOT CAUSE
Expected for a build item: v2-01 built only the frame; `_build_status` (window.py:460) still builds v1, and the data seams the design needs do not exist. MEASURED:
1. No producer: `Listener.run` (listener.py:243-283) never looks at the chunk's samples; `controller._handle` (controller.py:588) has no `level`; `snapshot()` (630) has no level, no mic-warning state; there is no `clear_history`.
2. A level event routed through the normal path would repaint the whole tree: `_dispatch` calls `_notify()` after EVERY event (controller.py:586), and `_render` (1081) repaints all cards — measured 47.6 ms per `_render()` with 20 history rows.
3. Rows are rebuilt, not reused: `_render_history` (1372) clears `recent_frame` and creates 20 CTkLabels per new event — measured 61.3 ms, 0/20 widgets kept (`CTkLabel` ids all new), i.e. the item's 100 ms Tk budget (L31) is nearly spent by one row event.
4. Stdlib is mandatory for RMS: numpy IS installed (2.5.2) but `build_exe.py:67` EXCLUDES it from the frozen build. Measured `array('h')`+`math` RMS on a real 16000-byte fixture chunk: 0.536 ms (budget 1 ms); silence 0.0, `phrase.wav` first chunk 0.1189.
5. Rate throttling must be by AUDIO frames, not wall clock: `phrase.wav` is 6×0.5 s chunks and decodes in 0.06 s (46× real time), so a wall-clock 10/s cap emits ≤1 event — the regression test would be vacuous.
6. Fixtures give deterministic speech/silence: per-chunk RMS 0.119, 0.088, 0.042, 0.000, 0.000, 0.000.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: in `run()` after `audio.get`, compute `rms` (array 'h' + math) on the SAME bytes, emit `{"type":"level","rms":0..1}` throttled by frames seen (≥1600 samples = 0.1 s audio; the real 8000-frame block → 2/s), then pass the unchanged chunk to `AcceptWaveform`. Flags off on unset? No: phrase-less event, no new required keys for existing consumers.
- `controller.py`: `self.level` plain attribute set in `_handle("level")`, and `_dispatch` (586) skips `_notify()` for `kind == "level"`; `clear_history()` (under `_run_lock` + notify); `self.mic_warning` + `dismiss_mic_warning()`, both reset in `_start_locked` (271, next to `self.warnings = []`); `snapshot()` adds `level`, `mic_warning`, `mic_warning_dismissed`.
- `window.py`: replace `_build_status` (460) with banners + 3 cards; keep `window.status_text` as a property fed from `_rendered["status"]` (contract used by 6+ assertions) and drop only the visible v1 widgets; `_render_level()` called from `drain` ONLY when `self._visible and self.current_tab == ACTIVITY_TAB` (keeps `tests/test_window.py:153` "idle drain reads no state" green — a plain attribute read, never `snapshot()`); age label repainted only when its text changes (≤1/s); Recent rows created once and updated in place by index.
- `widgets.py` (new): `keycaps(parent, hotkey)` using the design's `pretty` map (`design/ui-v2.html:361`; token list `Ctrl Alt Shift Win Space Enter Tab Esc`, single letters upper, `f\d`→`F\d`, `+` separators), `chip(...)`, tint helper.
- `ui_theme.py` (needs your OK, see QUESTION): 3 precomputed color-mix pairs (banner bg 12 %, chip bg 14 %, banner border 35 %).
- REGRESSION: `tests/test_activity.py::test_a_wav_run_reports_the_input_level` — pre-fix emits zero `level` events → boolean assertion fails (no load error). Run: `py -3 -m pytest -q -rf tests/test_activity.py -k level`. New file also carries the banner/last/recent/keycap/level-no-refresh cases per the item. Rewrite v1 assertions: `test_window.py:106,129,141,171,195,222,241,312` and `test_commands_editor.py:677` (`recent_frame` → new Recent card container; `_clear`/L22 must stay). Stay green: TEST-CMD full suite, notably `test_listener`, `test_controller`, `test_ui_shell`, `test_mic_picker`, `test_tray`.

ALTERNATIVES CONSIDERED
1. numpy RMS — rejected: excluded from the exe (`build_exe.py:67`), and stdlib measured 0.54 ms < 1 ms.
2. wall-clock throttle — rejected: 46× faster-than-real fixtures give ≤1 event (0.06 s/2.76 s), untestable.
3. reuse the whole-tree `_render` for levels — rejected: 47.6 ms measured per repaint at up to 10/s (L31).
4. keep destroy/recreate for rows — rejected: 61.3 ms and 0/20 reused per event (measured).

RISK / BLAST RADIUS
- Removing the v1 Activity widgets touches tests that read `status_label`, `dot_colour`, `recent_labels`, `notice_label`, `commands_frame`, `recent_frame`; keep `status_text` a property and move the `dot_colour` assertion (test_window.py:312) to `orb_colour`.
- Level must not alter recognition: same chunk bytes, grammar/thresholds/cooldown byte-identical; history entry strings (`"ignored: cooldown"`, pinned at test_window.py:205) and settings schema unchanged.
- L38: the new event type is optional-keyed; `discord_clip_voice.py:60` if/elif silently falls through (measured, no KeyError) — controller must not notify and the tray tooltip must not show it.
- Mic-warning dismissal must reset on each listener start, else the banner never comes back; banners must not double the autostart/settings messages the v1 notice showed (test_window.py:241 moves to the error + skipped-phrase banners).

QUESTION FOR ARCHITECT
`ui_theme.py` is not in SCOPE, but the design's banner/chip backgrounds are `color-mix` tints that no current token holds: may I add three precomputed tint pairs there (like `ORB_*`), or must `widgets.py` compute them from `SURFACE`/`OK`/`WARN`/`BAD`?

## LESSONS PROPOSED
- `build_exe.py:67` EXCLUDES numpy from the frozen app (it is installed in dev), so any listener-side DSP must be stdlib; `array('h')`+`math` RMS of one 8000-sample chunk measures 0.54 ms.
- The WAV fixtures decode ~46× faster than real time (0.06 s for 2.76 s), so an event-rate cap must count audio frames, not wall clock, or fixture tests see ≤1 event.
- `tests/test_window.py:153` pins that an idle drain calls no `controller.snapshot()`; a per-frame poll must be a plain attribute read gated on `_visible` + Activity tab.
- `tests/fixtures/phrase.wav` is 6 chunks of 0.5 s: RMS 0.119/0.088/0.042 then 0.000×3 — speech-vs-silence can be asserted from the fixture alone.

## Gate 1 decision (Architect)

APPROVE — plan accepted; `ui_theme.py` may gain the precomputed tint tokens (scope amended below).

AMENDED SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state), `window.py` (Activity tab), a small new `widgets.py` (keycaps, chip, tint lookup), `ui_theme.py` (ADD ONLY: the banner background 12 %, chip background 14 % and banner border 35 % tint constants for `ok`/`warn`/`bad`, dark and light, precomputed from the design's `color-mix` values; no existing token changes), tests. Everything else in OUT OF SCOPE and FORBIDDEN PATHS stays as in item.md.

Notes for the builder:
- Put a comment next to each tint constant that gives its `color-mix` source (base token, mix token, percentage). Add a test that recomputes each tint from the base tokens and compares the result.
- Normalise RMS by 32768 and clamp it to 0..1. `array('h')` uses native byte order, which is little-endian on Windows. Pin that with a comment or with `sys.byteorder`.
- Clear `controller.level` (meter shows "off") when the listener stops, errors or pauses. Test it.
- Clear the mic warning, the warning dismissal and the level in `_start_locked`.
- Keep the intent of each rewritten v1 assertion (`test_window.py` lines, `test_commands_editor.py:677`). Do not delete any of them. In the result, list each old assertion beside its new one.
- Keep the level test non-vacuous. Count the level events from `phrase.wav` (the plan gives 6 events in 3 s). Assert at least 1 event and at most 10 per second of audio. Assert that silence chunks are below speech chunks.
- Prove that a level event causes zero `_render` calls with a counter on the real window. Prove that row reuse keeps the same widget ids.
- Add the four proposed lessons to the result under "LESSONS PROPOSED". The Architect files them.

Recommendation: Run the builder on this plan with the amended scope.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item completely? **FAIL** (one binding requirement is not met)

The four Activity blocks and the level pipeline are genuinely built:
- level: `listener.py:79-99` (RMS 0..1, `array`/math stdlib, doc URL), `listener.py:293-300` (same chunk still passed to `AcceptWaveform`, cap `LEVEL_FRAMES`); `controller.py:601-605` (level events skip `_notify`), `621-625` (only latest, only while listening), `282-284/578-580/635` (cleared on start/stop/error), `663-668` (dismiss), `680-686` (snapshot); `window.py:1453-1745` (banners/last/meter/recent, rows reused, `drain` polls only when visible+Activity, `window.py:323-331`).
- recognition/grammar/cooldown untouched; `discord_clip_voice.py` silently ignores `level`.

**Failure: the Microphone card names the wrong device after the mic fallback.**
Item DESIGN 4 requires “the device name **in use**”. `window.py:1591-1598` (`_render_mic_card`) calls `_mic_label()` (`window.py:1389-1398`), which returns the **saved** `editor_state()["mic_device"]` and never reads `snapshot["mic_warning"]` (`controller.py:641,685`). The design reference says `micName = micMissing ? "Windows default" : mic.replace(...)` (`design/ui-v2.html:497`). Read-only probe (real window, temp settings, injected quiet listener): saved `Microphone (Gone)` + fallback warning → card shows `Microphone (Gone)` while the banner says “using the Windows default”. The design also strips the `Microphone (` wrapper; the card shows it raw. The same deviation exists in the header subtitle (`window.py:1387` vs `design/ui-v2.html:374`; pre-existing v2-01, but now detectable via `mic_warning`). No test asserts the card name (`mic_name_label` is only referenced in `window.py`).

## Test commands + results
- Fail-before (`04-failbefore.result.md`): before `d8279a1` exit 1, `AssertionError: the listener reported no input level`; after `b9b9763` exit 0. Genuine defect failure (pre-fix reads no samples), not a load error/tautology; removing the emission would fail it again.
- `py -3 -m pytest -q -rf` → **217 passed, 2 skipped** (103 s). The 2 skips are the `VCV_BUILD_TEST` opt-ins: `tests/test_installer.py:250`, `tests/test_self_test.py:126`.
- `py -3 -m pytest -q -rf tests/test_activity.py tests/test_window.py tests/test_ui_shell.py` → **56 passed**.

## Test-quality note
Real Vosk model, WAV fixtures, recording sender, real controller queues, real CTk on the main thread with the root withdrawn; no accept-anything fake of the thing under test. Independent measurement of `input_level` on an 8000-frame chunk: min/mean/max 0.371/0.379/0.389 ms (silence), 0.580/0.583/0.589 ms (tone) — the <1 ms budget holds. Gaps:
- **The ≤10/s cap is not exercised.** `phrase.wav` is six 8000-frame chunks = 2 chunks/s, so emitting per chunk (cap deleted) still gives 6 ≤ 27.6 (`tests/test_activity.py:127`). The code’s cap is correct but unpinned.
- Perf test asserts `min(timings) < 1 ms` (`tests/test_activity.py:160`), not the worst case; a regression with min 0.9 ms but mean >1 ms passes.
- **No test for the mic card’s name under the fallback** — the major above.
- Empty states compare against module constants (`tests/test_activity.py:427,519`), not the item/design literals; a typo in `LAST_EMPTY`/`RECENT_EMPTY` passes. The “confidence” caption/font sizes are untested.

## Q2 — Findings
**Major**
- Mic card (and header subtitle) name the saved/missing device instead of the Windows default actually in use: `window.py:1591-1598`, `1389-1398`; item DESIGN 4; `design/ui-v2.html:497,374`. Untested.

**Minor**
- Deleting the notice removed the only UI surface for `autostart_message` (v1-03 migration) and dispatcher `errors` (`window.py d8279a1:1395-1396`; nothing renders them now). The design’s banner list omits both, so likely intended — confirm v2-04/Settings covers autostart state.
- `window.status_text` now returns the render cache (`window.py:265-268`, set at `1321`), so the many `window.status_text == controller.status_text` L19 assertions are self-echoes rather than a widget read (the header itself is still pinned by `test_ui_shell`).
- `window.py:1762 _place` is dead.
- `widgets.py:35` comment claims CTkLabel’s `min(corner_radius, height/2)` reproduces the design’s `0 7px` keycap padding; the installed code gives 5 px (`ctk_label.py:174`). Cosmetic/doc only.
- Recent/last-trigger confidence uses Python `round` vs the design’s `Math.round` (banker’s rounding at exact .5); cosmetic.

## LESSONS PROPOSED
- A design fallback state must be pinned on every widget that renders it: `design:497`’s micName and `design:374`’s subtitle say “Windows default” when the mic is missing; only the banner was tested, so the card still names the missing device (`window.py:1591`).
- Test a rate cap with a chunk size that would exceed it: `phrase.wav`’s 8000-frame chunks give 2 events/s, so removing `LEVEL_FRAMES` still passes the “≤10/s” bound (`test_activity.py:127`).
- A performance-budget test must assert the worst case (`max`/median), not `min` (`test_activity.py:160`).

VERDICT: REJECT: mic card ignores mic_warning and names the saved/missing device instead of the Windows default actually in use (item DESIGN 4, design:497); no test covers the fallback card name.

Reason: audit REJECT: mic card ignores mic_warning and names the saved/missing device instead of the Windows default actually in use (item DESIGN 4, design:497); no test covers the fallback card name.