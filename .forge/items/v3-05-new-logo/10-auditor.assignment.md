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

## Builder diff (c9b8df9f9e02386f9950c990c10c8094c270ea7c..28a01cc5be0a473f23e746a4feca64afe13293ad)

```
diff --git a/tests/test_logo_mark.py b/tests/test_logo_mark.py
index 789cbbc..9c0f87d 100644
--- a/tests/test_logo_mark.py
+++ b/tests/test_logo_mark.py
@@ -85,6 +85,15 @@ def start_animation(window, window_module):
     return window._anim_job
 
 
+def drain_animation(window, limit=40):
+    """Tick until the job chain stops, returning the tick count (never hangs)."""
+    steps = 0
+    while window._anim_job is not None and steps < limit:
+        window.anim_tick()
+        steps += 1
+    return steps
+
+
 # ---- the mark itself ------------------------------------------------------
 
 def test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark(tmp_path):
@@ -168,11 +177,15 @@ def test_frames_are_scheduled_only_while_visible_and_listening(animating):
     jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
     assert armed not in jobs
 
-    # A pause stops the bounce and shows the still V at once (<= 9 frames).
+    # A pause PLAYS the bars -> V morph (cubic-bezier), then the still V.
     start_animation(window, window_module)
     window._listening = False
     window._state = "paused"
     window._sync_animation()
+    assert window._anim_job is not None
+    assert window._anim_mode == "reverse"
+    steps = drain_animation(window)
+    assert steps <= window_module.ANIM_MORPH_FRAMES
     assert window._anim_job is None
     assert window.mark_state == "off"
     assert window._mark_image is window._still_image("off")
@@ -186,7 +199,7 @@ def test_frames_are_scheduled_only_while_visible_and_listening(animating):
     assert window._mark_image is window._still_image("error")
 
 
-def test_a_pause_during_the_morph_ends_on_the_still_v(animating):
+def test_a_pause_during_the_morph_reverses_to_the_still_v(animating):
     window, _controller, window_module = animating
     start_animation(window, window_module)
     assert window._anim_frames is window._morph_images()   # morph in progress
@@ -194,10 +207,57 @@ def test_a_pause_during_the_morph_ends_on_the_still_v(animating):
     window._listening = False
     window._state = "paused"
     window._sync_animation()
+    assert window._anim_job is not None
+    assert window._anim_mode == "reverse"
+    assert drain_animation(window) <= window_module.ANIM_MORPH_FRAMES
     assert window._anim_job is None
     assert window._mark_image is window._still_image("off")
 
 
+def test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v(animating):
+    """REGRESSION: V3_05_REVERSE_REG -- pause must morph, never snap.
+
+    Pre-fix `_sync_animation` cancels the job and swaps in the still V in one
+    frame, so the `_anim_job is not None` / `_anim_mode == "reverse"` assertion
+    fails on the PRE-EXISTING animation API (no new import).
+    """
+    window, _controller, window_module = animating
+    start_animation(window, window_module)
+    for _ in range(12):                       # settle into the bounce loop
+        window.anim_tick()
+    assert window._anim_mode == "loop"
+    assert window.mark_state == "on"
+
+    window._listening = False
+    window._state = "paused"
+    window._sync_animation()
+
+    assert window._anim_job is not None
+    assert window._anim_mode == "reverse"
+    assert window._anim_frames is window._unmorph_images()
+    steps = drain_animation(window)
+    assert 0 < steps <= window_module.ANIM_MORPH_FRAMES
+    assert window._anim_job is None
+    assert window.mark_state == "off"
+    assert window._mark_image is window._still_image("off")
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
 def test_reduced_motion_shows_the_end_shape_and_schedules_nothing(
         animating, monkeypatch):
     window, _controller, window_module = animating
@@ -267,11 +327,12 @@ def test_the_per_frame_main_thread_cost_is_measured(animating):
     window, _controller, window_module = animating
     started = time.perf_counter()
     window._morph_images()
+    window._unmorph_images()
     window._loop_images()
     one_off = time.perf_counter() - started
 
     start_animation(window, window_module)
-    warmup = (window_module.ANIM_MORPH_FRAMES
+    warmup = (window_module.ANIM_MORPH_FRAMES * 2
               + window_module.ANIM_LOOP_FRAMES)
     for _ in range(warmup):                    # show every frame once: fill caches
         window.anim_tick()
diff --git a/window.py b/window.py
index fadcee5..13da23a 100644
--- a/window.py
+++ b/window.py
@@ -184,7 +184,8 @@ ORB_SIZE = 42
 MARK_SIZE = 34
 ANIM_MS = 50               # 20 fps: offsets 0.45/0.15/-0.15 s = 9/3/-3 frames
 ANIM_LOOP_FRAMES = 36      # bounce 0.9 s + halo 1.8 s = 36 frames, both periodic
-ANIM_MORPH_FRAMES = 9      # 0.45 s V -> bars
+ANIM_MORPH_FRAMES = 9      # 0.45 s V -> bars (and bars -> V on pause)
+MORPH_BEZIER = (0.4, 0.0, 0.2, 1.0)   # cubic-bezier(.4,0,.2,1)
 BAR_MIN = 0.35             # scaleY .35 to 1 around the bar's centre
 BAR_OFFSETS = (9, 3, -3)   # m1 +0.45 s, m2 +0.15 s, m3 -0.15 s
 HALO_MIN = 0.85            # scales .85 -> 1.25 while fading .5 -> 0
@@ -235,6 +236,36 @@ class _WindowImage(ctk.CTkImage):
                             self._scaled_dark_photo_images)
 
 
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
 def reduced_motion():
     """True when Windows animations are OFF (SPI_GETCLIENTAREAANIMATION)."""
     if not hasattr(ctypes, "windll"):
@@ -443,11 +474,13 @@ class StatusWindow:
         self._mark_stills = {}
         self._mark_loop = None
         self._mark_morph = None
+        self._mark_unmorph = None
         self._mark_image = None
         self._mark_kind = "off"
         self._anim_job = None
         self._anim_frames = None
         self._anim_index = 0
+        self._anim_mode = None       # "forward", "loop" or "reverse"
         self._theme_loaded = False      # the loaded theme was adopted once
         self.theme_message = ""         # a theme pick that could not be saved
         # The appearance mode must be set before a CTk root exists (CTk reads it
@@ -2474,21 +2507,32 @@ class StatusWindow:
 
         Hidden (withdrawn) carries _visible False; a minimise sets _minimised
         from the root's <Unmap>. Either way NO animation `after` job survives.
-        A pause/error immediately shows the still V (no timer at all). A CTk
-        root always has its own pending `after` job (AppearanceModeTracker), so
-        the animation is tracked by its OWN id (measured).
+        A visible pause plays the bars -> V morph, then the still V; an error
+        shows the still red V at once. A CTk root always has its own pending
+        `after` job (AppearanceModeTracker), so the animation is tracked by its
+        OWN id (measured).
         """
         self._assert_main_thread()
         if self._closed or self.mark_label is None:
             return
-        active = self._bounce_active() and not reduced_motion()
+        motion = not reduced_motion()
+        active = self._bounce_active() and motion
         if active:
             self._show_mark()
+            if self._anim_mode == "reverse":
+                self._cancel_animation()
             if self._anim_job is None:
                 self._start_animation()
-        else:
-            self._cancel_animation()
-            self._show_still()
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
 
     def _mark_pixel_size(self):
         """The frame's pixel side: the 42 px cell at the window's DPI scaling.
@@ -2510,6 +2554,7 @@ class StatusWindow:
             self._mark_stills = {}
             self._mark_loop = None
             self._mark_morph = None
+            self._mark_unmorph = None
             self._mark_scale = scaling
         return pixel, MARK_SIZE * pixel / ORB_SIZE
 
@@ -2559,34 +2604,58 @@ class StatusWindow:
             self._mark_loop = frames
         return self._mark_loop
 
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
     def _morph_images(self):
         """9 pre-rendered frames: the OFF V morphing into the ON bars."""
         if self._mark_morph is None:
-            pixel, mark_px = self._mark_canvas()
-            frames = []
-            for step in range(1, ANIM_MORPH_FRAMES + 1):
-                amount = step / ANIM_MORPH_FRAMES
-                strokes = []
-                for off, on in zip(icons.OFF_STROKES, icons.ON_STROKES):
-                    start = icons.scaled_strokes((off,), 1)[0]
-                    end = icons.scaled_strokes((on,), 1)[0]
-                    strokes.append(tuple(
-                        (a[0] + (b[0] - a[0]) * amount,
-                         a[1] + (b[1] - a[1]) * amount)
-                        for a, b in zip(start, end)))
-                colour = icons.blend(ui_theme.MARK_OFF, ui_theme.MARK_ON, amount)
-                frames.append(self._mark_photo(icons.draw_mark(
-                    pixel, mark_px, colour, tuple(strokes))))
-            self._mark_morph = frames
+            self._mark_morph = self._morph_frames(
+                icons.OFF_STROKES, icons.ON_STROKES,
+                ui_theme.MARK_OFF, ui_theme.MARK_ON)
         return self._mark_morph
 
+    def _unmorph_images(self):
+        """9 pre-rendered frames: the ON bars morphing back to the OFF V."""
+        if self._mark_unmorph is None:
+            self._mark_unmorph = self._morph_frames(
+                icons.ON_STROKES, icons.OFF_STROKES,
+                ui_theme.MARK_ON, ui_theme.MARK_OFF)
+        return self._mark_unmorph
+
     def _start_animation(self):
         self._assert_main_thread()
         self._anim_frames = self._morph_images()
+        self._anim_mode = "forward"
         self._anim_index = 0
         self._set_mark_image(self._anim_frames[0], "on")
         self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
 
+    def _start_reverse_morph(self):
+        """Pause: morph the bars back to the V, then show the still V."""
+        self._assert_main_thread()
+        self._anim_frames = self._unmorph_images()
+        self._anim_mode = "reverse"
+        self._anim_index = 0
+        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
+
     def anim_tick(self):
         """One animation frame (plain method: a test calls it, no Tk loop needed)."""
         self._assert_main_thread()
@@ -2598,16 +2667,37 @@ class StatusWindow:
                 self.root.after_cancel(pending)
             except Exception:               # noqa: BLE001 - this call IS that job
                 pass
+        if self._anim_mode == "reverse":
+            self._reverse_tick()
+            return
         if not self._bounce_active():
-            self._show_still()
+            # _sync_animation starts the reverse morph when paused visible.
+            self._sync_animation()
             return
         self._anim_index += 1
         if self._anim_index >= len(self._anim_frames):
             self._anim_frames = self._loop_images()
+            self._anim_mode = "loop"
             self._anim_index = 0
         self._set_mark_image(self._anim_frames[self._anim_index], "on")
         self._anim_job = self.root.after(ANIM_MS, self.anim_tick)
 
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
+
     def _cancel_animation(self):
         self._assert_main_thread()
         job, self._anim_job = self._anim_job, None
@@ -2618,6 +2708,7 @@ class StatusWindow:
                 pass
         self._anim_frames = None
         self._anim_index = 0
+        self._anim_mode = None
 
     def _show_still(self):
         """The state's still mark: green bars (on), grey V or red V (error)."""
```

## Gate 1 decision (Architect)

APPROVE — draw the mark at about 34 px inside the same 42 px header cell. The header height stays the same.

Notes for the builder (binding):
- Answer to the Investigator's question: draw the mark at about 34 px in the 42 px cell. The header height does not change. The halo scales from 0.85 to 1.25 of the mark size. The cell edge can clip the halo only where its alpha is near 0. State the final mark size and halo size in the result.
- `<Map>`/`<Unmap>` on the root also fire for child widgets, because the root is in every child's bindtags. Tab swaps and `grid_remove` cause these events. Only act when `event.widget is root`, or make `_sync_animation()` idempotent. Add a test: a tab switch while listening does not add a second animation job.
- Keep one animation job at most. Each arm cancels the earlier job id before it schedules a new one. Pin this with the job-id count (L59).
- DPI scaling: CTkImage resizes the PIL source to the scaled size. Make the pre-rendered frames at `42 × widget scaling`, so that a scaling above 1.0 does not blur them. Draw the frames once, lazily, at the first animation start, not in the window build. Report the one-off cost and the cost per frame.
- The morph goes in both directions. A pause during the bounce ends on the still V in no more than 9 frames. The error state shows a still red V (`#ef5d5d`) and has no timer.
- Read reduced motion once per arm, not once per tick. Test it with an injected value; the real SPI value is not used in the test.
- The exe/window .ico uses the ON mark (green bars). The tray uses ON = green bars, paused = grey V, error = red V, all still. The tooltip does not change.
- The self-test FAIL test injects a temporary app dir without `assets/`. It never moves or deletes the real `assets/` folder.
- Scope is unchanged from item.md.

Recommendation: Run the builder on this plan with the notes above.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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