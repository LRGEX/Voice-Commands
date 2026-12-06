# Gate 1 request — item v3-05-new-logo (2026-12-06T20:18:23.458Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

All the evidence is gathered. Here is the packet.

```
ITEM / TIER
v3-05 New logo "E · Solid key" everywhere + header listening animation + footer removal + About "Developed by"/LRGEX logo — TIER 2, KIND code, risk high.

SYMPTOM            (needed work, not a defect) Measured pre-state, `py -3 -m pytest -q tests/test_ui_shell.py tests/test_tray.py -rf` → 21 passed in 14.12 s.
  - icons.py:40 `logo()` draws the v2 badge + dark PILL (:21) — no mark E.
  - window.py:602-613 header = `status_orb` frame 42 px + `orb_core` 14 px; :2339-2389 the breathe.
  - window.py:665-673 the footer row + :668/:672 its two texts; :333-334 of tests pins its 1 px rule.
  - window.py:1030-1035 About has Version/model/path rows only — no image row.
  - Nothing ships `assets/` (build_exe.py:110-115 copies only the model); self_test.py:96-101 has no assets check.
  - No reduced-motion (SPI) read anywhere; `_visible` is written ONLY in show()/hide() (window.py:532, 540).

ROOT CAUSE         (the gaps, each MEASURED)
  1. The mark is not drawable by the current code and no mask/cut-out exists (icons.py:53-61 fills a pill).
     MEASURED with a 4x-supersampled L-mask + putalpha (temp /tmp/vcv_probe_mark2.py, Pillow 12.3.0):
     ON 256: corner (0,0)=(0,0,0,0); body (16,60)=(61,220,132,255); centre (60,60) alpha 0 (bar cut);
     stroke centre-lines alpha min/max 0/0; modal opaque = exactly the state colour. Same at 64. .ico from a
     256 source holds all six sizes. At 24 px strokes still read alpha 0..3 but edges blend (LANCZOS), so
     24 px tests must probe stroke centres / modal colour, not edges. Pillow `ImageDraw.line` has NO cap
     style and a zero-length line draws ONE pixel (measured bbox (32,32,33,33)) — round caps and the m2 dot
     must be `ellipse`s (icons.py:1-22's docstring lists the APIs to extend).
  2. Timer lifecycle cannot satisfy "no timer when minimised": the predicate is `_visible and _listening`
     (window.py:2347, 2366) and nothing observes a minimise — grep shows no `<Map>`/`<Unmap>` binding and no
     `wm_state()` in the tick. MEASURED (plain Tk, alpha 0 at +8000+8000): `iconify()` on a mapped root →
     `<Unmap>` + wm_state "iconic"; `deiconify()` → `<Map>`; `iconify()` on a NEVER-mapped root → "iconic",
     ismapped 0, with an `<Unmap>` event. A CTk root at rest already holds 2 `after` jobs (measured), so the
     test must count the animation's OWN id (L59).
  3. Per-frame cost is affordable pre-rendered (MEASURED, withdrawn CTk root, 30 cached CTkImages, 42 px):
     `CTkLabel.configure(image=)` 0.239 ms/frame; drawing one 42 px mark 0.71 ms → 36 pre-rendered frames
     = 27 ms one-off; a 256 px .ico export 18 ms; 24/64 px = 0.28/1.40 ms. CTkImage caches one
     ImageTk.PhotoImage per (scaled size, mode) (ctk image/ctk_image.py:88-104), so a swap is a cache hit.
  4. Footer removal is deterministic to pin: MEASURED on a withdrawn root — `grid_size()` is (1,5) today, the
     body's bottom is 54 px short of the root's bottom; with rows 0-2 only it is exactly equal (200 == 200)
     and `grid_size()` = (1,3). NOTE (measured): `geometry("480x700")` is IGNORED while withdrawn (root
     reports 200x200), so pin the relative "body reaches the root's bottom", never an absolute height.
  5. Assets: `listener.app_dir()` (listener.py:101-112) is the exe folder when frozen; `installer/VoiceCommands.iss:126`
     copies `{SourceDir}\*` recursively, so an `assets/` folder beside the exe reaches the user automatically.
     MEASURED both PNGs: 1039x215 RGBA, transparent, dark-theme letters (179,179,179) grey, light-theme
     letters (4,0,31) navy, orange (205,127,50); 16 px high → 77.3 px wide (aspect 4.833).
  No existing test pins either footer TEXT (grep FOOTER_*/"Close hides"/"nothing leaves" over tests/ = 0 hits).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
 - icons.py: `mark(size, colour, on)` = L-mask (rounded_rectangle 6/6/108/108 rx28 + 3 strokes, width 14,
   round caps as endpoint ellipses) → putalpha → LANCZOS downscale from 4x; `write_ico(..., on=True)`,
   `window_icon_path()` unchanged. ui_theme.py: MARK_ON "#3ddc84", MARK_OFF "#8a9099", MARK_ERROR "#ef5d5d"
   (theme-independent → ONE frame cache, not per theme).
 - window.py: replace status_orb/orb_core with one CTkLabel 42 px (mark drawn ~34 px inside it so the halo
   fits; header height unchanged) and `reduced_motion()` via ctypes `SystemParametersInfoW(0x1042)`
   (docs: learn.microsoft.com/windows/win32/api/winuser/nf-winuser-systemparametersinfow; window.py:90 already
   imports ctypes). `_sync_animation()` predicate = `_visible and _listening and not _closed and
   wm_state() not in ("withdrawn","iconic")`, armed/cancelled from show/hide/render_status AND from `<Map>`/
   `<Unmap>` bindings on the root; 20 fps (50 ms) so offsets 0.45/0.15/-0.15 s are exactly 9/3/-3 of 36
   frames; morph 9 frames; reduced motion = end shape, 0 timers. Remove BREATHE_* (window.py:180-182, 2338-2389).
 - window.py: delete `_build_footer` (:587, :659-673) + FOOTER_OFFLINE/FOOTER_TRAY (:183-184); row 2 keeps
   weight 1 → the body grows. About: `_about_image_row` with
   `ctk.CTkImage(light_image=…light-theme.png…, dark_image=…dark-theme.png…, size=(77,16))`, Pillow LANCZOS,
   path `os.path.join(listener.app_dir(), "assets", …)`; a vanished file → row skipped, no raise.
 - tray.py: `COLOURS` → MARK_* values, `IMAGES` from `mark(64, colour, on=state==listening)`
   (listening green bars / paused grey V / error red V), tooltip untouched; self_test.py `_check_tray` updated.
 - build_exe.py: `copy_assets(dist_dir)` (SystemExit when `assets/` or either PNG is missing) after the
   PyInstaller run; self_test.py `_check_assets()` → `OK assets`.
 - REGRESSION: `test_logo_mark.py` in tests/ — `tray.IMAGES["listening"].getpixel((32,32))[3] == 0` and
   `IMAGES["paused"]` centre opaque + `icons.write_ico` six sizes (pre-fix the centre is the dark pill, alpha
   255 → assertion failure on a PRE-EXISTING API). Run: `py -3 -m pytest -q tests/test_logo_mark.py`.
   Animation/footer/assets tests live in the same file (iconify() for minimise, grid_size()==(1,3) +
   body-bottom==root-bottom for the footer, copy_assets on tmp dirs, CHECK_NAMES 8→9).
 - Update (and why): test_ui_shell.py:116 (orb_colour/orb_core → mark image), :296 (footer 1 px rule gone),
   :454 (old badge/pill probe), :488 (breathe → animation), SHELL_API :38-41; test_window.py:334 (orb_colour);
   test_self_test.py:44 CHECK_NAMES; test_tray.py:28 docstring/probe point. Stay green: test_settings_tab,
   test_packaging, test_activity, test_window_responsiveness, test_commands_*, then the full `py -3 -m pytest -q`.

ALTERNATIVES CONSIDERED
 - Draw each animation frame live with ImageDraw per tick: rejected — 0.71 ms + garbage per frame vs 0.24 ms
   for a cached CTkImage swap, and it allocates Pillow objects on the Tk thread (v3-01 latency work).
 - Bind only `wm_state()` polling in the 100 ms drain instead of `<Map>`/`<Unmap>`: rejected — the timer would
   still be armed up to 100 ms after a minimise and the item demands zero timers; the bindings are measured to
   fire on iconify (above).

RISK / BLAST RADIUS
 Every read of `orb_colour`/`orb_core` (window.py:435-437, 2304-2309; tests above) moves to the mark; the
 header row height must stay 42 px and the About card's column layout unchanged. Must NOT change: state colour
 MEANINGS (listening ok / paused / error red #ef5d5d as a V), the tooltip, meter polling, theme switching
 (247→134 ms path), the no-flash show(), and every v3-0x behaviour. The 42 px cell is the one real design
 squeeze: the halo at 1.25x cannot fit the cell.

QUESTION FOR ARCHITECT
 The halo (1.25x of the mark) does not fit the 42 px header cell: OK to draw the mark at ~34 px inside the same
 42 px cell (header height unchanged, halo fades out at the cell edge), or should the header grow ~5 px?

## LESSONS PROPOSED
- Pillow's `ImageDraw.line` has no cap style and a zero-length line paints ONE pixel (measured bbox (32,32,33,33)): round caps and the mark-E dot need an `ellipse` per endpoint. A 4x L-mode mask + `putalpha` gives exact cut-outs (alpha 0 on stroke centres at 24/64/256 px).
- A withdrawn Tk root ignores `geometry()` (reports 200x200) yet lays out children exactly; `iconify()` on a never-mapped root reaches wm_state "iconic" and fires `<Unmap>` with ismapped 0 — deterministic minimise tests with no visible window.
- A CTk root at rest already has 2 `after` jobs; count the animation's own job id, and CTkImage caches one PhotoImage per (scaled size, mode) so a pre-rendered frame swap costs 0.24 ms.
```

## Item

ITEM: v3-05 New logo "E · Solid key" everywhere, the listening animation in the window header, no footer, and "Developed by" + the LRGEX logo in About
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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-05-new-logo/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
