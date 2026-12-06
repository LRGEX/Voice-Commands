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
