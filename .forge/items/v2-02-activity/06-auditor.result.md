## Q1 — Does it fix the item completely? **FAIL** (one binding requirement is not met)

The four Activity blocks and the level pipeline are genuinely built:
- level: `listener.py:79-99` (RMS 0..1, `array`/math stdlib, doc URL), `listener.py:293-300` (same chunk still passed to `AcceptWaveform`, cap `LEVEL_FRAMES`); `controller.py:601-605` (level events skip `_notify`), `621-625` (only latest, only while listening), `282-284/578-580/635` (cleared on start/stop/error), `663-668` (dismiss), `680-686` (snapshot); `window.py:1453-1745` (banners/last/meter/recent, rows reused, `drain` polls only when visible+Activity, `window.py:323-331`).
- recognition/grammar/cooldown untouched; `discord_clip_voice.py` silently ignores `level`.

**Failure: the Microphone card names the wrong device after the mic fallback.**
Item DESIGN 4 requires “the device name **in use**”. `window.py:1591-1598` (`_render_mic_card`) calls `_mic_label()` (`window.py:1389-1398`), which returns the **saved** `editor_state()["mic_device"]` and never reads `snapshot["mic_warning"]` (`controller.py:641,685`). The design reference says `micName = micMissing ? "Windows default" : mic.replace(...)` (`design/ui-v2.html:497`). Read-only probe (real window, temp settings, injected quiet listener): saved `Microphone (Gone)` + fallback warning → card shows `Microphone (Gone)` while the banner says “using the Windows default”. The design also strips the `Microphone (` wrapper; the card shows it raw. The same deviation exists in the header subtitle (`window.py:1387` vs `design/ui-v2.html:374`; pre-existing v2-01, but now detectable via `mic_warning`). No test asserts the card name (`mic_name_label` is only referenced in `window.py`).

## Test commands + results
- Fail-before (`04-failbefore.result.md`): before `d8279a1` exit 1, `AssertionError: the listener reported no input level`; after `b9b9763` exit 0. Genuine defect failure (pre-fix reads no samples), not a load error/tautology; removing the emission would fail it again.
- `py -3 -m pytest -q -rf` → **217 passed, 2 skipped** (103 s). The 2 skips are the `VCV_BUILD_TEST` opt-ins: `tests/test_installer.py:250`, `tests/test_self_test.py:126`.
- `py -3 -m pytest -q -rf tests/test_activity.py tests/test_window.py tests/test_ui_shell.py` → **56 passed**.

## Test-quality note
Real Vosk model, WAV fixtures, recording sender, real controller queues, real CTk on the main thread with the root withdrawn; no accept-anything fake of the thing under test. Independent measurement of `input_level` on an 8000-frame chunk: min/mean/max 0.371/0.379/0.389 ms (silence), 0.580/0.583/0.589 ms (tone) — the <1 ms budget holds. Gaps:
- **The ≤10/s cap is not exercised.** `phrase.wav` is six 8000-frame chunks = 2 chunks/s, so emitting per chunk (cap deleted) still gives 6 ≤ 27.6 (`tests/test_activity.py:127`). The code’s cap is correct but unpinned.
- Perf test asserts `min(timings) < 1 ms` (`tests/test_activity.py:160`), not the worst case; a regression with min 0.9 ms but mean >1 ms passes.
- **No test for the mic card’s name under the fallback** — the major above.
- Empty states compare against module constants (`tests/test_activity.py:427,519`), not the item/design literals; a typo in `LAST_EMPTY`/`RECENT_EMPTY` passes. The “confidence” caption/font sizes are untested.

## Q2 — Findings
**Major**
- Mic card (and header subtitle) name the saved/missing device instead of the Windows default actually in use: `window.py:1591-1598`, `1389-1398`; item DESIGN 4; `design/ui-v2.html:497,374`. Untested.

**Minor**
- Deleting the notice removed the only UI surface for `autostart_message` (v1-03 migration) and dispatcher `errors` (`window.py d8279a1:1395-1396`; nothing renders them now). The design’s banner list omits both, so likely intended — confirm v2-04/Settings covers autostart state.
- `window.status_text` now returns the render cache (`window.py:265-268`, set at `1321`), so the many `window.status_text == controller.status_text` L19 assertions are self-echoes rather than a widget read (the header itself is still pinned by `test_ui_shell`).
- `window.py:1762 _place` is dead.
- `widgets.py:35` comment claims CTkLabel’s `min(corner_radius, height/2)` reproduces the design’s `0 7px` keycap padding; the installed code gives 5 px (`ctk_label.py:174`). Cosmetic/doc only.
- Recent/last-trigger confidence uses Python `round` vs the design’s `Math.round` (banker’s rounding at exact .5); cosmetic.

## LESSONS PROPOSED
- A design fallback state must be pinned on every widget that renders it: `design:497`’s micName and `design:374`’s subtitle say “Windows default” when the mic is missing; only the banner was tested, so the card still names the missing device (`window.py:1591`).
- Test a rate cap with a chunk size that would exceed it: `phrase.wav`’s 8000-frame chunks give 2 events/s, so removing `LEVEL_FRAMES` still passes the “≤10/s” bound (`test_activity.py:127`).
- A performance-budget test must assert the worst case (`max`/median), not `min` (`test_activity.py:160`).

VERDICT: REJECT: mic card ignores mic_warning and names the saved/missing device instead of the Windows default actually in use (item DESIGN 4, design:497); no test covers the fallback card name.
