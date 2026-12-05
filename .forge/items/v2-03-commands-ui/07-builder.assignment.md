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

ITEM: v2-03 Commands tab — the designed Commands tab: command cards with keycaps, an inline editor (add at the top, edit in place), a hotkey RECORDER, a confidence slider and cooldown stepper with live per-field validation, and an inline delete confirm
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-commands`, `.cmd`, `.editor`, `.recorder`, `.stepper`, `.confirm` + `renderCommands`/`validate`/`renderEditor` and the keydown recorder JS (user: "everything approved", ledger I13) + Roadmap v2.3 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Commands frame still holds the v1-01a editor (window.py `_build_editor` ~612, `_open_form` ~1015): plain rows
"phrase → hotkey confidence 0.90 cooldown 3s" with Edit/Delete buttons, a plain form, typed hotkeys, immediate delete.
The approved design defines the new tab.

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`; keycaps from the v2-02 helper):
1. Header row: "Commands" + count (faint) left, "Add command" button (accent, plus icon) right — disabled while a
   form is open.
2. Cards (one per command): the phrase in quotes (semibold 14, ellipsized), a meta line: keycaps · "90% min" ·
   "3 s cooldown"; icon buttons Edit (pencil) and Delete (trash, hover `bad`). A command with an unknown word gets a
   `warn` outline and "Skipped: the model does not know “…”". Delete on the LAST command is disabled with the reason
   "Keep at least one command" (tooltip or a short label). Delete → inline "Delete? [Delete] [Keep]" in that card;
   only [Delete] removes it (then the existing Save/apply path).
3. Editor (Add = a card at the top; Edit = the form takes that card's place): title "New command" / "Edit command";
   - Phrase entry with live validation (the existing `settings.validate_command` + `listener.unknown_words` rules,
     unchanged): an error line in `bad` under the field once touched; "All words known to the speech model" in `ok`
     when valid; else the help text "Two or more English words. Longer, unusual phrases trigger by mistake less often."
   - Hotkey RECORDER: a field "Click, then press the keys"; on click it shows "Press the keys… (Esc to cancel)" with a
     red dot and captures the NEXT key press IN THE WINDOW (Tk `<KeyPress>` bindings on the window, active only while
     recording): modifiers ctrl/alt/shift from the event state + one non-modifier key → a `keyboard`-library hotkey
     string ("ctrl+shift+k", "f1", "m", "alt+c"); Esc cancels; the result is validated with the REAL
     `keyboard.parse_hotkey` (L6). Shown as keycaps with a "Clear" link. A small "Type it instead" link switches to a
     text entry (for keys Tk cannot capture, e.g. Win combos). The investigator MEASURES the Tk keysym → keyboard-name
     mapping on this PC for letters, digits, F1–F12, space, enter, tab, arrows, and the modifier state bits for
     Ctrl/Alt/Shift on Windows, and cites the Tk docs. The recorder uses NO global keyboard hook.
   - "Minimum confidence" slider 50–100 % (step 1) with the value shown ("90%") and the help "Higher = fewer false
     triggers, may miss you" (L23: `CTkSlider.set()` does not run its command).
   - "Cooldown" stepper: − / value / + (0.5 s steps, 0–60), typed values validated, help "seconds".
   - Cancel / "Add command" or "Save" (disabled while any field is invalid). Save keeps the existing atomic save +
     listener restart path (one apply path, L18/L32).
4. Footer help under the list: "Say the phrase exactly. Anything else, in any language, is ignored."

SCOPE: `window.py` (Commands frame), the v2-02 widgets helper if shared pieces are needed, tests. `settings.py` /
`listener.py` / `controller.py` only if a seam is missing, with no behaviour change (state each line).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings files under tmp_path; real Vosk model;
real Listener on WAV fixtures with an injected sender; test-only lock/quit names; all lessons):
- cards: 2 commands → 2 cards with quoted phrase, keycaps texts and "90% min"/"3 s cooldown"; unknown word → warn
  outline + message; last command → Delete disabled with the reason;
- delete: Delete → confirm shown, Keep restores, Delete removes the command from settings.json and the listener
  restarts with one command (ONE live listener thread, L18);
- recorder: real Tk key events delivered to the recording field (event_generate; the investigator measures how to
  deliver them to a withdrawn root) → "alt+c", "ctrl+shift+k", "f5", "m"; Esc cancels and keeps the old value;
  a key Tk cannot name → no change + a hint; every recorded string passes `keyboard.parse_hotkey`; no global hook is
  installed (assert `keyboard` has no hooks after recording);
- "Type it instead" → entry; a bad typed hotkey shows the error and disables Save;
- slider/stepper: values, bounds 0–60, typed "abc" → error; Save disabled until valid;
- add: the form opens at the top, Add disabled while open; Save adds the command (file + listener) and a WAV of the
  new phrase fires its hotkey through the injected sender; edit in place keeps the card order;
- REGRESSION: the recorder test ("alt+c" captured from real Tk key events; pre-fix has no recorder).

OUT OF SCOPE: Activity tab, Settings tab (v2-04), sound on trigger, global hotkey hooks, actions other than hotkeys,
recognition changes, the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; only the main thread touches Tk (L22); never open the real mic, send real keys (the recorder
reads Tk events only — it must never call `keyboard.press`/`send` in tests), show a window (L27), or touch the user's
real app, settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf`
and report any failing test BY NAME.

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
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)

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

**Investigation complete — read-only, no repo writes.** (Scratch scripts live in `%TEMP%\v203-inv`; `git status` untouched.)

```
ITEM / TIER        v2-03 Commands tab (design #p-commands) — Tier 2, risk: high, KIND: code

SYMPTOM            Observed by reading (not a defect, it is un-built work): window.py has no card, keycap,
                   recorder, slider-50–100 or stepper anywhere — `grep -c` on window.py: recorder 0, KeyPress 0,
                   stepper 0, parse_hotkey 0. What is there is the v1-01a editor: `_render_editor` window.py:897
                   builds one plain text row/command at :911-913 `f'{phrase}  →  {hotkey}   confidence {..:.2f}
                   cooldown {..:g}s'` with text Edit/Delete buttons (:919-926), a form BELOW the list
                   (`_build_editor` :612, `form_frame` :653, typed `hotkey_entry` :674-677), one shared confirm
                   frame (:633-651) and a 0.50–1.00 slider (:707). Design reference: design/ui-v2.html:144-158
                   (.cmd/.confirm/.editor/.recorder/.stepper), :258-267 (#p-commands), :414-431 renderCommands,
                   :448-479 renderEditor, :482-492 keydown recorder.

ROOT CAUSE         Not a defect — the design is simply not built. Two real findings for the plan:
                   1) MEASURED — **real Tk key events cannot be delivered to a withdrawn root**, so the item's
                      recorder-test recipe as written is impossible. Tk redirects KeyPress to the FOCUS window
                      (Tk 8.6 `event`/`bind` man, tcl-lang.org; tkEvent/TkFocusKeyEvent behaviour): with the
                      root mapped and the focus on an Entry, `event_generate("<KeyPress>",keysym="q")` on the
                      Entry AND on the root ran both the entry and root bindings; with the focus on the root,
                      the same generate on the Entry ran only the ROOT binding. A withdrawn toplevel cannot take
                      focus: `focus -force` on it leaves `focus` = '' (measured). Result: on a withdrawn root the
                      widget binding and a root binding both stay empty while a Button-1 on the same window
                      fires (control) — and on a mapped `overrideredirect` 1×1 CTk root at +32000+32000 with
                      `focus_force()` the identical generate delivers (focus → '.', mapped 1, screen 2560x1440).
                   2) MEASURED — the Tk→keyboard name mapping (prototype run, all four target strings built from
                      real events): keysyms a,z,m,0..9 → char, lowercase ('K' under Shift → 'k'); F1/F5/F12 →
                      'f1/f5/f12'; space/Return/Tab/Escape; Left/Right/Up/Down/Home/End/Prior/Next/Insert/
                      Delete/BackSpace; punctuation arrives as named keysyms ('minus','equal'…) with
                      `ev.char` = '-' etc.; Shift+1 arrives as keysym 'exclam' (unmappable → the
                      "no change + hint" path). State bits: Ctrl 0x4, Shift 0x1, Alt **0x20000** (tkWinX.c:1378
                      ALT_MASK; tkInt.h:1020 `ALT_MASK (AnyModifier<<2)`, AnyModifier 1<<15 → 0x20000; also
                      matched at 0x10). Produced 'alt+c','ctrl+shift+k','f5','m','ctrl+alt+delete' all pass
                      `keyboard.parse_hotkey`, and after them `keyboard._hotkeys == {}`, `_listener.listening
                      is False` (no hook). Related, MEASURED: CTkSlider `set()` writes its variable (a trace
                      fires) but never calls `command=` and CLAMPS out-of-range (42.4→50.0) — ctk_slider.py:336-341,
                      395-402 (L23 confirmed); a command stored below 0.5 is silently raised to 0.5 on Edit (pre-existing).
                   3) SEAM GAP: design caps cooldown at 60 s but settings._cooldown_problem (settings.py:99-101)
                      has no upper bound, so a UI-only cap makes the editor stricter than the file rule.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS 1. window.py: rebuild `_build_editor`(:612)/`_render_editor`(:897) into header (count + Add
                   disabled while open) → card per command (quoted phrase, `widgets.keycaps`, "90% min"/"3 s
                   cooldown", warn outline + "Skipped: the model does not know …" from listener.unknown_words,
                   Edit/Delete, last-one Delete disabled + reason, inline Delete?/Delete/Keep) → editor card
                   inserted at row 0 (Add) or the command's row (Edit) → footer help. KEEP every existing
                   attribute name (editor_rows, form_open, pending_delete, confirm_label, delete_reason_label,
                   add_button, editor_notice_label, phrase_var/hotkey_var/confidence_var/cooldown_var,
                   *_problem_label, form_save_button) so tests/editor_helpers.py and the 724-line editor test
                   file survive (L50); `_editor_key` must also key on controller.model/model_error or the warn
                   outline never appears.
                   2. Recorder in window.py (pure mapping helper in widgets.py so it is testable without Tk):
                   `root.bind("<KeyPress>", …)` only while recording, unbound in cancel/save/close/tab-switch;
                   Esc cancels; mods from state 0x4/0x20000/0x1; printable keys from `ev.char`, named keys
                   from the measured table; result validated by settings.validate_command
                   (keyboard.parse_hotkey); "Clear" + "Type it instead" entry; NO keyboard hook.
                   3. Slider from_=50 to=100, number_of_steps=50, "%" label driven by the variable trace (not
                   `command=`); cooldown stepper −/value/+ (0.5 s, 0–60, typed text validated) with the cap as a
                   window rule unless the Architect adds it to settings.
                   4. REGRESSION test: `tests/test_commands_recorder.py` (own mapped off-screen overrideredirect
                   CTk root, withdrawn+destroyed at the end), test name
                   `test_the_recorder_captures_alt_c_from_real_tk_key_events`; run from repo root:
                   `py -3 -m pytest -q -rf tests/test_commands_recorder.py`. Pre-fix it fails on the
                   `pytest.fail("the commands recorder is not built yet")` guard (assertion, no load error).
                   Cards/delete/add tests → new `tests/test_commands_cards.py`.
                   5. Suites that must stay green: tests/test_commands_editor.py (with the 3 wording assertions at
                   :199, editor_helpers.py:109-115, test_ui_shell.py:264 updated), test_ui_shell.py, test_window.py
                   (:147), test_mic_picker.py, test_activity.py (:635 pins widgets.keycaps and must not change).

ALTERNATIVES CONSIDERED 1. Keep the withdrawn root and drive the recorder with a synthetic `tkinter.Event`
                   object — rejected: it skips the only risky part (real Tk delivery + bind/unbind lifecycle),
                   so the test would pass with a binding that never works.
                   2. Capture the keys with a global `keyboard` hook (hook_key/add_hotkey) — rejected: out of
                   scope in the item, and it starts keyboard's listener thread (measured: `_listener.listening`
                   turns True on the first hook) in the user's desktop.
                   3. Put the 60 s cooldown cap in settings (one rule everywhere) — rejected for now: it changes
                   load() semantics for a hand-edited file (a 90 s entry would become "broken"); window-level cap
                   is the no-behaviour-change route.

RISK / BLAST RADIUS window.py ~600-1140 (editor section) plus the _paint_editor/_editor_key cache; a stale root
                   `<KeyPress>` binding would swallow typing in the whole window if any exit path forgets unbind;
                   `focus_force()` in the recorder test steals focus briefly (one invisible window); ~1000 lines
                   of tests name editor attributes (L50: grep before removing any); the ONE apply path
                   `_start_apply`/`apply_settings` and `check_model` polling must not change; widgets.keycaps
                   behaviour is pinned by test_activity.py:635. Must NOT change: settings/listener/controller
                   rules, recognition, mic picker, Activity tab, frozen-build compatibility.
                   FYI/HYPOTHESIS: a stored min_confidence < 0.5 is silently clamped to 0.5 on Edit (pre-existing).

QUESTION FOR ARCHITECT  The recorder test needs a MAPPED window (measured: the only way to get real Tk key
                   events). May its test module map its own `overrideredirect` 1×1 CTk root far off-screen
                   (+32000+32000, no taskbar/Alt-Tab entry) and `focus_force()` it, as a documented exception to
                   "root withdrawn"/L27? If not, "real Tk key events" must be dropped from the item and the
                   recorder can only be tested through a synthetic event object.

## LESSONS PROPOSED
- Tk delivers `event generate` KeyPress only to the FOCUS window; a withdrawn toplevel can never take focus (`focus -force` leaves `focus` = ''), so key events to it are dropped while Button events fire. Key-event tests must map an `overrideredirect` off-screen root and `focus_force()` it. (measured)
- Real Tk state bits on win32: Ctrl 0x4, Shift 0x1, Alt 0x20000 (tkInt.h:1020 ALT_MASK, tkWinX.c:1378); Shift uppercases a letter keysym and Shift+1 arrives as keysym `exclam`, so map printable keys from `ev.char` and keep a keysym table for named keys. (measured)
- `CTkSlider(variable=…)`: `set()` writes the variable (traces fire) but never calls `command=`, clamps out-of-range instead of raising, and constructing it with an out-of-range variable leaves the variable unclamped while the slider shows `from_`. (measured; extends L23)
```

## Gate 1 decision (Architect)

APPROVE — the recorder test may map its own off-screen overrideredirect root, under the limits below.

AMENDED SCOPE: item.md for v2-03-commands-ui stands in full (DESIGN 1-4, SCOPE, TESTS, OUT OF SCOPE, FORBIDDEN PATHS, RULES), with these changes only:
1. Recorder tests exception to "root withdrawn":
   - Only `tests/test_commands_recorder.py` may map its own CTk root.
   - That root is `overrideredirect(True)`, 1×1, at +32000+32000, with no taskbar or Alt-Tab entry, and it calls `focus_force()`.
   - A module-scoped fixture creates the root, then withdraws and destroys it in `finally`.
   - After `focus_force()` + `update()`, the test asserts that `focus_get()` is not None. If focus is not taken, the test fails with a clear message. It does not skip.
   - Every other test module keeps the withdrawn root.
2. Cooldown cap 0–60 s is a window rule only. `settings.py` stays unchanged. A stored value above 60 shows the field error and disables Save until the user fixes it. The file is never rewritten silently.
3. A stored `min_confidence` below 0.50 must not change silently on Edit. Show a line in `warn`, for example "Stored 42% raised to 50% on save". Test it.

Builder notes (not scope changes):
- When recording starts, move focus to the recorder field, which is not a text widget. The `<KeyPress>` handler returns `"break"`, so no key reaches the phrase entry or the "Type it instead" entry.
- Unbind on every exit path: Esc, a captured key, Clear, Cancel, Save, a tab switch, window hide or close, and the listener apply. Test that a KeyPress after each of Esc, Cancel and a tab switch leaves the hotkey unchanged.
- Map printable keys from `ev.char` and named keys from the measured keysym table. An unmappable key (for example `exclam`) leaves the value unchanged and shows the hint.
- Assert `keyboard._hotkeys == {}` and that `keyboard._listener.listening` is falsy after every recording. Cite `keyboard/__init__.py` lines for these private names.
- Drive the slider "%" label from the variable trace, not from `command=`.
- `widgets.keycaps` behaviour stays as test_activity.py:635 pins it.
- Report the three updated wording assertions (test_commands_editor.py:199, editor_helpers.py:109-115, test_ui_shell.py:264) in the result as old text → new text.
- Lessons proposed (Tk focus/KeyPress, win32 state bits, CTkSlider set/clamp): accepted for the lessons file. The Architect writes them; the builder does not.

Recommendation: Start the builder on this plan now. Watch the recorder test's focus-steal in the gate-2 review.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — Does it fix the item completely? — **FAIL** (one real gap)

The v1-01a rows/form are gone: `_build_editor` now builds header + cards + an editor card, and `_render_editor` is the only list-building path (`window.py:656-762`, `903-965`), so nothing of the old UI survives on another path. Cards, inline confirm, add-at-top / edit-in-place, slider, stepper, footer and the Save/apply path all match DESIGN 1–4 and the gate notes (evidence: `window.py:966-1063`, `1065-1225`, `1400-1517`; tests below).

But the recorder mis-maps **Space**, a key the DESIGN explicitly has the investigator measure:
- `widgets.py:118-119` returns `ev.char` for any single printable char **before** the named table (`:122`). A real Tk Space press carries `char=' '` (measured: `event_generate(keysym="space")` → `e.char == ' '`), so `key_name("space"," ")` returns `' '`, never the `NAMED_KEYSYMS["space"]` entry (`widgets.py:91`).
- Reproduced through the real recorder (mapped off-screen root, real Tk event): `hotkey_var == ' '`, `recording == False`, and because `_refresh_recorder_ui` strips the value (`window.py:1630`) the field shows the idle placeholder `"Click, then press the keys"` while `keyboard.parse_hotkey(" ")` succeeds, so **Save stays enabled** — the form looks empty but saves a hidden space hotkey.
- `ctrl+space` / `alt+space` → `"ctrl+ "` / `"alt+ "` → `parse_hotkey` ValueError → `_on_recorder_key` shows the "cannot be recorded" hint (`window.py:1603-1610`); value unchanged. A common hotkey is unrecordable even though the named-key table covers it.

Fail-before (`04-failbefore.result.md`): before exit 1 "the commands recorder is not built yet", after exit 0 — a valid absence guard for the recorder regression, but it does not exercise the mapping.

## Tests I ran
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py` → **14 passed**, 24.4 s.
- `py -3 -m pytest -q -rf tests/test_commands_editor.py tests/test_window.py tests/test_ui_shell.py tests/test_activity.py` → **74 passed**, 78.8 s.
- `py -3 -m pytest -q -rf` (item TEST-CMD) → **233 passed, 2 skipped**, 144.7 s, no failures.
- Repros in OS temp only (no repo writes): stored `cooldown_sec=90` on Edit → `cooldown_problem_label == "seconds"`, Save disabled, file untouched; Space/Ctrl+Space as above.

**Test-quality note:** the recorder tests arm via `recorder_clicked()` directly (documented; the clipped 1×1 root cannot take a real click) and assert the canvas binding — acceptable but the click path is not end-to-end. Events are generated on the root, so "the key never lands in the phrase entry" rests on the `state == "disabled"` assertion, not on delivery. The private pins (`keyboard._hotkeys == {}`, `_listener.listening` falsy) are real (verified against installed 0.13.5). The decisive gap: **no Space case**, which is exactly why the mapping defect shipped.

## Q2 — Findings
- **major** — Space mapping (above): recorder saves a hidden `" "` hotkey with an apparently empty field and cannot record `ctrl/alt+space`; no test covers it.
- **major** — Gate note 2 is half-implemented: a stored `cooldown_sec > 60` shows the help `"seconds"`, not the field error, because `_set_field_message` suppresses pre-touch problems (`window.py:1276-1280`); verified with a 90 s file: Save disabled, no error, no notice (contrast the stored-confidence notice `window.py:1286-1297`). No test for the stored-90 case. (`settings.py` untouched, file never silently rewritten — those parts hold.)
- **minor** — the card's phrase is ellipsized at `RECENT_PHRASE_MAX = 24` (`window.py:196`, `2303`), a Recent-tab constant, regardless of width: "the weather is nice today" renders as "the weather is nice tod…". Design `.cmd .phrase` ellipsizes on overflow.
- **minor** — style-only deviations: quote glyphs use `TEXT` not `FAINT`; recorder border is not dashed / accent-tinted while armed; stepper is three widgets, not one pill. No behaviour impact.
- **minor** — `tests/editor_helpers.py:172-175` `states()` raises KeyError for a card in inline-confirm (rows then have no `edit`/`delete`); not hit today, but the helper is fragile.
- **minor** — the "Clear" link and the `hide()/close()/apply` unbind paths have no test (gate only required Esc/Cancel/tab-switch, which are covered). Scope is clean: no `settings.py`/`listener.py`/`controller.py` edits, no new deps, no forbidden paths.

## LESSONS PROPOSED
- A Tk Space KeyPress carries `ev.char == ' '`; a keysym→name mapper must consult the named-key table before a printable `char`, or `space`/`ctrl+space` mis-map (`widgets.py:118`). Evidence: measured event + Ctrl+Space hint.
- A "stored value violates a window-only rule" case needs its own up-front error/notice plus a test; the touched-only error line hides it. Evidence: stored `cooldown_sec=90`.
- [runner] The item's fail-before ran only the REG test; the other 13 new tests were never fail-before checked per test (all would fail on `require_cards`/`require_form` guards by inspection).

VERDICT: REJECT: recorder mis-maps Space (hidden " " hotkey, ctrl/alt+space unrecordable, untested) and stored cooldown >60 shows no field error (gate note 2, untested)

Reason: audit REJECT: recorder mis-maps Space (hidden " " hotkey, ctrl/alt+space unrecordable, untested) and stored cooldown >60 shows no field error (gate note 2, untested)