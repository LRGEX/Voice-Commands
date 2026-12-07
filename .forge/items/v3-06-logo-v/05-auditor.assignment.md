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

## Builder diff (ceeffad7ebb368dd391b6e1a582c5657ea963fef..f8b9f8c80c404d012e4698929b7c277106ea066a)

```
diff --git a/icons.py b/icons.py
index dfb5edb..d2538cb 100644
--- a/icons.py
+++ b/icons.py
@@ -50,7 +50,7 @@ SUPERSAMPLE = 4                   # 4x mask, LANCZOS downscale: clean round caps
 
 OFF_COLOUR = "#8a9099"            # a mic off / paused: grey
 ON_COLOUR = "#3ddc84"             # listening: green
-OK = ON_COLOUR                    # the .exe / window icon uses the ON (ok) mark
+OK = ON_COLOUR                    # the .exe / window icon: the OK green
 ICO_SIZES = (16, 24, 32, 48, 64, 256)
 
 # ((x1, y1), (x2, y2)) per stroke, in viewBox units.
@@ -139,15 +139,18 @@ def draw_mark(canvas, mark_size, colour, strokes, halo=None,
     return image.resize((canvas, canvas), Image.LANCZOS)
 
 
-def mark(size, colour, on=False):
-    """The mark at `size` px in `colour`: ON bars or the OFF "V", RGBA."""
-    strokes = ON_STROKES if on else OFF_STROKES
-    return draw_mark(size, size, colour, strokes)
+def mark(size, colour):
+    """The OFF "V" mark at `size` px in `colour`, RGBA.
+
+    Every STATIC mark is the V (user I41/I42); the bars exist only in the
+    header animation, which draws them via `draw_mark` + `ON_STROKES`.
+    """
+    return draw_mark(size, size, colour, OFF_STROKES)
 
 
 def write_ico(path, colour=OK, sizes=ICO_SIZES):
     """Write the multi-size .ico (drawn at 256 px so every size is kept)."""
-    image = mark(max(sizes), colour, on=True)
+    image = mark(max(sizes), colour)
     image.save(os.fspath(path), format="ICO", sizes=[(size, size) for size in sizes])
     return os.fspath(path)
 
diff --git a/self_test.py b/self_test.py
index 5f4d72f..fd1c7f1 100644
--- a/self_test.py
+++ b/self_test.py
@@ -117,7 +117,7 @@ def _check_tray():
     from controller import STATE_LISTENING
     from tray import COLOURS, ICON_SIZE, icon_image
 
-    image = icon_image(COLOURS[STATE_LISTENING], on=True)
+    image = icon_image(COLOURS[STATE_LISTENING])
     if image.size != (ICON_SIZE, ICON_SIZE):
         raise RuntimeError(f"icon image is {image.size}, expected {ICON_SIZE}x{ICON_SIZE}")
     return f"pystray {ICON_SIZE}x{ICON_SIZE} icon image"
diff --git a/tests/test_logo_mark.py b/tests/test_logo_mark.py
index 1a0e11b..c1ead25 100644
--- a/tests/test_logo_mark.py
+++ b/tests/test_logo_mark.py
@@ -139,12 +139,14 @@ def assert_widget_shows_mark(window):
 
 # ---- the mark itself ------------------------------------------------------
 
-def test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark(tmp_path):
-    """REGRESSION: V3_05_TRAY_REG -- the tray ON image is the cut-out bars mark.
-
-    Pre-fix the tray image is the old badge with an opaque dark pill in the
-    centre, so the cut-out assertion fails (alpha 255, not 0) on the PRE-EXISTING
-    `tray.IMAGES` / `icons.mark` code path.
+def test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark(tmp_path):
+    """REGRESSION: V3_06_TRAY_REG -- every STATIC mark is the V (user I41/I42).
+
+    Pre-fix `tray.IMAGES["listening"]` and `icons.write_ico` draw the ON bars
+    (`mark(..., on=True)`), so the arm probes fail by assertion on the
+    PRE-EXISTING `tray.IMAGES` / `icons.write_ico` code path: both arms read
+    body (alpha 255), not a cut-out. Colour carries the state; the bars stay
+    only in the header animation.
     """
     icons = app_helpers.tray_module("icons")
     tray = app_helpers.tray_module("tray")
@@ -155,44 +157,62 @@ def test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark(tmp_path
     assert listening.size == paused.size == error.size == (64, 64)
     assert listening.mode == "RGBA"
 
-    # ON: the middle bar is CUT OUT of the square, the body is the state colour.
-    assert listening.getpixel(unit_point(64, 60, 60))[3] == 0
-    assert_body(listening.getpixel(unit_point(64, 16, 60)), MARK_ON)
-    # paused: the V leaves the centre solid; the dot (60, 88) is cut out and
-    # BOTH arms (46, 59) / (74, 59) are transparent cut-outs too.
-    assert_body(paused.getpixel(unit_point(64, 60, 60)), MARK_OFF)
-    for x in (46, 74):
-        assert paused.getpixel(unit_point(64, x, 59))[3] < 8, x
-    assert paused.getpixel(unit_point(64, 60, 88))[3] == 0
-    # error keeps the app's red meaning, as a V
-    assert_body(error.getpixel(unit_point(64, 60, 60)), MARK_ERROR)
-    for x in (46, 74):
-        assert error.getpixel(unit_point(64, x, 59))[3] < 8, x
-    assert error.getpixel(unit_point(64, 60, 88))[3] == 0
-
-    # The .ico is the ON mark at every ICO_SIZES size.
+    # All three states draw the SAME V: both arms and the dot are cut out of
+    # the square, the outer-bar slot (36, 60) and the centre (60, 60) stay
+    # body, and the body colour is the state's (green / grey / red).
+    for image, colour in ((listening, MARK_ON), (paused, MARK_OFF),
+                          (error, MARK_ERROR)):
+        for x in (46, 74):                       # BOTH V arms, y=59
+            assert image.getpixel(unit_point(64, x, 59))[3] < 8, (colour, x)
+        assert image.getpixel(unit_point(64, 60, 88))[3] == 0, colour   # the dot
+        # Where a bars mark cuts: the body must cover it (alpha is the
+        # discriminator there -- LANCZOS rings the RGB off the arm edge,
+        # measured +8 at (36, 60), so the colour pin sits at (31, 60)).
+        assert image.getpixel(unit_point(64, 36, 60))[3] >= 245, colour  # left bar
+        assert_body(image.getpixel(unit_point(64, 31, 60)), colour)     # left bar
+        assert_body(image.getpixel(unit_point(64, 60, 60)), colour)     # centre
+
+    # The .ico (exe / Start-menu / window icon): the V, green body.
     path = icons.write_ico(tmp_path / "voice-commands.ico")
     with Image.open(path) as handle:
         assert handle.ico.sizes() == {(size, size) for size in icons.ICO_SIZES}
+        large = handle.ico.getimage((256, 256))
+        for x in (46, 74):
+            assert large.getpixel(unit_point(256, x, 59))[3] < 8, (256, x)
+        assert large.getpixel(unit_point(256, 60, 88))[3] == 0          # the dot
+        assert_body(large.getpixel(unit_point(256, 36, 60)), MARK_ON)  # left bar
+        assert_body(large.getpixel(unit_point(256, 60, 60)), MARK_ON)   # centre
+        assert_body(large.getpixel(unit_point(256, 16, 60)), MARK_ON)   # body
+        # 24 px: LANCZOS ringing (measured) relaxes the arm cut to < 32, and
+        # 24 px is narrower than the dot, so only arms + one far body pixel.
+        small = handle.ico.getimage((24, 24))
+        for x in (46, 74):
+            assert small.getpixel(unit_point(24, x, 59))[3] < 32, (24, x)
+        assert_body(small.getpixel(unit_point(24, 16, 60)), MARK_ON)
 
 
 def test_the_mark_reads_the_same_at_24_and_256_px():
-    """The cut-outs survive LANCZOS: probe stroke centres and modal body pixels."""
+    """The V cut-outs survive LANCZOS: stroke centres and modal body pixels.
+
+    v3-06: every static mark is the V in its colour (the bars live only in
+    the header animation), so the green and the grey mark read the same shape.
+    """
     icons = app_helpers.tray_module("icons")
     for size in (24, 256):
-        on = icons.mark(size, icons.ON_COLOUR, on=True)
-        off = icons.mark(size, icons.OFF_COLOUR, on=False)
-        assert on.getpixel((0, 0))[3] == 0                 # transparent corner
-        assert on.getpixel(unit_point(size, 60, 60))[3] == 0   # middle bar cut
-        assert_body(on.getpixel(unit_point(size, 16, 60)), MARK_ON)
-        assert off.getpixel((0, 0))[3] == 0
-        assert_body(off.getpixel(unit_point(size, 16, 60)), MARK_OFF)
+        green = icons.mark(size, icons.ON_COLOUR)
+        grey = icons.mark(size, icons.OFF_COLOUR)
+        assert green.getpixel((0, 0))[3] == 0                 # transparent corner
+        assert_body(green.getpixel(unit_point(size, 16, 60)), MARK_ON)
+        assert grey.getpixel((0, 0))[3] == 0
+        assert_body(grey.getpixel(unit_point(size, 16, 60)), MARK_OFF)
         # both V arms are cut out, not only the dot: a dot-only OFF mark fails.
         for x in (46, 74):
-            assert off.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
+            assert green.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
+            assert grey.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
         if size == 256:
             # 24 px is narrower than the dot; 256 keeps the exact cut-out.
-            assert off.getpixel(unit_point(size, 60, 88))[3] == 0
+            assert green.getpixel(unit_point(size, 60, 88))[3] == 0
+            assert grey.getpixel(unit_point(size, 60, 88))[3] == 0
 
 
 # ---- the header animation -------------------------------------------------
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index ca371b0..c706d5e 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -447,7 +447,7 @@ def test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported(tmp_path, mo
 # ---- the logo -------------------------------------------------------------
 
 def test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes(tmp_path):
-    """icons.mark: RGBA, transparent corners, the V/bars cut-outs, six .ico sizes."""
+    """icons.mark: RGBA, transparent corners, the V cut-outs, six .ico sizes."""
     icons = app_helpers.tray_module("icons")
     tray = app_helpers.tray_module("tray")
 
@@ -461,11 +461,20 @@ def test_the_logo_draws_the_mark_e_and_the_ico_holds_six_sizes(tmp_path):
     for x in (25, 39):                                        # BOTH V arms
         assert off.getpixel((x, 31))[3] < 8, x
 
-    # A tuple colour works too (the tray passes RGBA tuples).
-    on = icons.mark(256, (61, 220, 132, 255), on=True)
-    assert on.size == (256, 256)
-    assert on.getpixel((128, 128))[3] == 0                    # middle bar: cut out
-    assert on.getpixel((round(16 * 256 / 120), 128)) == (61, 220, 132, 255)
+    # A tuple colour works too (the tray passes RGBA tuples): every static
+    # mark is the V (v3-06), never the bars.
+    green = icons.mark(256, (61, 220, 132, 255))
+    assert green.size == (256, 256)
+    for x in (46, 74):                                # BOTH V arms cut out
+        assert green.getpixel((round(x * 256 / 120),
+                               round(59 * 256 / 120)))[3] < 8, x
+    assert green.getpixel((128, 188))[3] == 0              # the dot: cut out
+    for x in (36, 60):                                # bar slot / centre: body
+        pixel = green.getpixel((round(x * 256 / 120), 128))
+        assert pixel[3] >= 245 and all(
+            abs(pixel[index] - (61, 220, 132)[index]) <= 3 for index in range(3)), \
+            (x, pixel)
+    assert green.getpixel((round(16 * 256 / 120), 128)) == (61, 220, 132, 255)
 
     # Pillow drops sizes larger than the source, so the .ico is drawn at 256.
     path = icons.write_ico(tmp_path / "voice-commands.ico")
diff --git a/tray.py b/tray.py
index 907d1c8..ec5bdb5 100644
--- a/tray.py
+++ b/tray.py
@@ -39,8 +39,9 @@ v0-05 hands them window/controller REQUESTS that only put something into a queue
 thread is done from this thread.
 
 Pillow images (the v3-05 "E . Solid key" mark, icons.py): the tray is always
-STILL -- green bars while listening, the grey V while paused, the red V on an
-error (user I35: the animation runs only in the window). No halo here.
+STILL -- the green V while listening, the grey V while paused, the red V on an
+error (user I41/I42: the bars belong only to the window's header animation).
+No halo here.
 """
 
 import threading
@@ -55,18 +56,18 @@ TITLE_MAX = 120          # szTip is 128 wide; leave room, never raise in the set
 READY_TIMEOUT = 2.0      # the stop budget when the loop has not come up yet
 # The mark's state colours (ui_theme MARK_*), theme-independent.
 COLOURS = {
-    STATE_LISTENING: (61, 220, 132, 255),    # MARK_ON: green bars
+    STATE_LISTENING: (61, 220, 132, 255),    # MARK_ON: green V
     STATE_PAUSED: (138, 144, 153, 255),      # MARK_OFF: grey V
     STATE_ERROR: (239, 93, 93, 255),         # MARK_ERROR: red V
 }
 
 
-def icon_image(colour, on=False):
-    """The mark in `colour` on a transparent 64x64 canvas (ON bars / OFF V)."""
-    return icons_module.mark(ICON_SIZE, colour, on=on)
+def icon_image(colour):
+    """The OFF "V" mark in `colour` on a transparent 64x64 canvas."""
+    return icons_module.mark(ICON_SIZE, colour)
 
 
-IMAGES = {state: icon_image(colour, on=(state == STATE_LISTENING))
+IMAGES = {state: icon_image(colour)
           for state, colour in COLOURS.items()}
```

## Gate 1 decision (Architect)

APPROVE — plan verified; 1-line re-scope to `self_test.py:120` approved

AMENDED SCOPE: `icons.py`, `tray.py`, `self_test.py` (line 120 only: remove `on=True` from the `icon_image` call), tests. The header animation, `window.py` and the build are unchanged.

Notes for the builder:
- Yes, delete `on=True` at `self_test.py:120` so `tray.icon_image` has no stale callers and `--self-test` / `tests/test_self_test.py` stay green.
- In `tests/test_logo_mark.py`, run the full V probe set (both arms `(46, 59)` & `(74, 59)`, dot `(60, 88)`, outer-bar `(36, 60)`, centre `(60, 60)`, and per-state body colour) across ALL three tray states (`listening`, `paused`, `error`), not only `listening`.
- For the `.ico` check: at 256 px assert both V arms, the V dot `(60, 88)`, outer-bar `(36, 60)`, centre `(60, 60)`, and green body; at 24 px use the investigator's measured LANCZOS tolerances (both arms `< 32`, body `(16, 60)`).
- State in the result which `on` parameters/kwargs were removed, include the `py -3 build_exe.py` + exe `--self-test` `RESULT ok` output, and include a `DOCS FOR ARCHITECT` note to update `CLAUDE.md:17` ("tray STILL: grey V paused / green bars listening" → green V listening / grey V paused / red V error).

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
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. A REG whose pre-fix
  failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05)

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