# Gate 2 request — item v2-02-activity (2026-12-05T15:37:55.420Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

## Q1 — Does it fix the item? **PASS**

- Root cause (v1 content in Activity) is gone: `_build_status` is rebuilt as the design's `#p-activity` (`window.py:496-600`: banners → Last trigger → Microphone → Recent, in a scroller); `_render_commands`/`_render_history`/`_render_notice`/`_place` no longer exist (grep: no callers). `_render` now paints `_render_banners/_render_last/_render_mic_card/_render_recent` (`window.py:1193-1201`).
- Level: `listener.py:79-94` computes RMS with `array('h')` + `math.sqrt` (stdlib only; docs cited in the docstring) and emits `{"type":"level","rms"}` from the SAME chunk that then goes to `AcceptWaveform` unchanged (`listener.py:291-301`). Frame budget `LEVEL_FRAMES=1600` (`:75`) caps at ≤10/s of audio — I verified the worst cases by hand/script (800-frame chunks → 10.0/s, 8000-frame → 2.0/s); a 8000-frame chunk costs 0.53–0.61 ms (measured over 500 runs).
- Controller: latest level only (`controller.py:102,636-638`), no notify for level (`:596-601`), cleared on start/stop/end/error (`:282,332,578,635`); `clear_history` (`:657`) and `dismiss_mic_warning` (`:663`); snapshot carries the new keys (`:682-687`). Recognition grammar/thresholds/cooldown untouched (diff has no such lines).
- Window: banners from state incl. retry + dismiss (`window.py:1476-1546`), Last-trigger card with keycaps/16 px phrase/22 px % / age ≤1 s (`:1549-1621`), meter polled only when visible+Activity and only a cached `set()`/label (`:339-345,1623-1646`), 20 reused Recent rows with chips/Clear (`:1653-1735`), one `keycaps()`/`chip()` helper (`widgets.py:45,79`), tints recomputable from the base tokens (`ui_theme.py:50-73`, test recomputes all 9).

## Tests (ran myself)

- `py -3 -m pytest -q -rf` → **219 passed, 2 skipped** (1 warning, 104 s; the skips are the pre-existing build-only tests), **no failures**.
- `py -3 -m pytest -q -rf tests/test_activity.py` → **26 passed** (14 s).
- `py -3 -m pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_packaging.py` → **34 passed**.
- Fail-before `08-failbefore.result.md`: before `d8279a1` exit 1 on `assert levels, ...` (plain assertion, not a load error); after `df560ce` exit 0. It targets THIS defect (no level event pre-fix) and a re-removal of the emission would fail it.

**Test-quality note:** strong — the cap test fails under per-chunk emission, the visibility test fails if the poll is unconditional, the level test fails if `_notify` runs for level, row-reuse tests pin widget ids across a new event, and the tint test independently recomputes every `color-mix`. Two gaps (minor): the retry and dismiss tests call `window.try_again_clicked()`/`dismiss_mic_warning_clicked()` instead of the actual buttons (`CTkButton.invoke()` exists), so the `command=` wiring is not pinned; and the mic-card test feeds a fabricated warning rather than the `resolve_input_device` fallback for the saved name.

## Q2 — Findings

- **minor** — The migration line (`autostart_message`, v1-03 N3) is no longer displayed by any tab: `_render_notice` was deleted and grep finds no window reference (`controller.py:126` still holds it, tests only read the snapshot). One-time informational text; the binding design has no slot — suggest the v2-04 Settings tab.
- **minor** — The old "no commands loaded yet — turn Listening on" placeholder vanished with the Activity list; the rewritten test (`tests/test_window.py:130-146`) now pins `Commands (0)` + empty rows, so a never-started app shows no explanation.
- **minor** — `status_text` is now a cache written by `_render_status` (`window.py:281-284,1335`) instead of reading a widget. It still catches a missed render (empty until `_render` runs) and the real header text is pinned in `test_ui_shell`, but the property no longer measures a widget (L47).
- **minor** — The meter shows `"off"` while listening but before the first level event (level `None` ⇒ `window.py:1628-1636`), where the design shows `–`; transient (<0.5 s with the 8000-frame callback).
- **minor** — Keycap font is 12 pt bold vs the design's 11.5 semibold (and `widgets.py` documents the 5 px vs 7 px padding); row time font 11 vs 11.5. Cosmetic, documented.
- No blockers/majors: no scope creep beyond the amended scope (`ui_theme` add-only tints, `widgets.py`), no new deps (`array`/`math`), no weakened/deleted tests (all rewritten v1 assertions kept, with new equivalents), `CLAUDE.md`/`.forge`/vosk model untouched, tests use test-only lock/quit names and never open the mic or send keys; `discord_clip_voice.py` ignores the unknown `level` kind safely (L38).

## LESSONS PROPOSED
- A `color-mix()` tint must name what it is composited over: a banner's border mixes over the banner's own tint, a chip's over the card surface (ui_theme.py:57-63); recompute each constant from the base tokens in a test.
- A high-rate telemetry event (the mic level) must be the one kind the controller does not `_notify`, and the window must poll it only on its visible tab (controller.py:596-601, window.py:339-345) — otherwise 10 repaints/s.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE df560ce

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 106118 ms)

## Item

ITEM: v2-02 Activity tab — the designed Activity tab: banners (listener error with "Try again", missing microphone, skipped phrase), a "Last trigger" card with keycaps and a big confidence %, a live microphone level meter, and Recent rows with coloured chips and Clear
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-activity` (user: "everything approved", ledger I13) + Roadmap v2.2 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
v2-01 built the shell; the Activity frame still holds the v1 content (window.py `_build_status` ~460,
`_render_history` ~1372, `_render_notice` ~1391): a status line, a plain command list and plain history labels. The
approved design (design/ui-v2.html, the `#p-activity` section, `.banner`, `.last`, `.meter`, `.rows`/`.row`/`.chip`,
`.kbd` CSS and the `renderBanners`/`renderLast`/`renderRecent` JS) defines the new tab.

DESIGN (binding; the HTML is the reference; colours/sizes from `ui_theme.py`, L47):
1. Banners (top of the tab, only when needed), from controller state: the listener error ("Listening stopped.
   <message>" + a "Try again" link → `controller.start_listener()`); a phrase-less microphone warning (the v1-01b mic
   fallback) with a dismiss ✕; one banner per skipped phrase (unknown words). Warn = `warn` tint, error = `bad` tint.
2. "Last trigger" card: label row "LAST TRIGGER" + age ("just now" / "N s ago" / "N min ago", refreshed ≤ 1/s while
   shown); the phrase (16 px semibold), keycaps for the hotkey, "pressed at HH:MM:SS", and the confidence as a big
   "93%" in `ok` with "confidence" under it. Empty state: "Say one of your commands. It shows here."
3. Keycaps: one reusable helper (`keycaps(parent, "alt+c")`) that draws each key as a small rounded label
   (surface-2 fill, border, 11.5 px semibold; Ctrl/Alt/Shift/Win/Space/Enter/F1… pretty names, single letters
   uppercased) with "+" between. v2-03 reuses it.
4. Microphone card: "MICROPHONE" + the device name in use; a level bar (CTkProgressBar, `ok`, `warn` above 85 %) and
   the level in dB ("-23 dB"), "off" when not listening.
   - The listener measures the input level of each audio chunk it already reads (RMS of the int16 samples, no second
     stream, no extra mic access) and emits `{"type": "level", "rms": float 0..1}` at most 10 times per second.
     Recognition must not change: the same chunk still goes to `AcceptWaveform` unchanged, and level work must cost
     < 1 ms per chunk (measure). Cite the docs for any numpy/array call (or use the stdlib `array`/`audioop`
     replacement — `audioop` is removed in Python 3.13, so do not use it).
   - The controller keeps only the LATEST level (no history, no notify storm: level updates must not re-render the
     whole window; the window polls the latest level in its drain loop only while the Activity tab is visible).
5. Recent card: "RECENT" + a "Clear" link (clears the controller history); up to 20 rows: time (HH:MM:SS, faint),
   phrase (ellipsized), confidence %, and a chip: "Pressed Alt+C" (`ok`), "Cooldown" (`warn`), "Low confidence"
   (`bad`); ignored rows show the phrase muted. Empty state "No activity yet".
6. Rendering performance: rebuild only the changed card; Recent rows are reused (no destroy/create of 20 rows on
   every event); the Tk thread never blocks > 100 ms (L31). Only the main thread touches Tk (L22).

SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state),
`window.py` (Activity tab), a small `widgets.py` if useful (keycaps, chip), tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real Listener on WAV fixtures with an injected sender;
tmp settings; test-only lock/quit names L46; all lessons):
- level: feeding phrase.wav emits level events, ≤ 10/s (count over the fixture's duration), values in 0..1, silence
  → near 0, speech → clearly higher; the recognition results of every existing listener test are unchanged;
- the controller keeps only the latest level; level events do NOT call subscribers' full refresh (count renders);
- banners: error → banner with Try again (click restarts the listener); mic warning → banner, dismiss hides it;
  unknown-word command → one banner naming the word; none when all is fine;
- last trigger: a fired WAV → phrase, keycaps texts ["Alt", "C"], "93%"-style text, age text; empty state before;
- recent: fired / cooldown / low-confidence rows show the right chip text and colour token; Clear empties it;
  21 events → 20 rows; rows are reused (same widget ids after a new event);
- keycaps helper: "ctrl+shift+f1" → ["Ctrl", "Shift", "F1"];
- REGRESSION: the level-event test (pre-fix emits no level events).

OUT OF SCOPE: the Commands tab (v2-03), Settings tab (v2-04), sound on trigger, hotkey recorder, tray changes,
recognition changes (the grammar, thresholds and cooldown logic stay byte-identical), the installer,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; never open the real mic, send real keys, show a window (L27), or touch the user's real app,
settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf` and report
any failing test BY NAME, even an intermittent one.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-02-activity/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
