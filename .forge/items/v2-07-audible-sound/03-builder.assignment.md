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

ITEM: v2-07 Sound on trigger is inaudible — replace the 30 ms click with an audible ~150 ms cue; add a "Test" button
TIER: 1
KIND: code
USER-SPEC: user 2026-12-05 "I enabled sound on trigger and it didn't sound anything when triggering" + Architect measurement below; Test button approved by the user (ledger I20)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, measured by the Architect 2026-12-05 on the user's PC, default output "Speakers (HyperX Cloud III S Wireless)"):
- settings.json holds `"sound_on_trigger": true`; a fired command plays nothing the user can hear.
- From source, `sounds.SoundPlayer().play_click()` returns with NO error (175 ms) but the user hears nothing.
- In the same run: `PlaySound('SystemAsterisk', SND_ALIAS)` -> heard; a 400 ms 1 kHz tone, peak 0.5, via SND_MEMORY ->
  heard; `play_click()` played right after that tone (device awake) -> NOT heard.
So the device path works and the headset is not asleep: the cue itself (`sounds.click_wav`, ~30 ms, 1 kHz, exponential
decay DECAY=40, peak 0.5, 16 kHz mono) is too short / too fast-decaying to be heard (or is dropped by the audio engine
as shorter than its buffer period — the investigator: cite evidence either way, do not guess).

WANTED:
1. A new cue in `sounds.py`: ~150 ms (state the exact length and why), clearly audible at normal volume, pleasant
   (e.g. a short two-note blip, ~5 ms fade-in and fade-out so there is no pop), generated in memory with stdlib only
   (`wave`/`array`/`math`; numpy is excluded from the build, L49), still played with the blocking SND_MEMORY call on the
   `vcv-sound` thread (unchanged threading; the listener never waits).
2. Settings tab, "Sound on trigger" row: a small "Test" button that plays the cue once through the SAME player on the
   `vcv-sound` thread (never on Tk's thread); a play error shows in the row's existing sound notice. Works whether the
   switch is on or off.
3. Keep: the settings key, the switch, the fire-only rule, the logged-once error.

SCOPE: `sounds.py`, `controller.py` (a `test_sound()` entry if needed), `window.py` (Test button only), tests.

TESTS (injected recording player — never play real sound in tests; real CustomTkinter on the main thread, root
withdrawn; all lessons):
- REGRESSION: the generated cue is a valid WAV (parse with `wave`) and lasts >= 120 ms; must fail before the change.
- the cue has no click at the edges: first and last 1 ms below 5% of full scale; peak between 0.4 and 0.8 of full scale.
- Test button: one press -> the injected player is called exactly once, on a thread other than the main thread; a
  player that raises -> the message shows in the sound notice; the Tk thread is not blocked by a player that sleeps 1 s.
- a fired command still calls the player once when on, never when off / ignored (existing tests stay green).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it).
The Architect then plays the new cue once for the user to confirm by ear (a role never plays real sound).

OUT OF SCOPE: recognition, the level meter (v2-06), the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player (the user's desktop: L27); cite docs or
installed source lines for every NEW external API call; only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a window, or touch the user's real app, settings, Run value or install
(L42, L46); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)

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
ITEM / TIER          v2-07-audible-sound · Tier 1 · code (sounds.py, controller.py, window.py, tests)

SYMPTOM              Not reproducible by ear (roles never play real sound, L42/L46). Reproduced the stated
                     mechanism numerically instead — command `py -3 %TEMP%\cue_metrics.py` (imports the real
                     `sounds.click_wav`, parses with `wave`, no PlaySound call):
                     current click: frames=480 rate=16000 dur=30.0ms peak=0.495 rms=-13.2dBFS
                       5ms-window RMS dBFS: [-9.9, -11.6, -13.3, -15.1, -16.8, -18.6]
                       total energy 1.4205 (FS^2*s)
                     400ms 1kHz tone at peak 0.5 (the buffer you heard): rms=-9.0dBFS, energy 49.995 (35x)
                     The plumbing is intact: `py -3 -m pytest -q tests/test_sound.py -rf` -> 7 passed in 7.57s.
                     So the defect is the cue, not the thread, the player call or the fire-only rule.

ROOT CAUSE           MEASURED: sounds.py:29 `CLICK_SECONDS = 0.03`, :32 `DECAY = 40.0`, :35-42 — a 30 ms
                     1 kHz tone whose envelope is `exp(-40t)` (tau 25 ms), so 85% of its energy lands in the
                     first 10 ms (see the 5 ms window profile above) and it is 13x shorter and 4.2 dB lower
                     RMS than the tone the user actually heard. Bounded, tick-like, and short: it is the cue.
                     HYPOTHESIS (labelled): that the endpoint/APO or the shared-mode engine also drops or
                     attenuates a buffer this short. Not measurable from here — it needs the cue played on the
                     real device (loopback capture or the ear), which a role may not do. What IS measured is
                     that `winsound.PlaySound(...)` (sounds.py:65) returns with no error, i.e. silence is not
                     an error path; the fix must not rely on that call failing to detect a bad cue.
                     MEASURED sub-finding for the new spec: the item's "first and last 1 ms below 5% of full
                     scale" is INCOMPATIBLE with a 5 ms LINEAR fade at peak 0.5 (660 Hz, first 1 ms = 6.4% FS,
                     %TEMP%\cue_variants.py). A 5 ms RAISED-COSINE fade gives 2.9% / 4.2% FS and rms -9.4 dBFS
                     (= the level of the tone the user heard). Any builder that writes `i/fade` fails the test.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS   Fix, 5 bullets:
                     - sounds.py: replace `CLICK_SECONDS`/`DECAY` with `CUE_SECONDS = 0.15` and a two-note
                       recipe measured here: 75 ms at 660 Hz + 75 ms at 990 Hz, peak 0.5, 5 ms raised-cosine
                       fade in/out per note -> 150.0 ms, peak 0.500, rms -9.4 dBFS, edges 2.9%/4.2% FS.
                       Why 150 ms: 5x the length that was reported silent, 2.7x under the 400 ms reference,
                       still a blip; keeps stdlib only (L49) and the blocking SND_MEMORY call on `vcv-sound`.
                       KEEP the names `click_wav()`/`play_click()` (5 existing tests and 3 fakes inject it);
                       only the docstring/constants say "cue".
                     - controller.py:~390 and the sound block: add `test_sound()` -> a `vcv-sound` daemon
                       thread running the SAME `self._sound.play_click()`; `_play_click(report=False)` gets one
                       flag that sets a new plain attribute `self.sound_test_error` (message `f"sound: {exc}"`)
                       and calls `self._notify()`; the once-logged `self.errors` line (controller.py:702-709)
                       stays for the fired path. Reset `sound_test_error = None` when `test_sound()` starts.
                       `_notify()` from that thread is safe (window.on_state_changed only queues, window.py:404).
                     - window.py:890-906: a small `self.sound_test_button` (CTkButton "Test", styled like
                       mic_refresh_button) inside the existing sound_row, `command=self._on_sound_test`;
                       `_on_sound_test` only does `_assert_main_thread()`, clears the notice, calls
                       `self.controller.test_sound()`. `_render_sound` (window.py:2751) picks up
                       `controller.sound_test_error` after its `apply_running` early return, shows it via the
                       existing `_render_sound_message` and clears the attribute; no new poll needed, because
                       `_render` (window.py:1995-2007) already calls `_render_settings` on every repaint.
                       Works with the switch on or off (no settings read at all).
                     - tests/test_sound.py: replace `test_the_generated_click_is_a_valid_wav` (220-232, pins
                       20-60 ms) with the REGRESSION; add the edge/peak test (edges asserted FIRST, because
                       peak 0.4-0.8 already passes on the old cue — measured 0.495 — so it is vacuous alone).
                     - tests/test_settings_tab.py: 3 Test-button tests in the existing `windows` fixture
                       (local recording player, no real sound).
                     REGRESSION: `test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms` in
                       tests/test_sound.py. Run `py -3 -m pytest -q tests/test_sound.py -rf`.
                       Fails now by assertion: measured duration 30.0 ms < 120 ms.
                     Must stay green: tests/test_sound.py (7), tests/test_settings_tab.py,
                     tests/test_controller.py, tests/test_window.py, tests/test_self_test.py,
                     tests/test_packaging.py (sounds.py is in its module list; add no import);
                     then the item's full `py -3 -m pytest -q`.

ALTERNATIVES CONSIDERED   1. Play a Windows alias (`PlaySound('SystemAsterisk', SND_ALIAS)`, measured audible):
                     rejected — it depends on the user's sound scheme ("No Sounds" plays nothing), cannot be
                     parsed/asserted as a WAV, and a 2.2 s asterisk on every clip is intrusive.
                     2. Keep 30 ms and only raise the level: rejected — the measured level deficit vs the heard
                     tone is only 4.2 dB, so level alone cannot explain "nothing"; a 30 ms cue also stays under
                     whatever the engine/APO does to short buffers, and near-full-scale peaks get harsh.

RISK / BLAST RADIUS  Must NOT change: the `sound_on_trigger` key/switch, the fire-only rule (an `ignored`
                     event never plays), the once-logged error line, the `vcv-sound` thread, the blocking
                     SND_MEMORY call, the listener/recognition, the level meter (v2-06), the installer.
                     A Test press now also notifies subscribers (one extra repaint, Test path only).
                     No numpy, no new import (frozen build, L49); the cue builds 2400 samples (~1.8 ms, once).
                     Layout: only the sound row gains a widget; the notice label must stay the row it is, so
                     `test_a_sound_pick_over_a_broken_file_is_put_back_and_explained` keeps passing.

QUESTION FOR ARCHITECT  Confirm the recipe (150 ms = 75 ms 660 Hz + 75 ms 990 Hz, peak 0.5, 5 ms raised-cosine
                     fades) so the AFTER-BUILD ear test judges your approved cue and not a builder's pitch
                     choice — or name the pitch/timbre you want (only the ear can settle it; the tests can
                     only pin length, edges and peak).

## LESSONS PROPOSED
- A cue's audibility here is duration-bound, not level-bound: 30 ms at -13.2 dBFS RMS was reported silent while
  400 ms at -9.0 dBFS was heard on the same endpoint, i.e. only 4.2 dB apart. Pin new cues at >=120 ms.
- `winsound.PlaySound(SND_MEMORY)` returns cleanly for a cue the user cannot hear: silence is not an error path,
  so a sound bug is invisible to tests. Only `wave`-parsing the buffer, or playing it, can see it.
- The edge spec "first/last 1 ms < 5% FS" rejects a 5 ms LINEAR fade at peak 0.5 (measured 6.4% FS); a 5 ms
  raised-cosine fade passes (2.9%). Fade shape, not fade length, decides it.
```

## Gate 1 decision (Architect)

APPROVE — recipe confirmed: 150 ms = 75 ms at 660 Hz + 75 ms at 990 Hz, peak 0.5, 5 ms raised-cosine fade in and out on each note.

Notes for the builder:
- Write the fade as raised-cosine only, `0.5 - 0.5*cos(pi*i/fade)`. Never use a linear `i/fade` fade, because the edge test then fails at 6.4% FS.
- Keep the names `click_wav()` and `play_click()`. Change only the docstrings and constants.
- `sound_test_error`: the `vcv-sound` thread only sets it, and the Tk thread reads and clears it in `_render_sound`. Keep it a single attribute assignment. Do not add a lock or a new poll.
- Test-button double press: let a second press start its own `vcv-sound` thread. Make sure no press blocks Tk. Do not add a queue.
- The notice label must stay in its present row. `test_a_sound_pick_over_a_broken_file_is_put_back_and_explained` must stay green.
- Prove that the REGRESSION test fails before the change with the assertion message (30.0 ms < 120 ms). An import error does not count. Run pytest with `-rf` and report any failing test by name.
- AFTER-BUILD: run `py -3 build_exe.py`, then the exe `--self-test --report`. Paste `RESULT ok`. The Architect then plays the approved cue once so the user can confirm it by ear.
- The three proposed lessons are measured. Accept them into the inbox when the item closes.

Recommendation: run the builder with this exact recipe. After the build, play the cue once for the user to confirm by ear.