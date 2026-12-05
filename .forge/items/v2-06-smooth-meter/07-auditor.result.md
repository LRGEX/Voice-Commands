## Q1 — Does it fix the item completely?

**Claim: the meter's data resolution was the 0.5 s mic block; the fix opens a 0.1 s block, emits one level per block, and rejoins the bytes into 16000-byte `AcceptWaveform` calls — PASS.**

Root cause verified in the code, not the message: pre-change `listener.py:69` `MIC_BLOCKSIZE = 8000` + one level per chunk (old `:292-299`) → 2 levels/s. Now `listener.py:378` opens `blocksize=MIC_BLOCK_FRAMES` (1600), `:306-311` emits one level per full 3200-byte block, `:315-319` rejoins into 16000-byte pieces through the single `_accept` (`:325-346`, verbatim old fire path), `:297-301` flushes the partial tail at `END_OF_AUDIO` and drops it on `stop_event`. The `audio_source` path goes through the same code (no branching) ✓. Window: `window.py:226-228` (`METER_TAU 0.08`, `METER_SNAP 0.005`, clock seam), `:326` state, `:2469-2515` rise-immediate / exp-fall / snap / drawn-value cache key / off-at-once; both meters via `_render_meter` ✓. No new `after()` chain anywhere (grep: only `drain`'s existing `self.root.after(self.drain_ms, self.drain)`).

Independent equivalence check (my own, against the **real** pre-change module, not the test's reimplementation): `git show 9b43003:listener.py` imported in temp, both listeners fed the same WAV (old at 16000-byte chunks, new at 3200-byte), forwarding wrapper around the real `KaldiRecognizer`:

```
phrase.wav        bytes+boundaries: True | results: True | non-level events: True | keys: True ['alt+c'] | chunk sizes [8320, 16000]
phrase_then_b.wav ... True/True/True/True ['alt+c'] [5920, 16000]
phrase_twice.wav  ... True/True/True/True ['alt+c'] [11840, 16000]
other.wav         ... True/True/True/True []        [11520, 16000]
```
Recognition, confidence, cooldown, exact-text match and event shapes are unchanged. Fail-before (`05-failbefore.result.md`) is a genuine defect fail: `assert 6 == 27` on level count, exit 1 → 0; the copied test only imports pre-existing names (L18).

## Tests I ran

- `py -3 -m pytest -q tests/test_smooth_meter.py -rf` → **19 passed** (8.7 s).
- `py -3 -m pytest -q tests/test_activity.py tests/test_listener.py tests/test_settings_tab.py tests/test_window.py tests/test_ui_shell.py -rf` → **70 passed, 1 failed**: `test_the_level_work_is_under_a_millisecond_per_chunk` (max 1.269 ms > 1 ms). Unrelated flake: the test times a hardcoded 16000-byte chunk through `input_level`, which the diff does not touch (`git diff` only moves its call site); before-tree worktree 9/9 pass, after-tree 7/9, failing only under load.
- `py -3 -m pytest -q tests/ --ignore=tests/test_installer.py -rf` → **279 passed, 1 skipped, 1 failed**: `test_app.py::test_the_app_bridge_queues_every_tray_click_ITEM05_REG` (`TclError: ... application has been destroyed` — Tk teardown race; **reproduces at 9b43003, 1/4**).
- `tests/test_mic_picker.py::test_refresh_rereads_the_device_list_off_the_tk_thread` flakes on `click_ms < 100` (101/118 ms) — **reproduces at 9b43003, 2/3**. `test_installer.py` not run (real ISCC compile, ~45 s) — the runner's TEST-CMD covers it.
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report <temp>` → exit 0, `RESULT: ok`; exe mtime 00:34:31 vs commit 00:33:33 (built after the fix) ✓. Report printed: `OK devices / OK tk / OK tray / OK autostart / RESULT: ok`.

## Test-quality note

Good: the only fake is an allow-list over `RawInputStream` kwargs (rejects unknown ones); the equivalence proof uses the **real** `KaldiRecognizer` through a forwarding wrapper and compares length+sha256+accepted plus every `Result()` JSON, on 5 fixtures × 2 source sizes, and also pins the 8320-byte tail and the identical trigger/ignore events. `sounddevice.py:1634-1650` confirms `blocksize` = "the number of frames passed to the stream callback", so 1600 frames = 0.1 s at 16 kHz (the diff introduces no new external API, only a different value of an existing parameter).

## Q2 — Anything introduced? (no blockers, no majors)

- **minor** `stop_event` now discards up to 0.5 s of buffered audio that the old loop would already have fed to Vosk (gate note 3 approved this; it costs a partial phrase at pause time, nothing else).
- **minor** real-mic level rate 2/s → 10/s propagates to `discord_clip_voice.py`'s debug print (10 lines/s) and to `controller.level`; no consumer depends on the old rate (all level consumers are tests, which pass).
- **minor** the dB cell now shows the *smoothed* value (up to ~0.4 s lag), not the instantaneous level — a display-semantics change implied by "smooth the drawn level" but not called out in the item.
- **minor** `LEVEL_FRAMES` is now a pure alias used nowhere else (dead constant); harmless.
- **minor** `test_no_meter_timer_chain_while_hidden_or_on_another_tab` only asserts every scheduled job is ≥ `DRAIN_MS`, so an extra **same-rate** (100 ms) chain would pass; it does catch a faster one. The real check (`polls == []`) is sound.
- **minor (observation, not a defect vs. the approved spec)** `exp(-0.1/0.08)` keeps 29 % of the gap per tick, so a fall is 4 frames (~0.4 s) — matches gate note 2, but the fall is visually fast-removing (71 %/tick); the Architect's real-mic eye test is the right judge.
- **minor** pre-existing test flakiness (3 tests above) makes the item's TEST-CMD noisy; all reproduced at 9b43003, none caused by this diff.
- No scope creep: 3 files (2 source + 1 new test), no dependency, doc, protected-path or `.forge` edits; no existing test weakened or changed. No Windows pitfall added (callback stays `audio.put(bytes(indata))`; all event queues are unbounded — `controller.py:93`, `listener.py:251`).

Residual risk for the Architect (not testable without the real mic): MME may add its own buffering for a non-zero `blocksize` (`sounddevice.py:1647-1650` note); "kept to the theoretical minimum", but the ear test should confirm no underruns/dropouts at 100 ms blocks.

## LESSONS PROPOSED

- An "equivalence" proof is only as good as its reference: import the real pre-change module (`git show <before>:listener.py` in temp) and drive it too, because an in-test reimplementation of the old loop can drift with the code it mirrors (this item: both agreed, but only the imported old module proves it).
- [runner] Fail-before selects tests by name, so a multi-test new file can pass fail-before while its *other* new regression tests were never checked pre-fix — state per-test before/after modes, not just the selected one.

VERDICT: ACCEPT
