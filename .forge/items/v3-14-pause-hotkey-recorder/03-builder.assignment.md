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

ITEM: v3-14 Pause hotkey click-to-record in Settings + rising/falling pause/resume audio cue
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I50 + I51 (locked): (1) Settings → General Pause hotkey row uses click-to-record (reusing `widgets.hotkey_from_event`, window-only Tk `<KeyPress>`, no global hook) with a "Type it instead" fallback and Clear; (2) when `sound_on_trigger` is enabled, toggling listening via the global pause/resume hotkey plays a distinct 150 ms rising cue on resume and falling cue on pause on `vcv-sound` so the user knows the state in-game without alt-tabbing.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
1. In Settings → General, the Pause hotkey row (`v3-13`) only offers a plain text entry (`pause_hotkey_entry`) instead of the click-to-record experience the Commands tab has (`v2-03`).
2. When the user presses the global pause/resume hotkey in-game, there is no audio confirmation of whether listening just turned ON (resumed) or OFF (paused).

WANTED:
1. Pause/resume audio cues (`sounds.py` + `controller.py`):
   - `sounds.py`: generalize `click_wav()` via a shared `tone_wav(notes)` helper using the same 150 ms raised-cosine envelope (stdlib `array` + `wave`, no numpy). Add `RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))` (rising) and `PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))` (falling), `resume_wav()`, `pause_wav()`, and `SoundPlayer.play_resume()` / `SoundPlayer.play_pause()` (same blocking `SND_MEMORY | SND_NODEFAULT` pattern, lazily cached WAVs). Keep `CUE_NOTES`, `click_wav()`, and `play_click()` byte-identical.
   - `controller.py`: when the global pause hotkey fires (`_on_global_hotkey` / hotkey trigger callback) AND `sound_on_trigger` is True, play `play_pause()` when toggling from listening → paused and `play_resume()` when toggling from paused → listening (on a `vcv-sound` daemon thread, using the existing injectable `sound_player`, never blocking `vcv-hotkey` or the listener, and swallowing any sound error). Do NOT play pause/resume cues during initial startup or `exit()`.
2. Pause hotkey click-to-record UI (`window.py`):
   - Upgrade the Settings → General Pause hotkey row to default to a clickable recorder box (`self.pause_recorder_field`, same visual style as the Commands tab's `recorder_field`: `SURFACE_2`, `BORDER`, `RADIUS_S`, showing keycaps for the saved hotkey or `"Click to record"` when empty, `"Press keys…"` while armed), plus a `"Type it instead"` / `"Record instead"` toggle button (`self.pause_type_instead_button`) that swaps to the existing `self.pause_hotkey_entry` + `self.pause_hotkey_save_button`, and keep `self.pause_hotkey_clear_button` and `self.pause_hotkey_message_label`.
   - Clicking `pause_recorder_field` arms window-only Tk `<KeyPress>` capture (reusing `widgets.hotkey_from_event`; disarming the Commands recorder first if it was armed so two recorders are never armed at once; Escape cancels recording; Tab/focus-out or switching tabs cancels cleanly).
   - When a key combo is captured in record mode: validate via `settings.validate_pause_hotkey(combo)`. If invalid (e.g. bare `"p"`), show the validation error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and disarm without saving. If valid, immediately save through the existing `_save_pause_hotkey(combo)` path (which validates, applies via `_start_apply(..., closes_form=False)`, and updates the global hotkey without restarting the listener).
   - Keep `"Type it instead"` mode working identically to `v3-13` (edit `pause_hotkey_var`, click Save, Clear still works in both modes).

SCOPE: `sounds.py`, `controller.py`, `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `sounds.py` WAV generation + real `settings.validate_pause_hotkey`; injected `sound_player` and `hotkey_factory` — NEVER play real audio or call real `RegisterHotKey`):
- **REGRESSION**:
  - `sounds.resume_wav()` and `sounds.pause_wav()` produce valid 150 ms WAVs distinct from each other and from `click_wav()`, and firing the global pause hotkey on `AppController` with `sound_on_trigger=True` calls `sound_player.play_pause()` on listening → paused and `sound_player.play_resume()` on paused → listening (and calls neither when `sound_on_trigger=False`).
  - Clicking `pause_recorder_field` in Settings → General arms recording and pressing a valid combo (e.g. `Ctrl+Alt+P` or `F9`) saves `pause_hotkey` to `settings.json` without restarting the listener; pressing an invalid bare key (e.g. `p`) shows `ui_theme.BAD` error and leaves `settings.json` unchanged; `Escape` cancels recording.
- `"Type it instead"` switches to `pause_hotkey_entry` + Save and `"Record instead"` switches back; Clear works in both modes.
- Arming the pause recorder disarms the Commands recorder (and vice versa); switching tabs cancels pause recording cleanly.
- Existing `tests/test_pause_hotkey_ui.py`, `tests/test_settings_tab.py`, `tests/test_sound.py`, and `tests/test_commands_recorder.py` stay green.

OUT OF SCOPE: non-hotkey actions (`v3-15`/`v3-16`), `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER play real audio or call real `RegisterHotKey` in tests; never open the mic, send keys, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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
v3-14 pause hotkey click-to-record (Settings → General) + rising/falling pause/resume cue — TIER 1, CODE, single investigator

SYMPTOM                       (both reproduced, real code, no mocks of the libraries)
1) Repro: OS-temp script builds a real StatusWindow on a withdrawn CTk root + real AppController, opens Settings, sends a window KeyPress:
   pause_recorder_field False · pause_type_instead_button False · pause_hotkey_entry grid_info=True value='ctrl+alt+p'
   root <KeyPress> binding '' -> after generating F9: '' ; pause_hotkey_var still 'ctrl+alt+p'   (exit 0)
2) Repro: real AppController, injected FakeHotkey + FakeSound(play_click/play_pause/play_resume), settings pause_hotkey=ctrl+alt+p:
   sound_on_trigger=True  after PAUSE  -> listening=False sound.calls=[]
   sound_on_trigger=True  after RESUME -> listening=True  sound.calls=[]
   sound_on_trigger=False same, sound.calls=[]
   sounds has resume_wav False · pause_wav False · SoundPlayer.play_resume False
Baseline: `py -3 -m pytest -q -rf tests/test_sound.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py` = 32 passed, 40.5 s.

ROOT CAUSE
A) UI: the row is entry-only. window.py:1166-1197 builds pause_hotkey_entry (col 1) + Save (col 2) + Clear (col 3) + message label (row 11); there is no pause recorder widget and no <KeyPress> bind on any Settings path — the only recorder is the Commands one (window.py:2156 start_recording, :2190 _bind_recorder, :2215 _on_recorder_key, :2249 _refresh_recorder_ui; field built at :1662-1675). MEASURED by the script above + grep.
B) Audio: sounds.py:41 CUE_NOTES, :55 click_wav, :85 play_click are the whole module (no tone_wav, no pause/resume notes). controller.py:460 hands the hotkey a callback that is plain `self.toggle` (controller.py:401-410: stop_listener/start_listener, no sound), and the only `SOUND_THREAD` spawns are the fired-command click (controller.py:835) and the Settings Test button (controller.py:895). MEASURED: 0 player calls in both toggle directions with sound_on_trigger=True.
MEASURED supporting facts: click_wav() = 4844 bytes, 2400 frames @16000 Hz = 150.0 ms, sha256 361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0; the proposed tone_wav formula gives 2400 frames / peak 16383 for all three, zero-crossings first/second half click 98/148, resume 78/116, pause 116/78 (rising vs falling is measurable that way). settings.validate_pause_hotkey: 'p' -> "key 'p' needs a modifier (ctrl, alt, shift or win)"; 'f9'/'ctrl+alt+p'/'ctrl+enter'/'ctrl+alt+shift+p' -> None; 'ctrl+-', 'ctrl+,' -> "unknown token" (the pause parser has no punctuation VKs — an expected refusal, not a bug).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1 sounds.py: `tone_wav(notes)` (the existing `_fade` + array/wave loop moved verbatim), `click_wav()` = `tone_wav(CUE_NOTES)`, add RESUME_NOTES/PAUSE_NOTES/`resume_wav()`/`pause_wav()`; SoundPlayer keeps `play_click()` unchanged and adds `play_resume()`/`play_pause()` via one lazy `self._wavs` cache + the same blocking `SND_MEMORY|SND_NODEFAULT` call. Pin click_wav byte-identity with the sha256 above.
2 controller.py: new `_on_global_hotkey()` (was = self.listening -> self.toggle(); if sound_on_trigger and not _closed and self.listening != was: spawn `vcv-sound` daemon running `play_resume()`/`play_pause()` in try/except Exception: pass) and pass it instead of `self.toggle` at controller.py:460. Do NOT put the cue in `toggle()`: window.py:3410 (header switch) and tray.py:154 call it too.
3 window.py: build `self.pause_recorder_field` in the pause_row at column 1 (SURFACE_2/BORDER/RADIUS_S, keycaps or "Click to record", "Press keys…" armed) + `self.pause_type_instead_button`; swap with `grid_remove()`/`grid()` (L64), keep entry/Save/Clear/message label and the typed path `_on_pause_hotkey_save`/`_save_pause_hotkey` (window.py:3541/:3551) untouched; add `pause_recording` + `_bind_pause_recorder`/`_stop_pause_recording`/`_on_pause_recorder_key` (Escape cancels; `widgets.hotkey_from_event`; `settings.validate_pause_hotkey`; invalid -> ui_theme.BAD on pause_hotkey_message_label, disarm, no save; valid -> disarm then `_save_pause_hotkey(combo)`) and `_refresh_pause_recorder()` called from `_render_pause_hotkey` (window.py:3587). Mutual disarm: `start_recording` (:2156) and stacking site `_on_tab_changed` (:1336, the existing `_stop_recording()` at :1340), `hide()` (:698), `close()` (:706).
4 REGRESSION tests (real CTk/sounds/settings, injected sound_player + hotkey_factory, never real audio/RegisterHotKey; real Tk KeyPress needs its own mapped 1x1 off-screen root like tests/test_commands_recorder.py:59-80; pre-fix failure must be a boolean/message assertion via `getattr`/`hasattr`, never direct attribute access):
   - tests/test_sound.py: resume_wav/pause_wav exist, parse as mono 16-bit 16 kHz 2400 frames, differ from each other and from click_wav (bytes) and rise/fall (half zero-crossings 78<116 / 116>78); click_wav sha256 unchanged.
   - tests/test_pause_hotkey.py: FakeHotkey.fire() with sound_on_trigger=True -> player calls "pause" then "resume"; with False -> no call; listener starts unaffected.
   - tests/test_pause_hotkey_recorder.py (NEW): arm via the field's `<Button-1>` binding, real KeyPress -> settings.json pause_hotkey updated, listener start count unchanged; bare 'p' -> BAD message + file bytes unchanged; Escape cancels; Type it instead / Record instead swap entry vs field and Clear works in both; arming pause disarms the commands recorder and vice versa; tab switch cancels.
   Run: `py -3 -m pytest -q -rf tests/test_sound.py tests/test_pause_hotkey.py tests/test_pause_hotkey_recorder.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py`
   Must stay green: those six (32 baseline tests in the four existing ones) + `tests/test_controller.py`, `tests/test_packaging.py` (no new module is added, so the three module lists stay as they are).

ALTERNATIVES CONSIDERED
- Cue inside `toggle()` (one line): rejected — the header switch (window.py:3410) and the tray Pause item (tray.py:154) share it, so a GUI click would beep too; the spec is the global hotkey only.
- Reuse the Commands recorder's flag/handler (`self.recording`, `_on_recorder_key`) for the pause row: rejected — that handler writes `hotkey_var` and repaints the command card (`_refresh_recorder_ui`), so it would corrupt the open editor form; a separate flag + handler plus explicit mutual disarm is smaller and testable.
- Cue inside `start_listener`/`stop_listener`: rejected — it would fire on startup, exit(), the tray and every settings apply (the item forbids startup/exit cues).

RISK / BLAST RADIUS
Must NOT change: click_wav/play_click bytes and threading (sha256 pin), the typed path `_on_pause_hotkey_save`/`_on_pause_hotkey_clear`/`_save_pause_hotkey` (5 v3-13 tests depend on the var + message label), `_pause_hotkey_entry_focused` semantics, the Commands recorder, and global_hotkey.py/settings.py/listener.py/tray.py. Watch: a second root `<KeyPress>` binding on the Settings tab eats keys globally if any disarm site is missed (:1336 :698 :706); a `<FocusOut>` cancel must be idempotent (the toggle button steals focus before its command runs); `_render_pause_hotkey` returns early while `apply_running`, so the field may show the old keycaps until the apply lands (same as the entry today); the cue must never delay `vcv-hotkey`/the listener and must stay silent when sound_on_trigger is False; the field width must fit the row (~110-150 px) so the Clear button does not clip.

QUESTION FOR ARCHITECT
The toggle button's wording: exactly the item's `"Type it instead"` / `"Record instead"`, or the existing shared constants `TYPE_INSTEAD`/`RECORD_INSTEAD` (window.py:173-174 = "Type it instead" / "Record it instead") so both rows read identically — which one should the test pin?

## LESSONS PROPOSED
- A pause/resume cue belongs on a hotkey-only callback, not on `controller.toggle()`: window.py:3410 (header switch) and tray.py:154 share `toggle()`, so cueing inside it silently adds audio to both (measured by grep; item wording says "global pause hotkey" only).
- `click_wav()` needs a byte pin to survive any `tone_wav()` refactor: 4844 bytes / 2400 frames @16 kHz / sha256 361fa8f2…ca0 (measured 2026-12-07 on this tree).
- A test that must see a REAL Tk KeyPress needs a mapped off-screen 1x1 root (a withdrawn root never takes focus) — see tests/test_commands_recorder.py:59-80; the pause-recorder test needs the same gate exception.
```

## Gate 1 decision (Architect)

APPROVE — plan and test radius are well-grounded and match the locked v3.2 spec.

Notes for builder:
- **Toggle button wording (answer to investigator question):** Reuse the existing shared constants `TYPE_INSTEAD` (`"Type it instead"`) and `RECORD_INSTEAD` (`"Record it instead"`) from `window.py:173-174` so the Commands and Settings recorders read identically, and pin those constants in the new tests.
- **Row layout in type mode:** When `"Type it instead"` switches to `pause_hotkey_entry` + `pause_hotkey_save_button`, keep `pause_type_instead_button` (showing `RECORD_INSTEAD`) accessible without colliding with Save/Clear or clipping in the 480 px window (e.g., place the toggle link cleanly below the controls or size the row so all visible buttons fit).
- **Modifier-only presses & disarm edges:** Mirror the Commands recorder on modifier-only `<KeyPress>` events (stay armed while the user holds Ctrl/Alt/Shift/Win for a combo), cancel cleanly on `Escape`, `Tab`/`ISO_Left_Tab`, `<FocusOut>`, tab switch, `hide()`, `close()`, Clear, mode toggle, and mutual disarm with the Commands recorder.
- **Controller concurrency:** In `_on_global_hotkey()`, read `was` under `_run_lock` (and bail out if `_closed`), call `now = self.toggle()`, and spawn the `vcv-sound` daemon thread only when `self.sound_on_trigger and not self._closed and now != was`.
- **Byte-identity pin:** Keep the `click_wav()` sha256 pin (`361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0`) in `tests/test_sound.py` and keep the new pause-recorder test on an off-screen mapped 1x1 root (same pattern as `tests/test_commands_recorder.py`) with `sound_player` and `hotkey_factory` injected.