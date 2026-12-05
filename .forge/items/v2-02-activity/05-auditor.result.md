## Audit — v2-02 Activity tab

**Q1 — Does it deliver the item completely? PASS**

This is a feature build; the stated symptom (the Activity frame still holding v1 content) is removed on every path that shared it. `_build_status` (window.py:480) is rewritten to the design's four blocks, and `_render` (window.py ~1180) now calls `_render_banners` (1453), `_render_last` (1526), `_render_mic_card` (1592), `_render_recent` (1630); `_render_history`, `_render_commands`, `_render_notice`, `command_labels`, `recent_labels`, `notice_label`, `status_label`, `dot_label` no longer exist (grep over the tree finds only the editors'/mic/theme "notice" widgets, which are unrelated).

The level event is real and wired end-to-end: `input_level` normalises int16 RMS to 0..1 (listener.py:79-99) and the run loop emits `{"type":"level"}` on the same bytes that still go to `AcceptWaveform` (listener.py:293-300); the controller keeps only the latest value under `if self.listening` (controller.py:621-625), skips `_notify()` for level (601), clears it on stop/error/start (282, 332, 578, 635), and the window polls it only when visible+Activity (window.py:323-331, 1600). Banners, Last trigger (keycaps/age/%/pressed-at), mic meter (ok/warn >85 %, dB, "off"), and reused Recent rows with chips/Clear all match the design (`design/ui-v2.html:384-410`); `widgets.keycaps`/`chip` and the additive `ui_theme` BANNER_*/CHIP_* tokens implement the CSS.

**Test commands + results**
- `py -3 -m pytest -q -rf tests/test_activity.py` → 24 passed (13.0 s)
- `py -3 -m pytest -q -rf` → **217 passed, 2 skipped** (103 s; the 2 skips are pre-existing: `test_installer.py:250` `VCV_BUILD_TEST`, and a `test_mic_picker.py` no-input-device skip)
- Fail-before (`04-failbefore.result.md`): before `d8279a1`, `-k V2_02_LEVEL_REG` exits 1 with `AssertionError: the listener reported no input level`; after `b9b9763` exits 0. I verified this is the real defect (pre-fix listener reads no samples), not a load error and not a tautology; removing the emission would fail it again.

**Test-quality note**
Tests use the real `Listener` on `phrase.wav`/injected sender, real CustomTkinter on the main thread with the root withdrawn, tmp settings, and real controller queues; no fakes of the thing under test. The regression is a genuine `assert levels` (pre-fix empty). Measured independently: `input_level` on a real 8000-frame chunk runs min 0.527 / median 0.542 / **max 0.809 ms** — within the 1 ms budget. One weak assertion: `test_the_level_work_is_under_a_millisecond_per_chunk` (test_activity.py:147) asserts `min(timings) < 0.001`, not the worst case; the code still meets the budget (max 0.81 ms), so this is a minor test-strength gap, not a product defect.

**Q2 — Anything introduced?**
No blockers or majors. Full suite green; scope matches the approved amendment (`listener.py`, `controller.py`, `window.py`, `widgets.py`, additive `ui_theme.py`, tests). No new deps; protected paths (`vosk-model-*`, `.forge/`, `CLAUDE.md`) untouched; `ui_theme` only adds constants; `discord_clip_voice.py`'s if/elif chain simply ignores the new `level` type (no crash/print).

Minors:
- m1: perf test uses `min()` (see above) rather than max/median; pin the worst case to match the comment's "0.54 ms" claim.
- m2: `window.py:1762 _place` is now dead code (its only callers were the removed v1 lists).
- m3: skipped-phrase and mic banners show the raw controller message; design `ui-v2.html:390` words them "is skipped: the speech model does not know …". Presentational only; item says banners come from controller state and the test pins phrase+word.
- m4: confidence uses Python `round()` vs the design's `Math.round()` — bank-half-even differs only at exact .5 (cosmetic).

## LESSONS PROPOSED
- A performance-budget test must assert the worst case (`max`/median), not `min()`: `test_activity.py:147` passes on `min < 1 ms` even if most chunks are over budget (evidence: measured max 0.809 ms on this PC).
- When adding an event type to the shared queue, prove the other consumer ignores it (`discord_clip_voice.py`'s if/elif falls through for `level`); cite it beside the new schema comment.

VERDICT: ACCEPT
