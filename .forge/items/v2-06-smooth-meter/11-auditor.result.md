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
