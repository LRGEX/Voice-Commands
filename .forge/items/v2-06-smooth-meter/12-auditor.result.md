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
