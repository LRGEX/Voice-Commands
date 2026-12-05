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

ITEM: v2-01 UI shell — design tokens from design/ui-v2.html, the new header (status orb + master Listening switch), segmented tabs Activity / Commands / Settings, footer, Dark/Light/System theme saved in settings, and the approved logo as the window, tray and .exe icon
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html (user: "everything approved the logo and everything", ledger I13) + Roadmap v2.1 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The window (window.py, ~1090 lines) uses CustomTkinter defaults: a CTkTabview with "Status" and "Commands", dark mode
fixed at window.py:166, the default CTk window icon, and a plain-circle tray icon (tray.py:63 `icon_image`). The user
approved the v2 design (design/ui-v2.html) as the locked spec. This item builds its FRAME; the tab contents are
rebuilt in v2-02 (Activity), v2-03 (Commands), v2-04 (Settings).

DESIGN (binding; the HTML is the reference — read its CSS tokens and layout, ignore its "Prototype controls" panel):
1. `ui_theme.py` (new): the design tokens as CustomTkinter colour tuples `(light, dark)` taken from the HTML's `:root`
   and `:root.light` blocks (win, surface, surface-2, surface-3, border, text, muted, faint, accent, accent-2, ok,
   warn, bad), radii (10 / 7) and the font family "Segoe UI Variable Text" → "Segoe UI" fallback with the HTML sizes
   (base 13, h1 17, label 11 bold uppercase). One place; every widget reads from it.
2. Window: 480 × 660 logical, min size 440 × 560, resizable. Top to bottom (HTML `.header`, `.tabs`, `.body`,
   `.footer`):
   - header: status orb (42 px circle, tinted background + 14 px core in ok/warn/bad by state; a slow breathe animation
     while listening via `root.after`, ≤ 10 frames/s, stopped when hidden), title "Listening"/"Paused"/"Microphone
     problem", subtitle ("2 commands · <mic name>" / "Turn on to listen for your commands" / the error), and the MASTER
     Listening switch on the right (`controller.toggle()`, follows the real state, disabled on error — L23).
   - a `CTkSegmentedButton` "Activity | Commands (n) | Settings" that swaps three frames (replace the CTkTabview).
   - footer: "Offline · nothing leaves this PC" left, "Close hides to tray" right (11 px, faint).
3. Content moves (no behaviour change; v2-02..04 restyle them): today's Status content → Activity; today's commands
   editor → Commands; today's Microphone section + Start with Windows switch → Settings. Every existing behaviour and
   test keeps working (state which test lines changed and why; no assertion weakened).
4. Theme: settings.json gains `"theme": "dark" | "light" | "system"` (default "dark"; invalid → default + error, the
   settings.py pattern; old files without the key load as "dark"). Settings tab gets the Dark/Light/System segmented
   control; `ctk.set_appearance_mode(...)` applies it live and Save persists it through the existing serialised save
   (L32). Replace the fixed `set_appearance_mode("dark")` at window.py:166.
5. Logo (HTML `.titlebar .logo`): a rounded square in the status colour with a dark vertical pill in the centre.
   - `icons.py` (new): draws it with Pillow at any size and colour (no image files committed except the generated
     `.ico`); tray icon = the logo in the state colour (ok/warn/bad) replacing tray.py's circle; window icon via
     `iconbitmap`/`iconphoto` (cite the docs; CTk may override the icon after start — the investigator MEASURES when to
     set it); `build_exe.py` passes `--icon <generated .ico>` (multi-size 16/24/32/48/64/256, ok colour) so the .exe,
     the Start-menu shortcut and Apps & features show it; the installer's `UninstallDisplayIcon` already points at the
     exe.
6. Footer/header text uses `version.VERSION` nowhere yet (About is v2-04).

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn; real settings under tmp_path; all
lessons; test-only lock/quit-event names, L46):
- the header shows the right title/subtitle/orb colour for listening, paused, error, and the master switch follows the
  state after toggles from the switch, the tray and the controller (L19);
- the segmented control shows each frame; "Commands (n)" follows the command count after an editor Save;
- theme: default dark; Settings → Light applies `get_appearance_mode() == "Light"` and saves `"theme": "light"`;
  old settings without the key load as dark; an invalid value → dark + one error;
- logo: `icons.logo(size, colour)` returns an RGBA image whose centre pixel is the dark pill and whose corner pixel is
  transparent; the tray image per state uses the right colour; the generated `.ico` holds the 6 sizes;
- the breathe animation stops while the window is hidden (no `after` job pending) and runs ≤ 10 frames/s;
- all existing window/editor/mic/autostart tests pass (moved, not weakened);
- REGRESSION: the header-follows-state test (pre-fix has no header orb/switch).

MANUAL CHECK (builder): build the exe (`py -3 build_exe.py`) and run its `--self-test` (RESULT ok). No screenshots:
never show (deiconify) a window on the user's desktop (L27). The Architect checks the look after accept.

OUT OF SCOPE: the Activity/Commands/Settings tab CONTENT redesign (v2-02..04), level meter, hotkey recorder, sound
on trigger, the installer (except that it picks up the new exe icon automatically), recognition changes,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call (CTkSegmentedButton, set_appearance_mode, iconbitmap/iconphoto, PIL ImageDraw rounded_rectangle,
PyInstaller --icon); only the main thread touches Tk (L22); never show a window or dialog (L27); never touch the
user's real app, Run value, settings or install (L42, L46).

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
- L37 Audio on this PC: only MME (and DirectSound) accept 16000 Hz/1 ch/int16; WASAPI and WDM-KS refuse. MME cuts
  device names to 31 chars; one mic appears on 4 host APIs, so look names up on MME only. `import sounddevice` costs
  ~237 ms (Pa_Initialize) — never import it lazily in a Tk callback. Hot-plug needs `sd._terminate()`+`_initialize()`
  with no open stream. (v1-01b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L40 PyInstaller 6 onedir: `--add-data` lands in `_internal/`, never beside the .exe (the model is copied post-build).
  `--collect-all vosk` pulls tqdm → pandas/scipy (267 MB): exclude them (177 MB with the model). A `--windowed` exe has
  `sys.stdout = None`: the self-test's evidence is its `--report` file. Build: `py -3 build_exe.py` (~30 s). (v1-02)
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
v2-01 UI shell — Tier 2, KIND code, risk high. No defect to find; the packet is the measured ground rules the Builder would otherwise burn runs on.

SYMPTOM
Not a defect ("not reproduced: nothing to reproduce"). Current state, measured at HEAD cc6752e:
`grep -n set_appearance_mode window.py` → `166: ctk.set_appearance_mode("dark")`; `271: self.tabs = ctk.CTkTabview(self.root, command=self._on_tab_changed)` (271-274: tabs "Status"/"Commands"); `tray.py:63 def icon_image(colour)` = plain ellipse; `tray.py:70 IMAGES = {state: icon_image(colour) …}`.

ROOT CAUSE (the gap: no tokens/theme/logo/header; plus 7 measured traps)
All MEASURED in installed customtkinter 6.0.0 / pillow 12.3.0 with a withdrawn probe root in %TEMP%:
1. Window icon: `CTk.__init__` schedules `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) which sets CustomTkinter's own .ico unless `_iconbitmap_method_called` (ctk_tk.py:62, 240-247). Probe: after `iconphoto(...)` the flag stays **False** (so the 200 ms job overwrites it); after `iconbitmap(path)` it is **True**. ⇒ set the window icon with `root.iconbitmap(<generated .ico>)`, never iconphoto.
2. PIL drops the 256 px ICO entry when the source image is smaller than 256: a 64 px source saved with `sizes=[16…256]` reads back **5** sizes; a 256 px source reads back **6** (dir entries 6, 5 010 B, 46.5 ms). ⇒ draw the .ico from `logo(256, …)`.
3. Theme: `set_appearance_mode` on a WITHDRAWN root keeps it withdrawn (`state()=="withdrawn"`, `winfo_viewable()==0`) and tuple colours repaint live (label fg `#eeeeee`→`#111111`→back). But `CTk._set_appearance_mode` → `_windows_set_titlebar_color` (ctk_tk.py:333-338) withdraws + restores the saved state (ctk_tk.py:319-327): HYPOTHESIS (source only, never shown on screen) that a VISIBLE window flickers on a live theme change. `get_appearance_mode()` returns only "Light"/"Dark" — "system" is not representable (customtkinter/__init__.py:60-65), so the setting must be stored separately.
4. A CTk root ALWAYS has a pending timer: `after info` shows `('…update','timer')`, the AppearanceModeTracker 30 ms loop (appearance_mode_tracker.py:11, 35, 92). ⇒ the item's "no after job pending" is unachievable; assert the breathe job's own id (probe: `after_cancel(id)` removes it from `after info`).
5. Existing window tests never pump Tk — they call `window.drain()` directly (tests/test_window.py:321 etc.; `wait_until` only sleeps). An `after`-driven breathe therefore never ticks in tests: the tick must be a plain method the test calls, re-arming at ≥100 ms.
6. `CTkSegmentedButton`: `set(v)` does NOT run `command` (probe: `calls==[]`; source :378-400 only with `from_button_callback`); a test "click" is `set(v, from_button_callback=True)`. `get()` is `""` before the first `set`. `configure(values=[…])` keeps `_current_value` stale (probe: `get()=="Commands (2)"` after the label became "(3)") ⇒ re-`set` the selected value after changing the count label.
7. `CTkSwitch.toggle()` on a disabled switch does nothing (probe: value unchanged, command not called).

Blast radius (grep/file:line): `window.py:166` fixed dark; `:271-274` CTkTabview; `:478-497` and `:776-795` read `self.tabs.get()==COMMANDS_TAB` (the segment text now carries "(n)"); `:742-747` `_start_apply` builds `settings.Settings(...)` with 4 kwargs ⇒ a `theme` field would be RESET on every command Save; `:939-...` `_render_status`; `tray.py:53-70` read by `self_test.py:116-118` and `tests/test_tray.py:15`; `settings.py:200-215` load / `:242-247` `_as_dict`; `tests/test_packaging.py:19-24` — `LOCAL_MODULES` must gain `icons`/`ui_theme` or `imported == set(RUNTIME_PACKAGES)` FAILS; `self_test.py:60-64` `_check_imports` names; `tests/test_tray.py:27-40` samples the CENTRE pixel — with the logo the centre is the dark pill in all three states (probe: `(21,23,28)`), so `len(set(centres))==3` fails; the 13 `window.status_text == controller.status_text` asserts (L19) must keep a label to read.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `ui_theme.py`: tokens as `(light, dark)` tuples; orb tints precomputed — measured: ok/warn/bad at 16 % over win = `#1a332b/#d7f0e5`, `#383021/#f5ecdb`, `#382226/#f5dee0`; family "Segoe UI Variable Text" IS installed, keep the "Segoe UI" fallback.
- `icons.py`: `logo(size, colour)` = rounded square (radius `size*4/14`) + centre pill `#15171c` (probe: corner `(0,0,0,0)`, centre `(21,23,28,255)`, `(size//2, size//8)` = badge colour, sizes 16-256); `write_ico(path)` from a 256 px image. `tray.py`: `IMAGES = {state: icons.logo(64, token)}` + keep `ICON_SIZE`/`COLOURS`/`icon_image` names or update `self_test.py:116` and `tests/test_tray.py:15`.
- `window.py`: header frame (orb 42 px CTkFrame + 14 px core, title/subtitle, master `listening_switch` moved there — keep `_on_switch` → TOGGLE_THREAD), `body` frame + 3 frames swapped by `CTkSegmentedButton` with a separate `self.current_tab` used by `check_model`/`_on_tab_changed` (never `self.tabs.get()`), footer; keep `show_commands_tab()` body unchanged (20 test call sites + 13 `mic_menu` uses rely on it), keep `status_label` + `notice_label`/`recent_frame` inside the Activity frame, keep `DOT_COLOURS` names remapped to the tokens; `root.iconbitmap(icons.write_ico(tempfile…))`; `theme` applied BEFORE `CTk()` and persisted through `_start_apply` (add `theme=state["theme"]`).
- `settings.py`: `theme: str = "dark"` as the LAST field; load: missing key → "dark" with no error, invalid → default + one error, file never rewritten; `_as_dict` writes it. `editor_state()` gains `"theme"`.
- `build_exe.py`: generate the 256 px ico into the work folder, `--icon <that path>`.

REGRESSION: `test_ui_shell.py::test_the_header_shows_the_state_and_the_switch_follows_it` — file `tests/test_ui_shell.py`, command `py -3 -m pytest -q tests/test_ui_shell.py -k header`. Fail-before: import `icons`/`ui_theme` only via `app_helpers.tray_module(...)` and guard window attributes with `pytest.fail("… not built yet", pytrace=False)` (L18 — never `import ui_theme` at module level, no load-error words); theme asserts as `getattr(config, "theme", None) == "dark"` booleans (a `Settings(theme=…)` call would TypeError pre-fix, not assert).
Must stay green: full suite (`py -3 -m pytest -q`), i.e. test_window, test_commands_editor, test_mic_picker, test_tray, test_settings, test_packaging, test_self_test, test_installer.

ALTERNATIVES CONSIDERED
- `iconphoto` + `ImageTk.PhotoImage` instead of a generated .ico: rejected, measured — it does not set `_iconbitmap_method_called`, so CTk's 200 ms job replaces it.
- Committing `assets/logo.ico` and bundling it with `--add-data`: rejected; PyInstaller 6 puts it in `_internal/` (L40), so window.py would need a `sys._MEIPASS` branch; generating it at runtime (46.5 ms, 5 KB) removes that.

RISK / BLAST RADIUS
The three frames move every widget; keep the attribute names (`listening_switch`, `status_label`, `notice_label`, `recent_frame`, `command_labels`, `editor_*`, `mic_menu`, `autostart_switch`) or ~40 asserts break. Theme through `_start_apply` stops+starts the listener (controller.py:500-504) — a ~0.1-2 s listening gap for a colour change. Must NOT change: `status_text` vs controller agreement (L19), the tray's five menu items/tooltip cap (L16), recognition, `settings.save` atomicity, one shared Model. Window size 480×660 / min 440×560 breaks no test (no geometry assert).

QUESTION FOR ARCHITECT
The design disables the master switch on error, but today that switch IS the retry path (`toggle()` → `start_listener`, controller.py:340-350) and v2-02's "Try again" banner does not exist yet — only the tray's Listening can recover during v2-01. Disable it now as designed, or keep it enabled until v2-02?

## LESSONS PROPOSED
- CTk 6.0.0: `iconphoto` is silently replaced by the after(200) titlebar-icon job; only `iconbitmap` sets `_iconbitmap_method_called` (ctk_tk.py:74, 236-247). Measured.
- A CTk root never has zero pending `after` jobs (AppearanceModeTracker's 30 ms loop, appearance_mode_tracker.py:11/35/92); pin animation jobs by their id, never by "after info is empty".
- PIL's ICO writer drops any `sizes` entry larger than the source image (64 px source → 5 sizes; 256 px source → 6). Measured.
- `CTkSegmentedButton.set()` does not run `command` and `configure(values=…)` leaves `_current_value` stale; "click" = `set(v, from_button_callback=True)`, and re-`set` after re-labelling. Measured.

## Gate 1 decision (Architect)

APPROVE — disable the master switch on error as designed; the plan matches the item scope.
Notes for the Builder:
1. Switch on error: disable it as item.md says. The tray Listening item stays the retry path until v2-02 adds "Try again". No user sees the build between v2-01 and v2-02, because the install happens after v2-04. Pin it with a test: in the error state the switch is disabled, and a later recovery from the tray enables it again and it follows the state (L19, L23).
2. Theme persistence: `_start_apply` passes `theme=state["theme"]`. Add a test: set the theme to Light, save an edited command, reload settings.json, and assert `"theme": "light"` is still there. The listener restart on a theme Save is accepted.
3. Tray test change: replace the centre-pixel sample in `tests/test_tray.py` with the badge point `(size//2, size//8)`. Keep the assert that the 3 states give 3 different colours. List every changed test line and the reason in the result.
4. Window .ico: write it once per process to a unique temp path. Delete it on Exit if you can, and ignore a failed delete. Never write it beside the exe or into the repo.
5. Breathe: the tick is a plain method that re-arms only while the window is visible and listening, at an interval of 100 ms or more. Tests assert that the job id is cancelled; they do not assert that `after info` is empty (measured trap 4).

Recommendation: start the Builder on this plan.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## AUDIT — v2-01 UI shell (second/adversarial)

### Q1 — Does it fix the item completely?
Claim by claim, checked at file:line:

| Claim (item) | Verdict | Evidence |
|---|---|---|
| 1. `ui_theme.py` tokens, "every widget reads from it" | **FAIL (major)** | Tokens are correct vs `design/ui-v2.html:11-31` (win/surface/…/ok/warn/bad, radii, font). But `ui_theme.WIN`, `SURFACE`, `SURFACE_2/3`, `BORDER`, `TEXT`, `ACCENT_2`, `RADIUS`, `RADIUS_S` are **never read** (grep: only MUTED/FAINT/WARN/OK/BAD/font are used in `window.py:137-145,387-417`). Measured on the real widget tree: `root.cget("fg_color") == ['gray92','gray14']` (the HTML maps `--win` → "CTk root fg_color", `ui-v2.html:12`), segmented button `selected_color=['#3B8ED0','#1F6AA5']`, `unselected_color=['#979DA2','gray29']`, `corner_radius=6` (design `--radius: 10`), header title `['gray10','#DCE4EE']` instead of `#e9ebf0`/`#1b1e24`. The approved palette is not what the shell paints. |
| 2. header: 42 px orb + 14 px core, title/subtitle, master switch | **PASS** | `window.py:369-398` (orb/core constants 131-134), `_render_header:1194-1212`, switch disabled on error `1180-1185`; breathe `1234-1300` (150 ms, stopped on hide). |
| 2. `CTkSegmentedButton` swaps three frames | **FAIL (major, state)** | Frames swap (`_show_frame:655-663`), but at build `_current_value` is `""` and nothing calls `tabs.set(ACTIVITY_TAB)`. Measured right after build+drain: `tabs.get() == ''` while `activity_tab` is gridded — the Activity segment is drawn unselected (visual regression vs the CTkTabview, which always showed a selection). It only heals on the first click or when the command count changes (`_sync_commands_tab:702-716` returns early while the label is still "Commands (0)"). |
| 3. content moves, no behaviour change | **PASS** | Activity=old status, Commands=old editor, Settings=mic+autostart (`_build_settings:565-631`); existing tests pass unchanged. |
| 4. theme in settings + live apply + serialised save | **PASS** | `settings.py:35-39,105-109,219-231,263-266`; `window.py:1401-1426`, `_start_apply:957-963`. Missing key → dark, invalid → dark + 1 error, no rewrite. |
| 5. logo / tray / window icon / .exe icon | **PASS (code), evidence stale (minor m5)** | `icons.py:39-91`; `tray.py:58-72`; `iconbitmap` measured OK (`_iconbitmap_method_called=True`, `wm_iconbitmap` set), `discard_window_icon()` removes the dir; `build_exe.py:87-92`. I rebuilt in an OS-temp `git archive` copy: PyInstaller logged "Copying icon to EXE", `.ico` has 6 sizes, `VoiceCommands.exe --self-test` → `RESULT: ok` (12 modules). |
| 6. footer/geometry | **PASS** | `window.py:96-97,405-419`. |

Commands I ran (real libs, no repo writes):
- `py -3 -m pytest -q tests/test_ui_shell.py tests/test_tray.py tests/test_packaging.py` → **18 passed**, 8.9 s.
- `py -3 -m pytest -q tests/test_window.py tests/test_commands_editor.py tests/test_mic_picker.py tests/test_autostart.py tests/test_settings.py` → **119 passed**, 54 s.
- Temp build + self-test (above), exit 0. Fail-before file read: pre-fix `ui_theme.py is not built yet` (module absent) → after 1 passed; a valid absence fail — but only `-k header` was checked, so 5 of 6 new tests have no per-test before-mode (L18).

Test-quality note: apart from the orb, **no test asserts a shell colour**, so the CTk-default palette above passes silently; the breathe test asserts `window._breathe_size` (bookkeeping set before the widget call) rather than `orb_core.cget("width")`, so a no-op `_set_core_size` still passes; nothing pins `icons.window_icon_path()`/`discard_window_icon()` (Gate note 4).

### Q2 — What it introduces
major:
- **M1** Tokens exist but the shell is painted by CTk defaults (measured above) — DESIGN item 1's "every widget reads from it" and the HTML's explicit CTk mappings (`win`→root fg_color, `radius`→corner_radius, `surface-3`→selected) are not implemented.
- **M2** Segmented control has no initial selected value (measured `tabs.get()==''`), and no test pins it.

minor:
- **m1** Header subtitle keeps the CTk default font (measured size 13) where the design's `.sub` is 12; `FONT_LABEL`/uppercase only reach the footer.
- **m2** Breathe test checks the internal size counter, not the widget.
- **m3** No test for the temp `.ico` lifecycle; `app_helpers.discard_window()` never calls `icons.discard_window_icon()`, so each pytest process leaves one `vcv-icon-*` folder (several observed in %TEMP%).
- **m4** A theme picked while `apply_running`/settings errors stand is applied live but not saved, and `_render_theme` then silently reverts it (no message).
- **m5** `dist/VoiceCommands/VoiceCommands.exe` is 08:54 (pre-change) and `build/VoiceCommands.spec` has no icon: the manual check was not left as evidence in the repo (I re-verified it in temp and it passes).
- **m6** `ui_theme.family()` reads the private `tkinter._default_root` and caches the fallback for the whole process if first called before a root exists.

No scope creep: no deps, no forbidden paths, no test deletions; tray paused grey→amber is design-mandated; guard/test isolation (tmp settings, unique tray name) respected.

## LESSONS PROPOSED
- A "design tokens" item must pin at least one MEASURED widget colour per token group (root `fg_color`, segmented `selected_color`): a green token module can coexist with a shell painted entirely by CTk defaults.
- Replacing CTkTabview with CTkSegmentedButton: pin `tabs.get()` right after build — `_current_value` starts `""` (ctk_segmented_button.py:60), so no segment is highlighted until a click or a count change.
- [runner] A fail-before selector like `-k header` leaves the other new tests' before-mode unrecorded; L18 asks for each new test's pre-fix failure mode.

VERDICT: REJECT: design tokens never applied to the shell chrome (root/tabs/header use CTk defaults) and the segmented control starts with no segment selected

Reason: audit REJECT: design tokens never applied to the shell chrome (root/tabs/header use CTk defaults) and the segmented control starts with no segment selected