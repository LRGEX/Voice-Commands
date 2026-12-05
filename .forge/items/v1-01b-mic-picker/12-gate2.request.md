# Gate 2 request — item v1-01b-mic-picker (2026-12-05T04:19:39.184Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? · **PASS**

Root cause verified at file:line, not from messages:
- `settings.py:99-110` — one `_mic_problem` rule: `None` / `int >= 0` (not `bool`) / non-empty `str`; `load` wires it at `settings.py:208-213` and falls back to `MIC_DEVICE` without rewriting the file. A saved name now survives load/save (`_as_dict`, `settings.py:245`).
- `listener.py:132-155` — `resolve_input_device`: `None → (None, None)`; int via `sd.query_devices(i)` wrapped in `(sd.PortAudioError, ValueError)`, only if `max_input_channels > 0` on any host API; str → first exact MME name (dedup + first-match documented, `listener.py:119-130`). `_open_source` (`listener.py:287-297`) resolves on **every** start and turns a miss into a phraseless `warning` while opening `device=None`, so `mic_device: null` is byte-for-byte the old call and recognition is untouched (diff to `run()` is doc-only).
- `discord_clip_voice.py:69-74` — the correction: `event.get("phrase")`; the `Skipped "<phrase>": ` prefix is added only when a phrase exists, matching `controller.py:514-519`. No other consumer reads `event["phrase"]` for warnings (grep: only `controller.py`, `discord_clip_voice.py`).
- `window.py:789-849` — picker lists `Windows default` + MME names, preselects, maps display-only labels back (`(not connected)` → saved name, `device <n> (legacy index)` → int); `mic_apply_clicked` (`:842`) goes through `_start_apply` → `controller.apply_settings` (same path as the form's Save; paused stays paused, one listener). `controller.py:423-450` Refresh = one `_toggle_lock` section: stop → `reinitialize_audio()` → `input_device_names()` → restart only if it was listening, called off Tk (`window.py:851-874`). Gate notes 1–7 all present (MME names; not-connected apply test; real `_terminate/_initialize` with source cites at `listener.py:159-167`; legacy-int wrapping; first-match docstring; null unchanged; phraseless warning without prefix).

Fail-before (08): `-k MICNAME_REG` — before `dc073b7` exit 1 (`mic_device must be an integer device index or null`), after `e345c16` exit 0. I additionally verified the correction's own regression by hand on a `git archive bccff1b` copy in temp: `test_the_console_wrapper_prints_a_phraseless_warning` fails there with `KeyError('phrase')` (right defect), and `test_importing_listener_does_not_query_the_host_api` fails with the import-time `sd.default.hostapi` RuntimeError — both genuine, not tautologies.

Tests I ran:
- `py -3 -m pytest -q tests/test_mic_picker.py` → **28 passed** (9.08 s)
- `py -3 -m pytest -q` → **152 passed** (53.43 s)
Repo left clean (`git status` only the runner's `.forge` unknowns); no stream/mic/key touched (conftest's `no_real_io` stayed empty).

**Test-quality note:** no mock of the thing under test. Device enumeration/`check_input_settings` are the real library (`check_input_settings` = `Pa_IsFormatSupported`, sounddevice.py:693, opens no stream), and every input is pinned at 16000/1/int16. The `Recorder` fakes only capture the `device=` kwarg; the real openability is pinned separately by `check_input_settings`, so they are capture stubs, not accept-anything oracles. Replacing the old `sd._initialized == 1` assert with call counts is correct — I confirmed `_terminate`/`_initialize` are balanced (sounddevice.py:2938/2954), so the counter cannot distinguish "ran" from "skipped". L18 guards ("not built yet", `pytest.fail`, no import of added names) hold on the pre-fix tree.

## Q2 — Findings by severity

**Blocker/major:** none.

**Minor**
1. `controller.py:444-445`: the stop-failed early return skips `_notify()`; `apply_settings` notifies on the same path (`controller.py:397-421`). Tray can show "listening" until the stale run's `stopped`/`_note_end` notifies. Unlikely (2 s join miss).
2. `controller.py:446-448`: if `reinitialize_audio()`/`input_device_names()` raises, the listener stays stopped and `_notify()` never runs (the window catches it into `MIC_UNREADABLE`, the tray does not). A `try/finally: self._notify()` would close it. Only on a PortAudio failure; recoverable by toggling Listening.
3. `window.py:682` (`form_save_clicked`) does not check `self.refreshing`, so a form Save can overlap a Refresh. `_toggle_lock` keeps the controller consistent, but the two notices/`mic_message` can interleave.
4. `window.py:822-826`: a legacy int always renders `device <n> (legacy index)`, even if a name matches; Gate note 5 only mandates that label "without a matching name". Display-only, Apply keeps the int — report, not a defect.
5. The console test asserts the phraseless message appears but not the exact `Warning: <message>` line; a regression to `Skipped "None": …` would pass. Gate note 7's "no `<phrase>: ` prefix" is pinned exactly only in the controller test.

## LESSONS PROPOSED
- `warning` events may have **no** `"phrase"` (the mic fallback); every consumer must use `event.get("phrase")` and prefix conditionally. Evidence: the v1-01b reject was exactly `discord_clip_voice.py`.
- [runner] A correction's fail-before must select the regression test of the **rejected finding**, not only the item's original `REG_` test: 08 ran `-k MICNAME_REG` on the console-KeyError correction, so that test (and the mid-item `input_host_api` test, absent at `dc073b7`) was never runner-proven; I had to prove it by hand.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## AUDIT — v1-01b mic picker (round 3, correcting diff bccff1b..e345c16)

**Q1 — the correction fixes the blocker, and the item as a whole holds: PASS.**

The blocker from audit 06 was `discord_clip_voice.py` indexing `event["phrase"]` on every `warning`, while the new microphone warning has no `phrase` (`listener.py:292-294` emits `{"type":"warning","message":…}` only). Root cause verified myself: `grep '\["phrase"\]'` over production code now shows only the `listening`/`triggered`/`ignored` branches (which always carry it); both `warning` consumers tolerate the absence — `controller.py:520-527` (already fixed in bccff1b) and `discord_clip_voice.py:67-74` (`event.get("phrase")`, prints `Warning: …` with no prefix, Gate note 7). No other reader of a warning exists (tray/window read the controller snapshot, not events). The underlying item logic is unchanged by this diff and matches the design/notes: resolver at `listener.py:132-146`, called at every start in the one stream site (`listener.py:288-297`); lazy host API `listener.py:69-77` (no import-time `Pa_GetDefaultHostApi`); settings rule `settings.py:99-113,210-213`; refresh order stop→re-init→read→restart-if-listening under `_toggle_lock` (`controller.py:423-453`); "(not connected)" / legacy labels map back to the saved value (`window.py:814-826,836-840`), first-match documented (`listener.py:135-138`), `null` still `device=None`.

**Commands + results (run myself, real devices/model):**
- `py -3 -m pytest -q tests/test_mic_picker.py` → **28 passed** (was 19)
- `py -3 -m pytest -q` → **152 passed** (54 s)
- Fail-before `08-failbefore.result.md`: the regression fails on the pre-fix tree at `assert errors == []` with the old "mic_device must be an integer…" error and passes after — it fails for **this** defect (name support), not a tautology. It only selected `-k MICNAME_REG`, so the correction's own test has no runner fail-before; I established that by mutation instead.
- Mutation checks on a read-only `git archive` copy of e345c16 in OS temp (junction to the model, removed after): deleting `reinitialize_audio()` → `test_refresh_terminates_and_reinitializes_portaudio_once` FAILED; moving it before `_stop_locked()` → `…stops_the_stream_before…` FAILED; `failed = not self._start_locked()` → `…refresh_while_paused…` FAILED; restoring `event["phrase"]` → `…console_wrapper…` FAILED; `_mic_choice` returning the raw label → `…not_connected…` FAILED. The round-2 majors are now genuinely pinned, and `sd._initialized == 1` is gone.

**Test-quality note:** the console test fakes `build_listener` with a `FakeListener`, so by itself it would not prove the real producer's event shape; that gap is closed by `test_a_missing_microphone_warns_and_the_run_uses_the_default` (real `Listener`, exact `{"type":"warning","message":…}`) plus the controller test. No accept-anything fake of an external API; the `Recorder` fake only records `device=` and its value is asserted to be the real MME index.

**Q2 — findings by severity:**
- No blockers or majors. No scope creep (diff touches only `settings/listener/controller/window/discord_clip_voice` + tests); no new deps; `CLAUDE.md`, `.forge/`, `.bat`, model untouched; no real mic/keys/APPDATA; recognition logic and `device=None` path unchanged; the docstring line about `check_input_settings` is now true.
- **minor** — `_mic_choice()` (`window.py:836-840`) falls back to returning the raw label when `_mic_values` has no entry; if Apply were reachable before the first picker render it would save `"Windows default"` as a device name. Unreachable today (the Commands tab reads `mic_names` before the button can be clicked), but a defensive guard would be cheap.
- **minor** — `_apply_closes_form` is never reset (harmless: every `_start_apply` sets it).
- **minor** — every Refresh restarts the listener and clears `last_trigger`/`warnings` via `_start_locked`; acceptable per Gate note 3, just noting it.

## LESSONS PROPOSED
- A new OPTIONAL key in a shared event schema must be traced through every consumer: the item fixed `controller` but missed `discord_clip_voice.py`, and only a grep of `["phrase"]` across production code found it.
- Pair a test that fakes the producer (`build_listener` → `FakeListener`) with a real-producer test of the same event shape, or the contract is only assumed.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE e345c16

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 55132 ms)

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-01b-mic-picker/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
