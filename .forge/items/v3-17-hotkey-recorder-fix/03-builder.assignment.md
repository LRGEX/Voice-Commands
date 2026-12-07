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

ITEM: v3-17 Reliable layout-independent hotkey recording (Win32 keycode/VK + GetKeyState modifiers + live modifier feedback + Alt/F10 focus guard)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I53 (approved): fix fragile hotkey recording in both the Commands tab recorder and the Settings Pause hotkey recorder so Ctrl+key, F1-F24, Pause/Scroll Lock, Win modifier, and non-Latin (Arabic) active keyboard layouts record reliably without focus theft or silent drops.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on installed build):
Hotkey recording in `widgets.py` + `window.py` is fragile: `Ctrl+key` fails under Arabic/non-Latin keyboard layouts (where Tk sends `keysym='??'` / `'Arabic_...'` and non-printable `char='\x03'`), `Ctrl+symbol` fails, `F13–F24` and `Pause`/`Scroll_Lock` are rejected, `Win` modifier is unsupported, holding `Ctrl` gives no visual feedback, and pressing `Alt` or `F10` triggers Windows' system menu / `<FocusOut>` and disarms the recorder before the main key arrives.

WANTED:
1. Layout-independent key & modifier mapping in `widgets.py`:
   - Add Win32 Virtual-Key (`event.keycode`) mapping (`vk_key_name(keycode)`) used FIRST when `keycode` is provided (integer > 0), with existing `key_name(keysym, char)` as fallback (keeps all existing synthetic-event tests with `keycode=0` or omitted `keycode` working unchanged!):
     - `0x41`–`0x5A` → `"a"`–`"z"`, `0x30`–`0x39` → `"0"`–`"9"`, `0x70`–`0x87` → `"f1"`–`"f24"`, `0x20` → `"space"`, `0x09` → `"tab"`, `0x0D` → `"enter"`, `0x08` → `"backspace"`, `0x2E` → `"delete"`, `0x2D` → `"insert"`, `0x24` → `"home"`, `0x23` → `"end"`, `0x21` → `"page up"`, `0x22` → `"page down"`, `0x25`–`0x28` → `"left"`/`"up"`/`"right"`/`"down"`, `0x13` → `"pause"`, `0x91` → `"scroll lock"`.
     - OEM punctuation VKs (`0xBA`–`0xC0`, `0xDB`–`0xDF`, `0xE2`) mapped via explicit US-layout table or `user32.MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR)` (explicit `argtypes`/`restype`, MSDN URL cited) returning printable ASCII punctuation (e.g. `'-'`, `'='`, `'['`, `']'`, `';'`, `"'"`, `','`, `'.'`, `'/'`, ``'`'``, `'\\'`).
     - Also extend `key_name(keysym, char)` fallback to accept `F1`–`F24` (not just `F1`–`F12`), `"Pause"` → `"pause"`, and `"Scroll_Lock"` → `"scroll lock"`.
     - Recognize Win32 modifier VKs (`0x10`/`0xA0`/`0xA1` Shift, `0x11`/`0xA2`/`0xA3` Ctrl, `0x12`/`0xA4`/`0xA5` Alt, `0x5B`/`0x5C` Win) in `is_modifier_key(keysym, keycode=0)` so pressing a modifier alone never fails or stops recording regardless of layout.
   - Update `hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None)`:
     - Keep signature backward compatible (`keycode=0, pressed_modifiers=None` optional!).
     - Combine modifier bits from `state` (`MOD_CTRL`, `MOD_ALT`, `MOD_SHIFT`) with any extra modifiers reported by `pressed_modifiers` (iterable of `"ctrl"`, `"alt"`, `"shift"`, `"win"` — ordered `ctrl`, `alt`, `shift`, `win`, deduplicated).
   - Provide `win32_pressed_modifiers()` helper using `ctypes.windll.user32.GetKeyState` (`VK_CONTROL=0x11`, `VK_MENU=0x12`, `VK_SHIFT=0x10`, `VK_LWIN=0x5B`, `VK_RWIN=0x5C`, checking `& 0x8000`, explicit `argtypes`/`restype`, MSDN URL cited; never raises).
2. Robust window-only recording in `window.py` (BOTH Commands recorder and Settings Pause hotkey recorder):
   - Add injectable `read_modifiers=None` seam on `StatusWindow.__init__` (defaults in body to `widgets.win32_pressed_modifiers`, so tests can inject deterministic modifier sets without touching real OS key state!).
   - Pass `keycode=getattr(event, "keycode", 0)` and `pressed_modifiers=self._read_modifiers()` into `widgets.hotkey_from_event(...)` in both `_on_recorder_key` and `_on_pause_recorder_key`.
   - **Live held-modifier feedback:** when a modifier-only key is pressed while armed (`is_modifier_key(...)` is True), update the armed recorder's label to show the held modifiers (e.g. `"Ctrl + …"`, `"Ctrl + Alt + …"`) and return `"break"`, so the user immediately sees `Ctrl`/`Alt`/`Shift`/`Win` is detected! On `<KeyRelease>` of a modifier while still armed, refresh back to remaining held modifiers or `"Press keys…"` and return `"break"`.
   - **Prevent `Alt`/`F10` menu theft & premature disarm:**
     - Bind BOTH `<KeyPress>` AND `<KeyRelease>` while armed and return `"break"` on both (stops Windows' default `F10`/`Alt` menu activation from stealing focus!).
     - In `_on_pause_recorder_focus_out`, do NOT disarm when focus merely moved to a child widget of `pause_recorder_field` (or while a modifier key is currently held for `Alt`/`F10` combo entry).

SCOPE: `widgets.py`, `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`.

TESTS (real CustomTkinter + real `widgets.py` + injected `read_modifiers`; no visible window, no global hook, no real OS hotkeys):
- **REGRESSION**: `widgets.hotkey_from_event(keysym="??", char="\x03", state=widgets.MOD_CTRL, keycode=0x43)` (simulating Arabic layout `Ctrl+C`) returns `"ctrl+c"`, and `keycode=0x7B` (`VK_F12`) / `0x7C` (`VK_F13`) / `0x13` (`VK_PAUSE`) return `"f12"`, `"f13"`, `"pause"` (fails pre-fix: `keysym="??"` with `char="\x03"` returns `None`, `F13` returns `None`).
- `widgets.hotkey_from_event` with `pressed_modifiers=("ctrl", "win")` and `keycode=0x43` returns `"ctrl+win+c"`; `is_modifier_key("??", keycode=0x11)` returns `True`.
- Window recorder tests (Commands recorder + Pause hotkey recorder) with injected `read_modifiers`:
  - Pressing `Ctrl` alone updates armed text to show `"Ctrl + …"` and stays armed; pressing `C` with `keycode=0x43` and Arabic `keysym="??"` records `"ctrl+c"`.
  - Pressing `F12` (`keycode=0x7B`) and `F13` (`keycode=0x7C`) record `"f12"` / `"f13"`.
  - `<KeyRelease>` returns `"break"` while armed and updates held-modifier preview cleanly; unbinds `<KeyRelease>` on disarm.
  - Focus staying inside `pause_recorder_field` children (or modifier held during `Alt`/`F10`) does not prematurely disarm the pause recorder.
- Existing `tests/test_commands_recorder.py` and `tests/test_pause_hotkey_recorder.py` stay green.

OUT OF SCOPE: `v3.3` features, `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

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
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)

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
v3-17 Reliable layout-independent hotkey recording (Win32 keycode/VK + GetKeyState modifiers + live modifier feedback + Alt/F10 focus guard) · TIER 1 · KIND code

SYMPTOM
Reproduced at the function level (repo HEAD d2466f0, read-only):
  py -3 -c "import widgets; print(widgets.hotkey_from_event('??','\x03',widgets.MOD_CTRL), widgets.hotkey_from_event('F13','',0), widgets.hotkey_from_event('Pause','',0))"
  -> None None None            (Arabic Ctrl+C, F13, Pause all unusable)
  widgets.is_modifier_key('??') -> False ; key_name('Pause','') -> None ; key_name('Scroll_Lock','') -> None
Not reproduced live: a real Arabic layout / real Alt-F10 / real Win press (changing the OS keyboard layout and sending real keystrokes are outside-repo state changes and forbidden to roles). Code path that explains "no modifier feedback": window.py:2610-2611 returns "break" on a modifier press without touching any widget (MEASURED by reading the executed branch; the same for window.py:2760-2761).

ROOT CAUSE
1. The recorder names a key from the LAYOUT-DEPENDENT Tk text, never from the Win32 key: widgets.py:166-187 `key_name(keysym, char)` accepts only NAMED_KEYSYMS (:150-156), a printable one-char `char`/keysym, and `f1`-`f12`. Under a non-Latin layout Tk's char is a control char (`'\x03'`, not printable) and the keysym is `'??'`, so both branches fail -> None (MEASURED above). Same three gaps kill F13-F24, `Pause`, `Scroll_Lock`; the 12-limit is at widgets.py:184-186.
2. Tk on Windows already hands us the layout-INDEPENDENT code, unused: `event.keycode` IS the Win32 virtual-key code. MEASURED (real Tk 8.6, `event_generate` round trip): A->0x41, 0->0x30, minus->0xBD, F1->0x70, F12->0x7B, F13->0x7C, F24->0x87, Pause->0x13, Scroll_Lock->0x91, Control_L->0x11, Alt_L->0x12, Shift_L->0x10, Win_L->0x5B, semicolon->0xBA, backslash->0xDC.
3. Win modifier: widgets.py:140 MOD_CTRL/MOD_SHIFT/MOD_ALT are the only masks (`widgets.py:135-140` comment: measured 0x4/0x1/0x20000, no Win mask), and hotkey_from_event (widgets.py:189-210) reads only `state`, so a Win press is silently dropped: `hotkey_from_event('c','c',0)` -> `'c'` (MEASURED).
4. Both handlers call the 3-arg form (window.py:2616-2617, window.py:2766-2767) and bind `<KeyPress>` only (window.py:2580-2581, window.py:2734-2735) -> no KeyRelease feedback and no break on release.
5. Premature disarm: window.py:2746-2750 `_on_pause_recorder_focus_out` disarms on ANY `<FocusOut>` of the field. MEASURED in pure Tk (offscreen 1x1 overrideredirect root, `focus -force`): moving focus from a frame to a CHILD label sends FocusOut to the frame (`FocusOut-on-frame` followed by `FocusIn-on-label`). HYPOTHESIS (user report, not measurable here): Windows' Alt/F10 window-menu activation moves focus off the frame, so the pause recorder disarms before the main key.
6. Preview cache trap for the fix: `_refresh_pause_recorder` returns early when `(hotkey, mode, armed)` is unchanged (window.py:2787-2795), so a held-modifier preview must join that key or it will never repaint (L66).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- widgets.py: add `VK_NAMES`/`vk_key_name(keycode)` (letters, digits, 0x70-0x87 f1-f24, the named VKs, OEM 0xBA-0xC0/0xDB-0xDF/0xE2 via an explicit US table; do NOT rely on MapVirtualKeyW alone: MEASURED `MapVirtualKeyW(0xDF, MAPVK_VK_TO_CHAR) == 0`), `win32_pressed_modifiers()` (GetKeyState, VK 0x10/0x11/0x12/0x5B/0x5C, `& 0x8000`, `argtypes`/`restype=c_short`, never raises), `is_modifier_key(keysym, keycode=0)`, `key_name` f1-f24 + Pause/Lock, `hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None)` (keycode first when `>0`, ordered ctrl/alt/shift/win, dedup vs `state`). Cite https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes, .../nf-winuser-getkeystate, .../nf-winuser-mapvirtualkeyw.
- window.py: `read_modifiers=None` kwarg on `__init__` (defaulted in the body, L67) + `self._read_modifiers`; pass `keycode=getattr(event,"keycode",0)` and `pressed_modifiers=self._read_modifiers()` at :2616 and :2766; add `_recorder_release_binding`/`_pause_recorder_release_binding`, bind `<KeyRelease>`, unbind both in `_unbind_*`; modifier-press preview text `"\u25cf  Ctrl + \u2026"` (commands keeps the Esc hint) and add the preview to `_pause_recorder_key`; FocusOut -> `after_idle` re-check: stay armed when `root.focus_get()` is the field or its descendant (`str(path).startswith(str(field)+".")`) or when `self._read_modifiers()` is non-empty.
- REGRESSION: `test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record` in the NEW `tests/test_hotkey_recorder_keys.py` (copy the documented 1x1 offscreen root fixture, tests/test_commands_recorder.py:45-75). Run: `py -3 -m pytest -q -rf tests/test_hotkey_recorder_keys.py`. Pre-fix it fails BY ASSERTION because it uses today's arity first: `hotkey_from_event("??","\x03",MOD_CTRL) == "ctrl+c"`, `("F13","",0) == "f13"`, `("F24","",0) == "f24"`, `("Pause","",0) == "pause"`, `("Scroll_Lock","",0) == "scroll lock"` (all MEASURED None today); the keycode/pressed_modifiers asserts follow in the same test (put them AFTER a pre-existing-observable assert so the pre-fix failure is an assertion, not a TypeError — L62). Same rule for the window tests: set `window._read_modifiers = lambda: ("ctrl",)` (or build with the kwarg only in the one dedicated seam test) so pre-fix they fail behaviourally.
- MUST CHANGE, do not "keep green": tests/test_commands_recorder.py:240-250 `test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint` presses `Pause` and pins `hotkey_var` unchanged + the hint — exactly the behaviour this item reverses (MEASURED: `Pause` must now record `pause`). Rewrite it to an unmapped key: keysym `Execute` (VK 0x2B, generatable, not in the table — MEASURED), and add a positive "Pause records pause" assert. Existing suite to stay green: test_commands_recorder.py (after that edit), test_pause_hotkey_recorder.py, test_pause_hotkey_ui.py, test_commands_cards.py, test_actions_ui.py:130, test_window.py, test_settings_tab.py; full TEST-CMD `py -3 -m pytest -q`.
- Cosmetic, optional: `pretty_key` (widgets.py:85-95) already yields `F13`; `pause`/`scroll lock` render lowercase.

ALTERNATIVES CONSIDERED
- Raw keysym table for Arabic (`Arabic_c_...` -> c) instead of VK: rejected — unbounded, per-layout, and Tk reports `'??'` (no keysym at all) for the reported case.
- `GetAsyncKeyState` instead of `GetKeyState`: rejected per item spec and MSDN (GetKeyState reflects the state at the message being handled, and the recorder runs on the window-owning main thread); GetAsyncKeyState is a viable fallback if a real-build check shows a stale Win bit.
- Reading `event.char` for punctuation only (no MapVirtualKeyW/table): rejected — under Ctrl the char is a control code (MEASURED `'\x03'`), the very failure being fixed.

RISK / BLAST RADIUS
Only two call sites exist (grep: window.py:2616, :2766; nothing else calls `key_name`/`hotkey_from_event`/`is_modifier_key`). Behaviour changes to expect: shifted punctuation now records `shift+1` instead of `shift+!` (MEASURED: `keyboard.parse_hotkey('shift+!')` normalizes to scan code 2 without the shift — the new form is the correct one); `Pause`/F13+ now record instead of hinting; a recorded comma is still refused because `keyboard.parse_hotkey('ctrl+,')` splits on "+" and raises `unexpected ''` (MEASURED, unchanged by this item — comma could be emitted as `comma`, which `keyboard.parse_hotkey('ctrl+comma')` accepts); the pause recorder's validator rejects ALL punctuation by design (`parse_pause_hotkey('ctrl+,')`: "unknown token ','"). Must NOT change: `listener.py`/`settings.py`/`global_hotkey.py`/`actions.py`/`controller.py`/`tray.py`, no global hook (`keyboard._hotkeys == {}`), no visible window, existing hotkey strings for letters/digits/F1-F12, and the "two recorders never armed at once" rule.

QUESTION FOR ARCHITECT
Comma: mapping VK_OEM_COMMA to `","` keeps Ctrl+, UNRECORDABLE in the Commands tab (keyboard's `parse_hotkey` splits on "+", MEASURED) — map 0xBC to the `keyboard` alias `comma` (parses to scan code 51, MEASURED) or keep `","` and accept the known limitation?

## LESSONS PROPOSED
- Tk on Windows `event.keycode` is already the Win32 virtual-key code (MEASURED: F13=0x7C, Pause=0x13, Scroll_Lock=0x91, semicolon=0xBA, Win_L=0x5B via `event_generate` + `%k`); `event_generate(keysym='Arabic_…'/'??')` is impossible ("no keycode for keysym"), so non-Latin layout tests must pass a synthetic event object or call the pure mapper.
- `keyboard.parse_hotkey` splits the string on "+", so a bare `,` main key ("ctrl+,") raises `Can only normalize non-empty string names. Unexpected ''` while `keyboard.parse_hotkey("ctrl+comma")` works (MEASURED) — punctuation hotkeys need the package's alias, not the glyph, for comma only.
- Tk sends `<FocusOut>` to a container when focus moves to one of its CHILDREN (MEASURED: frame -> label gives `FocusOut-on-frame` then `FocusIn-on-label`); a FocusOut-disarm handler is therefore only safe with an `after_idle` re-check of `focus_get()`.
- `MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR)` returns 0 for 0xDF (VK_OEM_8) (MEASURED), so an OEM mapping needs an explicit table, not the API alone.
```
</｜DSML｜ parameter>
</｜DSML｜ invoke>

## Gate 1 decision (Architect)

APPROVE — plan is well-measured and in scope; notes answer the comma question and flag three small builder pitfalls.

Notes for the builder:
- **Comma (`0xBC` / `VK_OEM_COMMA`):** Map `0xBC` to `"comma"` (not `","`) so `Ctrl+,` parses cleanly through `keyboard.parse_hotkey("ctrl+comma")` and is recordable in the Commands tab.
- **Regression test arity & fail-before:** In `test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record`, put the 3-arg fallback assertions (`hotkey_from_event("F13", "", 0) == "f13"`, `"Pause"` → `"pause"`, `"Scroll_Lock"` → `"scroll lock"`) **first** so pre-fix fails with `AssertionError` rather than `TypeError`, and then pass `keycode=0x43` for the Arabic case (`hotkey_from_event("??", "\x03", widgets.MOD_CTRL, keycode=0x43) == "ctrl+c"` — without `keycode`, `("??", "\x03", MOD_CTRL)` still returns `None`).
- **Modifier keycode & focus-out cleanup:** Pass `keycode=getattr(event, "keycode", 0)` to `widgets.is_modifier_key(...)` as well as `widgets.hotkey_from_event(...)` in both `_on_recorder_key` and `_on_pause_recorder_key`. In `_stop_recording()` and `_stop_pause_recording()`, reset any held-modifier preview state, unbind both `<KeyPress>` and `<KeyRelease>`, and cancel any pending `after_idle` focus-out callback (guarding `winfo_exists()` inside the callback).
- **Existing `Pause` test:** Updating `tests/test_commands_recorder.py::test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint` to use an unmapped key (`Execute`, VK `0x2B`) plus adding a positive `Pause` → `"pause"` assertion is approved.
- **MSDN citations:** Cite the MSDN URLs for `GetKeyState` and Virtual-Key Codes (and `MapVirtualKeyW` only if actually called; an explicit US-layout OEM table is preferred given the `0xDF` measurement).