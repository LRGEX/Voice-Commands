I checked the gate request, the ledger, the gate 1 decision and the changed loop in `listener.py:285-346`.

- **Fix:** The stream now opens with 1600-frame blocks (`listener.py:378`). The loop emits one `level` event per full 3200-byte block (`:305-310`). It passes only 16000-byte pieces to `_accept` (`:314-318`).
- **Recognition:** The fire path in `_accept` is the old code, with `continue` changed to `return`. The equivalence test runs the real `KaldiRecognizer` on 5 fixtures × 2 chunk sizes. Bytes, chunk boundaries, results and fire/ignore events are identical.
- **Fail-before:** The new test fails on the old code (6 level events instead of 27) and passes after the fix.
- **Gate 1 notes:** The audits confirm all of them. There are still 3 pending `after` jobs, so no new timer chain. A meter tick takes about 1.8 ms. TAU and SNAP use the approved values, and the stop path drops the partial buffer as approved.
- **Tests and build:** Both audits say ACCEPT. The runner's full rerun passed. The built exe's self-test reports `RESULT: ok`.
- **Minor findings:**
  - `tests/test_app.py` has a test-only fix for an older flaky test. It does not belong to this item, but it removes no assertion.
  - The text about the meter rate in `CLAUDE.md` is now out of date.
  - The 100 ms timing limit in `test_mic_picker.py` fails on a busy machine, on the old code too.

APPROVE — recognizer input byte-identical (real-Kaldi equivalence), fail-before real, both audits ACCEPT, runner rerun PASS, exe self-test ok.
Notes for the Architect (follow-ups, not blockers):
1. Update `CLAUDE.md`: the meter gets about 10 level events per second from 0.1 s mic blocks, rejoined into 0.5 s chunks for Vosk. Fix the old "~2/s with the real mic's 0.5 s blocks" text and lesson L49.
2. Before the v2.1 install, test the meter by ear on the real mic. If the 1600-frame stream fails, set `MIC_BLOCK_FRAMES` back to 8000.
3. Add to the backlog: the 100 ms limit in `test_mic_picker.py::test_refresh_rereads_the_device_list_off_the_tk_thread` fails under machine load. Measure it again or raise it.
4. Add to the backlog: the CTk shutdown race (an `after(0)` drain runs inside CTk's start-up steps). Record that the `test_app.py` change in 421d06c works around it.
5. Add these lessons: on Windows, `time.monotonic` only moves in ~15.6 ms steps, so use `perf_counter` if the meter tick gets faster. Also record the CTk `_window_exists` order.

Recommendation: Merge v2-06, apply notes 1, 3, 4 and 5, then start v2-07. Do the ear test before the install.
