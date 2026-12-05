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

ITEM: v1-01b mic picker — choose the microphone in the window; saved by device NAME (stable) and resolved to an index at each listener start; Apply restarts the listener
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1b + Design intake I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`settings.mic_device` is an `int | None` index (settings.py:48) passed straight to `sd.RawInputStream(device=…)`
(listener.py:202). Nothing in the UI sets it. A Windows device INDEX changes when a headset is plugged in or after a
reboot, so a saved index can silently point at a different microphone.

DESIGN (binding; lessons L18, L19, L22–L24, L31–L35):
1. `mic_device` accepts: `null` (Windows default mic, today), an `int` (legacy index, still honoured), or a `str`
   (the device NAME as `sounddevice` reports it). The picker saves the NAME. `settings.load` validation: int >= 0 or a
   non-empty str or null; anything else → error + default (null), as the other rules do.
2. One public resolver, e.g. `listener.resolve_input_device(mic_device) -> (index | None, warning | None)`:
   null → (None, None); int → that index if it is an input device, else (None, warning); str → the index of the input
   device with that exact name on the chosen host API, else (None, "microphone '<name>' not found, using the Windows
   default"). The listener calls it at EACH start; a warning becomes a `warning` event (Status tab + tooltip) and the
   listener runs on the default mic instead of failing.
3. Host API: `sounddevice.query_devices()` lists one physical mic several times (MME, DirectSound, WASAPI, WDM-KS).
   The investigator MEASURES on this PC which host API lists each mic once and accepts 16000 Hz / 1 ch / int16 with
   `sounddevice.check_input_settings(...)` (it opens NO stream; cite the docs/installed source). Use that host API
   (expected: MME, `sd.default.hostapi`) for both the picker list and the resolver.
4. Picker UI in the Commands tab (or a small "Microphone" section under it): a `CTkOptionMenu` with "Windows default"
   + every input device name from the chosen host API; the current setting is preselected (a saved name that is
   missing shows as "<name> (not connected)"). A "Refresh" button re-reads the device list. Apply = save
   (`settings.save`, serialised, L32) + the same listener restart path as the editor's Save (one code path; never two
   listeners, L18). Applying while paused stays paused.
5. Device enumeration runs off the Tk thread if it takes > 100 ms (measure the first call in a fresh process, L31);
   the Tk thread never waits on it.

SCOPE: `settings.py` (mic_device type + validation), `listener.py` (resolver + call at start; no recognition change),
`controller.py` (apply path reuse, device list off the Tk thread if needed), `window.py` (picker), tests.

TESTS (real `sounddevice` for enumeration and `check_input_settings` only — NEVER open an input stream; real CTk on
the main thread with the root withdrawn; real settings files under tmp_path; L1–L35):
- resolver: null / valid int / int that is an OUTPUT-only device / name present / name missing → exact results; use
  names and indexes read from the REAL `query_devices()` of this PC (skip with a clear reason only if the PC has no
  input device);
- load: legacy int, str name, bad values (-1, "", 3.5, []) → validation as specified; save → load round trip of a name;
- picker: lists "Windows default" + the host API's input names, no duplicates; preselects the saved name; a missing
  saved name shows "(not connected)";
- apply while listening → settings.json holds the name, ONE listener thread afterwards, and the new Listener got the
  resolved index (assert on the constructed Listener / factory call, no stream opened); apply while paused → paused;
- a saved name that is missing → the listener start emits the warning event and uses the default (no crash);
- Tk thread never blocked > 100 ms by enumeration (time the main-thread call, cold, L31);
- REGRESSION: the "saved name resolves to its index at start" test (pre-fix has no name support).

OUT OF SCOPE: audio level meter, testing the mic by recording, model path editing, hotkey recording, .exe,
recognition changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (`sounddevice.query_devices`, `query_hostapis`, `check_input_settings`, `CTkOptionMenu`); NEVER open an input
stream or the real mic, never send real keys, never show OS dialogs (L27), never touch the real APPDATA settings;
the user's tray app runs and holds the lock — never start app.py.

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
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L32 `AppController._toggle_lock` is non-reentrant: compose start/stop with `_stop_locked`/`_start_locked`, never
  nest the public methods (deadlock). `settings.save()` uses one fixed `.tmp` name: serialise saves. (v1-01a)
- L33 Tk finalizers: `tkinter.font.Font.__del__` makes a Tcl call on whichever thread runs GC — collect widget garbage
  on the main thread after destroying widgets. `CTkSlider.set()` does not run its command. (v1-01a)
- L34 Two WAV fixtures back to back merge into ONE utterance; put >= 1 s of silence between them. (v1-01a)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)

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
v1-01b mic picker — Tier 1, KIND: code, risk: high (no defect; feature + one latent bug found)

SYMPTOM
Not a defect by itself: confirmed by reading the code —
`settings.py:48` `mic_device: int | None = MIC_DEVICE`, `listener.py:201-202`
`sd.RawInputStream(..., device=self.mic_device)`, and no writer of the field anywhere in the UI
(`grep mic_device window.py` → only `window.py:646` re-passes the loaded value). Device indexes are not
stable across replugs, so a saved index is not durable. The latent bug I did reproduce is in the
warning path (see ROOT CAUSE 2).

ROOT CAUSE
1. mic_device has no name form and no resolver: MEASURED `python /tmp/vcv01/devs.py` on this PC
   (sounddevice 0.5.6, PortAudio V19.7.0): `default.hostapi=0`, `default.device=[1, 4]` (both MME);
   MME input devices = `[0] 'Microsoft Sound Mapper - Input'`, `[1] 'Microphone (HyperX QuadCast S)'`,
   `[2] 'Microphone (HyperX Cloud III S '` (truncated to 31 chars); the same mic also appears at
   10 (DirectSound), 23 (WASAPI), 38 (WDM-KS). MEASURED `python /tmp/vcv01/check.py` with
   `sd.check_input_settings(device=i, samplerate=16000, channels=1, dtype="int16")` (no stream:
   sounddevice.py:691-694 → `Pa_IsFormatSupported`): MME 0/1/2 **OK** (0.0–0.8 ms),
   DirectSound 9/10/11 **OK**, WASAPI 23/24 `PortAudioError: Invalid sample rate [-9997]`,
   WDM-KS 31/32 `Sample format not supported [-9994]`, 38 `[-9997]`. So MME is the only host API whose
   every input accepts the listener's 16000/1/int16, and it is `sd.default.hostapi`, i.e. the family
   `device=None` already opens. MEASURED name lookup on MME: `'Microphone (HyperX Cloud III S '` → [2],
   while the full name `'Microphone (HyperX Cloud III S Wireless)'` → [] (MME truncation).
2. MEASURED (real dispatcher, `python /tmp/vcv01/warn2.py`): a warning event without a `phrase` key is
   swallowed — `controller.py:484` `self.warnings.append(f'{event["phrase"]}: ...')` raises KeyError,
   `controller.py:457` catches it into `errors`; result `warnings=[]`, `errors=["warning: 'phrase'"]`,
   tooltip `"Voice Commands — paused — warning: 'phrase'"`. The design's mic warning
   (`{"type": "warning", "message": ...}`) would therefore never reach the Status tab or tooltip as a
   warning. This is the shared code path of every phraseless warning.
3. HYPOTHESIS (only one mic of each model on this PC, so unprovable here): two identical mics share one
   31-char MME name → the resolver's exact-name search matches the first; use first-match order and keep
   it documented.
4. MEASURED cold cost: `python /tmp/vcv01/init.py` (fresh process) `import sounddevice` = **237 ms**
   (`Pa_Initialize` runs at import, sounddevice.py:2973), then the first `query_devices()` = **0.21 ms**
   (warm 0.2 ms), `query_hostapis()` 0.1 ms. So enumeration is cheap ON THE TK THREAD, but a lazy
   `import sounddevice` inside a Tk callback would cost 237 ms — the module must be imported at import
   time of `listener.py` (it already is, listener.py:33-35).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- settings.py:48,193-200 — `mic_device: int | str | None`; keep None | int ≥ 0 (not bool) | non-empty str,
  everything else → error + `MIC_DEVICE` (null). One function for the rule so `load` stays the only place.
  Blast radius: `tests/test_settings.py:229-237` uses `mic_device="0"`, which becomes VALID — that case
  must move to a truly bad value (`3.5` or `[]`) with the new message text.
- listener.py — add `resolve_input_device(mic_device) -> (index|None, warning|None)` and
  `input_device_names() -> list[str]` (both over `query_hostapis(sd.default.hostapi)["devices"]`, inputs
  only, one module constant for the host API; unsupported = `check_input_settings` is NOT used, see
  ALTERNATIVES). `_open_source` (listener.py:199) keeps its CURRENT signature and resolves there
  (`sd.query_devices(i)` raises `PortAudioError` for 999/-1 — MEASURED — so wrap it), puts
  `{"type": "warning", "message": "microphone '<name>' not found, using the Windows default"}` on the
  queue and passes `device=index or None`. It runs before the `listening` event (listener.py:137-138), so
  the order is warning → listening. Blast radius: `tests/test_settings.py:315`
  (`test_mic_stream_uses_instance_mic_device`, `mic_device=4`) — index 4 is MME **'Speakers (HyperX Cloud
  III S Wi'**, an OUTPUT-only device, so post-fix it resolves to `(None, warning)` and that test must use
  a real MME input index read from `query_devices()` (measured: 0, 1 or 2).
- controller.py:484 — `event.get("phrase")`, and omit the `"<phrase>: "` prefix when absent. This is the
  one shared-logic fix; `tooltip`/`_render_notice` already read `warnings`.
- window.py:281-394 (Commands tab) + 641-652 — "Microphone" section: `CTkOptionMenu` with
  `["Windows default", *input_device_names()]` plus `"<name> (not connected)"` when the saved name is
  absent from `values` (`CTkOptionMenu.set` neither validates membership nor runs the command —
  ctk_optionmenu.py:385-395, so a label not in `values` would make `index()` raise; `configure(values=…)`
  replaces the list without touching the selection, :267-269), a Refresh button, and Apply →
  `_start_apply(commands, state, mic_device=<choice>)` — add that one optional parameter so the picker and
  the form's Save share ONE apply path (stop+start under `_toggle_lock`; `apply_settings` already keeps a
  paused app paused, controller.py:386-422). Re-render the menu only when `(saved mic, names)` changed,
  else every `drain()` repaint resets a half-made choice. Disable while `state["errors"]` (broken file).
  Never `import sounddevice` on the Tk thread (237 ms).
- REGRESSION: `test_a_saved_microphone_name_resolves_to_its_index_at_start` in
  `tests/test_mic_picker.py` — module-level imports only pre-existing names (`settings`, `controller`,
  `listener`), body: write a settings.json holding the REAL MME name (read at test time), `settings.load`
  → `assert errors == []` and `config.mic_device == name` (fails pre-fix as a plain assertion, no load
  error), `controller.build_listener(...)` + `monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)`
  → `_open_source` → `assert isinstance(seen["device"], int)` and `== the MME index`. Other picker tests:
  `assert hasattr(window, "mic_menu")` first, so pre-fix they fail as an assertion, not an AttributeError.
  Run: `py -3 -m pytest -q tests/test_mic_picker.py tests/test_settings.py tests/test_listener.py`
- Must stay green: the whole suite (`py -3 -m pytest -q`, 124 today) — cross-cutting (settings schema +
  listener + controller + window). Note tests/app_helpers.py's factory (app_helpers.py:156-159) does NOT
  pass `mic_device`, so no test may rely on it; assert through `build_listener` instead.

ALTERNATIVES CONSIDERED
- Hand the saved NAME straight to `sd.RawInputStream(device="…")` (sounddevice accepts name substrings,
  sounddevice.py:472) and drop the resolver. REJECTED — MEASURED: `sd.query_devices("Microphone (HyperX
  QuadCast S)")` raises `ValueError: Multiple input/output devices found` (it matches MME 1, DirectSound
  10, WASAPI 23, WDM-KS 38; sounddevice.py:2852-2895), i.e. sounddevice would pick across host APIs and
  can land on WASAPI, which cannot open 16000 (measured above).
- Use WASAPI or DirectSound for full, untruncated names. REJECTED — WASAPI fails 16000 for both mics here
  (`-9997`), WDM-KS fails 2 of 4; MME is the only host API where every input passes and it matches
  `sd.default.device`.
- Filter the picker list by `check_input_settings`. REJECTED — all 3 MME inputs already pass (≤0.8 ms), so
  it changes nothing today, and it adds a raise path for a freshly hot-plugged device that would hide a
  device the user may still want.

RISK / BLAST RADIUS
`settings.load`'s mic rule (error text + the `str` case) touches every load: controller start, editor,
tests. The listener's `_open_source` now emits a warning per failing start — the tray title has
`TITLE_MAX = 120` (tray.py:48), so a long truncated MME name + the message will be CAPPED in the tooltip
(full text stays in the Status tab). Must NOT change: recognition (grammar/confidence/cooldown), the one
apply path's lock order, one listener at a time, `device=None` behaviour for `mic_device: null`
(byte-identical to today), and `settings.save`'s atomic `.tmp`+`os.replace` (one save at a time).
Applying while paused must stay paused (already true: controller.py:404-412).

QUESTION FOR ARCHITECT
The picker can only save what ONE host API reports, and MME truncates names at 31 chars (measured:
'Microphone (HyperX Cloud III S '), so the user sees a cut-off name in the menu and in settings.json —
accept that (my recommendation: MME, consistent with `device=None`), or do you want the label to show
the friendly full name from WASAPI while storing the MME name?

## LESSONS PROPOSED
- MME truncates device names to 31 chars (measured: `'Microphone (HyperX Cloud III S '` for
  "… Wireless"), and the FULL name matches no MME device — so a saved mic name must come from the same
  host API the resolver searches.
- `sd.query_devices("<name>")` raises `ValueError: Multiple input/output devices found` when the mic is on
  >1 host API (4 here: MME/DirectSound/WASAPI/WDM-KS), so a name can never be passed to `RawInputStream`;
  only an index can (sounddevice.py:2852-2895).
- On this PC only MME (and DirectSound) accept 16000/1/int16 for every input; WASAPI raises
  `Invalid sample rate [-9997]`, WDM-KS `Sample format not supported [-9994]` — `check_input_settings`
  is the cheap probe (`Pa_IsFormatSupported`, sounddevice.py:691-694, opens no stream).
- `controller._handle` requires `event["phrase"]` for a warning; a phraseless warning lands in `errors` as
  `"warning: 'phrase'"` and never reaches `warnings` (measured through the real dispatcher). New warning
  kinds must go through `event.get("phrase")`.
- `import sounddevice` costs 237 ms (Pa_Initialize at import, sounddevice.py:2973) while `query_devices()`
  is 0.2 ms — never import it lazily inside a Tk callback.
```

## Gate 1 decision (Architect)

APPROVE — MME host API with its truncated names; conditions below.

Notes for the builder:
1. **Architect's answer on names:** use MME names everywhere: the menu label, `settings.json` and the resolver. Do not use WASAPI names as labels. A 31-character name is only a cosmetic issue. Two lookup tables could give a different device than the one the user picked.
2. **"(not connected)" label:** this label is display only. Apply with this label selected must keep the saved name exactly as it is. Never save the label text. Add a test for this.
3. **Refresh and hot-plug:** PortAudio usually reads the device list once, at `Pa_Initialize`. Cite the installed sounddevice source that shows whether `query_devices()` sees a device plugged in after start.
   - If the list is fixed, Refresh must re-initialize PortAudio (`sd._terminate()` + `sd._initialize()`; cite the source lines).
   - Never re-initialize while a stream is open. Run it through the controller's one apply path, under `_toggle_lock`: stop the listener, re-initialize, read the list, then restart only if it was listening.
   - Run this off the Tk thread, because the measured cold init is 237 ms. Send the new list back through the queue or the snapshot.
   - Test it with the real sounddevice, and never open a stream. Assert one listener thread at the end and a Tk-thread block under 100 ms.
4. If note 3 cannot be done safely, stop. Report it under "DOCS FOR ARCHITECT". Do not ship a Refresh button that re-reads a list that cannot change.
5. **Legacy int:** resolve it with `sd.query_devices(i)`, wrapped against `PortAudioError` and `ValueError`. Use it only if `max_input_channels > 0`, on any host API, as the design says. Without a matching name in the list, the menu shows `"device <n> (legacy index)"`. Apply keeps the int until the user picks a name.
6. **Same name twice:** take the first match in list order. Document it in the resolver docstring.
7. `mic_device: null` must keep `device=None`, byte for byte, and the recognition logic must not change. Warning text with no phrase has no `"<phrase>: "` prefix.

Recommendation: run the builder with these notes. If note 4 applies, send the hot-plug Refresh back to the Architect.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## AUDIT — v1-01b mic picker (adversarial, second auditor)

**Q1 — does it fix the item? PASS.**
Root cause verified myself: pre-fix `settings.py` accepted only `int`, so a saved name was rejected and `listener.py:287` fed an unstable index straight to `RawInputStream`. The name→index path now exists on every path that shares it: `resolve_input_device` (`listener.py:125-149`) is called at each start in the one stream-opening site (`listener.py:283-290`); `settings._mic_problem` (`settings.py:99-113`, applied at `settings.py:210-213`) accepts null / int ≥ 0 / non-empty str; `discord_clip_voice.py:31` and `controller.build_listener` (`controller.py:50-53`) both reach it through `Listener`, and `grep RawInputStream` shows exactly one production call site. Only MME is listed/resolved (`listener.py:69-72,115-149`); I re-measured the premise the design rests on with the real API (no stream): every MME input accepts 16000/1/int16 while WASAPI returns `-9997` and WDM-KS `-9994` — the comment's claim holds. Legacy int is only honoured when `max_input_channels > 0` (Gate note 5); `null` still yields `device=None` byte for byte; no recognition change.

**Tests I ran** (`py -3 -m pytest -q`, this PC's real devices):
- `tests/test_mic_picker.py tests/test_settings.py` → **57 passed**
- `tests/test_window.py tests/test_controller.py tests/test_tray.py` → **36 passed**
- `tests/test_listener.py tests/test_multi_command.py tests/test_app.py` → **18 passed**
- `tests/test_commands_editor.py tests/test_model_path.py` → **19 passed**
- Cold timing (fresh process): `import listener` 440 ms, first `input_device_names()` **0.1 ms** — so the Tk-thread read is genuinely cheap and the 262 ms is the pre-existing import, as claimed.
- I did not re-run fail-before; `04-failbefore.result.md` shows the regression failing at `assert errors == []` (old "must be an integer" error) and passing after — it fails for **this** defect, not a tautology.

**Test-quality note — the new feature's riskiest path is effectively untested.** In a temp worktree at `bccff1b` (removed) I mutated `controller.refresh_input_devices` (`controller.py:423-451`) and ran `tests/test_mic_picker.py` (19 tests):
1. deleting `reinitialize_audio()` (`:446`) → **19 passed**
2. moving `reinitialize_audio()` *before* `_stop_locked()` (the exact "never re-initialize under an open stream" rule, `:444-446`) → **19 passed**
3. `failed = not self._start_locked()` — always restart, so a Refresh while *paused* silently starts the listener → **19 passed**

So all three conditions Gate 1 note 3 singled out are unpinned, and `tests/test_mic_picker.py:485` (`assert sd._initialized == 1`) is presented as proof of the terminate/initialize pair but is vacuous — the counter is 1 whether or not the re-init runs. The Refresh test does pin good things (list adoption: a mutant that discards the list fails; one listener thread; <100 ms drains), but a regression here would ship a Refresh that re-reads a frozen list or, worse, silently resumes listening (Alt+C in-game) with a green suite. Two supporting contract checks that *would* be cheap: count `sd._terminate`/`_initialize` calls (they are already spied on by the balance assert), and assert a paused controller is still paused after a refresh. Also `tests/test_mic_picker.py:9-13` claims "`check` calls (`check_input_settings` …)" that the file never makes — a small false doc claim (the item explicitly allows `check_input_settings`, so the pin is available).

**Q2 — findings by severity**
- **major** — the three unpinned `refresh_input_devices` invariants above (demonstrated by mutants, not guessed).
- **minor** — `INPUT_HOST_API = sd.default.hostapi` (`listener.py:72`) runs at import and `_check`s `Pa_GetDefaultHostApi` (sounddevice.py:2238-2240): on a box with no host API, `import listener` now raises, so the app cannot even start. Not reachable here (MME=0), but it is a new import-time failure mode.
- **minor** — a mic Apply with the command form open goes through `_finish_apply` → `_close_form()` (`window.py:735-737`) and discards the draft; the editor's Save at least means "I'm done".
- **minor** — Refresh re-renders the picker from the saved setting (`window.py:789-820`), silently dropping an un-applied pick; `mic_message` never clears; `refreshing` sticks at True (buttons disabled) if the app exits mid-change; every Refresh stops/restarts the listener and clears `warnings` (`_start_locked` reloads the file, `controller.py:186-199`).
- **minor** — `tests/test_mic_picker.py:485` comment overstates what the assert proves (see above).
- No scope creep beyond `settings/listener/controller/window` + tests; no new deps; `CLAUDE.md`/`.forge/`/`.bat`/model untouched; no real mic, keys, dialogs or APPDATA writes (the `Recorder` fake only records `device=`, and the resolved value is asserted to be the real MME index, so it is not an accept-anything oracle).

## LESSONS PROPOSED
- A test that asserts a global counter is "1 again" after a balanced `_terminate()`/`_initialize()` proves nothing; count the calls (or assert the intermediate 0) — `tests/test_mic_picker.py:485` stayed green with `reinitialize_audio()` deleted.
- When a gate names an ORDER (stop → re-init → read → restart if listening), mutate each clause in a temp worktree before accepting: all three reorderings of `refresh_input_devices` passed the full new test file.

VERDICT: REJECT: major — `refresh_input_devices` re-init, stop-before-reinit and restart-only-if-listening are all unpinned (mutants pass 19/19), and `sd._initialized == 1` is a vacuous substitute for the pin.

Reason: audit REJECT: major — the phrase-less microphone warning crashes the console wrapper (`discord_clip_voice.py:66-67`, `KeyError: 'phrase'`) instead of falling back to the default mic; `controller.py` was fixed but this consumer was missed.