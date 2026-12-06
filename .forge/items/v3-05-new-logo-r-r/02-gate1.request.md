# Gate 1 request — item v3-05-new-logo-r-r (2026-12-06T22:23:46.529Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-05-new-logo-r-r (re-run 2 of v3-05-new-logo) / Tier 2 — code (NO PRE-FIX: baseline = dev)

SYMPTOM
Not a product defect. The -r item escalated "test cannot fail" because its PRE-FIX (252c5ba) already
drew mark E. Measured on a temp `git archive` of dev (25225f0), record test file copied in:
  py -3 -m pytest -q -rf tests/test_logo_mark.py -k V3_05_TRAY_REG
  → 1 failed: tests/test_logo_mark.py:149  `assert 255 == 0`  (old badge pill, not a cut-out).
Same selection on the record (73e0487) → 1 passed; whole file → 22 passed (17.7 s).

ROOT CAUSE
Item-configuration error, not a code fault: PRE-FIX pointed at an implementation commit that already
had the feature, so the fail-before was vacuous. Against the real baseline (dev) the feature is absent
(dev icons.py = v2 pill, 93 lines vs record 179). The record 73e0487 already carries every -r audit fix
(all MEASURED in temp copies):
- V arms pinned: tray probes (46,59)/(74,59) at tests/test_logo_mark.py:153-160, ui_shell:461;
  dot-only OFF_STROKES mutation → 2 failed (TRAY_REG, 24/256 px), 20 passed.
- Bounce loop pinned: test_V3_05_BOUNCE_REG:332 asserts `_anim_mode == "loop"`, `_anim_frames is
  _loop_images()`, all 36 frames, BAR_OFFSETS==(9,3,-3), halo ring; loop-disabling mutation in anim_tick
  → 2 failed (BOUNCE_REG, REVERSE_REG), 20 passed.
- One job: window.py:2643 `_start_animation` cancels before arming; sequence test :385; zero after hide.
- Asset size guard restored: self_test.py:127 `ASSET_SIZE=(1039,215)`, checked :143; tests :649/:661.
- Reverse morph + cubic-bezier: window.py:2661, `morph_ease` :269.
  Record NEW-TESTS (5 files) → 64 passed, 1 skipped (68.6 s). No new code needed.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- Apply the 12 files in `git diff --name-status dev 73e0487` (minus .forge): icons.py, window.py, tray.py,
  ui_theme.py, self_test.py, build_exe.py, BUILD.md + 5 test files. No new code.
- REGRESSION: `test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark` in
  tests/test_logo_mark.py; run `py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG`
  (fails on dev: `assert 255 == 0`).
- NEW-TESTS-CMD: tests/test_logo_mark.py, test_tray.py, test_ui_shell.py, test_window.py, test_self_test.py
  (the copied files); keep them green, builder runs the full suite once.
- Re-paste in the result: dot-only OFF_STROKES → 2 fail; loop-disabling → 2 fail (evidence above).
- Per-frame (MEASURED): 69.8 ms one-off for 54 pre-rendered frames, 0.102 ms/frame cached (max 0.143),
  ≤ the 50 ms / 20 fps budget. Bounce cut-outs m1 8–16, m2 12–26, m3 8–16 px (full 16.1/26.0/16.1).

ALTERNATIVES CONSIDERED
- Pin the loop only with `_anim_mode == "loop"`: rejected — a mutation that keeps the frames but freezes
  the bars passes it; the BOUNCE test measures per-bar heights.
- Pin by pixel-equality against recomputed draw_mark math: rejected — re-implements production math in the
  test (tautology) and is AA-fragile.

RISK / BLAST RADIUS
Only the header animation scheduler, self-test asset check and build copy step. Must NOT change: mark
geometry/colours, tray stills/tooltip, footer removal, About logo, timer predicate (visible+listening+not
minimised, one job), reduced motion. Leftover minors in the record (not blockers): dead `ui_theme.py:64-65`
colour-mix comment (ORB_* gone); per-frame test uses an absolute ms bound (500x margin); full suite
320.29 s at the 320 s hygiene limit.

QUESTION FOR ARCHITECT
Should the builder also clean the two leftover minors in the record (delete the dead `ui_theme.py:64`
comment; keep or convert the absolute per-frame bound), or leave them so the diff equals 73e0487?

## LESSONS PROPOSED
- A re-run item's PRE-FIX must point at the PRODUCT baseline, never the previous attempt: otherwise the
  fail-before run is vacuous (measured: tray REG passed at 252c5ba, but fails at dev with `255 != 0`).
- [runner] Fail-before copies any path containing "test" (here the product `self_test.py`), so a
  product-side guard's before-run can silently use fixed code; keep REGRESSION on a test file the runner
  copies from the change (evidence: 08-failbefore "copied test files: self_test.py").
```

## Item

ITEM: v3-05-new-logo-r-r (re-run of v3-05-new-logo-r) — v3-05-new-logo-r (re-run of v3-05-new-logo) — v3-05 New logo "E · Solid key" everywhere, the listening animation in the window header, no footer, and "Developed by" + the LRGEX logo in About
Architect: no PRE-FIX — escalation class "test cannot fail" does not prove the code wrong; add PRE-FIX: escalated/v3-05-new-logo-r by hand if the record code is the true pre-fix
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

RE-RUN (created by `run.ts rerun`): re-run of v3-05-new-logo-r, escalated — test cannot fail (REGRESSION-CMD passed at the pre-fix commit 252c5ba4)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-05-new-logo-r/05-auditor.result.md, .forge/items/v3-05-new-logo-r/06-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-05-new-logo-r/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR RE-RUN 2 (2026-12-07):
- NO PRE-FIX on purpose: fail-before runs against `dev` (the OLD logo, no header animation). The -r item escalated
  "test cannot fail" because PRE-FIX pointed at the previous attempt, which already drew the V correctly; the open
  finding was a missing TEST, not wrong code (Architect item error).
- Reuse the record code `escalated/v3-05-new-logo-r` (0d47cd1, 6b01927, 73e0487): it carries all fixes so far, incl. the
  V-arm pixel probes (06-auditor's finding), the bounce-loop pin, one animation job, the asset-size check.
- REGRESSION: one test that fails on `dev` by ASSERTION for this item's feature (e.g. the tray ON image is the green-bars
  mark E: pixel probes inside the bars = transparent cut-out) — not by a missing attribute or import (load error).
- Show again, in a temp worktree: a dot-only `OFF_STROKES` mutation and a loop-disabling mutation each FAIL a test.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-05-new-logo-r-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
