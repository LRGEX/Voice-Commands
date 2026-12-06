# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (25225f09cc8fae6cd93dade10470f499db64545d..e4548a54c3dd360f7aafd2520e5bcd9370def235)

```
diff --git a/BUILD.md b/BUILD.md
index 63d1524..aa436f7 100644
--- a/BUILD.md
+++ b/BUILD.md
@@ -32,15 +32,18 @@ files and the generated `.spec` go) and `--model` (another model folder).
 dist\VoiceCommands\VoiceCommands.exe          the app (no console window)
 dist\VoiceCommands\_internal\                 PyInstaller 6 puts the program's files here
 dist\VoiceCommands\vosk-model-small-en-us-0.15\   a COPY of the model
+dist\VoiceCommands\assets\                   a COPY of the two LRGEX logo PNGs
 build\                                        PyInstaller's working files
 ```
 
 The .exe's icon (also the window and tray logo) is drawn at build time by
-`icons.py` into the work folder and passed to PyInstaller with `--icon`; no image
-file is kept in the repo.
+`icons.py` into the work folder and passed to PyInstaller with `--icon`, so the
+app icons are code, not files. The only committed images are the two LRGEX logo
+PNGs in `assets/` (used by the About card); the build FAILS when either is
+missing and copies the folder beside the .exe.
 
 `build\` and `dist\` are gitignored. The build copies the source model folder and
-never changes it.
+the `assets\` folder and never changes them.
 
 **Measured on this PC** (Windows 11, Python 3.12.10, PyInstaller 6.22.3):
 **177 MB total**, **30 s** for the whole build (the cache is cleared first;
@@ -65,6 +68,7 @@ OK grammar -- 1 phrase(s) + [unk]
 OK devices -- 39 device(s)
 OK tk -- withdrawn root created and destroyed
 OK tray -- pystray 64x64 icon image
+OK assets -- 2 logo(s) in C:\Users\...\dist\VoiceCommands\assets
 OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: on
 RESULT: ok
 ```
diff --git a/build_exe.py b/build_exe.py
index 32c4afd..5c8def3 100644
--- a/build_exe.py
+++ b/build_exe.py
@@ -43,6 +43,13 @@ https://pyinstaller.org/en/stable/usage.html):
                  .spec go (#cmdoption-distpath, #cmdoption-workpath,
                  #cmdoption-specpath); the .spec is generated, so it stays under
                  the work folder and is gitignored with it
+The two LRGEX logo PNGs (`assets/`) are copied beside the .exe too (keep the
+folder; `listener.app_dir()` resolves them there). They are NOT added with
+--add-data for the same reason as the model: PyInstaller 6 puts --add-data in
+_internal/, not beside the .exe. The build FAILS when `assets/` or either PNG is
+missing (user: the logo must always ship), and the frozen `--self-test` reports
+`FAIL assets` when they are not beside the .exe.
+
 sounddevice, customtkinter and pystray need no extra flag: the installed
 pyinstaller-hooks-contrib ships hook-sounddevice.py (collects
 _sounddevice_data/portaudio-binaries), hook-customtkinter.py and hook-pystray.py.
@@ -64,6 +71,7 @@ from settings import MODEL_PATH as MODEL_DIR
 REPO = os.path.dirname(os.path.abspath(__file__))
 ENTRY = "app.py"
 NAME = "VoiceCommands"
+ASSET_NAMES = ("lrgex-logo-light-theme.png", "lrgex-logo-dark-theme.png")
 EXCLUDES = ("pandas", "numpy", "scipy", "matplotlib", "pytest", "_pytest",
             "fsspec", "pydantic", "pydantic_core", "jinja2", "pygments")
 
@@ -74,6 +82,24 @@ def folder_size(path):
                for root, _, names in os.walk(path) for name in names)
 
 
+def copy_assets(dist_dir, assets=None):
+    """Copy `assets/` (both LRGEX PNGs) beside the exe; missing files FAIL.
+
+    The installer copies `{SourceDir}/*` recursively, so the folder reaches the
+    user's install automatically (installer/VoiceCommands.iss:126).
+    """
+    assets = os.path.join(REPO, "assets") if assets is None else assets
+    for name in ASSET_NAMES:
+        if not os.path.isfile(os.path.join(assets, name)):
+            raise SystemExit(f"the logo asset is missing: "
+                             f"{os.path.join(assets, name)}")
+    target = os.path.join(dist_dir, "assets")
+    if os.path.isdir(target):
+        shutil.rmtree(target)
+    shutil.copytree(assets, target)
+    return target
+
+
 def build(dist=None, work=None, spec=None, model=None, entry=None):
     """Run PyInstaller, then copy the model beside the .exe; returns the exe path."""
     dist = os.path.join(REPO, "dist") if dist is None else os.path.abspath(dist)
@@ -102,6 +128,7 @@ def build(dist=None, work=None, spec=None, model=None, entry=None):
     if not os.path.isfile(exe):
         raise SystemExit(f"PyInstaller did not produce {exe}")
     shutil.copytree(model, os.path.join(dist, NAME, MODEL_DIR))   # copy, never move
+    copy_assets(os.path.join(dist, NAME))
     return exe
 
 
diff --git a/icons.py b/icons.py
index ab723ca..dfb5edb 100644
--- a/icons.py
+++ b/icons.py
@@ -1,23 +1,39 @@
 """
-The v2 logo, drawn with Pillow -- the window icon, the tray icon and the .exe icon.
-
-The design (design/ui-v2.html, `.titlebar .logo`): a rounded square in the status
-colour with a dark vertical pill in the centre -- 14x14 px, radius 4, pill 4x7.
-Scaled: radius = size*4/14, pill = size*4/14 wide and size*7/14 high, pill radius
-size*2/14. No image file is committed: every icon is drawn here, and the one file
-that must exist on disk (the .ico for the window and the frozen .exe) is written
-into the OS temp dir at runtime (Gate 1 note 4: once per process, never beside the
-.exe nor in the repo).
-
-Pillow API used (installed pillow 12.3.0):
+The "E . Solid key" mark, drawn with Pillow -- the window icon, the tray icon,
+the .exe icon and the window header (design/Listening mode animation-html.zip,
+`Listening.dc.html`, mark E, approved by the user I35).
+
+The design (viewBox 0 0 120 120): a rounded square `rect x=6 y=6 w=108 h=108
+rx=28` filled with the mark colour, and three strokes CUT OUT of it (mask):
+stroke width 14, round caps. OFF is a "V" (two arms plus a dot), ON is three
+vertical bars. No image file is committed: every icon is drawn here, and the one
+file that must exist on disk (the .ico for the window and the frozen .exe) is
+written into the OS temp dir at runtime (Gate 1 note 4: once per process, never
+beside the .exe nor in the repo).
+
+MEASURED facts this file relies on (installed pillow 12.3.0):
+  * `ImageDraw.line` has no cap style and a zero-length line paints ONE pixel
+    (bbox (32,32,33,33)), so each endpoint -- and the OFF dot -- is an
+    `ellipse` of radius width/2.
+  * A 4x supersampled "L" mask (white body, the strokes painted black) fed to
+    `putalpha()` gives exact cut-outs: at 24/64/256 px the stroke centre-lines
+    read alpha 0 and the body reads exactly the state colour after a LANCZOS
+    downscale.
+
+Pillow API used:
   Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
+  Image.putalpha -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.putalpha
+  Image.alpha_composite -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.alpha_composite
+  Image.resize -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.resize
   ImageDraw.rounded_rectangle
       -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
+  ImageDraw.line -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.line
+  ImageDraw.ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.ellipse
   Image.save(..., format="ICO", sizes=[...])
       -- https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#ico
-      MEASURED (pillow 12.3.0): the writer drops any `sizes` entry LARGER than
-      the source image, so the .ico is always drawn at 256 px -- a 64 px source
-      saved with all six sizes reads back five.
+      MEASURED: the writer drops any `sizes` entry LARGER than the source image,
+      so the .ico is always drawn at 256 px -- a 64 px source saved with all six
+      sizes reads back five.
 """
 
 import os
@@ -26,10 +42,25 @@ import tempfile
 
 from PIL import Image, ImageColor, ImageDraw
 
-PILL = "#15171c"                  # the design's dark window colour, as drawn
-OK = "#35c97a"                    # the .exe / window icon uses the ok token
+UNITS = 120                       # the design's viewBox
+BODY_BOX = (6, 6, 114, 114)       # rect x=6 y=6 w=108 h=108
+BODY_RADIUS = 28                  # rx=28
+STROKE_WIDTH = 14
+SUPERSAMPLE = 4                   # 4x mask, LANCZOS downscale: clean round caps
+
+OFF_COLOUR = "#8a9099"            # a mic off / paused: grey
+ON_COLOUR = "#3ddc84"             # listening: green
+OK = ON_COLOUR                    # the .exe / window icon uses the ON (ok) mark
 ICO_SIZES = (16, 24, 32, 48, 64, 256)
 
+# ((x1, y1), (x2, y2)) per stroke, in viewBox units.
+OFF_STROKES = (((32, 30), (60, 88)),          # m1: left arm
+               ((60, 88), (60, 88)),          # m2: the dot
+               ((88, 30), (60, 88)))          # m3: right arm
+ON_STROKES = (((36, 44), (36, 76)),           # m1: left bar
+              ((60, 30), (60, 90)),           # m2: middle bar
+              ((84, 44), (84, 76)))           # m3: right bar
+
 _icon_path = None
 
 
@@ -43,25 +74,80 @@ def _rgba(colour):
     return tuple(colour)
 
 
-def logo(size, colour):
-    """The logo at `size` px in `colour`: RGBA, rounded square + dark pill."""
-    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
-    draw = ImageDraw.Draw(image)
-    badge = _rgba(colour)
-    radius = size * 4 / 14
-    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=badge)
-    width = size * 4 / 14
-    height = size * 7 / 14
-    left = (size - width) / 2
-    top = (size - height) / 2
-    draw.rounded_rectangle((left, top, left + width - 1, top + height - 1),
-                           radius=size * 2 / 14, fill=_rgba(PILL))
-    return image
+def blend(colour_a, colour_b, amount):
+    """`amount` (0..1) of the way from `colour_a` to `colour_b`, RGB kept opaque."""
+    first = _rgba(colour_a)
+    second = _rgba(colour_b)
+    return tuple(round(first[index] + (second[index] - first[index]) * amount)
+                 for index in range(3)) + (255,)
+
+
+def scaled_strokes(strokes, scale):
+    """Each stroke's y endpoints moved by `scale` about the stroke's midpoint."""
+    if scale == 1:
+        return strokes
+    scaled = []
+    for (x1, y1), (x2, y2) in strokes:
+        middle = (y1 + y2) / 2
+        scaled.append(((x1, middle + (y1 - middle) * scale),
+                       (x2, middle + (y2 - middle) * scale)))
+    return tuple(scaled)
+
+
+def draw_mark(canvas, mark_size, colour, strokes, halo=None,
+              supersample=SUPERSAMPLE):
+    """The mark, `mark_size` px of viewBox on a `canvas` px square, RGBA.
+
+    `strokes` is a sequence of ((x1, y1), (x2, y2)) in viewBox units. `halo`
+    is `(side, radius, width, alpha)` in CANVAS px, drawn as a mark-coloured
+    rounded-square outline around the body, or None.
+    """
+    canvas = max(1, int(canvas))
+    work = canvas * supersample
+    unit = (mark_size / UNITS) * supersample       # one viewBox unit in work px
+    offset = (work - UNITS * unit) / 2
+    mask = Image.new("L", (work, work), 0)
+    draw = ImageDraw.Draw(mask)
+    left, top, right, bottom = BODY_BOX
+    draw.rounded_rectangle(
+        (offset + left * unit, offset + top * unit,
+         offset + right * unit, offset + bottom * unit),
+        radius=BODY_RADIUS * unit, fill=255)
+    width = max(1, round(STROKE_WIDTH * unit))
+    radius = width / 2
+    for (x1, y1), (x2, y2) in strokes:
+        start = (offset + x1 * unit, offset + y1 * unit)
+        end = (offset + x2 * unit, offset + y2 * unit)
+        draw.line([start, end], fill=0, width=width)
+        for x, y in (start, end):
+            draw.ellipse((x - radius, y - radius, x + radius, y + radius),
+                         fill=0)
+    image = Image.new("RGBA", (work, work), _rgba(colour))
+    image.putalpha(mask)
+    if halo is not None:
+        side, halo_radius, halo_width, alpha = halo
+        overlay = Image.new("RGBA", (work, work), (0, 0, 0, 0))
+        centre = work / 2
+        half = side * supersample / 2
+        outline = _rgba(colour)[:3] + (round(alpha * 255),)
+        ImageDraw.Draw(overlay).rounded_rectangle(
+            (centre - half, centre - half, centre + half, centre + half),
+            radius=halo_radius * supersample,
+            outline=outline,
+            width=max(1, round(halo_width * supersample)))
+        image = Image.alpha_composite(image, overlay)
+    return image.resize((canvas, canvas), Image.LANCZOS)
+
+
+def mark(size, colour, on=False):
+    """The mark at `size` px in `colour`: ON bars or the OFF "V", RGBA."""
+    strokes = ON_STROKES if on else OFF_STROKES
+    return draw_mark(size, size, colour, strokes)
 
 
 def write_ico(path, colour=OK, sizes=ICO_SIZES):
     """Write the multi-size .ico (drawn at 256 px so every size is kept)."""
-    image = logo(max(sizes), colour)
+    image = mark(max(sizes), colour, on=True)
     image.save(os.fspath(path), format="ICO", sizes=[(size, size) for size in sizes])
     return os.fspath(path)
 
diff --git a/self_test.py b/self_test.py
index b015c85..5f4d72f 100644
--- a/self_test.py
+++ b/self_test.py
@@ -19,6 +19,8 @@ What it proves, one line each:
   devices   sounddevice.query_devices(): the device list only, NO stream opened
   tk        a WITHDRAWN CustomTkinter root, created, checked, destroyed
   tray      pystray + the tray icon image (never icon.run())
+  assets    both LRGEX PNGs beside the app (assets/, never the cwd): a frozen
+            build without them FAILS here, so a missing logo cannot ship
   autostart the HKCU Run value, READ only: this check never writes it
 
 `app.main` calls this BEFORE the single-instance lock, so it works while the
@@ -115,12 +117,36 @@ def _check_tray():
     from controller import STATE_LISTENING
     from tray import COLOURS, ICON_SIZE, icon_image
 
-    image = icon_image(COLOURS[STATE_LISTENING])
+    image = icon_image(COLOURS[STATE_LISTENING], on=True)
     if image.size != (ICON_SIZE, ICON_SIZE):
         raise RuntimeError(f"icon image is {image.size}, expected {ICON_SIZE}x{ICON_SIZE}")
     return f"pystray {ICON_SIZE}x{ICON_SIZE} icon image"
 
 
+ASSET_NAMES = ("lrgex-logo-light-theme.png", "lrgex-logo-dark-theme.png")
+ASSET_SIZE = (1039, 215)          # the two committed source PNGs, exact
+
+
+def _check_assets():
+    """Both LRGEX theme PNGs load from <app folder>/assets (never the cwd)."""
+    from PIL import Image
+
+    import listener
+
+    folder = os.path.join(listener.app_dir(), "assets")
+    for name in ASSET_NAMES:
+        path = os.path.join(folder, name)
+        if not os.path.isfile(path):
+            raise RuntimeError(f"missing: {path}")
+        with Image.open(path) as handle:
+            handle.load()
+            if handle.size != ASSET_SIZE:
+                raise RuntimeError(
+                    f"{name} is {handle.size[0]}x{handle.size[1]}, "
+                    f"expected {ASSET_SIZE[0]}x{ASSET_SIZE[1]}")
+    return f"{len(ASSET_NAMES)} logo(s) in {folder}"
+
+
 def _check_autostart():
     """winreg + autostart import and the Run value READS; nothing is written."""
     import autostart
@@ -176,6 +202,7 @@ def run_self_test(settings_path=None, report_path=None):
     check("devices", _check_devices)
     check("tk", _check_tk)
     check("tray", _check_tray)
+    check("assets", _check_assets)
     check("autostart", _check_autostart)
 
     lines.append(f"RESULT: {'failed' if failed else 'ok'}")
diff --git a/tests/test_logo_mark.py b/tests/test_logo_mark.py
new file mode 100644
index 0000000..be248b2
--- /dev/null
+++ b/tests/test_logo_mark.py
@@ -0,0 +1,705 @@
+"""The v3-05 "E . Solid key" mark, its header animation, the footer removal and
+the About logo.
+
+Real Pillow and real CustomTkinter on the pytest main thread. A window is only
+ever mapped TRANSPARENT and off every monitor (the same `map_hidden` prelude as
+test_window_responsiveness.py), so nothing reaches the user's screen (L27).
+Reduced motion is INJECTED: the real SPI value is never asserted.
+"""
+
+import time
+import tkinter
+from pathlib import Path
+
+import pytest
+from PIL import Image
+
+import app_helpers
+
+REPO = Path(__file__).resolve().parent.parent
+MARK_ON = (61, 220, 132, 255)
+MARK_OFF = (138, 144, 153, 255)
+MARK_ERROR = (239, 93, 93, 255)
+FOOTER_TEXTS = ("Offline \u00b7 nothing leaves this PC", "Close hides to tray")
+
+
+def unit_point(size, x, y):
+    """A viewBox (120 units) point as a pixel in a `size` px mark."""
+    return round(x * size / 120), round(y * size / 120)
+
+
+def assert_body(pixel, colour, tolerance=3):
+    """LANCZOS may shift a body pixel by 1-2 per channel; alpha stays opaque."""
+    assert pixel[3] >= 245, pixel
+    for index in range(3):
+        assert abs(pixel[index] - colour[index]) <= tolerance, (pixel, colour)
+
+
+@pytest.fixture(scope="session")
+def shared_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+@pytest.fixture
+def animating(monkeypatch, tmp_path, model, windows):
+    """A real window with reduced motion OFF; returns (window, controller, module)."""
+    window_module = app_helpers.tray_module("window")
+    monkeypatch.setattr(window_module, "reduced_motion", lambda: False,
+                        raising=False)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    window.drain()
+    try:
+        yield window, controller, window_module
+    finally:
+        controller.exit()
+
+
+def widget_texts(widget):
+    """Every `text` option in the tree, so a removed label cannot hide."""
+    texts = []
+    stack = [widget]
+    while stack:
+        current = stack.pop()
+        try:
+            text = current.cget("text")
+        except Exception:                  # noqa: BLE001 - not every widget has one
+            text = ""
+        if text:
+            texts.append(str(text))
+        stack.extend(current.winfo_children())
+    return texts
+
+
+def start_animation(window, window_module):
+    """Put the window in the 'visible + listening' state the animation needs."""
+    window._visible = True
+    window._listening = True
+    window._state = "listening"
+    sync = getattr(window, "_sync_animation", None)
+    if sync is not None:
+        sync()
+    return getattr(window, "_anim_job", None)
+
+
+def animation_job_ids(window):
+    """The IDs of the LIVE jobs whose script is the mark's anim_tick."""
+    root = window.root
+    ids = []
+    for job in root.tk.splitlist(root.tk.call("after", "info")):
+        info = root.tk.call("after", "info", job)
+        script = info[0] if isinstance(info, (tuple, list)) else info
+        if "anim_tick" in str(script):
+            ids.append(job)
+    return ids
+
+
+def drain_animation(window, limit=40):
+    """Tick until the job chain stops, returning the tick count (never hangs)."""
+    steps = 0
+    while window._anim_job is not None and steps < limit:
+        window.anim_tick()
+        steps += 1
+    return steps
+
+
+def bar_cut_height(frame, x_units, window_module):
+    """The transparent cut-out height, in px, at one bar's viewBox column.
+
+    The body is opaque, the cut-out stroke is alpha 0; the canvas margin and
+    the rounded body corners are excluded by scanning only the body's vertical
+    span. `frame` is a `_WindowImage` (its `_light_image` is the PIL frame).
+    """
+    image = frame._light_image
+    pixel = image.width
+    mark_px = window_module.MARK_SIZE * pixel / window_module.ORB_SIZE
+    x = round(pixel / 2 + (x_units - 60) * mark_px / 120)
+    top = round(pixel / 2 + (6 - 60) * mark_px / 120) + 1
+    bottom = round(pixel / 2 + (114 - 60) * mark_px / 120) - 1
+    rows = [y for y in range(top, bottom + 1)
+            if image.getpixel((x, y))[3] < 8]
+    return max(rows) - min(rows) + 1 if rows else 0
+
+
+# ---- the mark itself ------------------------------------------------------
+
+def test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark(tmp_path):
+    """REGRESSION: V3_05_TRAY_REG -- the tray ON image is the cut-out bars mark.
+
+    Pre-fix the tray image is the old badge with an opaque dark pill in the
+    centre, so the cut-out assertion fails (alpha 255, not 0) on the PRE-EXISTING
+    `tray.IMAGES` / `icons.mark` code path.
+    """
+    icons = app_helpers.tray_module("icons")
+    tray = app_helpers.tray_module("tray")
+
+    listening = tray.IMAGES["listening"]
+    paused = tray.IMAGES["paused"]
+    error = tray.IMAGES["error"]
+    assert listening.size == paused.size == error.size == (64, 64)
+    assert listening.mode == "RGBA"
+
+    # ON: the middle bar is CUT OUT of the square, the body is the state colour.
+    assert listening.getpixel(unit_point(64, 60, 60))[3] == 0
+    assert_body(listening.getpixel(unit_point(64, 16, 60)), MARK_ON)
+    # paused: the V leaves the centre solid; the dot (60, 88) is cut out and
+    # BOTH arms (46, 59) / (74, 59) are transparent cut-outs too.
+    assert_body(paused.getpixel(unit_point(64, 60, 60)), MARK_OFF)
+    for x in (46, 74):
+        assert paused.getpixel(unit_point(64, x, 59))[3] < 8, x
+    assert paused.getpixel(unit_point(64, 60, 88))[3] == 0
+    # error keeps the app's red meaning, as a V
+    assert_body(error.getpixel(unit_point(64, 60, 60)), MARK_ERROR)
+    for x in (46, 74):
+        assert error.getpixel(unit_point(64, x, 59))[3] < 8, x
+    assert error.getpixel(unit_point(64, 60, 88))[3] == 0
+
+    # The .ico is the ON mark at every ICO_SIZES size.
+    path = icons.write_ico(tmp_path / "voice-commands.ico")
+    with Image.open(path) as handle:
+        assert handle.ico.sizes() == {(size, size) for size in icons.ICO_SIZES}
+
+
+def test_the_mark_reads_the_same_at_24_and_256_px():
+    """The cut-outs survive LANCZOS: probe stroke centres and modal body pixels."""
+    icons = app_helpers.tray_module("icons")
+    for size in (24, 256):
+        on = icons.mark(size, icons.ON_COLOUR, on=True)
+        off = icons.mark(size, icons.OFF_COLOUR, on=False)
+        assert on.getpixel((0, 0))[3] == 0                 # transparent corner
+        assert on.getpixel(unit_point(size, 60, 60))[3] == 0   # middle bar cut
+        assert_body(on.getpixel(unit_point(size, 16, 60)), MARK_ON)
+        assert off.getpixel((0, 0))[3] == 0
+        assert_body(off.getpixel(unit_point(size, 16, 60)), MARK_OFF)
+        # both V arms are cut out, not only the dot: a dot-only OFF mark fails.
+        for x in (46, 74):
+            assert off.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
+        if size == 256:
+            # 24 px is narrower than the dot; 256 keeps the exact cut-out.
+            assert off.getpixel(unit_point(size, 60, 88))[3] == 0
+
+
+# ---- the header animation -------------------------------------------------
+
+def test_frames_are_scheduled_only_while_visible_and_listening(animating):
+    window, _controller, window_module = animating
+    assert window._anim_job is None                 # hidden and paused
+    assert window.mark_state == "off"
+
+    job = start_animation(window, window_module)
+    assert job is not None
+    assert window.mark_state == "on"
+
+    # Each tick replaces its job: never two chains (L59).
+    previous = window._anim_job
+    window.anim_tick()
+    assert window._anim_job is not None and window._anim_job != previous
+    with pytest.raises(tkinter.TclError):
+        window.root.tk.call("after", "info", previous)
+
+    # A tab switch (child <Map>/<Unmap> events) must not add a second job.
+    job = window._anim_job
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    window.root.update_idletasks()
+    window._sync_animation()
+    assert window._anim_job == job
+
+    # Hidden: no timer at all.
+    armed = window._anim_job
+    window._visible = False
+    window._sync_animation()
+    assert window._anim_job is None
+    jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
+    assert armed not in jobs
+
+    # A pause PLAYS the bars -> V morph (cubic-bezier), then the still V.
+    start_animation(window, window_module)
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+    assert window._anim_job is not None
+    assert window._anim_mode == "reverse"
+    steps = drain_animation(window)
+    assert steps <= window_module.ANIM_MORPH_FRAMES
+    assert window._anim_job is None
+    assert window.mark_state == "off"
+    assert window._mark_image is window._still_image("off")
+
+    # An error is a still red V, also without a timer.
+    window._listening = False
+    window._state = "error"
+    window._sync_animation()
+    assert window._anim_job is None
+    assert window.mark_state == "error"
+    assert window._mark_image is window._still_image("error")
+
+
+def test_a_pause_during_the_morph_reverses_to_the_still_v(animating):
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    assert window._anim_frames is window._morph_images()   # morph in progress
+    window.anim_tick()
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+    assert window._anim_job is not None
+    assert window._anim_mode == "reverse"
+    assert drain_animation(window) <= window_module.ANIM_MORPH_FRAMES
+    assert window._anim_job is None
+    assert window._mark_image is window._still_image("off")
+
+
+def test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer(
+        animating):
+    """REGRESSION: V3_05_ONE_JOB_REG -- at most one animation `after` job.
+
+    A pause starts the bars -> V morph while the forward chain is still
+    pending. Pre-fix `_start_reverse_morph` overwrote `_anim_job` without
+    cancelling it, so TWO anim_tick jobs were live and a later hide() left the
+    forward one armed. The job IDs are counted in Tk itself (a pre-existing
+    observable), not only via `_anim_job` (L59).
+    """
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    tick = getattr(window, "anim_tick", None)
+    if tick is not None:
+        tick()                                # a forward job is now pending
+    assert len(animation_job_ids(window)) == 1
+
+    # A DIRECT second arm must cancel the first (before this fix it left 2).
+    window._start_animation()
+    assert len(animation_job_ids(window)) == 1
+    assert window._anim_job is not None
+
+    tick = getattr(window, "anim_tick", None)
+    if tick is not None:
+        tick()                                # settle into the bounce loop
+    assert getattr(window, "_anim_job", None) is not None
+
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+
+    assert getattr(window, "_anim_job", None) is not None
+    assert len(animation_job_ids(window)) == 1      # PRE-FIX: 2
+
+    # Hide: every animation timer must be gone, not only the reversed id.
+    window._visible = False
+    window._sync_animation()
+    assert getattr(window, "_anim_job", None) is None
+    assert animation_job_ids(window) == []
+
+
+def test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v(animating):
+    """Pause must morph the bars back to the V, never snap.
+
+    The first assertions use only the PRE-EXISTING animation API (`_anim_job`,
+    `mark_state`), so a fail-before run reaches the pause assertion instead of
+    dying on the new `_anim_mode` attribute.
+    """
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    for _ in range(12):                       # settle into the bounce loop
+        tick = getattr(window, "anim_tick", None)
+        if tick is None:
+            break
+        tick()
+    assert getattr(window, "_anim_job", None) is not None
+    assert window.mark_state == "on"
+    assert window._anim_mode == "loop"
+    assert window._anim_frames is window._loop_images()
+
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+
+    assert getattr(window, "_anim_job", None) is not None
+    assert window._anim_mode == "reverse"
+    assert window._anim_frames is window._unmorph_images()
+    steps = drain_animation(window)
+    assert 0 < steps <= window_module.ANIM_MORPH_FRAMES
+    assert window._anim_job is None
+    assert window.mark_state == "off"
+    assert window._mark_image is window._still_image("off")
+
+
+def test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars(animating):
+    """Pin the bounce LOOP: every frame of one 36-frame cycle changes the bars.
+
+    The old pin (`_anim_mode == "loop"`) was deleted; without this test a
+    mutation that drops the loop transition passes the whole suite. The tick
+    must show every frame of the cached cycle, and each bar's cut-out must
+    reach below 0.75 of its full height and vary by at least 1.7x
+    (design scaleY .35 <-> 1, phases 9/3/-3 frames).
+    """
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    for _ in range(window_module.ANIM_MORPH_FRAMES):
+        window.anim_tick()
+
+    assert window._anim_mode == "loop"
+    loop = window._loop_images()
+    assert window._anim_frames is loop
+    assert len(loop) == window_module.ANIM_LOOP_FRAMES
+    # The design's phases (m1 +0.45 s, m2 +0.15 s, m3 -0.15 s) at 20 fps.
+    assert window_module.BAR_OFFSETS == (9, 3, -3)
+    # The halo is drawn: in the first quarter it paints OUTSIDE the body (the
+    # same frame without a halo has no pixel there). Scan the margin above it.
+    halo_frame = loop[window_module.ANIM_LOOP_FRAMES // 4]._light_image
+    side_px = halo_frame.width
+    mark_px = window_module.MARK_SIZE * side_px / window_module.ORB_SIZE
+    body_top = side_px / 2 - 0.45 * mark_px
+    ring = [halo_frame.getpixel((x, y))[3]
+            for y in range(max(0, int(body_top) - 6), max(1, int(body_top)))
+            for x in range(side_px)]
+    assert max(ring) > 20, (side_px, body_top, max(ring))
+
+    # Read every frame of ONE full cycle as the tick actually shows it.
+    shown = []
+    for _ in range(window_module.ANIM_LOOP_FRAMES):
+        window.anim_tick()
+        shown.append(window._mark_image)
+    assert {id(frame) for frame in shown} == {id(frame) for frame in loop}
+
+    icons = window_module.icons
+    pixel = loop[0]._light_image.width
+    mark_px = window_module.MARK_SIZE * pixel / window_module.ORB_SIZE
+    for column, stroke in zip((36, 60, 84), icons.ON_STROKES):
+        (_, y1), (_, y2) = stroke
+        full = ((abs(y2 - y1) + icons.STROKE_WIDTH) * mark_px
+                / icons.UNITS)
+        heights = [bar_cut_height(frame, column, window_module)
+                   for frame in loop]
+        print(f"\nbar x={column}: min {min(heights):.0f} px, "
+              f"max {max(heights):.0f} px, full {full:.1f} px")
+        assert min(heights) <= 0.75 * full, (column, heights, full)
+        assert max(heights) / min(heights) >= 1.7, (column, heights)
+
+
+def test_at_most_one_job_across_pause_resume_hide_show_and_theme(animating):
+    """One animation job at any time; zero after hide, in every order."""
+    window, _controller, window_module = animating
+    saved_theme = window.current_theme
+
+    def at_most_one():
+        assert len(animation_job_ids(window)) <= 1
+
+    try:
+        start_animation(window, window_module)
+        at_most_one()
+
+        window._listening = False          # pause while a forward job is pending
+        window._state = "paused"
+        window._sync_animation()
+        at_most_one()
+        assert window._anim_mode == "reverse"
+
+        window._listening = True           # resume before the reverse finishes
+        window._state = "listening"
+        window._sync_animation()
+        at_most_one()
+        assert window._anim_mode in ("forward", "loop")
+
+        window.apply_theme("dark" if saved_theme != "dark" else "light")
+        window._sync_animation()           # a theme change in the middle
+        at_most_one()
+
+        window._visible = False            # hide: no timer at all
+        window._sync_animation()
+        assert window._anim_job is None
+        assert animation_job_ids(window) == []
+
+        window._visible = True             # show again
+        window._sync_animation()
+        at_most_one()
+
+        window._listening = False          # pause, then hide mid-reverse
+        window._state = "paused"
+        window._sync_animation()
+        at_most_one()
+        window._visible = False
+        window._sync_animation()
+        assert window._anim_job is None
+        assert animation_job_ids(window) == []
+    finally:
+        window.apply_theme(saved_theme)
+
+
+def test_the_morph_uses_the_design_cubic_bezier():
+    """cubic-bezier(.4,0,.2,1): endpoints exact, slow start, eased finish."""
+    window_module = app_helpers.tray_module("window")
+    assert window_module.MORPH_BEZIER == (0.4, 0.0, 0.2, 1.0)
+    ease = window_module.morph_ease
+    assert ease(0.0) == pytest.approx(0.0, abs=1e-6)
+    assert ease(1.0) == pytest.approx(1.0, abs=1e-6)
+    assert ease(0.25) < 0.25          # ease-in start
+    assert ease(0.5) > 0.5            # then ahead of linear
+    previous = 0.0
+    for step in range(1, 11):
+        value = ease(step / 10)
+        assert value >= previous
+        previous = value
+
+
+def test_reduced_motion_shows_the_end_shape_and_schedules_nothing(
+        animating, monkeypatch):
+    window, _controller, window_module = animating
+    monkeypatch.setattr(window_module, "reduced_motion", lambda: True)
+    window._visible = True
+    window._listening = True
+    window._state = "listening"
+    window._sync_animation()
+    assert window._anim_job is None
+    assert window.mark_state == "on"
+    assert window._mark_image is window._still_image("on")
+
+
+def test_a_minimised_window_has_no_timer(animating):
+    window, _controller, window_module = animating
+    root = window.root
+    start_animation(window, window_module)
+    assert window._anim_job is not None
+
+    saved_geometry = root.wm_geometry()
+    try:
+        root.geometry("480x660+32000+32000")
+        root.attributes("-alpha", 0.0)
+        assert root.wm_state() == "withdrawn"
+        root.deiconify()
+        root.update()
+        assert root.winfo_x() >= root.winfo_screenwidth()
+
+        root.iconify()
+        root.update()
+        assert root.wm_state() == "iconic"
+        assert window._minimised is True
+        assert window._anim_job is None
+
+        root.deiconify()
+        root.update()
+        assert root.wm_state() == "normal"
+        assert window._minimised is False
+        assert window._anim_job is not None
+    finally:
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+
+def test_the_header_mark_follows_the_three_states(animating):
+    window, _controller, window_module = animating
+    # paused
+    window._state = "paused"
+    window._listening = False
+    window._sync_animation()
+    assert window.mark_colour == MARK_OFF
+    # listening while hidden: the still ON bars
+    window._listening = True
+    window._state = "listening"
+    window._sync_animation()
+    assert window.mark_state == "on"
+    assert window.mark_colour == MARK_ON
+    # error
+    window._state = "error"
+    window._listening = False
+    window._sync_animation()
+    assert window.mark_colour == MARK_ERROR
+
+
+def test_animation_ticks_reuse_the_prerendered_frames(animating, monkeypatch):
+    """Deterministic: after warm-up a tick swaps a cached frame, never draws.
+
+    Gate 1 replaced the old absolute-ms bound (CLAUDE.md test hygiene) with a
+    count: every frame shown by the morph, the loop and the reverse morph is
+    one of the pre-rendered cache objects, and Pillow's `draw_mark` is never
+    called again. The measured cost is printed as evidence, not asserted.
+    """
+    window, _controller, window_module = animating
+    icons = window_module.icons
+    started = time.perf_counter()
+    morph = window._morph_images()
+    unmorph = window._unmorph_images()
+    loop = window._loop_images()
+    stills = {kind: window._still_image(kind) for kind in ("on", "off", "error")}
+    one_off = time.perf_counter() - started
+
+    calls = []
+    real_draw = icons.draw_mark
+
+    def counted(*args, **kwargs):
+        calls.append(1)
+        return real_draw(*args, **kwargs)
+
+    monkeypatch.setattr(icons, "draw_mark", counted)
+
+    def tick():
+        started = time.perf_counter()
+        window.anim_tick()
+        return time.perf_counter() - started
+
+    start_animation(window, window_module)
+    samples = []
+    shown = set()
+    for _ in range(window_module.ANIM_MORPH_FRAMES
+                   + window_module.ANIM_LOOP_FRAMES):
+        samples.append(tick())
+        shown.add(id(window._mark_image))
+    assert shown <= {id(frame) for frame in morph + loop}
+    assert window._anim_frames is loop
+
+    # Pause: the reverse morph ends on the cached still V (no new draw).
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+    assert window._anim_mode == "reverse"
+    reverse_shown = set()
+    for _ in range(window_module.ANIM_MORPH_FRAMES):
+        samples.append(tick())
+        reverse_shown.add(id(window._mark_image))
+    assert reverse_shown <= {id(frame) for frame in unmorph + [stills["off"]]}
+    assert window._mark_image is stills["off"]
+    assert calls == [], "an animation tick re-drew a mark frame"
+
+    average = sum(samples) / len(samples)
+    print(f"\nmark frames: {one_off * 1000:.1f} ms one-off for "
+          f"{len(morph) + len(unmorph) + len(loop)} pre-rendered PIL frames; "
+          f"cached swap {average * 1000:.3f} ms/frame "
+          f"(max {max(samples) * 1000:.3f} ms, {len(samples)} ticks)")
+    assert window_module.ANIM_MS >= 34, "no faster than 30 fps"
+
+
+def test_child_map_events_never_touch_the_animation(animating):
+    """A tab swap's child <Map>/<Unmap> must not re-arm or cancel the job."""
+    import types
+
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    job = window._anim_job
+    assert job is not None
+    child = window.root.winfo_children()[0]
+    window._on_root_unmap(types.SimpleNamespace(widget=child))
+    window._on_root_map(types.SimpleNamespace(widget=child))
+    assert window._anim_job == job
+    window.root.after_cancel(job)
+    window._anim_job = None
+
+
+# ---- the removed footer ---------------------------------------------------
+
+def test_no_footer_and_the_body_fills_the_height(animating):
+    window, _controller, window_module = animating
+    window.root.update_idletasks()
+    texts = widget_texts(window.root)
+    for footer in FOOTER_TEXTS:
+        assert footer not in texts
+    # rows: header, tabs, body -- the footer's two rows are gone.
+    assert window.root.grid_size() == (1, 3)
+    body_bottom = window.body.winfo_y() + window.body.winfo_height()
+    assert body_bottom == window.root.winfo_height()
+
+
+# ---- the About card's "Developed by" + LRGEX logo -------------------------
+
+def test_about_shows_developed_by_and_the_real_logo(animating):
+    window, _controller, window_module = animating
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    window.root.update_idletasks()
+
+    assert window.about_developer_label.cget("text") == "Developed by"
+    image = window.about_developer_image
+    assert image is not None
+    light = image.cget("light_image")
+    dark = image.cget("dark_image")
+    assert light.size == dark.size == (77, 16)
+    # Pixel probe of a letter: navy in the light theme, grey in the dark one.
+    navy = light.getpixel((18, 0))
+    grey = dark.getpixel((18, 0))
+    assert navy[3] == 255 and navy[0] < 40 and navy[2] < 70      # (4, 0, 31)
+    assert grey[3] == 255 and abs(grey[0] - grey[1]) < 4 and grey[0] > 150
+    texts = widget_texts(window.root)
+    assert not [text for text in texts if "LRGEX" in text.upper()]
+
+
+def test_a_vanished_logo_does_not_break_the_about_card(tmp_path, model,
+                                                       shared_root, monkeypatch):
+    window_module = app_helpers.tray_module("window")
+    monkeypatch.setattr(window_module, "app_dir", lambda: str(tmp_path))
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    try:
+        with app_helpers.windows_on(shared_root) as build:
+            window = build(controller)
+            assert window.about_developer_label is not None
+            assert window.about_logo_label is None
+            assert window.about_developer_image is None
+    finally:
+        controller.exit()
+
+
+# ---- shipping the two PNGs ------------------------------------------------
+
+def test_a_build_without_assets_fails(tmp_path):
+    build_exe = app_helpers.tray_module("build_exe")
+    empty = tmp_path / "assets"
+    empty.mkdir()
+    with pytest.raises(SystemExit):
+        build_exe.copy_assets(str(tmp_path / "dist"), assets=str(empty))
+
+
+def test_copy_assets_copies_the_folder_unchanged(tmp_path):
+    build_exe = app_helpers.tray_module("build_exe")
+    source = tmp_path / "assets"
+    source.mkdir()
+    for name in build_exe.ASSET_NAMES:
+        (source / name).write_bytes((REPO / "assets" / name).read_bytes())
+    target = build_exe.copy_assets(str(tmp_path / "dist"), assets=str(source))
+    assert Path(target) == tmp_path / "dist" / "assets"
+    for name in build_exe.ASSET_NAMES:
+        assert (Path(target) / name).read_bytes() == (source / name).read_bytes()
+
+
+def test_self_test_reports_assets_and_fails_without_them(tmp_path, monkeypatch):
+    self_test = app_helpers.tray_module("self_test")
+    import listener
+
+    detail = self_test._check_assets()          # the real repo assets
+    assert "2 logo(s)" in detail
+
+    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
+    with pytest.raises(RuntimeError):
+        self_test._check_assets()
+
+
+def _write_logo(folder, name, size):
+    folder.mkdir(parents=True, exist_ok=True)
+    Image.new("RGBA", size, (10, 20, 30, 255)).save(folder / name)
+
+
+def test_self_test_rejects_a_wrong_size_logo(tmp_path, monkeypatch):
+    """A loadable PNG of the wrong size is a FAIL, not just "it opened"."""
+    self_test = app_helpers.tray_module("self_test")
+    import listener
+
+    for name in self_test.ASSET_NAMES:
+        _write_logo(tmp_path / "assets", name, (10, 10))
+    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
+    with pytest.raises(RuntimeError, match="expected 1039x215"):
+        self_test._check_assets()
+
+
+def test_self_test_rejects_a_garbled_logo(tmp_path, monkeypatch):
+    """A damaged PNG raises, so the report's FAIL + exit 1 path runs."""
+    self_test = app_helpers.tray_module("self_test")
+    import listener
+
+    folder = tmp_path / "assets"
+    for name in self_test.ASSET_NAMES:
+        _write_logo(folder, name, self_test.ASSET_SIZE)
+    (folder / self_test.ASSET_NAMES[0]).write_bytes(b"not a png")
+    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
+    with pytest.raises(OSError):
+        self_test._check_assets()
diff --git a/tests/test_self_test.py b/tests/test_self_test.py
index 6c4f523..9163c1f 100644
--- a/tests/test_self_test.py
+++ b/tests/test_self_test.py
@@ -32,7 +32,7 @@ REPO = Path(__file__).resolve().parent.parent
 APP = REPO / "app.py"
 RUN_TIMEOUT = 600
 CHECK_NAMES = ("imports", "settings", "model", "grammar", "devices", "tk", "tray",
-               "autostart")
+               "assets", "autostart")
 BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"
 
 
@@ -43,7 +43,7 @@ def ok_checks(report_text):
 
 
 def assert_report_ok(report_text):
-    """Every check passed: no FAIL line, the RESULT line, all eight checks."""
+    """Every check passed: no FAIL line, the RESULT line, all nine checks."""
     assert [line for line in report_text.splitlines() if line.startswith("FAIL")] == []
     assert ok_checks(report_text) == list(CHECK_NAMES)
     assert "RESULT: ok" in report_text
diff --git a/tests/test_tray.py b/tests/test_tray.py
index 396defa..ffeabdc 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -30,11 +30,11 @@ def tray(controller):
 
 
 def test_images_are_64_square_and_differ_per_state():
-    """Green, amber and red on the logo's badge -- the icon says its state.
+    """Green, grey and red on the mark's body -- the STILL icon says its state.
 
-    The v2 logo (icons.py) keeps the centre for the dark pill in every state, so
-    the state colour is sampled at the badge point (size//2, size//8), inside the
-    rounded square and above the pill.
+    The v3-05 mark (icons.py) cuts the V/bars out of the body, so the state
+    colour is sampled at (size//2, size//8): inside the square and above every
+    stroke of both shapes.
     """
     colours = {}
     for state in ("listening", "paused", "error"):
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 3489808..ca371b0 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -1,4 +1,4 @@
-"""The v2 UI shell (v2-01): header, segmented tabs, theme, logo and breathe.
+"""The v2 UI shell (v2-01): header, segmented tabs, theme and logo.
 
 Real CustomTkinter on the pytest main thread, with the root WITHDRAWN before it
 is ever mapped: no test here calls `deiconify()` / `show()` (L27), so nothing
@@ -35,10 +35,10 @@ BAD_COMMAND = [{"phrase": "zorbnic clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
 ADDED_PHRASE = "the weather is nice today"
 # Everything a pre-fix window does not have: the v2 shell itself.
-SHELL_API = ("header_title", "header_subtitle", "status_orb", "orb_core",
-             "listening_switch", "tabs", "activity_tab", "commands_tab",
-             "settings_tab", "theme_selector", "current_theme", "breathe_tick",
-             "theme_notice_label", "_breathe_job")
+SHELL_API = ("header_title", "header_subtitle", "mark_label", "mark_state",
+             "mark_colour", "listening_switch", "tabs", "activity_tab",
+             "commands_tab", "settings_tab", "theme_selector", "current_theme",
+             "anim_tick", "theme_notice_label", "_anim_job")
 TOKEN_API = ("WIN", "SURFACE", "SURFACE_2", "SURFACE_3", "BORDER", "TEXT",
              "MUTED", "ACCENT", "ACCENT_2", "RADIUS", "RADIUS_S",
              "FONT_SUB")
@@ -58,9 +58,9 @@ def require_shell(window):
             pytest.fail("the v2 header is not built yet", pytrace=False)
     module = app_helpers.tray_module("window")
     for name in ("ACTIVITY_TAB", "COMMANDS_TAB", "SETTINGS_TAB",
-                 "HEADER_PAUSED_HINT", "CORE_SIZE", "BREATHE_MS",
-                 "BREATHE_FRAMES", "BREATHE_MIN", "THEME_NOT_SAVED",
-                 "THEME_BROKEN_SETTINGS"):
+                 "HEADER_PAUSED_HINT", "MARK_SIZE", "ANIM_MS",
+                 "ANIM_LOOP_FRAMES", "ANIM_MORPH_FRAMES", "BAR_MIN",
+                 "THEME_NOT_SAVED", "THEME_BROKEN_SETTINGS"):
         if not hasattr(module, name):
             pytest.fail("the v2 header is not built yet", pytrace=False)
     return window
@@ -115,9 +115,9 @@ def dark_by_default():
 
 def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
                                                               windows):
-    """REGRESSION: V2_01_UI_SHELL_REG -- the header orb/title/switch per state.
+    """REGRESSION: V2_01_UI_SHELL_REG -- the header mark/title/switch per state.
 
-    Pre-fix the window has no header at all (a CTkTabview, no orb, no title and
+    Pre-fix the window has no header at all (a CTkTabview, no mark, no title and
     no master switch there), so this fails as an assertion, never a load error.
     """
     window_module = app_helpers.tray_module("window")
@@ -128,23 +128,23 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
     try:
         require_shell(window)
         window.drain()
-        # paused: the design's title/subtitle, the warn orb, the switch OFF
+        # paused: the design's title/subtitle, the grey V, the switch OFF
         assert window.header_title.cget("text") == "Paused"
         assert window.header_subtitle.cget("text") == window_module.HEADER_PAUSED_HINT
-        assert window.orb_colour == ui_theme.ORB_WARN
-        assert window.orb_core.cget("fg_color") == ui_theme.WARN
+        assert window.mark_state == "off"
+        assert window.mark_colour == (138, 144, 153, 255)
         assert window.listening_switch.get() == 0
         assert window.listening_switch.cget("state") == "normal"
         assert window.status_text == controller.status_text
 
-        # listening: "n commands · <mic>", the ok orb, the switch ON
+        # listening: "n commands · <mic>", the green mark, the switch ON
         assert controller.start_listener() is True
         assert app_helpers.wait_until(lambda: controller.listening)
         assert drained(window, lambda: window.header_title.cget("text")
                        == "Listening")
         assert window.header_subtitle.cget("text") == "1 command · Windows default"
-        assert window.orb_colour == ui_theme.ORB_OK
-        assert window.orb_core.cget("fg_color") == ui_theme.OK
+        assert window.mark_state == "on"
+        assert window.mark_colour == (61, 220, 132, 255)
         assert window.listening_switch.get() == 1
         assert window.status_text == controller.status_text
 
@@ -164,7 +164,7 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
     finally:
         controller.exit()
 
-    # an error state: the bad title/subtitle, the bad orb, the switch DISABLED
+    # an error state: the bad title/subtitle, the red V, the switch DISABLED
     bad_path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
     error_controller = app_helpers.make_controller(bad_path, model)
     error_window = windows(error_controller)
@@ -176,8 +176,8 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
         assert drained(error_window, lambda: error_window.header_title.cget("text")
                        == "Microphone problem")
         assert error_window.header_subtitle.cget("text")
-        assert error_window.orb_colour == ui_theme.ORB_BAD
-        assert error_window.orb_core.cget("fg_color") == ui_theme.BAD
+        assert error_window.mark_state == "error"
+        assert error_window.mark_colour == (239, 93, 93, 255)
         assert error_window.listening_switch.cget("state") == "disabled"
         assert error_window.status_text == error_controller.status_text
 
@@ -205,7 +205,7 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
                            == "Listening")
             assert error_window.listening_switch.cget("state") == "normal"
             assert error_window.listening_switch.get() == 1
-            assert error_window.orb_colour == ui_theme.ORB_OK
+            assert error_window.mark_state == "on"
             assert error_window.status_text == error_controller.status_text
         finally:
             tray.stop()
@@ -299,8 +299,7 @@ def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
     A green `ui_theme` module can coexist with a shell painted entirely by CTk's
     defaults, so every token group the shell uses is read back from the real
     widget: the root (--win), the tab rail/selected segment (.tabs + --radius),
-    the header title/.sub (--text/--muted + 12 px) and the footer rule
-    (--border).
+    and the header title/.sub (--text/--muted + 12 px).
     """
     tokens = require_tokens()
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
@@ -328,10 +327,6 @@ def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
         assert window.theme_selector.cget("selected_color") == tokens.SURFACE_3
         assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
         assert window.add_button.cget("hover_color") == tokens.ACCENT_2
-        # the one-pixel footer rule carries --border
-        rules = [child for child in window.root.winfo_children()
-                 if child.cget("height") == 1]
-        assert [rule.cget("fg_color") for rule in rules] == [tokens.BORDER]
     finally:
         controller.exit()
 
@@ -451,23 +446,26 @@ def test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported(tmp_path, mo
 
 # ---- the logo -------------------------------------------------------------
 
-def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes(
-        tmp_path):
-    """icons.logo: RGBA, a transparent corner, the dark pill and the badge."""
+def test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes(tmp_path):
+    """icons.mark: RGBA, transparent corners, the V/bars cut-outs, six .ico sizes."""
     icons = app_helpers.tray_module("icons")
     tray = app_helpers.tray_module("tray")
 
-    image = icons.logo(64, "#35c97a")
-    assert image.mode == "RGBA"
-    assert image.size == (64, 64)
-    assert image.getpixel((0, 0))[3] == 0                     # corner: transparent
-    assert image.getpixel((32, 32)) == (21, 23, 28, 255)      # centre: the pill
-    assert image.getpixel((32, 8)) == (53, 201, 122, 255)     # badge: the colour
+    off = icons.mark(64, "#8a9099")
+    assert off.mode == "RGBA"
+    assert off.size == (64, 64)
+    assert off.getpixel((0, 0))[3] == 0                       # corner: transparent
+    body = off.getpixel((32, 32))                             # the V: body
+    assert body[:3] == (138, 144, 153) and body[3] >= 245
+    assert off.getpixel((32, 47))[3] == 0                     # the dot: cut out
+    for x in (25, 39):                                        # BOTH V arms
+        assert off.getpixel((x, 31))[3] < 8, x
 
     # A tuple colour works too (the tray passes RGBA tuples).
-    big = icons.logo(256, (53, 201, 122, 255))
-    assert big.size == (256, 256)
-    assert big.getpixel((128, 128)) == (21, 23, 28, 255)
+    on = icons.mark(256, (61, 220, 132, 255), on=True)
+    assert on.size == (256, 256)
+    assert on.getpixel((128, 128))[3] == 0                    # middle bar: cut out
+    assert on.getpixel((round(16 * 256 / 120), 128)) == (61, 220, 132, 255)
 
     # Pillow drops sizes larger than the source, so the .ico is drawn at 256.
     path = icons.write_ico(tmp_path / "voice-commands.ico")
@@ -475,7 +473,7 @@ def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes
         assert handle.ico.sizes() == {(16, 16), (24, 24), (32, 32), (48, 48),
                                       (64, 64), (256, 256)}
 
-    # The tray image per state is the logo in that state's colour.
+    # The tray image per state is the mark in that state's colour.
     for state in ("listening", "paused", "error"):
         drawn = tray.IMAGES[state]
         assert drawn.size == (tray.ICON_SIZE, tray.ICON_SIZE)
@@ -483,63 +481,6 @@ def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes
             == tray.COLOURS[state]
 
 
-# ---- the breathe ----------------------------------------------------------
-
-def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model,
-                                                                 windows):
-    """The orb breathes <= 10 frames/s while visible+listening, then stops.
-
-    The frame size is read from the WIDGET (`orb_core.cget("width")`), never from
-    the window's own counter: a no-op `_set_core_size` must fail here (audit m2).
-    """
-    window_module = app_helpers.tray_module("window")
-    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
-    controller = app_helpers.make_controller(path, model)
-    window = windows(controller)
-    try:
-        require_shell(window)
-        window.drain()
-        assert window._breathe_job is None               # paused and hidden
-        assert window_module.BREATHE_MS >= 100                  # <= 10 frames per second
-
-        assert controller.start_listener() is True
-        assert app_helpers.wait_until(lambda: controller.listening)
-        assert drained(window, lambda: window.header_title.cget("text")
-                       == "Listening")
-        assert window._breathe_job is None               # still hidden
-
-        # What show() sets. The test never deiconifies the real window (L27).
-        window._visible = True
-        window.request("refresh")
-        window.drain()
-        assert window._breathe_job is not None
-        assert window.orb_core.cget("width") == window_module.CORE_SIZE
-
-        sizes = []
-        for _ in range(window_module.BREATHE_FRAMES // 2):
-            previous = window._breathe_job
-            window.breathe_tick()                        # one plain frame
-            assert window._breathe_job is not None       # re-armed, not stacked
-            # The replaced job is gone: `after info <id>` raises TclError.
-            with pytest.raises(tkinter.TclError):
-                window.root.tk.call("after", "info", previous)
-            sizes.append(window.orb_core.cget("width"))
-        assert min(sizes) == round(window_module.CORE_SIZE * window_module.BREATHE_MIN)
-        assert max(sizes) == window_module.CORE_SIZE
-
-        armed = window._breathe_job
-        window.hide()                                    # close hides to tray
-        assert window._breathe_job is None
-        assert window.orb_core.cget("width") == window_module.CORE_SIZE
-        jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
-        assert armed not in jobs
-
-        window.breathe_tick()                            # a tick while hidden
-        assert window._breathe_job is None
-    finally:
-        controller.exit()
-
-
 # ---- the generated window icon (Gate 1 note 4) ----------------------------
 
 def test_the_window_icon_is_written_once_and_its_temp_folder_is_discarded():
diff --git a/tests/test_window.py b/tests/test_window.py
index 9514a85..c06321b 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -314,7 +314,7 @@ def test_status_agrees_after_a_listener_ends_on_its_own(tmp_path, model, windows
 
 
 def test_status_agrees_after_an_error(tmp_path, model, windows):
-    """A listener error: red dot, error line, same text everywhere (L19)."""
+    """A listener error: red V mark, error line, same text everywhere (L19)."""
     path = write_settings(tmp_path / "unknown.json", [
         {"phrase": "zorbnic clip that", "hotkey": "alt+c",
          "min_confidence": 0.9, "cooldown_sec": 3}])
@@ -330,8 +330,8 @@ def test_status_agrees_after_an_error(tmp_path, model, windows):
         assert window.status_text == controller.status_text
         assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
         assert window.status_text.startswith("error: ")
-        ui_theme = app_helpers.tray_module("ui_theme")
-        assert window.orb_colour == ui_theme.ORB_BAD
+        assert window.mark_state == "error"
+        assert window.mark_colour == (239, 93, 93, 255)
     finally:
         tray.stop()
         controller.exit()
diff --git a/tray.py b/tray.py
index cd48c50..907d1c8 100644
--- a/tray.py
+++ b/tray.py
@@ -38,11 +38,9 @@ v0-05 hands them window/controller REQUESTS that only put something into a queue
 (`window.request`): no Tk call, no join, nothing that can wait for the main
 thread is done from this thread.
 
-Pillow images (the v2 logo, icons.py: a rounded square in the state colour
-with a dark pill in the centre -- design/ui-v2.html `.titlebar .logo`):
-  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
-  ImageDraw.rounded_rectangle
-      -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
+Pillow images (the v3-05 "E . Solid key" mark, icons.py): the tray is always
+STILL -- green bars while listening, the grey V while paused, the red V on an
+error (user I35: the animation runs only in the window). No halo here.
 """
 
 import threading
@@ -55,20 +53,21 @@ from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 ICON_SIZE = 64
 TITLE_MAX = 120          # szTip is 128 wide; leave room, never raise in the setter
 READY_TIMEOUT = 2.0      # the stop budget when the loop has not come up yet
-# The design's state colours (ui_theme ok/warn/bad): listening, paused, error.
+# The mark's state colours (ui_theme MARK_*), theme-independent.
 COLOURS = {
-    STATE_LISTENING: (53, 201, 122, 255),    # ok: listening
-    STATE_PAUSED: (242, 177, 62, 255),       # warn: paused
-    STATE_ERROR: (239, 93, 93, 255),         # bad: error / no command left
+    STATE_LISTENING: (61, 220, 132, 255),    # MARK_ON: green bars
+    STATE_PAUSED: (138, 144, 153, 255),      # MARK_OFF: grey V
+    STATE_ERROR: (239, 93, 93, 255),         # MARK_ERROR: red V
 }
 
 
-def icon_image(colour):
-    """The v2 logo in `colour` on a transparent 64x64 canvas."""
-    return icons_module.logo(ICON_SIZE, colour)
+def icon_image(colour, on=False):
+    """The mark in `colour` on a transparent 64x64 canvas (ON bars / OFF V)."""
+    return icons_module.mark(ICON_SIZE, colour, on=on)
 
 
-IMAGES = {state: icon_image(colour) for state, colour in COLOURS.items()}
+IMAGES = {state: icon_image(colour, on=(state == STATE_LISTENING))
+          for state, colour in COLOURS.items()}
 
 
 class TrayIcon:
diff --git a/ui_theme.py b/ui_theme.py
index 48e2164..5735064 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -53,11 +53,14 @@ SWITCH_KNOB = ("#ffffff", "#ffffff")
 OK = ("#35c97a", "#35c97a")
 WARN = ("#f2b13e", "#f2b13e")
 BAD = ("#ef5d5d", "#ef5d5d")
+# The "E . Solid key" mark (v3-05, design/Listening mode animation-html.zip):
+# theme-INDEPENDENT (one hex, not a light/dark tuple), so the header has ONE
+# frame cache, not one per theme. ON (listening) = the design's green bars,
+# OFF (paused) = grey V, ERROR = the app's existing red meaning as a V.
+MARK_ON = "#3ddc84"
+MARK_OFF = "#8a9099"
+MARK_ERROR = "#ef5d5d"
 
-# color-mix(state 16%, transparent) over win, per appearance mode.
-ORB_OK = ("#d7f0e5", "#1a332b")
-ORB_WARN = ("#f5ecdb", "#383021")
-ORB_BAD = ("#f5dee0", "#382226")
 
 # The Activity tab's banner and chip tints (v2-02). A `color-mix()` cannot be
 # handed to one CustomTkinter colour, so each is precomputed with the browser's
diff --git a/window.py b/window.py
index a0b076f..eef3f6c 100644
--- a/window.py
+++ b/window.py
@@ -101,6 +101,7 @@ import customtkinter as ctk
 import keyboard
 from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import \
     AppearanceModeTracker
+from PIL import Image, ImageTk
 from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker
 
 import autostart
@@ -110,7 +111,8 @@ import ui_theme
 import version
 import widgets
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
-from listener import input_device_names, resolve_model_path, unknown_words
+from listener import (app_dir, input_device_names, resolve_model_path,
+                      unknown_words)
 
 # v3-01: CTk's appearance switch withdraws and re-deiconifies the ROOT
 # (ctk_tk.py:276-331). The flag is a CLASS attribute read by that method, so it
@@ -175,21 +177,106 @@ TITLE_ERROR = "Microphone problem"
 HEADER_TITLES = {STATE_LISTENING: TITLE_LISTENING, STATE_PAUSED: TITLE_PAUSED,
                  STATE_ERROR: TITLE_ERROR}
 HEADER_PAUSED_HINT = "Turn on to listen for your commands"
+# The mark E (v3-05, design/Listening mode animation-html.zip): a 42 px header
+# cell holding a ~34 px mark, so the 1.25x halo only clips where its alpha is
+# near 0 (Gate 1 decision).
 ORB_SIZE = 42
-CORE_SIZE = 14
-BREATHE_MS = 150          # <= 10 frames/s (the item's cap); 16 frames = 2.4 s
-BREATHE_FRAMES = 16       # the design's 2.4 s breathe at 150 ms per frame
-BREATHE_MIN = 0.72        # `@keyframes breathe { 50% { transform: scale(.72) } }`
-FOOTER_OFFLINE = "Offline \u00b7 nothing leaves this PC"
-FOOTER_TRAY = "Close hides to tray"
-
-# The design's state colours (ui_theme ok/warn/bad), as (light, dark) tuples.
+MARK_SIZE = 34
+ANIM_MS = 50               # 20 fps: offsets 0.45/0.15/-0.15 s = 9/3/-3 frames
+ANIM_LOOP_FRAMES = 36      # bounce 0.9 s + halo 1.8 s = 36 frames, both periodic
+ANIM_MORPH_FRAMES = 9      # 0.45 s V -> bars (and bars -> V on pause)
+MORPH_BEZIER = (0.4, 0.0, 0.2, 1.0)   # cubic-bezier(.4,0,.2,1)
+BAR_MIN = 0.35             # scaleY .35 to 1 around the bar's centre
+BAR_OFFSETS = (9, 3, -3)   # m1 +0.45 s, m2 +0.15 s, m3 -0.15 s
+HALO_MIN = 0.85            # scales .85 -> 1.25 while fading .5 -> 0
+HALO_MAX = 1.25
+HALO_ALPHA = 0.5
+HALO_REFERENCE = 160       # the design states the halo's radius/width at 160 px
+ABOUT_DEVELOPER_TITLE = "Developed by"
+ABOUT_LOGO_HEIGHT = 16     # <= the FONT_SUB value line (~16 px)
+
+# The design's state colours (ui_theme), as (light, dark) tuples.
 MUTED = ui_theme.MUTED
 WARNING = ui_theme.WARN
-ORB_COLOURS = {STATE_LISTENING: ui_theme.ORB_OK, STATE_PAUSED: ui_theme.ORB_WARN,
-               STATE_ERROR: ui_theme.ORB_BAD}
-CORE_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.WARN,
-                STATE_ERROR: ui_theme.BAD}
+MARK_COLOURS = {STATE_LISTENING: ui_theme.MARK_ON,
+                STATE_PAUSED: ui_theme.MARK_OFF,
+                STATE_ERROR: ui_theme.MARK_ERROR}
+
+# Windows' "Show animations" switch (SPI_GETCLIENTAREAANIMATION, 0x1042):
+# https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-systemparametersinfow
+SPI_GETCLIENTAREAANIMATION = 0x1042
+
+
+class _WindowImage(ctk.CTkImage):
+    """A CTkImage whose PhotoImages bind to THIS window's Tk root.
+
+    CTkImage.create_scaled_photo_image builds `ImageTk.PhotoImage(source)` with
+    no master (customtkinter/windows/widgets/image/ctk_image.py:88-104), so the
+    image binds to `tkinter._default_root`. The app has exactly one root, but a
+    second root (the test harness) then gets `image "pyimageN" doesn't exist`;
+    passing the window's own root fixes it for both.
+    """
+
+    def __init__(self, master, **kwargs):
+        self._master = master
+        super().__init__(**kwargs)
+
+    def _scaled(self, image, scaled_size, cache):
+        if scaled_size not in cache:
+            cache[scaled_size] = ImageTk.PhotoImage(
+                image.resize(scaled_size), master=self._master)
+        return cache[scaled_size]
+
+    def _get_scaled_light_photo_image(self, scaled_size):
+        return self._scaled(self._light_image, scaled_size,
+                            self._scaled_light_photo_images)
+
+    def _get_scaled_dark_photo_image(self, scaled_size):
+        return self._scaled(self._dark_image, scaled_size,
+                            self._scaled_dark_photo_images)
+
+
+def _bezier_axis(first, second, t):
+    """One axis of a cubic Bezier from 0 to 1 with controls `first`/`second`."""
+    inverse = 1 - t
+    return (3 * inverse * inverse * t * first
+            + 3 * inverse * t * t * second
+            + t * t * t)
+
+
+def cubic_bezier(x1, y1, x2, y2, x):
+    """The CSS cubic-bezier(x1,y1,x2,y2) output at time fraction `x`.
+
+    https://www.w3.org/TR/css-easing-1/#cubic-bezier-easing-functions
+    The x axis is solved by bisection (the control points are not a function
+    of x otherwise); 30 halvings are well below one pixel at 20 fps.
+    """
+    low, high = 0.0, 1.0
+    for _ in range(30):
+        middle = (low + high) / 2
+        if _bezier_axis(x1, x2, middle) < x:
+            low = middle
+        else:
+            high = middle
+    return _bezier_axis(y1, y2, (low + high) / 2)
+
+
+def morph_ease(progress):
+    """The design's morph timing: cubic-bezier(.4,0,.2,1), both directions."""
+    return cubic_bezier(*MORPH_BEZIER, progress)
+
+
+def reduced_motion():
+    """True when Windows animations are OFF (SPI_GETCLIENTAREAANIMATION)."""
+    if not hasattr(ctypes, "windll"):
+        return False
+    enabled = ctypes.c_int(1)
+    try:
+        ok = ctypes.windll.user32.SystemParametersInfoW(
+            SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0)
+    except Exception:                  # noqa: BLE001 - no API: keep animating
+        return False
+    return bool(ok) and not bool(enabled.value)
 # The Settings tab's theme control: label -> the stored value.
 THEME_VALUES = {"Dark": "dark", "Light": "light", "System": "system"}
 THEME_LABELS = {value: label for label, value in THEME_VALUES.items()}
@@ -349,7 +436,7 @@ class StatusWindow:
         self._dirty = True
         self._draining = False
         self._exit_requested = False
-        # The v2 shell (v2-01): the visible tab, the appearance and the breathe.
+        # The v2 shell (v2-01): the visible tab and the appearance.
         self.current_tab = ACTIVITY_TAB
         # The saved theme arrives WITH the settings the controller loads (the
         # window must never resolve the real %APPDATA% path itself); until then
@@ -370,13 +457,30 @@ class StatusWindow:
         self.about_version_label = None
         self.about_model_label = None
         self.about_path_label = None
+        self.about_developer_label = None
+        self.about_logo_label = None    # the LRGEX logo image in the About card
+        self.about_developer_image = None   # the CTkImage (an Image per theme)
+        self._about_logo_sources = None      # (light, dark) PIL images, until shown
         self.open_settings_button = None
         self.settings_file = None       # the full path the About card names
         self._visible = False
         self._listening = False
-        self._breathe_job = None
-        self._breathe_step = 0
-        self._breathe_size = CORE_SIZE
+        self._state = STATE_PAUSED
+        self._minimised = False         # <Unmap> with wm_state() == "iconic"
+        # The header mark (v3-05): the still/animation frames are drawn lazily
+        # at the first use and cached at the current DPI scaling.
+        self.mark_label = None
+        self._mark_scale = None
+        self._mark_stills = {}
+        self._mark_loop = None
+        self._mark_morph = None
+        self._mark_unmorph = None
+        self._mark_image = None
+        self._mark_kind = "off"
+        self._anim_job = None
+        self._anim_frames = None
+        self._anim_index = 0
+        self._anim_mode = None       # "forward", "loop" or "reverse"
         self._theme_loaded = False      # the loaded theme was adopted once
         self.theme_message = ""         # a theme pick that could not be saved
         # The appearance mode must be set before a CTk root exists (CTk reads it
@@ -415,6 +519,11 @@ class StatusWindow:
             pass                        # an icon is cosmetic, never fatal
         self._set_titlebar_colour(self.current_theme)
         self._build()
+        # v3-05: a minimise must stop the header animation at once. Tk's
+        # <Map>/<Unmap> fire for CHILD widgets too (the root is in every child's
+        # bindtags), so the handler only acts on the root itself.
+        self.root.bind("<Map>", self._on_root_map, add="+")
+        self.root.bind("<Unmap>", self._on_root_unmap, add="+")
         self.root.withdraw()
         controller.subscribe(self.on_state_changed)
 
@@ -432,9 +541,14 @@ class StatusWindow:
         return [banner["label"].cget("text") for banner in self.banners]
 
     @property
-    def orb_colour(self):
-        """The header orb's background (the tint of the state colour)."""
-        return self._rendered.get("orb", ORB_COLOURS[STATE_PAUSED])
+    def mark_state(self):
+        """The header mark's current kind: "on", "off" or "error"."""
+        return self._mark_kind
+
+    @property
+    def mark_colour(self):
+        """The header mark's current colour as an opaque RGBA tuple."""
+        return icons._rgba(MARK_COLOURS.get(self._state, ui_theme.MARK_OFF))
 
     # ---- what other threads may call: queue only --------------------------
     def request(self, kind):
@@ -530,7 +644,7 @@ class StatusWindow:
         else:
             self.root.lift()
         self._visible = True
-        self._sync_breathe()
+        self._sync_animation()
 
     def hide(self):
         """The close button: hide to the tray, keep listening."""
@@ -538,7 +652,7 @@ class StatusWindow:
         self._stop_recording()
         self.root.withdraw()
         self._visible = False
-        self._sync_breathe()
+        self._sync_animation()
 
     def close(self):
         """Stop the Tk loop and destroy the root; safe to call twice."""
@@ -556,7 +670,7 @@ class StatusWindow:
             except Exception:                  # noqa: BLE001 - a job that already ran
                 pass
         self._poll_job = None
-        self._breathe_job = None
+        self._anim_job = None
         icons.discard_window_icon()      # the temp .ico; a failed delete is ignored
         self.root.quit()
         self.root.destroy()
@@ -566,7 +680,7 @@ class StatusWindow:
 
     # ---- the widgets -------------------------------------------------------
     def _build(self):
-        """The v2 frame: header, segmented tabs, body with three panels, footer."""
+        """The v2 frame: header, segmented tabs and the body with three panels."""
         self._assert_main_thread()
         self.root.grid_columnconfigure(0, weight=1)
         self.root.grid_rowconfigure(2, weight=1)      # the body grows
@@ -584,7 +698,6 @@ class StatusWindow:
         self._build_status(self.activity_tab)
         self._build_editor(self.commands_tab)
         self._build_settings(self.settings_tab)
-        self._build_footer(self.root)
         self._show_frame(ACTIVITY_TAB)
         # Settle the layout ONCE, here: the v2 tree is bigger, and a later widget
         # configure (e.g. the picker's state during Refresh) would otherwise pay
@@ -592,25 +705,17 @@ class StatusWindow:
         self.root.update_idletasks()
 
     def _build_header(self, parent):
-        """The status orb, the title/subtitle and the MASTER Listening switch."""
+        """The mark E, the title/subtitle and the MASTER Listening switch."""
         self._assert_main_thread()
         header = ctk.CTkFrame(parent, fg_color="transparent")
         header.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 8))
         header.grid_columnconfigure(1, weight=1)
-        # 42 px tinted circle with a 14 px core; grid_propagate(False) keeps the
-        # ring 42 px while the core's breathe changes its size.
-        self.status_orb = ctk.CTkFrame(header, width=ORB_SIZE, height=ORB_SIZE,
-                                       corner_radius=ORB_SIZE // 2,
-                                       fg_color=ORB_COLOURS[STATE_PAUSED])
-        self.status_orb.grid(row=0, column=0, rowspan=2, padx=(0, 14))
-        self.status_orb.grid_propagate(False)
-        self.status_orb.grid_rowconfigure(0, weight=1)
-        self.status_orb.grid_columnconfigure(0, weight=1)
-        self.orb_core = ctk.CTkFrame(self.status_orb, width=CORE_SIZE,
-                                     height=CORE_SIZE,
-                                     corner_radius=CORE_SIZE // 2,
-                                     fg_color=CORE_COLOURS[STATE_PAUSED])
-        self.orb_core.grid(row=0, column=0)
+        # The same 42 px header cell as the old orb; the mark is drawn inside it
+        # and its image is set lazily (the still V first, at the first render).
+        self.mark_label = ctk.CTkLabel(header, text="", width=ORB_SIZE,
+                                       height=ORB_SIZE)
+        self.mark_label.grid(row=0, column=0, rowspan=2, padx=(0, 14))
+        self.mark_label.grid_propagate(False)
         self.header_title = ctk.CTkLabel(header, text=TITLE_PAUSED, anchor="w",
                                          font=ui_theme.font(ui_theme.FONT_H1, "bold"),
                                          text_color=ui_theme.TEXT)
@@ -656,24 +761,6 @@ class StatusWindow:
         self.tabs.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
         self.tabs.set(ACTIVITY_TAB)
 
-    def _build_footer(self, parent):
-        self._assert_main_thread()
-        # The design's .footer has border-top: 1px solid var(--border); a Tk frame
-        # has no per-side border, so the rule is its own one-pixel frame.
-        ctk.CTkFrame(parent, height=1, corner_radius=0,
-                     fg_color=ui_theme.BORDER).grid(row=3, column=0, sticky="ew")
-        footer = ctk.CTkFrame(parent, fg_color="transparent")
-        footer.grid(row=4, column=0, sticky="ew", padx=18, pady=(6, 10))
-        footer.grid_columnconfigure(0, weight=1)
-        ctk.CTkLabel(footer, text=FOOTER_OFFLINE, anchor="w",
-                     font=ui_theme.font(ui_theme.FONT_LABEL),
-                     text_color=ui_theme.FAINT).grid(
-            row=0, column=0, sticky="w")
-        ctk.CTkLabel(footer, text=FOOTER_TRAY, anchor="e",
-                     font=ui_theme.font(ui_theme.FONT_LABEL),
-                     text_color=ui_theme.FAINT).grid(
-            row=0, column=1, sticky="e")
-
     def _build_status(self, tab):
         """The Activity tab (design #p-activity): banners, Last trigger,
         Microphone (live level) and Recent, in that order."""
@@ -1040,6 +1127,65 @@ class StatusWindow:
             command=self.open_settings_folder_clicked)
         self.open_settings_button.grid(row=3, column=2, sticky="e", padx=(6, 14),
                                        pady=(2, 14))
+        # v3-05 fold I37: "Developed by" + the LRGEX logo (one image per theme).
+        self._build_about_developer(about, 4)
+
+    def _build_about_developer(self, parent, row):
+        """The About card's last row: the text and the shipped LRGEX logo.
+
+        The image is used AS IS (never recoloured/cropped): only a proportional
+        LANCZOS downscale to the value line's ~16 px height, 77 px wide. A file
+        that vanished after install skips the image and never raises (the build
+        and the self-test are the real guards).
+        """
+        self._assert_main_thread()
+        self.about_developer_label = ctk.CTkLabel(
+            parent, text=ABOUT_DEVELOPER_TITLE, anchor="w",
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            text_color=ui_theme.MUTED)
+        self.about_developer_label.grid(row=row, column=0, sticky="w",
+                                        padx=(14, 10), pady=(0, 14))
+        light = self._load_about_logo("light")
+        dark = self._load_about_logo("dark")
+        if light is None or dark is None:
+            return
+        width = max(1, round(light.width * ABOUT_LOGO_HEIGHT / light.height))
+        # CTkImage builds its PhotoImage through ImageTk, which binds to the
+        # DEFAULT Tk root (ctk_image.py:99-104); create it when the Settings tab
+        # is first shown (the window's own root is the default in the app) so a
+        # second test root can never receive an image from another interpreter.
+        self._about_logo_sources = (light, dark)
+        self.about_logo_label = ctk.CTkLabel(parent, text="")
+        self.about_logo_label.grid(row=row, column=1, sticky="w",
+                                   padx=(0, 6), pady=(0, 14))
+
+    def _ensure_about_logo(self):
+        """Create the LRGEX CTkImage once, on the Settings tab's first paint."""
+        self._assert_main_thread()
+        if self.about_developer_image is not None or \
+                self._about_logo_sources is None or self.about_logo_label is None:
+            return
+        light, dark = self._about_logo_sources
+        image = _WindowImage(self.root, light_image=light, dark_image=dark,
+                             size=(light.width, light.height))
+        self.about_developer_image = image
+        self.about_logo_label.configure(image=image)
+
+    @staticmethod
+    def _load_about_logo(theme):
+        """The theme's LRGEX PNG at ABOUT_LOGO_HEIGHT, or None if it is gone."""
+        path = os.path.join(app_dir(), "assets",
+                            f"lrgex-logo-{theme}-theme.png")
+        if not os.path.isfile(path):
+            return None
+        try:
+            with Image.open(path) as handle:
+                source = handle.convert("RGBA")
+        except OSError:
+            return None
+        height = ABOUT_LOGO_HEIGHT
+        width = max(1, round(source.width * height / source.height))
+        return source.resize((width, height), Image.LANCZOS)
 
     def _settings_card(self, scroller, row, title, columns=2, pady=(12, 8)):
         """One design card whose .label names it; the label is kept for tests."""
@@ -2250,6 +2396,7 @@ class StatusWindow:
         # The status line moved into the header in v2; `status_text` stays the one
         # value every test compares with the controller's (L19).
         self._rendered["status"] = snapshot["status_text"]
+        self._state = snapshot["state"]
         self._render_header(snapshot)
         # Compare with the WIDGET, never with the last snapshot: a click already
         # flips the switch before the controller answers, so a REFUSED start
@@ -2268,7 +2415,7 @@ class StatusWindow:
         if self.listening_switch.cget("state") != state:
             self.listening_switch.configure(state=state)
         self._listening = snapshot["state"] == STATE_LISTENING
-        self._sync_breathe()
+        self._sync_animation()
 
     def _render_theme(self):
         """Adopt the loaded settings' theme once; a LOST save reverts with a why.
@@ -2290,7 +2437,7 @@ class StatusWindow:
         self._theme_loaded = True
 
     def _render_header(self, snapshot):
-        """The v2 header: orb (tint + core), title and subtitle (design .header)."""
+        """The header: the mark E, the title and the subtitle (design .header)."""
         self._assert_main_thread()
         state = snapshot["state"]
         title = HEADER_TITLES.get(state, TITLE_PAUSED)
@@ -2301,12 +2448,6 @@ class StatusWindow:
         if self._rendered.get("header_subtitle") != subtitle:
             self._rendered["header_subtitle"] = subtitle
             self.header_subtitle.configure(text=subtitle)
-        orb = ORB_COLOURS.get(state, ORB_COLOURS[STATE_PAUSED])
-        core = CORE_COLOURS.get(state, CORE_COLOURS[STATE_PAUSED])
-        if self._rendered.get("orb") != orb:
-            self._rendered["orb"] = orb
-            self.status_orb.configure(fg_color=orb)
-            self.orb_core.configure(fg_color=core)
 
     def _header_subtitle(self, snapshot):
         """"2 commands \u00b7 <mic>" / the paused hint / the error text."""
@@ -2335,59 +2476,281 @@ class StatusWindow:
             return mic_display_name(device)
         return MIC_LEGACY.format(index=device)
 
-    # ---- the breathe (v2-01) ----------------------------------------------
-    def _sync_breathe(self):
-        """Arm the orb's breathe while visible AND listening, else stop it.
+    # ---- the header mark and its listening animation (v3-05) --------------
+    def _on_root_map(self, event):
+        """A root <Map>: the window is no longer minimised; re-sync the mark."""
+        self._assert_main_thread()
+        if event.widget is not self.root or self._closed:
+            return
+        self._minimised = False
+        self._sync_animation()
+
+    def _on_root_unmap(self, event):
+        """A root <Unmap>: withdraw is handled by _visible; iconic is a minimise."""
+        self._assert_main_thread()
+        if event.widget is not self.root or self._closed:
+            return
+        self._minimised = self.root.wm_state() == "iconic"
+        self._sync_animation()
+
+    def _bounce_active(self):
+        """Visible, listening and not minimised -- the timer's own predicate.
+
+        The reduced-motion SPI value is read ONCE per arm (in _sync_animation),
+        never on every tick.
+        """
+        return (self._visible and self._listening and not self._closed
+                and not self._minimised)
+
+    def _sync_animation(self):
+        """Arm the mark's bounce while visible + listening, else stop it.
+
+        Hidden (withdrawn) carries _visible False; a minimise sets _minimised
+        from the root's <Unmap>. Either way NO animation `after` job survives.
+        A visible pause plays the bars -> V morph, then the still V; an error
+        shows the still red V at once. A CTk root always has its own pending
+        `after` job (AppearanceModeTracker), so the animation is tracked by its
+        OWN id (measured).
+        """
+        self._assert_main_thread()
+        if self._closed or self.mark_label is None:
+            return
+        motion = not reduced_motion()
+        active = self._bounce_active() and motion
+        if active:
+            self._show_mark()
+            if self._anim_mode == "reverse":
+                self._cancel_animation()
+            if self._anim_job is None:
+                self._start_animation()
+            return
+        can_reverse = (motion and self._visible and not self._minimised
+                       and not self._closed and self._state != STATE_ERROR)
+        if can_reverse and self._anim_mode == "reverse":
+            return                      # the reverse morph already runs
+        if can_reverse and self._mark_kind == "on":
+            self._start_reverse_morph()
+            return
+        self._cancel_animation()
+        self._show_still()
+
+    def _mark_pixel_size(self):
+        """The frame's pixel side: the 42 px cell at the window's DPI scaling.
+
+        CTkImage resizes its source to `size * widget scaling`, so a source
+        drawn at exactly that size is a no-op resize at scaling > 1.0 (no blur).
+        """
+        self._assert_main_thread()
+        try:
+            scaling = ScalingTracker.get_window_scaling(self.root)
+        except Exception:                  # noqa: BLE001 - no tracker entry
+            scaling = 1.0
+        return max(1, round(ORB_SIZE * scaling)), scaling
+
+    def _mark_canvas(self):
+        """(pixel side, mark size in canvas px); clears caches on a DPI change."""
+        pixel, scaling = self._mark_pixel_size()
+        if self._mark_scale != scaling:
+            self._mark_stills = {}
+            self._mark_loop = None
+            self._mark_morph = None
+            self._mark_unmorph = None
+            self._mark_scale = scaling
+        return pixel, MARK_SIZE * pixel / ORB_SIZE
+
+    def _mark_photo(self, image):
+        self._assert_main_thread()
+        return _WindowImage(self.root, light_image=image, dark_image=image,
+                            size=(ORB_SIZE, ORB_SIZE))
+
+    def _still_image(self, kind):
+        """The cached still mark for "off", "on" or "error"."""
+        image = self._mark_stills.get(kind)
+        if image is None:
+            pixel, mark_px = self._mark_canvas()
+            if kind == "error":
+                colour, on = ui_theme.MARK_ERROR, False
+            elif kind == "on":
+                colour, on = ui_theme.MARK_ON, True
+            else:
+                colour, on = ui_theme.MARK_OFF, False
+            image = self._mark_photo(
+                icons.draw_mark(pixel, mark_px, colour,
+                                icons.ON_STROKES if on else icons.OFF_STROKES))
+            self._mark_stills[kind] = image
+        return image
+
+    def _loop_images(self):
+        """36 pre-rendered frames: the bounce + halo, one 1.8 s period."""
+        if self._mark_loop is None:
+            pixel, mark_px = self._mark_canvas()
+            frames = []
+            half = ANIM_LOOP_FRAMES / 2
+            for frame in range(ANIM_LOOP_FRAMES):
+                strokes = []
+                for stroke, offset in zip(icons.ON_STROKES, BAR_OFFSETS):
+                    phase = ((frame - offset) % ANIM_LOOP_FRAMES) / half
+                    value = 0.5 + 0.5 * math.cos(math.pi * phase)
+                    strokes.append(icons.scaled_strokes(
+                        (stroke,), BAR_MIN + (1 - BAR_MIN) * value)[0])
+                progress = frame / ANIM_LOOP_FRAMES
+                ease = 1 - (1 - progress) ** 3          # ease-out
+                side = mark_px * (HALO_MIN + (HALO_MAX - HALO_MIN) * ease)
+                halo = (side, side * 40 / HALO_REFERENCE,
+                        max(1.0, 4 * pixel / HALO_REFERENCE),
+                        HALO_ALPHA * (1 - ease))
+                frames.append(self._mark_photo(icons.draw_mark(
+                    pixel, mark_px, ui_theme.MARK_ON, tuple(strokes), halo)))
+            self._mark_loop = frames
+        return self._mark_loop
+
+    def _morph_frames(self, start_strokes, end_strokes,
+                      start_colour, end_colour):
+        """9 frames from one stroke set to another, cubic-bezier eased."""
+        pixel, mark_px = self._mark_canvas()
+        frames = []
+        for step in range(1, ANIM_MORPH_FRAMES + 1):
+            amount = morph_ease(step / ANIM_MORPH_FRAMES)
+            strokes = []
+            for off, on in zip(start_strokes, end_strokes):
+                start = icons.scaled_strokes((off,), 1)[0]
+                end = icons.scaled_strokes((on,), 1)[0]
+                strokes.append(tuple(
+                    (a[0] + (b[0] - a[0]) * amount,
+                     a[1] + (b[1] - a[1]) * amount)
+                    for a, b in zip(start, end)))
+            colour = icons.blend(start_colour, end_colour, amount)
+            frames.append(self._mark_photo(icons.draw_mark(
+                pixel, mark_px, colour, tuple(strokes))))
+        return frames
+
+    def _morph_images(self):
+        """9 pre-rendered frames: the OFF V morphing into the ON bars."""
+        if self._mark_morph is None:
+            self._mark_morph = self._morph_frames(
+                icons.OFF_STROKES, icons.ON_STROKES,
+                ui_theme.MARK_OFF, ui_theme.MARK_ON)
+        return self._mark_morph
+
+    def _unmorph_images(self):
+        """9 pre-rendered frames: the ON bars morphing back to the OFF V."""
+        if self._mark_unmorph is None:
+            self._mark_unmorph = self._morph_frames(
+                icons.ON_STROKES, icons.OFF_STROKES,
+                ui_theme.MARK_ON, ui_theme.MARK_OFF)
+        return self._mark_unmorph
+
+    def _start_animation(self):
+        """Arm the forward morph. Cancel any pending job FIRST: a direct second
+        call (or a future caller that forgets `_anim_job is None`) must never
+        leave two chains armed, exactly like `_start_reverse_morph`.
+        """
+        self._assert_main_thread()
+        job, self._anim_job = self._anim_job, None
+        if job is not None:
+            try:
+                self.root.after_cancel(job)
+            except Exception:           # noqa: BLE001 - the job already ran
+                pass
+        self._anim_frames = self._morph_images()
+        self._anim_mode = "forward"
+        self._anim_index = 0
+        self._set_mark_image(self._anim_frames[0], "on")
+        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
+
+    def _start_reverse_morph(self):
+        """Pause: morph the bars back to the V, then show the still V.
 
-        A CTk root always has one pending `after` job (the AppearanceModeTracker,
-        appearance_mode_tracker.py:11/35/92), so the animation is tracked by its
-        OWN id; "after info is empty" proves nothing (measured).
+        Cancel the pending forward job FIRST: overwriting `_anim_job` would
+        leave that chain armed, so a later hide() would keep a timer.
         """
         self._assert_main_thread()
-        active = self._visible and self._listening and not self._closed
-        if active and self._breathe_job is None:
-            self._breathe_step = 0
-            self._set_core_size(CORE_SIZE)
-            self._breathe_job = self.root.after(BREATHE_MS, self.breathe_tick)
-        elif not active and self._breathe_job is not None:
-            self._cancel_breathe()
+        job, self._anim_job = self._anim_job, None
+        if job is not None:
+            try:
+                self.root.after_cancel(job)
+            except Exception:           # noqa: BLE001 - the job already ran
+                pass
+        self._anim_frames = self._unmorph_images()
+        self._anim_mode = "reverse"
+        self._anim_index = 0
+        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
 
-    def breathe_tick(self):
-        """One breathe frame (plain method: a test calls it, no Tk loop needed)."""
+    def anim_tick(self):
+        """One animation frame (plain method: a test calls it, no Tk loop needed)."""
         self._assert_main_thread()
         # Cancel the job this call replaces, so a manual tick can never stack a
-        # second chain (the same rule check_model's poll chain follows).
-        pending, self._breathe_job = self._breathe_job, None
+        # second chain; >=1 job at most (L59).
+        pending, self._anim_job = self._anim_job, None
         if pending is not None:
             try:
                 self.root.after_cancel(pending)
             except Exception:               # noqa: BLE001 - this call IS that job
                 pass
-        if not (self._visible and self._listening and not self._closed):
-            self._set_core_size(CORE_SIZE)
+        if self._anim_mode == "reverse":
+            self._reverse_tick()
             return
-        self._breathe_step = (self._breathe_step + 1) % BREATHE_FRAMES
-        wave = math.cos(2 * math.pi * self._breathe_step / BREATHE_FRAMES)
-        middle = (1 + BREATHE_MIN) / 2            # 0.86
-        amplitude = (1 - BREATHE_MIN) / 2         # 0.14
-        self._set_core_size(round(CORE_SIZE * (middle + amplitude * wave)))
-        self._breathe_job = self.root.after(BREATHE_MS, self.breathe_tick)
-
-    def _set_core_size(self, size):
-        self._breathe_size = size
-        self.orb_core.configure(width=size, height=size,
-                                corner_radius=max(1, size // 2))
+        if not self._bounce_active():
+            # _sync_animation starts the reverse morph when paused visible.
+            self._sync_animation()
+            return
+        self._anim_index += 1
+        if self._anim_index >= len(self._anim_frames):
+            self._anim_frames = self._loop_images()
+            self._anim_mode = "loop"
+            self._anim_index = 0
+        self._set_mark_image(self._anim_frames[self._anim_index], "on")
+        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
+
+    def _reverse_tick(self):
+        """One frame of the bars -> V morph; the last frame is the still V."""
+        self._assert_main_thread()
+        if (not self._visible or self._minimised or self._closed
+                or self._anim_index >= len(self._anim_frames)):
+            self._cancel_animation()
+            self._show_still()
+            return
+        self._set_mark_image(self._anim_frames[self._anim_index], "on")
+        self._anim_index += 1
+        if self._anim_index >= len(self._anim_frames):
+            self._cancel_animation()
+            self._show_still()
+            return
+        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
 
-    def _cancel_breathe(self):
+    def _cancel_animation(self):
         self._assert_main_thread()
-        job, self._breathe_job = self._breathe_job, None
+        job, self._anim_job = self._anim_job, None
         if job is not None:
             try:
                 self.root.after_cancel(job)
             except Exception:               # noqa: BLE001 - the job already ran
                 pass
-        self._breathe_step = 0
-        self._set_core_size(CORE_SIZE)
+        self._anim_frames = None
+        self._anim_index = 0
+        self._anim_mode = None
+
+    def _show_still(self):
+        """The state's still mark: green bars (on), grey V or red V (error)."""
+        if self._state == STATE_ERROR:
+            kind = "error"
+        elif self._listening:
+            kind = "on"
+        else:
+            kind = "off"
+        self._set_mark_image(self._still_image(kind), kind)
+
+    def _show_mark(self):
+        """While animating, keep the current frame (do not restart the morph)."""
+        if self._anim_frames is not None:
+            return
+        self._show_still()
+
+    def _set_mark_image(self, image, kind):
+        if self._mark_image is not image:
+            self._mark_image = image
+            self.mark_label.configure(image=image)
+        self._mark_kind = kind
 
     # ---- the Activity tab's four blocks (v2-02) ---------------------------
     def _render_banners(self, snapshot):
@@ -2957,6 +3320,7 @@ class StatusWindow:
         text to fall back on.
         """
         self._assert_main_thread()
+        self._ensure_about_logo()
         if state["model_path"] is None:
             return                     # the settings are not loaded yet
         model = os.path.basename(resolve_model_path(state["model_path"]))
```

## Gate 1 decision (Architect)

APPROVE — reuse the record 73e0487 as planned; clean up the two minor leftovers as described in the notes below.

Notes:
- Delete the dead colour-mix comment at `ui_theme.py:64-65`. Change nothing else in `ui_theme.py`.
- Replace the absolute ms bound in the per-frame test with a deterministic check. CLAUDE.md "Test hygiene" forbids fixed-ms timing checks. Assert that animation ticks reuse the pre-rendered frames: the same image objects, and no Pillow draw call after warm-up. Report the measured cost per frame (one-off ms, mean and max per frame) in the result as evidence, not as an assertion.
- Add no other tests. The suite is at the 320 s hygiene limit (320.29 s). Report the full-suite time from one serial run. The Architect writes a hygiene item if the time goes over the limit.
- In the result, paste the fail-before output of the REGRESSION test on `dev` (`assert 255 == 0`). Also paste the two mutation runs, each with the names of the failing tests.
- The runner copies `self_test.py` as a "test" file. Do not use it as REGRESSION evidence. The asset-size guard is covered by the tests in `test_self_test.py` (:649/:661).
- AFTER-BUILD stays the same: run `py -3 build_exe.py`, then the exe `--self-test`. Paste the `OK assets` line and the RESULT line.
- Both proposed lessons are valid. The Architect moves them to the runner inbox. The builder does not edit `.forge/**` or `CLAUDE.md`.

Recommendation: Approve. Make the per-frame check deterministic, delete the dead comment, and otherwise ship the record code unchanged.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L58 Time a test SERIALLY (xdist -n8 inflated tests 3-6x). A stuck-listener test may patch `JOIN_TIMEOUT` to 0.25 s when the
  run is held on a test Event (restore before cleanup). `window._clear()`'s `gc.collect()` costs ~60 ms per rebuild. (v3-02b)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).