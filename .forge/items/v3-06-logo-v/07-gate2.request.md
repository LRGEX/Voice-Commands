# Gate 2 request — item v3-06-logo-v (2026-12-07T00:44:00.663Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

Q1 — Does it fix the item completely?

Claim: static marks draw the V (`OFF_STROKES`); `on` removed from static use; bars only in the header animation.
PASS — evidence at file:line:
- `icons.py:142-148`: `mark(size, colour)` now hard-wires `draw_mark(size, size, colour, OFF_STROKES)`; the `on` parameter is gone.
- `icons.py:153`: `write_ico` no longer passes `on=True` → the .ico (all 6 sizes) is the green V. `build_exe.py:114` and `icons.py:169` (`window_icon_path`) reach it through the default `colour=OK` green — exe / Start-menu / window icon = green V.
- `tray.py:65-70`: `icon_image(colour)` lost `on`; `IMAGES` builds all three states from it → tray = green V listening / grey V paused / red V error; `COLOURS` (tray.py:59-63) unchanged.
- `self_test.py:120`: stale `on=True` caller removed (per Gate 1 amendment).
- Sibling/caller sweep: grep for `mark(…on=`, `icon_image(…on`, `on=True` across the repo → zero remaining product callers; `window.py:2578-2639` still uses `draw_mark` + `ON_STROKES` directly for the header animation (untouched — diff touches only icons.py, tray.py, self_test.py:120, tests).
- I independently rendered `draw_mark(..., ON_STROKES)` vs `OFF_STROKES` (temp script, read-only) and confirmed every test probe FAILS for a bars mark at 64 px (arms α=254/253 vs <8; left-bar α=0 vs ≥245; centre α=0 vs body) and at 256 px (arms α=255, bar/centre α=0), and at 24 px (arms α=255/122 vs <32). So the probes genuinely discriminate bars vs V at every probed size.

Test commands + results:
- Fail-before (read `04-failbefore.result.md`, not re-run): before = exit 1 with `AssertionError: ((61, 220, 132, 255), 46) / assert 254 < 8` on `tray.IMAGES["listening"]` — this defect (bars where the V cut-out belongs) on the pre-existing path; after = exit 1→0. Not a tautology, not a mock.
- `py -3 -m pytest -q -rf` → **336 passed, 2 skipped, exit 0** (both skips are the pre-existing `VCV_BUILD_TEST` env gates in test_installer/test_self_test). Includes the whole header-animation section of test_logo_mark.py — animation tests stay green.
- NEW-TESTS-CMD section: `test_the_mark_reads_the_same_at_24_and_256_px` and `test_ui_shell.py::test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes` ran at the pre-fix commit: 2 passed. Both are shape/LANCZOS probes whose before-mode (passing) fits their purpose — pre-fix `mark()` defaulted to `on=False`, so they were never defect detectors; detection rests on the V3_06 REG test, which fails pre-fix. No test was left renamed off its marker; no copied file holding tests was missed.

Test-quality note: the REG test probes both V arms, the dot, the outer-bar slot, the centre and per-state body colour across ALL three tray states, plus the .ico at 256 and 24 with measured LANCZOS tolerances — every stroke of the V probed (L62). No fakes involved (real Pillow).

Q2 — Findings:
- minor: `CLAUDE.md:17` still says "tray STILL: grey V paused / green bars listening" — stale doc. The builder is forbidden from editing CLAUDE.md and Gate 1 already mandated a DOCS FOR ARCHITECT note; **Architect must update CLAUDE.md:17** to "tray: green V listening / grey V paused / red V error".
- minor: the AFTER-BUILD evidence (`py -3 build_exe.py` + exe `--self-test` RESULT ok) lives in `03-builder.result.md`; not re-verifiable here without a repo-writing build (read-only role) — Architect should confirm it there.
- Nothing else: scope is exactly the Gate-1-amended set (5 files, numstat confirms; no window.py/build/CLAUDE.md/.forge edits); no tests deleted or weakened (the one renamed test went from 1-state to 3-state probes with bar-slot anti-probes); no new deps; no GUI/real-system/paid operations; no git or destructive ops.

LESSONS PROPOSED
- none

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE f8b9f8c

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 279482 ms)

## Item

ITEM: v3-06 Static logo = the V everywhere; the bars appear only in the header animation
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I41 + I42: "the logo default is the V one not the bars; bars is only when animation" + "colors confirmed": tray = green V listening / grey V paused / red V error; exe, Start-menu and window icon = green V; header = V when paused, the V → bars animation only while listening and visible (v3-05 behaviour, unchanged).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on the installed v3-05 build):
Static icons draw the BARS for the "on" state: `icons.write_ico` draws `mark(max(sizes), colour, on=True)` (icons.py:150)
→ the exe / Start-menu / window icon shows bars; `tray.py:66` draws `icons_module.mark(ICON_SIZE, colour, on=on)` → the
tray shows green BARS while listening. The user's logo is the V; the bars belong only to the header animation.

WANTED:
1. Every STATIC mark draws the V strokes (`OFF_STROKES`): the .ico (all sizes, green = the listening/OK colour), the
   window icon, and the tray in every state — colour carries the state (green listening, grey paused, red error; keep
   today's colours). `ON_STROKES` stays only for the header animation frames (window.py ~2578-2623).
2. Remove the `on` parameter from static use if nothing else needs it (state what you removed); no other change.

SCOPE: `icons.py`, `tray.py`, tests. The header animation, window.py and the build are unchanged.

TESTS (real Pillow; no window, no tray run):
- tray images listening / paused / error: pixel probes inside BOTH V arms and the V point = transparent cut-out; probes
  where the outer bars would be cut (e.g. the left bar centre, outside the V arms) = body colour; body colour per state.
- the .ico at 24 and 256 px: the same V probes; green body.
- REGRESSION: the tray image while listening is the V (fails before: bars).
- the header animation tests stay green unchanged (the bars still appear while listening).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: the header animation, About, window layout, recognition, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles
never install software.

RULES: tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the
user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; prefer
deterministic pixel probes (L59, L62: probe EVERY stroke); run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-06-logo-v/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
