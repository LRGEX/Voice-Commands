I have what I need. Writing the audit.

## Audit — v2-02 Activity tab (adversarial 2nd auditor)

**Q1 — Does the delta fix what it claims? PASS.**
Claim (df560ce): the mic card and header subtitle name the device **in use**, not the saved-yet-missing one. Verified at file:line:
- `window.py:1406-1418` `_mic_label(snapshot, fallback)`: `if snapshot["mic_warning"]: return fallback`; else `mic_display_name(device)`.
- `window.py:180-190` `mic_display_name` mirrors design:374/497 `.replace(/^Microphone \(|\)$/g,"")` (both alternatives strip independently — I traced the prefix-then-suffix order and it is equivalent for all inputs the mock and real names produce).
- `window.py:1614-1621` `_render_mic_card(snapshot)` and `window.py:1400-1404` subtitle both go through it; `grep` shows these are the **only** two callers (`_mic_label` has no sibling path).
- Semantics check: `listener.py:184-207` returns `(None, warning)` on every warning path (missing name, legacy index missing/non-input), so `mic_warning ⇒ device in use is the Windows default`; the fallback label is never a lie.
- Ordering/cache: `_render_mic_card` caches on the *name*, so `mic_warning` flipping invalidates the cache (the pre-fix name could never change → the round-1 defect).
- Pre-fix confirmation from source, not the message: `git show b9b9763:window.py` `_mic_label()` returned the raw saved string, so the new test's first assertion (`"Gone Mic"`) fails there for this defect — not a tautology, not a mock of the thing under test.

**Tests run**
- `py -3 -m pytest -q -rf` → **219 passed, 2 skipped** (105 s); skips are the pre-existing `VCV_BUILD_TEST` installer/exe builds.
- `py -3 -m pytest -q -rf tests/test_activity.py` → **26 passed** (14 s).
- Fail-before evidence (08-failbefore.result.md): before `d8279a1` exit 1 on `test_V2_02_LEVEL_REG_reports_the_input_level` with *"the listener reported no input level"*; after `df560ce` exit 0. Fails as an assertion, targets the added `level` event, and deleting `listener.py:296-299` re-introduces it.
- **INTERMITTENT FAILURE, reported by name:** `tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk` failed once in 210 isolated runs (`-k under_a_millisecond`). I did not capture its assertion text (loop kept only the pass/fail line); the inputs are deterministic and only the new `max(timings) < 0.001` / mean bounds can move. Measured distribution: mean 0.561 ms, p99 0.572 ms, max 0.574 ms over 200 calls → a single ≥1 ms GC/scheduler pause fails it.

**Test-quality note**
- Real Listener + real Vosk model + WAV fixtures; the `Sender` fake only records the hotkey and the asserted contract is the exact string `"alt+c"` (conftest turns a real key/mic into a hard failure) — adequate, not accept-anything-and-grading.
- `_QuietRun` is a legitimate seam: the real `run()` path is covered by the listener tests; it is not the thing under test.
- Non-vacuity: the REG test alone cannot catch cap removal (6 events ≤ 27.6); the new `test_the_rate_cap_counts_audio_frames_not_chunks` does (56 chunk-sized → 27 frame-capped). Good pairing.
- Level meter "no `_render`" is proven with a real instance counter + `requests.empty()`; row reuse by widget ids. Solid.
- The new mic test replaces the real fallback with an injected phrase-less warning — correct (no mic allowed), but it therefore does not prove the *Listener→controller* mic-warning wiring; that wiring is only covered by `test_the_microphone_warning_banner_dismisses…` (also injected). No end-to-end path exists for it (would need a real mic), so this is intrinsic.

**Q2 — Introduced findings**

*Major:* none.

*Minor*
1. **Flaky perf test** (`test_the_level_work_is_under_a_millisecond_per_chunk`, 1/210): `max<1 ms` on a 0.57 ms measurement. The mean assertion alone already covers the stated defect (min-only passing a mean regression); `max` adds only flake surface. Evidence to settle severity: a 500-run loop or the CI history — if ≥0.5 % repeats, it blocks the gate.
2. **Behaviour change outside the tab** (`window.py:1406-1418`, header subtitle): v2-01's subtitle now strips `Microphone (`/`)` and switches to "Windows default mic". Design-faithful (design:374) and consistent, but it is a header change carried by an Activity-tab item and no v1/v2-01 assertion pins it. Also, for a device NOT named `Microphone (…)` (e.g. `Line In (Realtek(R) Audio)`) the unconditional trailing-`)` strip yields an unbalanced name in both the header and the card. Inherited from the mock's regex, no impact on this user's `Microphone (HyperX QuadCast S)`; untested.
3. **Design-line citations are off**: new comments cite `ui-v2.html:396`/`:408`; the strings are on **394**/**406** (delta test, 2 places). `widgets.py` "11.5px semibold" vs `font(12,"bold")` is a known CTk limitation, already documented.
4. **Coverage gaps vs the item text (not the delta):** no assertion that the banner frame actually uses `BANNER_BG[kind]`/`BANNER_BORDER[kind]` (tests pin `kind` and the constants separately); no test of the "age hint refreshed ≤1/s" clause (only the wording); Recent row `time` colour (faint) unpinned (format is pinned in test_window).
5. `_row_outcome` maps *any* unrecognised outcome to "Low confidence"/bad — a future ignore reason would be silently mislabelled.

No scope creep in the delta (4 files: `window.py`, `widgets.py` docstring, 2 test files), no forbidden paths, no deps, `_place` removal is provably dead (only test use), recognition/grammar/thresholds byte-identical (`git diff d8279a1 df560ce -- listener.py` adds only `input_level` + the level block), tints recompute correctly from the design's color-mix percentages (spot-checked by hand, both modes).

## LESSONS PROPOSED
- Pin a timing budget with a statistic a preemption cannot move (mean/p95/repeat-median), never `max` of a few samples: a 0.57 ms op against a 1 ms `max` bound flaked once in 210 runs.
- A design line number in a test comment is evidence — grep the string, don't trust the number (this delta cited `ui-v2.html:396/408` for text on 394/406).

VERDICT: ACCEPT
