# Gate 1 request — item v3-05-new-logo-r (2026-12-06T21:47:57.284Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

All measurements are done and the repo is untouched. Here is the packet.

```
ITEM / TIER
v3-05-new-logo-r (re-run of v3-05-new-logo) / Tier 2 — code

SYMPTOM
Not a user-visible symptom; spec item. The three open audit findings reproduce by measurement on the
record code `escalated/v3-05-new-logo` (252c5ba), on a `git archive` copy in OS temp (repo untouched):
 1. `py -3 -m pytest -q -rf tests/test_logo_mark.py` → 18 passed. With the loop switch in
    `anim_tick` removed, it is still 18 passed — the bounce loop is unguarded.
 2. `window._start_animation(); window._start_animation()` → two live Tk jobs: `['after#4', 'after#3']`.
 3. `self_test._check_assets()` with two 10x10 PNGs → returns `"2 logo(s) in <tmp>/assets"` (no size guard);
    the real files are 1039x215. A garbled file does raise `UnidentifiedImageError` today.

ROOT CAUSE
1. MAJOR — no pin on the bounce loop. `tests/test_logo_mark.py:268-296`
   (`test_V3_05_REVERSE_REG_...`) settles 12 ticks through the forward morph and never asserts the
   `"loop"` transition; `git show 252c5ba -- tests/test_logo_mark.py` shows the deleted line
   `-    assert window._anim_mode == "loop"`. MEASURED: disabling the transition
   (`window.py:2685-2690`: drop `self._anim_frames = self._loop_images(); self._anim_mode = "loop"`)
   leaves 18/18 green. No other test greps loop mode (`grep _anim_mode tests/text_logo_mark.py` → only
   reverse assertions).
2. MINOR/MAJOR — `_start_animation` (`window.py:2643-2649`) assigns `self._anim_job = self.root.after(...)`
   with no cancel, unlike the now-fixed `_start_reverse_morph` (`window.py:2651-2669`). Safe only because
   its one caller (`_sync_animation`, `window.py:2524-2525`) tests `_anim_job is None`; a direct second
   arm leaves 2 jobs (MEASURED above).
3. MINOR — `self_test._check_assets` (`self_test.py:129-142`) only `handle.load()`s; the size guard was
   deleted in 252c5ba (same commit message: "self-test only loads the two PNGs (no exact source size)").
   MEASURED: 10x10 PNGs pass.
Confirmed intact (finding 4): reverse morph + `cubic_bezier` exist; MEASURED at c9b8df9 the reverse REG
fails at `tests/test_logo_mark.py:289` with `assert None is not None` = the pause-snap defect, not a
missing attribute. With the loop assertion restored, it passes at 28a01cc.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `window.py:2643` `_start_animation`: take `job, self._anim_job = self._anim_job, None` and
  `after_cancel(job)` before arming (same block as `_start_reverse_morph`).
- `self_test.py:126`: add `ASSET_SIZE = (1039, 215)`; in `_check_assets` raise
  `RuntimeError(f"{name} is {w}x{h}, expected 1039x215")` after `load()`; keep the `OK assets` detail.
- `tests/test_logo_mark.py:232` `test_V3_05_ONE_JOB_REG_...`: extend with a direct second
  `window._start_animation()` then `assert len(animation_job_ids(window)) == 1` (PRE-FIX: 2).
- `tests/test_logo_mark.py:268` `test_V3_05_REVERSE_REG_...`: restore
  `assert getattr(window, "_anim_mode", None) == "loop"` after the 12-tick settle (L18-safe form).
- Add `test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars`: after `ANIM_MORPH_FRAMES` ticks assert
  mode `"loop"`, `window._anim_frames is window._loop_images()`, and per bar measure the cut-out height in
  the frame's PIL image (`_light_image`, transparent run at x = 36/60/84 units): `min <= 0.75*full` and
  `max/min >= 1.7` (design scaleY .35↔1; MEASURED ranges: m1 8-16, m2 12-26, m3 6-12 px). This fails the
  loop-disabling mutation (MEASURED: mutation + this test → `test_candidate_bounce_loop` failed).
- Add `test_self_test_rejects_a_wrong_size_logo` (10x10 PNGs, `monkeypatch listener.app_dir`) →
  `pytest.raises(RuntimeError)`. MEASURED: fails before the guard, passes after.
- REGRESSION: `test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer` (extended) —
  file `tests/test_logo_mark.py`; run `py -3 -m pytest -q -rf tests/test_logo_mark.py`. Its pre-fix mode is
  the measured 2-job double arm, and the pause-then-hide path fails at 28a01cc (`2 == 1`); the bounce test's
  fail-before proof is the loop-disabling mutation (no earlier commit lacks the loop — c9b8df9 has it).
- NEW-TESTS-CMD must cover every copied test file: tests/test_logo_mark.py, test_self_test.py,
  test_tray.py, test_ui_shell.py, test_window.py. Keep those five green, then the full suite once.
- Per-frame cost (not re-measured this run): cached swap 0.103 ms/frame, one-off 53 ms / 54 frames
  (13-auditor); `ANIM_MS >= 34` and `< ANIM_MS/1000` per frame are still pinned at
  `tests/test_logo_mark.py:403-405`.

ALTERNATIVES CONSIDERED
- Pin the loop by pixel-equality of each frame against `icons.draw_mark(...)` recomputed with the design's
  stroke scales: rejected — re-implements the production math in the test (tautology) and is brittle to AA.
- Pin the loop by `_anim_frames is _loop_images()` only: rejected — a mutation that keeps the frames but
  stops advancing (static bar) would pass; the measured height ratio catches it.
- Leave `_start_animation` caller-guarded only: rejected — Gate 1 requires each arm to cancel the earlier
  job id, and a future direct call re-introduces the 2-job class (measured now).

RISK / BLAST RADIUS
Fixes touch only the header animation scheduler and the self-test asset check; the `_start_animation`
cancel is a no-op on the production path (caller already guards `_anim_job is None`). The size guard now
FAILS a wrong-but-loadable shipped PNG by design. Must NOT change: mark geometry/colours, halo, reverse
morph + bezier, timer predicate (`visible + listening + not minimised`, one job), footer removal, About
logo, tray stills/tooltip, `icons.py`, `build_exe.py` copy behaviour.

QUESTION FOR ARCHITECT
Should `build_exe.copy_assets` also reject a wrong-size PNG (build-time), or is presence at build +
size check in `--self-test` enough?

## LESSONS PROPOSED
- A "removed assertion" audit finding is not fixed by adding a sibling test: the pin must live where the
  old one was, or a loop-disabling mutation stays invisible (measured 18/18 green).
- Grep every scheduling site when fixing an overwrite-without-cancel bug (`_start_reverse_morph` was fixed
  but `_start_animation` kept the same shape two functions above).
```

## Item

ITEM: v3-05-new-logo-r (re-run of v3-05-new-logo) — v3-05 New logo "E · Solid key" everywhere, the listening animation in the window header, no footer, and "Developed by" + the LRGEX logo in About
PRE-FIX: escalated/v3-05-new-logo
TIER: 2
KIND: code
risk: high
USER-SPEC: user 2026-12-06 I35: design/Listening mode animation-html.zip (`Listening.dc.html`, mark "E · Solid key") — "ok E and the animation in the window mode only". The tray icon stays STILL (grey paused / green listening); the animation runs only in the window, only while it is visible. FOLD (user I36, screenshot): remove the window footer ("Offline · nothing leaves this PC" / "Close hides to tray") — "not needed".
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The current logo is drawn by `icons.py` (`logo(size, colour)`, `write_ico`, `window_icon_path`; tray, window and exe
icon). The window header shows a status orb with a "breathe" animation (`window.py` ~180 BREATHE_*, ~595 header orb,
~377 `_breathe_*`). The user approved a new mark and a listening animation.

THE DESIGN (binding values; from `design/Listening mode animation-html.zip` → `Listening.dc.html`, mark E):
- Mark (viewBox 0 0 120 120): a rounded square `rect x=6 y=6 w=108 h=108 rx=28`, fill = mark colour, with three strokes
  CUT OUT of it (mask; stroke width 14, round caps).
- OFF (mic off / paused): the strokes form a "V": m1 `M32 30 L60 88`, m2 `M60 88 L60 88` (a dot), m3 `M88 30 L60 88`;
  colour `#8A9099`.
- ON (listening): the strokes are three vertical bars: m1 `M36 44 L36 76`, m2 `M60 30 L60 90`, m3 `M84 44 L84 76`;
  colour `#3DDC84`.
- OFF → ON: the strokes morph from the V to the bars in 0.45 s, `cubic-bezier(.4,0,.2,1)` (and back on ON → OFF).
- ON, then: each bar bounces `scaleY .35 ↔ 1` around its own centre, 0.9 s ease-in-out, alternate, infinite; phase
  offsets m1 +0.45 s delay, m2 +0.15 s, m3 −0.15 s.
- ON halo: a rounded-square outline (radius 40 at 160 px, 4 px, mark colour) that scales .85 → 1.25 while fading .5 → 0,
  1.8 s ease-out, infinite.
- Reduced motion (Windows "Show animations" off — `SystemParametersInfo(SPI_GETCLIENTAREAANIMATION)`): no bounce, no
  halo, no morph tween (jump to the end shape).
- Tray (24 px) and every icon size: the STILL mark — OFF = grey V, ON = green bars (no halo). Error state keeps today's
  red meaning (state the colour used).

WANTED:
1. `icons.py`: draw mark E with Pillow (stdlib/Pillow only, no SVG library; numpy excluded from the build, L49) at any
   size, both states; exe/window .ico and the tray images from it. Supersample (e.g. 4x) for clean round caps.
2. Window header: replace the orb with the mark (same header size/place). Animate with Tk `after` frames on the MAIN
   thread only (L22): <= 30 fps, ONLY while the window is visible and listening (hidden/minimised/paused = no timer
   at all, measured by counting `after` jobs). Prefer pre-rendered frames (e.g. Pillow images cached per theme) over
   per-frame drawing; measure and report the main-thread cost per frame (L55/L59 style, deterministic where possible).
   Remove the old breathe animation.
3. FOLD (I36): remove the footer row (both texts and its frame) and give its height back to the tab content; nothing else
   moves. Update or remove the tests that pin the footer texts (name them and why).
4. Keep: every state colour meaning (listening / paused / error) and the tray tooltip; the meter, theme, open (no
   flash), and every v3-0x behaviour.

FOLD (user I37, "also fold it into 05"): About card — "Developed by" + the LRGEX logo, one image per theme.
- Files (committed by the Architect before this run; do NOT edit them): `assets/lrgex-logo-dark-theme.png` (grey
  letters) and `assets/lrgex-logo-light-theme.png` (navy letters); both 1039x215 RGBA, orange accents, transparent.
- About card (`window.py` ~1026 `_about_row`): a row "Developed by" + the logo as `ctk.CTkImage(light_image=…,
  dark_image=…)` (cite ctk_image.py), Pillow LANCZOS to ~16 px high (≈ 77 px wide; aspect kept) — user: "reduce size to fit the aesthetic of the app":
  no taller than the About row's value text line, aligned with it, right side like the other values; state the size.
  User: "small but readable" — the logo image is used AS IS (never edit, recolour, crop or re-space it); only scale it
  down proportionally so it is about as tall as the "Developed by" text beside it, still readable. The user judges by eye.
- Ship with the exe: resolve `assets/` like `listener.app_dir()` (exe folder when frozen, source folder otherwise; never
  the cwd); `build_exe.py` copies `assets/` beside the exe (keep its structure; cite PyInstaller docs); the exe
  `--self-test` gains `OK assets` (both files load).
- The row is exactly: the text "Developed by" + the LRGEX logo image. No "LRGEX" text anywhere (user: "no LRGEX text
  needed"). The images ALWAYS ship (user: "it shouldn't be missing, it should be shipped with the exe"): `build_exe.py`
  FAILS the build when `assets/` or either PNG is missing, and the exe `--self-test` reports FAIL (exit 1) when they are
  not beside the exe. (Only as a last guard, the window must not crash if a file vanished after install.)
- Tests: About shows "Developed by" + a CTkImage from the two files (pixel probe of a letter: navy-ish light, grey dark);
  no widget shows the text "LRGEX"; a build without `assets/` fails; a self-test without them reports FAIL; `build_exe.py` copies `assets/` (unit-test the copy step, no full
  build); self-test `OK assets`.

SCOPE: `build_exe.py` (ship `assets/`), `self_test.py` (assets check), `icons.py`, `window.py` (header mark + animation + footer removal), `tray.py` (icon images only), `ui_theme.py` (mark colours),
tests. Commit NO new image files (L47: the icons are drawn in code); the two LRGEX PNGs are the only image files and the Architect commits them.

TESTS (real Pillow + real CustomTkinter on the main thread; a window may be mapped only transparent + off-screen):
- icons: the OFF and ON images at 24 and 256 px — pixel probes: inside the V/bars = transparent cut-out, the square body =
  the state colour; the .ico holds every ICO_SIZES size.
- animation: frames are scheduled only while visible + listening; zero timers when hidden, minimised or paused; a
  pause stops the bounce and shows the V within one morph; reduced motion = no timers after the end shape.
- REGRESSION: the tray image for ON is the green bars mark (fails before: the old logo).
- footer: no widget shows either footer text; the tab area grows by the footer's former height.
- per-frame main-thread cost measured and reported; existing tests green (name any changed and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok with the `OK assets` line (paste it). The user judges the look.

OUT OF SCOPE: recognition, listener, controller logic, installer script (it uses the generated .ico), other window parts,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. DOCS FOR ARCHITECT in the result.
Roles never install software.

RULES: tests import the REAL libraries; cite docs/installed source for every NEW external API (Pillow ImageDraw, Tk
`after`, `SystemParametersInfo`); never open the real mic, send real keys, play real sound, show a VISIBLE window, or
touch the user's real app, settings, Run value or install (L42, L46, F117); never start app.py or the exe in normal
mode; prefer deterministic checks (L59); run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-05-new-logo, escalated — 3 audit REJECTs (last: major — the diff removes the only assertion pinning the bounce loop (`_anim_mode == "loop"`), and a loop-disabling mutation passes the entire relevant suite; also unpself_test asset-size guard removed and `_start_animation` still doesn't cancel-before-arm.)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-05-new-logo/05-auditor.result.md, .forge/items/v3-05-new-logo/06-auditor.result.md, .forge/items/v3-05-new-logo/09-auditor.result.md, .forge/items/v3-05-new-logo/10-auditor.result.md, .forge/items/v3-05-new-logo/13-auditor.result.md, .forge/items/v3-05-new-logo/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-05-new-logo/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-07):
Reuse the record code on `escalated/v3-05-new-logo` (c9b8df9, 28a01cc, 252c5ba): mark E everywhere, the header animation
(forward morph, bounce loop, halo, reverse morph on pause), footer removed, About "Developed by" + LRGEX logo, assets
shipped. Logo / footer / About passed every audit; the open findings are all in the header animation and the self-test.
Carry Gate 1's notes (02-gate1.decision.md: mark ~34 px, …). Fix each, with a test, and list finding → fix → test → pre-fix mode:
1. MAJOR (14-auditor): the bounce LOOP has no pinning assertion any more (`_anim_mode == "loop"` was removed); a mutation
   that disables the loop passes the whole relevant suite. Pin the loop deterministically: after the forward morph, a
   loop frame job is scheduled and successive frames change the bar heights per the design (scaleY .35 ↔ 1, phases).
   Show the loop-disabling mutation now FAILS a test.
2. `self_test.py`: the asset-size guard was removed — restore it (both PNGs load, expected size 1039x215) and keep
   `OK assets`; a missing/garbled file → FAIL.
3. `_start_animation` must cancel any pending animation job BEFORE arming a new one (exactly one job at any time; pause,
   resume, hide, show, theme change in any order). Pin "<= 1 pending job" across those sequences, and zero when hidden.
4. Keep the earlier fixes: reverse morph with the design's cubic-bezier on pause; no timer survives `hide()`; the
   regression test fails pre-fix for the defect itself (not a missing attribute); NEW-TESTS-CMD covers every copied
   test file.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-05-new-logo-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
