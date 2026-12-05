# Gate 2 request — item v2-06-smooth-meter (2026-12-05T23:10:15.768Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

# AUDIT — v2-06 smooth live level meter (adversarial, independent)

## Q1 — Does it fix the item completely? **PASS**

Root cause confirmed at file:line, not from the message.

- Pre-fix `listener.py:69` `MIC_BLOCKSIZE = 8000` was *both* the mic block and the recognizer chunk (`:356` `blocksize=MIC_BLOCKSIZE`); pre-fix `listener.py:296-299` (`git show 9b43003:listener.py`) measured `input_level(chunk)` on that 0.5 s chunk, resetting `frames` — one level per 0.5 s, i.e. ~2/s (the symptom).
- Post-fix `listener.py:69-78` splits `MIC_BLOCK_FRAMES=1600` (stream, `:378`) from `MIC_BLOCKSIZE=8000` (`RECOGNIZER_BYTES=16000`). The one loop (`:285-320`) feeds **both** the real mic and `audio_source` (both go through `_IterableSource` → the same `audio` queue, `:370-382`), so no sibling path keeps the old resolution. `grep` for `input_level`/`"rms"` finds exactly one producer (`:310`), one consumer (`controller.py:677`).
- Recognizer path: two independent buffers, level per full 3200-byte block, `AcceptWaveform` only on complete 16000-byte chunks, `END_OF_AUDIO` flushes `chunk_tail` through the shared `_accept` (`:324-345`); `_accept` is the old fire block verbatim (`continue`→`return` only). Grammar/confidence/cooldown/exact-text/event shapes untouched (`git show 3c9fcc5 -- listener.py`).
- Window: `window.py:2469-2511` fast rise (`target >= state` → drawn at once), exponential fall `math.exp(-elapsed/METER_TAU)` on the **existing** drain, snap `< METER_SNAP`, cache key = rounded **drawn** value, `None` target → 0/"off" at once, `_meter_state` per meter.

Independent measurements I made (not in the builder's diff):
- pending Tk `after` jobs: **3 hidden and 3 with the Activity tab up, on both 9b43003 and 421d06c** → no new timer chain (Gate note 1 held).
- a *repainting* meter tick, pre vs post: median **1.835 → 1.805 ms**, worst **4.622 → 4.383 ms** (60 ticks) → the smoothing costs nothing measurable.
- frozen build: `dist/VoiceCommands/VoiceCommands.exe --self-test --report <tmp>` → `RESULT: ok` (all 10 checks).

## Test commands + results
- `py -3 -m pytest -q -rf` (TEST-CMD): **283 passed, 2 skipped**, 270.69 s, no failures.
- `… tests/test_smooth_meter.py tests/test_activity.py tests/test_listener.py`: **51 passed** (29.36 s).
- `… tests/test_app.py tests/test_window.py tests/test_settings_tab.py tests/test_ui_shell.py`: **43 passed** (65.33 s).
- `… tests/test_smooth_meter.py` verbose: **19 passed**.
- Fail-before (`10-failbefore.result.md`): before `assert 6 == 27` (6 level events for phrase.wav), after 1 passed — fails **for this defect**, exact symptom, and would catch a re-introduction (`MIC_BLOCK_FRAMES` back to 8000 → 5–6 levels).

## Test-quality note
The only fake is the allow-list `sd.RawInputStream` recorder (rejects unknown kwargs, asserts the exact blocksize/samplerate/dtype/channels/device, drives the real callback into the real queue). The equivalence proof wraps the **real** `KaldiRecognizer`, recording `(len, sha256, accepted)` and every `Result()` JSON, and compares bytes, boundaries, results and fire/ignore events against the pre-change 16000-byte reading for all 5 fixtures × 2 source chunk sizes. Not tautological (pre-fix the boundaries differ). Weak spots, all minor: the reference is a re-implementation (but it is the pre-change reading, and the REG test pins the defect independently); the Settings meter's "off" case isn't parameterized (Activity only, shared code path); Gate note 1's "3 pending jobs" is not pinned by a test (I measured it instead).

## Q2 — Findings
- **minor** — `tests/test_app.py` (commit 421d06c) is an unrelated test-only change in this item. Mechanism verified against the installed CTk: `ctk_tk.py:292` `withdraw()+update()` in the titlebar prelude, `:325 self.state(...)`, `:167 _window_exists=True`. No assertion removed, no coverage lost; it is loud (10 s timeout) if CTk renames the attribute. I reproduced the pre-change test 3/3 green here, so the "pre-existing flake" claim is plausible but not provable on demand — the race is independent of v2-06 (no `after(0)`/shutdown change). Should ideally have been its own item.
- **minor** — `_meter_clock = time.monotonic`: on this Windows/Python 3.12 `time.monotonic()` advances in ~15.6 ms steps (measured: 14 distinct values in 0.2 s). Harmless at the 100 ms drain (and why Gate's "no 50 ms chain" is right); a future sub-16 ms loop would read `elapsed == 0` on alternate ticks and freeze the fall. Swap the seam to `perf_counter` then.
- **minor** — `input_level`'s docstring ("0.54 ms per 8000-frame chunk") and `test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk` still measure a 16000-byte chunk while production now calls it with 3200-byte blocks: 4× stricter, so no weakening, just stale.
- **minor (scope note)** — on `stop_event` up to four buffered 0.1 s blocks (0.4 s) are dropped instead of fed to the recognizer (pre-fix consumed them before the stop). This is exactly Gate note 3 ("drop the partial buffer"); reported, not a defect.
- Nothing else: no dependency/file outside `listener.py`, `window.py`, `tests/`; grammar, confidence, cooldown, exact match, event shapes, `controller.level` and the `level` event shape unchanged; no protected path touched; `events.put` is on an unbounded `queue.Queue` (non-blocking); callback still one line.

## LESSONS PROPOSED
- Windows/Python 3.12 `time.monotonic()` steps in ~15.6 ms (measured 14 values/0.2 s): fine for a 100 ms drain, but a sub-16 ms render loop reading `elapsed` from it sees 0 and stalls; use `perf_counter` behind the `_meter_clock` seam if the drain ever speeds up.
- CTk 6.0.0 `mainloop()` runs its titlebar prelude (`withdraw()` + `update()`) *before* `_window_exists = True` (ctk_tk.py:167/292/325), so a pending `after(0)` drain can run inside that update; a test that clicks Exit before the loop must wait for `_window_exists`, or the root is destroyed under CTk and `self.state(...)` raises TclError.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — does it fix the item? · **PASS**

Root cause verified in code (not the message): the old loop took one level per *mic* chunk (`listener.py@9b43003:292-299`, cap `LEVEL_FRAMES=1600`) and the mic was opened at `blocksize=8000` (`:356`) → a level only every 0.5 s. The fix removes it on both paths that produce levels:

- `listener.py:69-78` — `MIC_BLOCK_FRAMES = 1600`, `LEVEL_BYTES = 3200`, `RECOGNIZER_BYTES = 16000`; `MIC_BLOCKSIZE` (8000) now only names the recognizer chunk.
- `listener.py:302-311` — one `level` per *full* 3200-byte block, `input_level(block)` on that block's own bytes; a trailing partial block emits none (Gate 1 note 3).
- `listener.py:313-318` — blocks rejoined and handed to `_accept` only as 16000-byte pieces, so bytes **and boundaries** are the pre-change stream's (16000 is a multiple of 3200, and arbitrary source splits realign from stream start).
- `listener.py:294-301` — `END_OF_AUDIO` flushes `chunk_tail` through the same `_accept` (today's short-tail behaviour pinned).
- `listener.py:325-345` — fire path moved verbatim: `AcceptWaveform → Result → exact text → min conf → cooldown → _send_key`; the diff's only change is `continue` → `return`.
- `listener.py:378` — `sd.RawInputStream(... blocksize=MIC_BLOCK_FRAMES ...)`, callback still `audio.put(bytes(indata))`. `events` is `queue.Queue()` (unbounded, `:251`), so `put` cannot block.
- Window: `window.py:226-228` (`METER_TAU=0.08`, `METER_SNAP=0.005`), `:2483-2498` fast rise / exponential fall on the existing 100 ms drain; polling only in `drain` while `_visible` and on the Activity (`:445`) or Settings (`:450`) tab. Not listening → `None` → "off" at once (`:2486-2488`, `:2502-2506`). `controller.level` and the `level` event shape untouched (`controller.py:673-677`, `window.py:2482`).

Fail-before (`10-failbefore.result.md`): regression fails at 9b43003 with `6 != 27` (level count), passes at 421d06c — the right defect, not a load error.

## Tests run (by me)

- `py -3 -m pytest -q tests/test_smooth_meter.py -rf` → **19 passed** (8.3 s).
- `py -3 -m pytest -q tests/test_listener.py tests/test_activity.py tests/test_settings_tab.py tests/test_window.py tests/test_app.py -rf` → **63 passed** (75 s).
- `py -3 -m pytest -q -rf` (full, slow deselected) → **282 passed, 2 skipped, 1 failed**: `tests/test_mic_picker.py::test_refresh_rereads_the_device_list_off_the_tk_thread` — `the Refresh click blocked the Tk thread 130 ms` (budget 100 ms). **Pre-existing, not this diff**: on a temp worktree at 9b43003 the same test failed 4/5 runs (108–130 ms); at 421d06c it passed 2/3. That test is on the Commands tab, where `drain` polls no meter, and the diff touches nothing it calls. The item's `TEST-CMD` can therefore fail spuriously.
- Built artefact (01:41, after the 01:36 commit): `dist/VoiceCommands/VoiceCommands.exe --self-test --settings <temp> --report <temp>` → **RESULT: ok**, exit 0 (13 modules, model, grammar, 39 devices, withdrawn Tk, tray, autostart read-only).

## Test-quality note

The equivalence proof is real: `test_smooth_meter.py:184` feeds the **actual** `KaldiRecognizer` a 16000-byte reference and compares `(len, sha256, accepted)` per `AcceptWaveform` plus every `Result()` JSON, for 5 fixtures × 2 source splits (3200 and 5000 bytes). A non-rejoining (3200/5000-byte) or wrong-boundary (8000) implementation fails on the call list; `reference_run` hardcodes `CHUNK_BYTES=16000` locally instead of importing the constant under test (L52). The short-tail test (`:203`) fails if the `END_OF_AUDIO` flush is dropped (last call would be 16000, not 8320). The one `sd` fake is an allow-list and also checks the callback stays a queue put. Minor edge: the fall test's 0.7 gap snaps at tick 4, but a gap ≳0.6 needs tick 5 (0.9·e⁻⁵ = 0.006 > 0.005) — within "~300–400 ms" only for moderate gaps; Gate 1 fixed TAU/SNAP, so no action.

## Q2 findings

- **minor** — `tests/test_app.py:149-163` (commit 421d06c) is outside this item's blast radius: it waits for CTk's private `_window_exists` before the Exit click, so the test no longer exercises "Exit arrives during CTk's mainloop prelude" (the `TclError: application has been destroyed` path). It is a pre-existing flake (prior audit reproduced it 1/4 at 9b43003; my base runs 3/3 passed, HEAD+old test 5/5 passed), the wait returns after ≤10 s and Exit still runs, so nothing hangs and no item behaviour is hidden. Suggest the Architect file the CTk teardown race separately rather than leave it undocumented.
- **minor** — docs now stale, Architect-owned: `CLAUDE.md` still says the meter is "≤ 10/s; ~2/s with the real mic's 0.5 s blocks" (and L49 says the mic delivers 0.5 s blocks). Builder correctly did not touch `CLAUDE.md`/`.forge/**`; the wording needs the Architect.
- **minor / residual risk** — a Windows host API that refuses or rounds `blocksize=1600` would show as a red listener error; if it delivers larger blocks the accumulation keeps bytes/boundaries correct (still 16000-byte pieces), so only the *ear* test can settle it (Architect's step).
- No new deps, no product-scope creep, no test deleted, no protected path touched, recognition inputs byte-identical.

## LESSONS PROPOSED

- `test_mic_picker.py`'s Refresh-click budget (100 ms) is machine-load dependent: 4/5 failures on 9b43003 vs 2/3 passes on 421d06c, unrelated to the diff — re-measure or raise it before it blocks a `TEST-CMD` rerun.
- A meter's data resolution is now the 0.1 s block (`listener.py:69-78,302-311`), not the mic callback; any doc or lesson that derives a rate from the 8000-frame blocksize is stale.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 421d06c

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 265943 ms)

## Item

ITEM: v2-06 Smooth live level meter — 0.1 s mic blocks for the level, rejoined into the SAME 0.5 s blocks for Vosk; a fast-rise / slow-fall bar in the window
TIER: 2
KIND: code
risk: high
hard: true
USER-SPEC: user 2026-12-05 "I want it to be smooth, triggers perfectly. So the user knows when he's talking how his voice is working" + "Approved on all" (the Architect's proposal: 0.1 s mic blocks, rejoined to 0.5 s for the recognizer, smoothed bar). Recognition must not change (Standing rule: frozen).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The level meter updates ~2/s. Cause: the mic stream is opened with `blocksize=MIC_BLOCKSIZE` (8000 frames = 0.5 s,
`listener.py:69`, `:356`), and the loop emits at most one `level` event per chunk (`listener.py:292-299`, capped by
`LEVEL_FRAMES = 1600`). The window draws the latest level on its 100 ms drain (`window.py:113`, `_render_meter ~2451`),
so the bar jumps twice a second and lags speech.

DESIGN (binding):
1. Listener (`listener.py`): open the real mic stream with a 1600-frame block (0.1 s). Emit ONE `level` event per
   1600-frame block, computed on that block's bytes (`input_level`), as the block is read. Accumulate blocks and pass
   them to `rec.AcceptWaveform` ONLY as 8000-frame chunks, byte-identical to what the 8000-frame stream gave: the
   recognizer's input (bytes AND chunk boundaries) must be the same as before. Recognition, grammar, confidence, cooldown,
   the exact-text match and the fire path stay byte-for-byte unchanged.
   - The `audio_source` (WAV fixtures / iterable) path must go through the SAME rejoin logic, so tests prove it.
   - Stop/END_OF_AUDIO: a partial buffer (< 8000 frames) at the end of an iterable source must be passed to the
     recognizer exactly as today (state today's behaviour for a source whose last chunk is short, and keep it).
   - Level events stay capped at 10/s (one per 0.1 s of audio) and never block the audio thread (`events.put` is
     non-blocking on an unbounded queue — confirm).
   - The callback stays tiny (`audio.put(bytes(indata))`); no work in the PortAudio callback.
2. Window (`window.py`): smooth the drawn level. Fast rise (the bar jumps up to a new higher level at once), slow fall
   (decay toward a lower level over ~300 ms, e.g. exponential per tick), on BOTH meters (Activity and Settings). The
   smoothing runs only while a meter is visible and listening; when not listening the bar shows "off" at once, as
   today. No extra timer chain while the window is hidden or the meter tab is not shown; the idle drain stays free.
   If a faster tick than the 100 ms drain is needed for smooth motion, it must run only while a meter is visible —
   measure and report Tk main-thread time per tick (the user already finds the window not very responsive).
3. Remove nothing the controller/window contract depends on (`controller.level`, the `level` event shape).

SCOPE: `listener.py` (stream blocksize + rejoin + level per block), `window.py` (meter smoothing), tests.
The recognizer's chunk size (8000 frames) is NOT changed.

TESTS (real Vosk model, real WAV fixtures via the audio_source path; real CustomTkinter on the main thread, root
withdrawn; no real mic, keys, sound, window; all lessons):
- EQUIVALENCE (the key proof): for every fixture WAV, record the exact sequence of byte chunks passed to
  `AcceptWaveform` (wrap the REAL KaldiRecognizer, forward every call) when the source yields 1600-frame blocks, and
  compare with the sequence produced by the pre-change 8000-frame reading of the same WAV: identical bytes and
  identical boundaries. Also identical recognizer results (text, words, conf) and identical fire/ignore events.
- REGRESSION: a 2 s fixture yields ~20 level events (one per 0.1 s), not ~4. Must fail before the change.
- Level events never exceed one per 1600 frames; each level equals `input_level` of its own block.
- Short final block / END_OF_AUDIO: same recognizer input as before (pin it).
- The stream is opened with blocksize 1600 (inspect the RawInputStream kwargs via an allow-list fake of `sd` that
  rejects unknown attributes — the ONLY fake; never open the real mic) and the recognizer still gets 8000-frame chunks.
- Window: rise is immediate; fall decays monotonically to the new level within ~300-400 ms of ticks; not listening →
  "off" at once; no meter ticks while hidden or on the Commands tab (count after() jobs); per-tick main-thread time
  measured and reported.
- All existing listener, activity and settings-tab tests pass unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: recognition settings, the grammar, the 8000-frame recognizer chunk, window responsiveness in general
(backlog), the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries (vosk, sounddevice, customtkinter); the one `sd` fake is an allow-list; cite
docs or installed source lines for every NEW external API call (sounddevice RawInputStream blocksize semantics: cite
the installed sounddevice.py); only the main thread touches Tk (L22); never open the real mic, send real keys, play
real sound, show a window, or touch the user's real app, settings, Run value or install (L42, L46); the user's
installed VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; run pytest
with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-06-smooth-meter/14-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 14)
