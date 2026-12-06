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

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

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

ITEM: v3-01-window-responsiveness-r (re-run of v3-01-window-responsiveness) — v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
PRE-FIX: escalated/v3-01-window-responsiveness
TIER: 2
KIND: code
risk: high
USER-SPEC: (folds: ledger I24 light-theme switch contrast, I25 slow theme switch) user 2026-12-06 I17 ("the new UI is perfect, although its responsiveness is somewhat lacking") + I22 ("v3.0 for now") + the user's report: "switching is kinda fine, clicking is fine, scrolling is slow, opening window from tray has visual white glitches and slow kinda". The design (design/ui-v2.html, I13) stays as it is: same look, same layout.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, on the installed 2.1.0):
1. Scrolling is slow. Each tab is a `ctk.CTkScrollableFrame` (`window.py:611` Activity, `:742` Commands, `:826`
   Settings); the Activity Recent list (up to 20 rows with chips) and the Commands cards are the long ones.
2. Opening the window from the tray (`window.py:457` `show()` → `root.deiconify()`) shows white areas for a moment
   (unpainted Tk/canvas backgrounds before CTk draws) and feels slow.
Tab switching and clicks are fine — do not regress them.

WANTED:
1. MEASURE first (investigator), on this PC, real CustomTkinter:
   - scroll: the Tk main-thread time per scroll step (`<MouseWheel>` event → idle) on each tab with realistic content
     (20 Recent rows; 6 command cards), and what CTk does per step (cite the installed
     customtkinter/windows/widgets/ctk_scrollable_frame.py lines: scroll increment, `_mouse_wheel_all`, canvas
     redraws). Say why it is slow: per-step cost, too small a scroll increment, or redraw of every child.
   - open: time from `show()` to the first fully painted frame, and which widgets are white first (root bg, canvas bg,
     titlebar). Cite the CTk/Tk lines (ctk_tk.py deiconify / titlebar code).
   Report numbers, not guesses.
2. FIX scrolling so it feels smooth: e.g. a larger, OS-like scroll step, cheaper rows (fewer nested CTk frames/canvases
   per row if a lighter widget gives the same look), no full re-layout per step. Same look.
3. FIX opening: no white flash (e.g. root/canvas backgrounds set to the theme colour before first map; show the window
   fully transparent, paint with `update_idletasks()`, then make it opaque; keep the built window and only deiconify),
   and faster to fully painted. Dark, light and system themes all without a flash.
4. Keep: tab switching and click behaviour, the 100 ms drain, the meter (v2-06), every existing test.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py` if needed, tests.

TESTS (real CustomTkinter on the main thread; all lessons):
- A window may be MAPPED in tests only when it is fully transparent (`-alpha 0`) AND placed off-screen, so nothing ever
  appears on the user's desktop; it is always destroyed afterwards. State how you check both before mapping.
- scroll: main-thread time per scroll step on the Recent list with 20 rows, before vs after (REGRESSION: the
  per-step cost or the step count to scroll the list must fail before the fix — choose the measurable the investigator
  proves is the cause; make it machine-independent, v3-00 style: compare against a baseline measured in the same run
  or count work (redraws/configure calls), not a fixed ms bound).
- open: the root and every scroll canvas have the theme background BEFORE the first map (dark + light) — read the
  real Tk `bg` values; the window is never opaque before its first idle paint (record the `-alpha` sequence).
- tab switch / clicks / meter / drain: existing tests stay green unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it). The Architect installs
only with the user's OK; the user judges the feel at checkpoint v3.CP.

FOLDED REQUIREMENTS (binding, same weight as the sections above; numbering continues them):
FOLD into v3-01 (user I24, 2026-12-06): "like it loads white and changes to dark when [opening], also light theme has the toggles colored, the button itself is white so it merges with the background"
Add to SYMPTOM:
3. Light theme: the CTkSwitch knob (white / design #c9ced8 off-knob on --surface-3) merges with the light card
   background, so a switch's state and position are hard to see. (The design CSS lines 66-70 have the same weakness in
   light mode: knob #c9ced8 on a light surface-3.)
Add to WANTED:
5. Switches readable in BOTH themes: measured WCAG non-text contrast >= 3:1 between the knob and its track, and
   between the OFF track and the card behind it, in dark AND light, on and off (compute from the real CTk widget
   colours read back from the widgets, L47). Keep the design's look otherwise (accent track when on); the smallest
   token change that reaches 3:1 (e.g. a darker light-theme off-track, or a knob border/shade). State the colours chosen.
Add to TESTS:
- switches: read the real `button_color`/`fg_color`/`progress_color` of every CTkSwitch in both themes and assert the
  contrast ratios >= 3:1 (REGRESSION: fails before the fix in light theme).
Add to SCOPE: `ui_theme.py` light tokens for the switch.

FOLD 2 into v3-01 (user I25, 2026-12-06): "switching themes is slow also"
Add to SYMPTOM:
4. Switching the theme (Settings → Appearance Dark/Light/System) is slow. CTk's `set_appearance_mode` redraws every
   widget; the app may also rebuild or re-key its own views (`_render_theme`) and saves settings + restarts the
   listener through the ONE apply path (window.py ~2680 `_start_apply(..., theme=...)`) — a listener restart for a
   theme change may be part of the delay.
Add to WANTED:
6. Measure the theme switch: total time, split into CTk redraw, app re-render, and the save/apply path (does a theme
   change restart the listener? if yes, it must not: a theme is a UI-only setting — save it without a listener
   restart, keeping the atomic save and the "never claims what the file does not hold" rule). Then make it faster.
Add to TESTS:
- a theme change saves settings.json and does NOT restart the listener (count listener starts; REGRESSION if the
  pre-fix restarts it); the switch is applied to every widget (existing theme tests stay green).

OUT OF SCOPE: recognition, listener, controller logic, the installer, the design itself (colours, layout, texts),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call (Tk
`wm attributes -alpha`: cite the Tk docs or tkinter source); only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a VISIBLE window, or touch the user's real app, settings, Run value or
install (L42, L46); the user's installed VoiceCommands.exe is running and holds the mutex — never start app.py or the
exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-01-window-responsiveness, escalated — 3 audit REJECTs (last: major — the CTk titlebar flag skips CTk's constructor withdraw, so StatusWindow maps an opaque on-screen window during _build (window.py:573) before its trailing withdraw() (window.py:400), flashing at startup and in every own-root test.)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-01-window-responsiveness/05-auditor.result.md, .forge/items/v3-01-window-responsiveness/06-auditor.result.md, .forge/items/v3-01-window-responsiveness/09-auditor.result.md, .forge/items/v3-01-window-responsiveness/10-auditor.result.md, .forge/items/v3-01-window-responsiveness/13-auditor.result.md, .forge/items/v3-01-window-responsiveness/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-01-window-responsiveness/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
The record code on `escalated/v3-01-window-responsiveness` (d59287c..9f4fc2a) fixed every round-1/round-2 major
(minimised-window restore, vacuous titlebar test, leaked `vcv-dispatch` thread). The builder MAY reuse it; the auditors
judge it fresh. Carry ALL Gate 1 notes of the original item (02-gate1.decision.md, notes 1-7 + amended scope).
Open findings of the last round (13/14-auditor.result.md) — fix each, with a test:
1. BLOCKER: `window.py:117` sets CTk's `_deactivate_windows_window_header_manipulation`, which also skips CTk's
   constructor withdraw; `_build()`'s `update_idletasks()` (`window.py:573`) then MAPS an opaque on-screen window
   before the trailing `withdraw()` (`window.py:400`): a startup flash, and every `own_root=True` test shows a window on
   the user's desktop. Fix: withdraw (and/or `-alpha 0`) the root BEFORE `_build()`; pin `root.winfo_ismapped() == 0`
   right after construction, for own-root and shared-root paths. REGRESSION: this pin fails on the record code.
2. minor: tests save `root.wm_geometry()` (raw px) and restore with `root.geometry(saved)`, which CTk re-scales ×1.25
   (`scaling_base_class.py:144-156`). Restore with the unscaled value (or `wm_geometry`) and assert the size round-trips.
3. minor: `show()`'s `try` wraps only `update()`; a raise in `deiconify()`/`lift()` leaves alpha 0. Put the whole
   sequence in the try and reset alpha 1 in `finally`; test it with a raising `deiconify`.
4. minor: `tests/test_window.py:483+` maps at alpha 0 but ends opaque off-screen: end every mapped test root withdrawn
   at alpha 0 (the item's mapping rule, letter and intent).
5. Report as a list: each finding above → the fix line(s) → the test name → its pre-fix failure mode.

## Builder diff (0d4945ef8a97067ffa12d1efb1c2fa5e7a9a9fe0..a22738caa71eeba5b2976538e5e697d5656f3df7)

```
diff --git a/controller.py b/controller.py
index 25d295d..6a6b4c7 100644
--- a/controller.py
+++ b/controller.py
@@ -111,6 +111,11 @@ class AppController:
         self.commands = ()
         self.settings = None         # the commands editor's base, loaded lazily
         self.settings_errors = []
+        # v3-01: the config the RUNNING run started with (never `self.settings`,
+        # which an apply overwrites even when its restart failed), and whether a
+        # failed restart is still waiting for a run to become free.
+        self._started_settings = None
+        self._restart_pending = False
         self.history = collections.deque(maxlen=HISTORY_SIZE)
         # "Start with Windows" (v1-03). Nothing is read here: refresh_autostart()
         # reads the Run key once the app starts, so building a controller never
@@ -313,6 +318,8 @@ class AppController:
             self.settings = config
             self.settings_errors = list(errors)
             self.sound_on_trigger = bool(config.sound_on_trigger)
+            self._started_settings = config
+            self._restart_pending = False
         thread.start()
         return True
 
@@ -331,7 +338,9 @@ class AppController:
         most one listener thread exists at any time.
         """
         with self._toggle_lock:
-            return self._stop_locked()
+            stopped = self._stop_locked()
+            self._restart_pending = False    # the user asked for paused
+        return stopped
 
     def _stop_locked(self):
         """stop_listener's body: the caller holds _toggle_lock."""
@@ -541,14 +550,28 @@ class AppController:
                 return self._model
             raise RuntimeError(f"{model_path}: {self._model_error}")
 
+    @staticmethod
+    def _restart_fields(config):
+        """What build_listener hands the run: commands, mic_device, model_path.
+
+        build_listener (controller.py:55-60) passes exactly those three to
+        Listener.__init__ (listener.py:248-258). A change to anything else
+        (theme, sound_on_trigger) is UI-only and must not stop/start the run.
+        """
+        if config is None:
+            return None
+        return (tuple(config.commands), config.mic_device, config.model_path)
+
     def apply_settings(self, new_settings):
         """Save the editor's settings and restart the listener with them.
 
-        (ok, message). One _toggle_lock section: save, then _stop_locked, then
-        _start_locked, so no other start/stop can interleave. A refused stop
-        keeps the old run registered and reports RESTART_MESSAGE: a second
-        listener would press the same hotkey twice. While paused the file is
-        saved and the next start uses it. _notify() runs after the lock (L19).
+        (ok, message). One _toggle_lock section: save, then (only when a field
+        the listener reads changed) _stop_locked + _start_locked, so no other
+        start/stop can interleave. A refused stop keeps the old run registered
+        and reports RESTART_MESSAGE: a second listener would press the same
+        hotkey twice. While paused the file is saved and the next start uses it;
+        a retry after a failed restart still starts once the old run is gone.
+        _notify() runs after the lock (L19).
         """
         with self._toggle_lock:
             if self._closed:
@@ -564,6 +587,10 @@ class AppController:
                 # keeps pressing the OLD hotkeys while the apply says success.
                 stale = (not listening and self._listener_thread is not None
                          and self._listener_thread.is_alive())
+                # Compare against what the RUNNING run started with: `settings`
+                # is overwritten below even when the restart then fails.
+                restart = (self._restart_fields(new_settings)
+                           != self._restart_fields(self._started_settings))
                 self.settings = new_settings
                 self.settings_errors = []
                 self.sound_on_trigger = bool(new_settings.sound_on_trigger)
@@ -571,10 +598,24 @@ class AppController:
                 # (gate: the Status tab agrees with the file after every apply).
                 self.commands = _command_rows(new_settings.commands)
             failed = False
-            if listening or stale:
+            if listening and restart:
+                if not self._stop_locked():
+                    self._restart_pending = True
+                    failed = True
+                elif not self._start_locked(new_settings):
+                    self._restart_pending = True
+                    failed = True
+            elif stale:
+                # Always stop a stale run, whatever the diff (gate 1 note 1).
                 if not self._stop_locked():
                     failed = True
-                elif listening and not self._start_locked(new_settings):
+                elif restart and self._restart_pending:
+                    if not self._start_locked(new_settings):
+                        failed = True
+            elif restart and self._restart_pending:
+                # The failed restart's run ended on its own: retrying the same
+                # settings must start a run, not claim what does not listen.
+                if not self._start_locked(new_settings):
                     failed = True
         self._notify()
         return (False, RESTART_MESSAGE) if failed else (True, None)
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 5848248..3489808 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -320,7 +320,10 @@ def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
         assert window.header_title.cget("text_color") == tokens.TEXT
         assert window.header_subtitle.cget("text_color") == tokens.MUTED
         assert window.header_subtitle.cget("font").cget("size") == tokens.FONT_SUB
-        assert window.listening_switch.cget("progress_color") == tokens.ACCENT
+        # v3-01 fold I24: the switch's ON track uses the readable SWITCH_ON
+        # token; ACCENT itself (buttons/text) is unchanged.
+        assert window.listening_switch.cget("progress_color") == tokens.SWITCH_ON
+        assert tokens.ACCENT == ("#4c9eff", "#4c9eff")
         assert window.theme_selector.cget("fg_color") == tokens.SURFACE_2
         assert window.theme_selector.cget("selected_color") == tokens.SURFACE_3
         assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
diff --git a/tests/test_window.py b/tests/test_window.py
index e2e4bba..f2cb695 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -480,16 +480,30 @@ def test_the_close_button_hides_the_window_and_keeps_listening(controller, windo
     window = windows(controller)
     assert controller.start_listener() is True
     assert app_helpers.wait_until(lambda: controller.listening)
-    window.show()
-    assert window.root.wm_state() != "withdrawn"
-
-    close_command = window.root.protocol("WM_DELETE_WINDOW")
-    assert close_command
-    window.root.tk.call(close_command)        # the window manager's close button
-
-    assert window.root.wm_state() == "withdrawn"
-    assert controller.listening is True
-    assert app_helpers.listener_threads() != [] or controller.listening
+    # v3-01 mapping rule: mapped off every monitor and fully transparent. The
+    # shared session root is restored afterwards, so later tests can still top
+    # it (it was left at alpha 0 / +32000+32000 before).
+    saved_geometry = window.root.wm_geometry()
+    try:
+        window.root.geometry("480x660+32000+32000")
+        window.root.attributes("-alpha", 0.0)
+        window.show()
+        assert window.root.wm_state() != "withdrawn"
+        assert window.root.winfo_x() >= window.root.winfo_screenwidth()
+
+        close_command = window.root.protocol("WM_DELETE_WINDOW")
+        assert close_command
+        window.root.tk.call(close_command)    # the window manager's close button
+
+        assert window.root.wm_state() == "withdrawn"
+        assert controller.listening is True
+        assert app_helpers.listener_threads() != [] or controller.listening
+    finally:
+        # Finding 2/4: RAW pixels back (CTk.geometry() re-scales) and end the
+        # mapped root withdrawn at alpha 0, as the v3-01 mapping rule requires.
+        window.root.wm_geometry(saved_geometry)
+        window.root.attributes("-alpha", 0.0)
+        window.root.withdraw()
     controller.exit()
 
 
diff --git a/tests/test_window_responsiveness.py b/tests/test_window_responsiveness.py
new file mode 100644
index 0000000..8cc792a
--- /dev/null
+++ b/tests/test_window_responsiveness.py
@@ -0,0 +1,918 @@
+"""Window responsiveness (v3-01): scroll step, flash-free open, switch contrast
+and a theme save that does not restart the listener.
+
+Real CustomTkinter on the pytest main thread. A window is MAPPED here only when
+it is FULLY TRANSPARENT and parked off every monitor: the test reads
+`root.attributes("-alpha")` (expected 0.0) and checks the wm geometry holds
+`+32000+32000` BEFORE `deiconify()`, then asserts `winfo_x() >= screenwidth`
+after mapping and withdraws the window again. Nothing can appear on the user's
+desktop.
+
+Each test reaches the code under change through modules that already exist
+before the fix (`window`, `widgets`, `ui_theme`, `controller`), so a defect
+shows as an assertion, never as a load error. The runner's REGRESSION for this
+re-run is `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap`: the
+CTk class flag that makes the theme switch fast also skips CTk's ONLY
+constructor withdraw (ctk_tk.py:276-290), so `iconbitmap` maps an opaque
+on-screen root during `_build()`. The record code reads `('normal', 0, 1.0)` at
+that call; the fix reads `('withdrawn', 0, ...)`. Other defects fail at the
+pre-fix commit too: the switch contrast (light knob/off 1.22, knob/on 2.75 in
+both modes), the theme save (listener factory count 1 -> 2) and the retry after
+a failed restart were measured there; the small-delta step (stock CTk drops a
+sub-notch delta) and `show()`'s missing transparent pre-paint (the old show()
+wrote no alpha) fail by construction, and a raise in `deiconify()`/`lift()`
+leaves the alpha at 0.0 instead of restoring 1.0.
+Tests that PIN behaviour that was already correct (the pre-map background, the
+visible-path show and the scroll step on the record code) pass before the fix
+by design; `test_geometry_restore_round_trips` cannot fail before the fix at all
+(its changed test file is copied onto the pre-fix tree) and its evidence is the
+600x825 -> 750x1031 measurement in the report.
+"""
+
+import ctypes
+import json
+import math
+import time
+import tkinter
+
+import customtkinter as ctk
+import pytest
+from customtkinter.windows import ctk_tk
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+write_settings = app_helpers.write_settings
+
+
+@pytest.fixture(scope="session")
+def shared_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    made.exit()
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+# ---- small helpers ---------------------------------------------------------
+
+def find_widgets(widget, kind):
+    """Every widget of `kind` below `widget` (CTk widgets are Tk children)."""
+    found = [widget] if isinstance(widget, kind) else []
+    for child in widget.winfo_children():
+        found.extend(find_widgets(child, kind))
+    return found
+
+
+def resolve(colour, mode):
+    """The real colour a CTk `(light, dark)` tuple takes in `mode`."""
+    if isinstance(colour, (tuple, list)):
+        return colour[0] if mode == "light" else colour[1]
+    return colour
+
+
+def _channel(value):
+    value = value / 255.0
+    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
+
+
+def luminance(hex_colour):
+    value = hex_colour.lstrip("#")
+    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
+    return (0.2126 * _channel(red) + 0.7152 * _channel(green)
+            + 0.0722 * _channel(blue))
+
+
+def contrast(first, second):
+    """WCAG 2.x contrast ratio (https://www.w3.org/TR/WCAG21/#dfn-contrast-ratio)."""
+    high, low = sorted((luminance(first), luminance(second)), reverse=True)
+    return (high + 0.05) / (low + 0.05)
+
+
+def tk_hex(widget, colour):
+    """A Tk colour name ("gray14") or hex, as #rrggbb, through Tk itself."""
+    try:
+        red, green, blue = widget.winfo_rgb(colour)
+    except tkinter.TclError:
+        return colour
+    return "#%02x%02x%02x" % (red // 257, green // 257, blue // 257)
+
+
+def background_behind(widget, mode):
+    """The first non-transparent `fg_color` above `widget` (its real backdrop)."""
+    node = getattr(widget, "master", None)
+    while node is not None:
+        try:
+            colour = node.cget("fg_color")
+        except Exception:                  # noqa: BLE001 - not every Tk widget has one
+            colour = None
+        if colour not in (None, "", "transparent"):
+            return tk_hex(node, resolve(colour, mode))
+        node = getattr(node, "master", None)
+    return None
+
+
+def map_hidden(window):
+    """Map a window fully transparent and off every monitor; check BOTH first."""
+    root = window.root
+    root.geometry("480x660+32000+32000")
+    root.attributes("-alpha", 0.0)
+    assert root.wm_state() == "withdrawn"
+    assert float(root.attributes("-alpha")) == 0.0
+    assert "+32000+32000" in root.wm_geometry()
+    root.deiconify()
+    root.update()
+    assert root.winfo_x() >= root.winfo_screenwidth()
+
+
+# ---- construction: the root is hidden BEFORE anything can map it ------------
+
+def test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap(
+        controller, shared_root, monkeypatch):
+    """REGRESSION: V3_01_CONSTRUCT_REG -- the root is withdrawn at iconbitmap.
+
+    The class flag `_deactivate_windows_window_header_manipulation` that makes
+    the theme switch cheap also skips CTk's ONLY constructor withdraw
+    (ctk_tk.py:276-290), so a fresh root is `normal`/alpha 1.0. The first call
+    that MAPS it is `root.iconbitmap(...)` (measured: ismapped 0 -> 1, state
+    stays "normal"); `_build()`'s update_idletasks (window.py:585) then paints
+    an opaque window on screen for ~0.58 s at startup. `iconbitmap` is replaced
+    here and calls no Tk, so NOTHING can map: the state recorded at that call
+    is the whole proof. Record code: ("normal", 0, "1.0"). Fix:
+    ("withdrawn", 0, ...) for a created AND a passed-in root.
+
+    tests/conftest.py replaces `customtkinter.CTk` with a retrying FACTORY, so
+    the module-level flag in window.py would land on that function, never on
+    the real class — the production condition (the class flag is already set
+    when the root is constructed) must be restored here; otherwise CTk's own
+    constructor withdraw hides the defect.
+    """
+    settings_module = app_helpers.tray_module("settings")
+    window_module = app_helpers.tray_module("window")
+    seen = []
+
+    def fake_iconbitmap(root, bitmap=None, default=None):
+        seen.append((root.wm_state(), root.winfo_ismapped(),
+                     str(root.attributes("-alpha"))))
+
+    monkeypatch.setattr(ctk_tk.CTk, "iconbitmap", fake_iconbitmap)
+    monkeypatch.setattr(
+        ctk_tk.CTk, "_deactivate_windows_window_header_manipulation", True)
+    saved_geometry = shared_root.wm_geometry()
+    made = []
+    try:
+        for mode in ("dark", "light"):
+            # Build under the requested mode: the constructor applies
+            # settings.DEFAULT_THEME before any saved theme is loaded.
+            monkeypatch.setattr(settings_module, "DEFAULT_THEME", mode)
+            for own_root in (True, False):
+                if not own_root:
+                    # A shared root that is already visible must be hidden by
+                    # the constructor too. MAPPED only transparent off-screen:
+                    # both are checked before deiconify (the mapping rule).
+                    shared_root.geometry("480x660+32000+32000")
+                    shared_root.attributes("-alpha", 0.0)
+                    assert float(shared_root.attributes("-alpha")) == 0.0
+                    assert "+32000+32000" in shared_root.wm_geometry()
+                    shared_root.deiconify()
+                    shared_root.update()
+                    assert shared_root.wm_state() == "normal"
+                    assert shared_root.winfo_x() >= shared_root.winfo_screenwidth()
+                built = window_module.StatusWindow(
+                    controller, root=None if own_root else shared_root)
+                made.append((built, own_root))
+                state, ismapped, alpha = seen[-1]
+                assert built.current_theme == mode
+                assert (state, ismapped) == ("withdrawn", 0), (
+                    mode, own_root, seen[-1])
+                assert built.root.wm_state() == "withdrawn", (mode, own_root)
+    finally:
+        for built, own_root in made:
+            if own_root:
+                built.close()
+            else:
+                app_helpers.discard_window(built, shared_root)
+        shared_root.withdraw()
+        shared_root.wm_geometry(saved_geometry)
+        shared_root.attributes("-alpha", 0.0)
+        ctk.set_appearance_mode("dark")
+
+
+# ---- the regression: one wheel notch must move the list like Windows ---------
+
+def test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines(controller, windows):
+    """REGRESSION: V3_01_SCROLL_REG -- a Windows notch moves >= 40 px.
+
+    CustomTkinter 6.0.0 pins `yscrollincrement=1` (px) and its
+    `_mouse_wheel_all` scrolls `-int(delta / 6)` = 20 units for a 120-delta
+    notch (customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278). The
+    20-row Recent list is 1606 px tall: 50 notches to the bottom. The measure
+    here is the distance per notch and the notches to the bottom, both machine
+    independent (they scale with the list's own pixel height).
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    with controller._run_lock:
+        for index in range(21):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+    window.drain()
+    try:
+        map_hidden(window)
+        scrollers = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
+        assert len(scrollers) == 1, scrollers
+        canvas = scrollers[0]._parent_canvas
+        box = canvas.bbox("all")
+        assert box is not None
+        content = box[3]
+        view = canvas.winfo_height()
+        assert content > view, (content, view)
+
+        before = canvas.yview()[0]
+        canvas.event_generate("<MouseWheel>", delta=-120, when="now")
+        root.update()
+        after = canvas.yview()[0]
+        moved = (after - before) * content
+        assert moved >= 40, f"one notch moved {moved:.1f} px of content"
+
+        remaining = content - view
+        notches = math.ceil(remaining / moved)
+        assert notches <= 25, f"the Recent list needs {notches} notches"
+    finally:
+        window.hide()
+        # Finding 2/4: restore the RAW pixels (CTk.geometry() re-scales them,
+        # measured 600x825 -> 750x1031) and end the mapped root withdrawn at
+        # alpha 0, as the mapping rule requires.
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+
+def test_every_tab_wheel_step_is_os_like(tmp_path, model, windows):
+    """The same 48 px step on all three tabs, not only the Recent list.
+
+    Each scroller gets a tall filler so it really overflows at 480x660; one
+    notch must then move >= 40 px of content on Activity, Commands and Settings.
+    """
+    window_module = app_helpers.tray_module("window")
+    commands = [{"phrase": f"phrase number {index}", "hotkey": "alt+f9",
+                 "min_confidence": 0.9, "cooldown_sec": 3}
+                for index in range(6)]
+    path = write_settings(tmp_path / "settings.json", commands)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller, own_root=True)
+    root = window.root
+    try:
+        for index in range(21):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+        window.drain()
+        scrollers = (find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.commands_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.settings_tab, ctk.CTkScrollableFrame))
+        assert len(scrollers) == 3, scrollers
+        for scroller in scrollers:
+            tall = ctk.CTkFrame(scroller, width=10, height=1200,
+                                fg_color="transparent")
+            tall.grid(row=100, column=0, sticky="ew")
+        map_hidden(window)
+        measured = 0
+        for tab, attribute in ((window_module.ACTIVITY_TAB, "activity_tab"),
+                               (window_module.COMMANDS_TAB, "commands_tab"),
+                               (window_module.SETTINGS_TAB, "settings_tab")):
+            window.tabs.set(tab, from_button_callback=True)
+            root.update()
+            scroller = find_widgets(getattr(window, attribute),
+                                    ctk.CTkScrollableFrame)[0]
+            canvas = scroller._parent_canvas
+            content = canvas.bbox("all")[3]
+            view = canvas.winfo_height()
+            assert content > view, (tab, content, view)
+            before = canvas.yview()[0]
+            canvas.event_generate("<MouseWheel>", delta=-120, when="now")
+            root.update()
+            moved = (canvas.yview()[0] - before) * content
+            assert moved >= 40, f"{tab}: one notch moved {moved:.1f} px"
+            measured += 1
+        assert measured == 3
+    finally:
+        window.close()
+        controller.exit()
+        ctk.set_appearance_mode("dark")
+
+
+def test_a_small_wheel_delta_is_not_dropped(controller, windows):
+    """120 one-unit wheel reports move the same 48 px as one notch.
+
+    CTk's own handler floors a sub-6 delta report to 0 px and the first fix
+    floored anything below 3 delta units (`int(delta / 120 * 48)`), so a
+    high-resolution wheel moved at a fraction of the intended step; the fix
+    accumulates the remainder. Pre-fix this moves 0 px.
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    with controller._run_lock:
+        for index in range(21):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+    window.drain()
+    try:
+        map_hidden(window)
+        scroller = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)[0]
+        canvas = scroller._parent_canvas
+        content = canvas.bbox("all")[3]
+        before = canvas.yview()[0]
+        for _ in range(120):
+            canvas.event_generate("<MouseWheel>", delta=-1, when="now")
+        root.update()
+        moved = (canvas.yview()[0] - before) * content
+        assert moved >= 40, f"120 one-unit reports moved {moved:.1f} px of content"
+    finally:
+        window.hide()
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+
+# ---- opening from the tray: transparent until the first paint ----------------
+
+def test_show_is_transparent_until_the_first_paint(controller, windows):
+    """show(): alpha 0 -> deiconify -> paint -> alpha 1, and only when withdrawn.
+
+    Tk's `wm attributes -alpha` is the per-toplevel opacity attribute
+    (tkinter source `wm_attributes`, C:\\Program Files\\Python312\\Lib\\tkinter\\
+    __init__.py:2033-2054; Tk 8.6 `wm` manual, "-alpha"). The wrapper records
+    every requested value but forwards 0.0, so the mapped window stays fully
+    transparent as well as off-screen (the mapping rule above).
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    root.geometry("480x660+32000+32000")
+    root.attributes("-alpha", 0.0)
+    assert root.wm_state() == "withdrawn"
+    assert float(root.attributes("-alpha")) == 0.0
+    assert "+32000+32000" in root.wm_geometry()
+
+    events = []
+    original_attributes = root.attributes
+    original_deiconify = root.deiconify
+    original_update = root.update
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            events.append(("alpha", float(args[1])))
+            return original_attributes("-alpha", 0.0)   # keep it transparent
+        return original_attributes(*args)
+
+    def deiconify(*args, **kwargs):
+        events.append(("deiconify",))
+        return original_deiconify(*args, **kwargs)
+
+    def update(*args, **kwargs):
+        events.append(("update",))
+        return original_update(*args, **kwargs)
+
+    root.attributes = attributes
+    root.deiconify = deiconify
+    root.update = update
+    try:
+        window.show()
+        assert root.winfo_x() >= root.winfo_screenwidth()
+    finally:
+        root.attributes = original_attributes
+        root.deiconify = original_deiconify
+        root.update = original_update
+        window.hide()
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+    assert ("alpha", 0.0) in events
+    assert ("deiconify",) in events
+    assert ("update",) in events
+    assert ("alpha", 1.0) in events
+    assert (events.index(("alpha", 0.0)) < events.index(("deiconify",))
+            < events.index(("update",)) < events.index(("alpha", 1.0)))
+
+
+def test_show_of_a_visible_window_only_lifts_it(controller, windows):
+    """An already visible window must not blink: no alpha write, lift only.
+
+    The window is first mapped transparent and off every monitor (map_hidden),
+    so it stays invisible while `show()` takes the visible branch.
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    map_hidden(window)
+    events = []
+    original_attributes = root.attributes
+    original_lift = root.lift
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            events.append(("alpha", args[1]))
+        return original_attributes(*args)
+
+    def lift(*args, **kwargs):
+        events.append(("lift",))
+        return original_lift(*args, **kwargs)
+
+    root.attributes = attributes
+    root.lift = lift
+    try:
+        window.show()
+        assert root.wm_state() == "normal"
+        assert root.winfo_x() >= root.winfo_screenwidth()
+    finally:
+        root.attributes = original_attributes
+        root.lift = original_lift
+        window.hide()
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+    assert events == [("lift",)], events
+
+
+def test_show_restores_a_minimised_window(controller, windows):
+    """A minimised window is deiconified again, transparent and off-screen.
+
+    `lift()` alone leaves an iconic window iconic (measured on this PC); the
+    pre-fix show() always deiconified, so a state branch that treats "iconic" as
+    visible is a regression. The alpha writes are recorded but forwarded as 0.0,
+    so the mapped window stays fully transparent as well as off-screen.
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    map_hidden(window)
+    events = []
+    original_attributes = root.attributes
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            events.append(("alpha", float(args[1])))
+            return original_attributes("-alpha", 0.0)
+        return original_attributes(*args)
+
+    try:
+        root.iconify()
+        root.update()
+        assert root.wm_state() == "iconic"
+        root.attributes = attributes
+        window.show()
+        root.attributes = original_attributes
+        assert root.wm_state() == "normal"
+        assert root.winfo_x() >= root.winfo_screenwidth()
+        assert events[0] == ("alpha", 0.0), events
+        assert ("alpha", 1.0) in events, events
+    finally:
+        root.attributes = original_attributes
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+def test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises(
+        controller, windows):
+    """REGRESSION: V3_01_SHOW_REG -- a raise in deiconify() leaves alpha 1.0.
+
+    The record show() wrapped only `root.update()` in try/finally; the alpha 0
+    write and `deiconify()`/`lift()` sat BEFORE it, so a raise there left the
+    window at alpha 0. A later show() takes the visible branch and never
+    restores it: the window stays invisible until restart. The whole
+    map/paint sequence is in the try now and the finally writes 1.0. Record
+    code: alpha stays 0.0. The window never maps (deiconify raises first), so
+    nothing appears on the desktop.
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    root.geometry("480x660+32000+32000")
+    root.attributes("-alpha", 0.0)
+    assert root.wm_state() == "withdrawn"
+    assert float(root.attributes("-alpha")) == 0.0
+    assert "+32000+32000" in root.wm_geometry()
+    original_deiconify = root.deiconify
+
+    def raising_deiconify(*args, **kwargs):
+        raise RuntimeError("deiconify failed")
+
+    root.deiconify = raising_deiconify
+    try:
+        with pytest.raises(RuntimeError):
+            window.show()
+        assert float(root.attributes("-alpha")) == 1.0
+        assert root.wm_state() == "withdrawn"
+    finally:
+        root.deiconify = original_deiconify
+        window.hide()
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+
+def test_geometry_restore_round_trips(controller, windows):
+    """Finding 2: restore with wm_geometry(), NOT CTk.geometry().
+
+    `wm_geometry()` returns RAW pixels; `CTk.geometry(saved)` feeds them
+    through `_apply_geometry_scaling` again (scaling_base_class.py:144-156:
+    measured 600x825 -> 750x1031 at 1.25), so the 5 restore sites in this file
+    and the one in test_window.py use `wm_geometry()`. This test cannot fail at
+    the pre-fix commit (the changed test files are copied there): its evidence
+    is that measurement, not a pre-fix red.
+    """
+    window = windows(controller)
+    root = window.root
+    original = root.wm_geometry()
+    try:
+        map_hidden(window)       # Tk reports a requested size only once mapped
+        root.wm_geometry("600x825+32000+32000")
+        root.update_idletasks()
+        saved = root.wm_geometry()
+        assert saved.split("+")[0] == "600x825", saved
+        root.wm_geometry("100x100+32000+32000")
+        root.update_idletasks()
+        root.wm_geometry(saved)
+        root.update_idletasks()
+        assert root.wm_geometry() == saved
+        root.geometry(saved)
+        root.update_idletasks()
+        assert root.wm_geometry() == root._apply_geometry_scaling(saved)
+    finally:
+        window.hide()
+        root.wm_geometry(original)
+        root.attributes("-alpha", 0.0)
+
+
+def test_the_titlebar_keeps_the_theme_after_the_first_map(controller, windows):
+    """Gate 1 note 3: the DWM write on a withdrawn root survives show().
+
+    Measured on this PC: attribute 20 reads back 1 (dark) / 0 (light) both
+    before and after the first map, with and without a re-apply, so show()
+    does not rewrite it. The window is mapped off every monitor and its alpha
+    writes are forwarded as 0.0 (fully transparent), per the mapping rule.
+    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
+
+    def titlebar():
+        value = ctypes.c_int(-1)
+        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
+            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
+            ctypes.sizeof(value))
+        return result, value.value
+
+    original_attributes = root.attributes
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            return original_attributes("-alpha", 0.0)   # stay transparent
+        return original_attributes(*args)
+
+    try:
+        for mode, expected in (("dark", 1), ("light", 0)):
+            window.apply_theme(mode)
+            assert titlebar() == (0, expected), (mode, "before the map")
+            root.geometry("480x660+32000+32000")
+            root.attributes("-alpha", 0.0)
+            assert root.wm_state() == "withdrawn"
+            assert float(root.attributes("-alpha")) == 0.0
+            assert "+32000+32000" in root.wm_geometry()
+            root.attributes = attributes
+            window.show()
+            root.attributes = original_attributes
+            assert root.wm_state() == "normal"
+            assert root.winfo_x() >= root.winfo_screenwidth()
+            assert titlebar() == (0, expected), (mode, "after the map")
+            window.hide()
+    finally:
+        root.attributes = original_attributes
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+def test_root_and_every_scroll_canvas_are_theme_coloured_before_first_map(
+        controller, windows):
+    """The real Tk `bg` of the root and all three scroll canvases, dark + light.
+
+    Read from the widgets while the root is still WITHDRAWN (never mapped), so
+    no unpainted default background can show through. This pins behaviour that
+    already passes; it fails only if a later change regresses the theme bg.
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller, own_root=True)
+    root = window.root
+    try:
+        assert root.wm_state() == "withdrawn"
+        scrollers = (find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.commands_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.settings_tab, ctk.CTkScrollableFrame))
+        assert len(scrollers) == 3, scrollers
+        for mode, index in (("dark", 1), ("light", 0)):
+            window.apply_theme(mode)
+            root.update_idletasks()
+            expected = ui_theme.WIN[index]
+            assert str(root.cget("bg")).lower() == expected, mode
+            for scroller in scrollers:
+                canvas_bg = scroller._parent_canvas.cget("bg")
+                assert str(canvas_bg).lower() == expected, (mode, canvas_bg)
+            assert root.wm_state() == "withdrawn"
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+# ---- switches readable in both themes ---------------------------------------
+
+def test_switches_keep_3_to_1_contrast_in_both_themes(controller, windows):
+    """(fold I24): knob/off, knob/on and off/backdrop are all >= 3:1 in both.
+
+    The colours are the real ones CTk returns from `button_color`, `fg_color`
+    and `progress_color`; they are resolved for the mode actually applied, and
+    the backdrop is the first opaque `fg_color` above each switch (the card, or
+    the window colour behind the header switch). Pre-fix the light knob is
+    #ffffff on a #e6e9ee off track -> 1.22:1.
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller, own_root=True)
+    try:
+        switches = find_widgets(window.root, ctk.CTkSwitch)
+        assert len(switches) == 3, switches
+        for mode in ("dark", "light"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            for switch in switches:
+                knob = resolve(switch.cget("button_color"), mode)
+                off = resolve(switch.cget("fg_color"), mode)
+                on = resolve(switch.cget("progress_color"), mode)
+                behind = background_behind(switch, mode)
+                assert knob and off and on and behind, (mode, switch)
+                assert contrast(knob, off) >= 3.0, (
+                    mode, switch, knob, off, contrast(knob, off))
+                assert contrast(knob, on) >= 3.0, (
+                    mode, switch, knob, on, contrast(knob, on))
+                assert contrast(off, behind) >= 3.0, (
+                    mode, switch, off, behind, contrast(off, behind))
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+def test_the_switch_tokens_are_the_real_widget_colours(controller, windows):
+    """L47: the switch tokens are pinned by MEASURING the real CTk widgets.
+
+    Every one of the three switches must carry SWITCH_OFF / SWITCH_ON in both
+    modes (the knob stays the design's white); the accent itself is unchanged
+    and is pinned by test_ui_shell.py.
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller, own_root=True)
+    try:
+        switches = find_widgets(window.root, ctk.CTkSwitch)
+        assert len(switches) == 3, switches
+        switch_off = getattr(ui_theme, "SWITCH_OFF", None)
+        switch_on = getattr(ui_theme, "SWITCH_ON", None)
+        assert switch_off is not None and switch_on is not None, (
+            "the switch tokens are not built yet")
+        for mode in ("dark", "light"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            off = resolve(switch_off, mode)
+            on = resolve(switch_on, mode)
+            for switch in switches:
+                assert resolve(switch.cget("fg_color"), mode) == off, (mode, off)
+                assert resolve(switch.cget("progress_color"), mode) == on, (mode, on)
+        assert switch_on == ui_theme.ACCENT_2
+        assert switch_off != ui_theme.SURFACE_3
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+def test_a_theme_change_never_withdraws_or_redeiconifies_the_window(
+        controller, windows):
+    """Gate 1 note 5: DWM attribute 20 reads back 1 (dark) / 0 (light), and no
+    Tk-level withdraw/deiconify runs on the way.
+
+    The class flag stops CTk withdrawing the root on an appearance change
+    (ctk_tk.py:276-331), so the window's own DwmSetWindowAttribute call keeps
+    the titlebar correct. DwmGetWindowAttribute reads the value back on the
+    real HWND. The calls are recorded at the Tk layer (`tkinter.Wm.withdraw` /
+    `deiconify`), because CTk bypasses a Tk-instance patch with
+    `super().withdraw()` and `self.state(...)` (ctk_tk.py:284-325). Patching an
+    instance method would not see the 561 -> 187 ms withdraw this pins out.
+    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
+    calls = []
+    original_deiconify = tkinter.Wm.deiconify
+    original_withdraw = tkinter.Wm.withdraw
+
+    def deiconify(widget, *args, **kwargs):
+        if widget is root:
+            calls.append("deiconify")
+        return original_deiconify(widget, *args, **kwargs)
+
+    def withdraw(widget, *args, **kwargs):
+        if widget is root:
+            calls.append("withdraw")
+        return original_withdraw(widget, *args, **kwargs)
+
+    def titlebar():
+        value = ctypes.c_int(-1)
+        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
+            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
+            ctypes.sizeof(value))
+        return result, value.value
+
+    tkinter.Wm.deiconify = deiconify
+    tkinter.Wm.withdraw = withdraw
+    try:
+        for mode, expected in (("light", 0), ("dark", 1), ("light", 0)):
+            window.apply_theme(mode)
+            assert titlebar() == (0, expected), mode
+    finally:
+        tkinter.Wm.deiconify = original_deiconify
+        tkinter.Wm.withdraw = original_withdraw
+        window.close()
+        ctk.set_appearance_mode("dark")
+    assert calls == [], calls
+
+
+def test_a_system_theme_change_still_recolours_the_titlebar(controller,
+                                                           windows):
+    """The class flag must not lose the titlebar on a live OS theme change.
+
+    In "system" mode the appearance tracker calls the root's
+    `_set_appearance_mode` (ctk_tk.py:333-337); with the flag set, CTk's own
+    body is skipped, so the window routes that call to its DWM write. Driving
+    the root callback directly is exactly the path the tracker uses.
+    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
+
+    def titlebar():
+        value = ctypes.c_int(-1)
+        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
+            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
+            ctypes.sizeof(value))
+        return result, value.value
+
+    try:
+        window.apply_theme("system")
+        for resolved, expected in (("Dark", 1), ("Light", 0), ("Dark", 1)):
+            root._set_appearance_mode(resolved)    # the tracker's callback
+            assert titlebar() == (0, expected), resolved
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+# ---- a theme change never restarts the listener ----------------------------
+
+def test_a_theme_change_saves_the_file_and_starts_no_listener(tmp_path, model,
+                                                            windows):
+    """(fold I25): the theme is UI-only, so the run keeps running.
+
+    Pre-fix `controller.apply_settings` stops and starts the listener for every
+    save, including this one: the factory count goes 1 -> 2.
+    """
+    import listener
+
+    controller_module = app_helpers.tray_module("controller")
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    starts = []
+
+    def factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(events=events, stop_event=stop_event,
+                                 send_key=app_helpers.Sender(),
+                                 audio_source=app_helpers.never_ending_audio(),
+                                 model=model, commands=config.commands,
+                                 mic_device=config.mic_device)
+
+    controller = controller_module.AppController(settings_path=path,
+                                                 listener_factory=factory)
+    controller.use_model(model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(starts) == 1
+
+        window.tabs.set("Settings", from_button_callback=True)
+        window.theme_selector.set("Light", from_button_callback=True)
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
+        assert len(starts) == 1, "a theme change restarted the listener"
+        assert controller.listening is True
+        # A refused save/restart writes the file and keeps starts == 1 while the
+        # window shows RESTART_MESSAGE: the apply's own result must be clean too.
+        assert window.apply_message == "", window.apply_message
+    finally:
+        controller.exit()
+        ctk.set_appearance_mode("dark")
+
+
+# ---- a failed restart is retried, not reported as success -------------------
+
+def test_a_retry_after_a_failed_restart_still_starts_the_run(tmp_path, model):
+    """Gate 1 note 1: the baseline is the settings the RUNNING run started with.
+
+    First apply: the stop misses its budget, so nothing restarts and the old
+    run lives on. It ends on its own; the same settings applied again must
+    start a run, not report success while nothing listens.
+    """
+    controller_module = app_helpers.tray_module("controller")
+    import settings
+
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_stuck_controller(path)
+    controller.use_model(model)
+    wanted = settings.Settings(
+        commands=[settings.Command(phrase=PHRASE, hotkey="ctrl+f2",
+                                   min_confidence=0.9, cooldown_sec=3)])
+    try:
+        assert controller.start_listener() is True
+        ok, message = controller.apply_settings(wanted)
+        assert ok is False
+        assert message == controller_module.RESTART_MESSAGE
+        assert controller.listening is False
+
+        thread = controller._listener_thread
+        for stuck in controller.stuck_listeners:
+            stuck.release.set()
+        assert app_helpers.wait_until(lambda: not thread.is_alive())
+
+        ok, message = controller.apply_settings(wanted)
+        assert (ok, message) == (True, None)
+        assert controller.listening is True
+        assert len(app_helpers.listener_threads()) == 1
+    finally:
+        app_helpers.release_stuck(controller)
+        controller.exit()
+
+
+# ---- the 100 ms drain neither re-enters nor re-arms twice -------------------
+
+def test_a_drain_inside_a_drain_keeps_exactly_one_100ms_rearm(controller, windows):
+    """show() calls root.update() from inside drain(); the chain stays single.
+
+    A re-entrant drain would consume the same queue and arm a SECOND 100 ms
+    job (two chains forever). This pins one re-arm per drain and the unchanged
+    drain_ms.
+    """
+    window = windows(controller)
+    window._running = True
+    window._dirty = True
+    delays = []
+    original_after = window.root.after
+
+    def recording_after(milliseconds, function=None, *args):
+        if function is not None or args:
+            delays.append(milliseconds)
+        return original_after(milliseconds, function, *args)
+
+    calls = []
+    original_render = window._render
+
+    def render():
+        calls.append(1)
+        if len(calls) == 1:
+            window.drain()             # the nested call a paint could make
+        original_render()
+
+    window.root.after = recording_after
+    window._render = render
+    try:
+        window.drain()
+    finally:
+        window.root.after = original_after
+        window._render = original_render
+        window._running = False
+
+    assert delays == [window.drain_ms], delays
diff --git a/ui_theme.py b/ui_theme.py
index 3a5d434..74a5082 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -38,6 +38,13 @@ MUTED = ("#5d6573", "#9ba2ae")
 FAINT = ("#8a919c", "#6b7280")
 ACCENT = ("#4c9eff", "#4c9eff")
 ACCENT_2 = ("#3a86e8", "#3a86e8")
+# Switch tracks (v3-01, user I24): the design's white knob on surface-3 is only
+# 1.22:1 against a light card. These tracks keep the white knob and the accent
+# on-state and reach WCAG's 3:1 non-text minimum in BOTH modes (measured from
+# the real widgets: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on
+# 3.65; dark knob/off 4.83, off/card 3.41, off/win 3.71, knob/on 3.65).
+SWITCH_OFF = ("#7c8494", "#6b7280")
+SWITCH_ON = ACCENT_2
 OK = ("#35c97a", "#35c97a")
 WARN = ("#f2b13e", "#f2b13e")
 BAD = ("#ef5d5d", "#ef5d5d")
diff --git a/widgets.py b/widgets.py
index 76b12dc..d72186e 100644
--- a/widgets.py
+++ b/widgets.py
@@ -11,6 +11,8 @@ Space/Enter/Tab/Esc get their names, a single letter is uppercased and `f1`-`f12
 become `F1`-`F12`; anything else is shown as written.
 """
 
+import sys
+
 import customtkinter as ctk
 
 import ui_theme
@@ -161,3 +163,43 @@ def chip(parent, text, token):
                         fg_color=ui_theme.CHIP_BG[token],
                         text_color=ui_theme.TOKENS[token],
                         font=ui_theme.font(11, "bold"))
+
+
+# A Windows wheel notch reports delta 120; CustomTkinter's own handler turns it
+# into `-int(delta / 6)` = 20 px because it pins `yscrollincrement=1`
+# (customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278). Windows moves
+# three lines per notch; 48 px keeps CTk's canvas and only widens that step.
+# Measured on the 1606 px Recent list: 20 px/notch = 50 notches, 48 px = 21.
+SCROLL_STEP_PX = 48
+
+
+class ScrollFrame(ctk.CTkScrollableFrame):
+    """A CTkScrollableFrame whose Windows wheel step is an OS-like 3 lines."""
+
+    def __init__(self, *args, **kwargs):
+        super().__init__(*args, **kwargs)
+        # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
+        # `int(delta / 6)` throws those away entirely.
+        self._wheel_remainder = 0
+
+    def _mouse_wheel_all(self, event):
+        if not sys.platform.startswith("win"):
+            super()._mouse_wheel_all(event)
+            return
+        if not self._check_if_valid_scroll(event.widget):
+            return
+        # Keep the part of a notch that is not yet a whole pixel step, and start
+        # a new direction from zero so a leftover never reverses the first notch.
+        if self._wheel_remainder and (event.delta > 0) != (self._wheel_remainder > 0):
+            self._wheel_remainder = 0
+        self._wheel_remainder += event.delta
+        step = -int(self._wheel_remainder / 120 * SCROLL_STEP_PX)
+        if not step:
+            return
+        self._wheel_remainder -= -step * 120 / SCROLL_STEP_PX
+        canvas = self._parent_canvas
+        if self._shift_pressed:
+            if canvas.xview() != (0.0, 1.0):
+                canvas.xview("scroll", step, "units")
+        elif canvas.yview() != (0.0, 1.0):
+            canvas.yview("scroll", step, "units")
diff --git a/window.py b/window.py
index db266f2..08a4178 100644
--- a/window.py
+++ b/window.py
@@ -87,10 +87,12 @@ The v2 shell (v2-01), MEASURED in the same CustomTkinter 6.0.0:
     by ITS job id, never by "after info is empty".
 """
 
+import ctypes
 import gc
 import math
 import os
 import queue
+import sys
 import threading
 import time
 import tkinter
@@ -107,6 +109,13 @@ import widgets
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 from listener import input_device_names, resolve_model_path, unknown_words
 
+# v3-01: CTk's appearance switch withdraws and re-deiconifies the ROOT
+# (ctk_tk.py:276-331). The flag is a CLASS attribute read by that method, so it
+# is set before the first CTk root exists: app.py imports this module before
+# StatusWindow creates the root. The titlebar is then coloured by
+# _set_titlebar_colour() below, with CTk's own DwmSetWindowAttribute call.
+ctk.CTk._deactivate_windows_window_header_manipulation = True
+
 TITLE = "Voice Commands"
 GEOMETRY = "480x660"       # the v2 window (design/ui-v2.html .window)
 MIN_SIZE = (440, 560)
@@ -328,6 +337,7 @@ class StatusWindow:
         self._running = False
         self._closed = False
         self._dirty = True
+        self._draining = False
         self._exit_requested = False
         # The v2 shell (v2-01): the visible tab, the appearance and the breathe.
         self.current_tab = ACTIVITY_TAB
@@ -365,6 +375,25 @@ class StatusWindow:
         ctk.set_appearance_mode(self.current_theme)
         # The design's --win is the CTk root's fg_color (ui-v2.html:12).
         self.root = ctk.CTk(fg_color=ui_theme.WIN) if root is None else root
+        # v3-01 audit finding 1: the class flag below also skips CTk's ONLY
+        # constructor withdraw (ctk_tk.py:276-290), so a fresh root is `normal`
+        # and alpha 1.0. `iconbitmap` is the FIRST call that maps it (measured:
+        # winfo_ismapped 0 -> 1, state stays "normal"), and _build()'s
+        # update_idletasks would then paint an opaque window on screen. Hide it
+        # here, at once, on BOTH paths (created and passed-in), before title /
+        # geometry / iconbitmap / _build.
+        self.root.withdraw()
+        # Pin the flag on the class of the ROOT actually built, not only on
+        # `ctk.CTk`: a test harness (or any wrapper) may replace that name with
+        # a factory function, and the flag is read on every appearance switch
+        # (ctk_tk.py:276). In the app the module-level line above already covers
+        # the pre-root window; this keeps the switch withdraw-free anyway.
+        type(self.root)._deactivate_windows_window_header_manipulation = True
+        # The flag also silences CTk's own titlebar call on a live OS dark/light
+        # change in "system" mode (the tracker calls the root's
+        # _set_appearance_mode, ctk_tk.py:333-337). Keep that call path, routed
+        # to our withdraw-free DWM write.
+        self.root._windows_set_titlebar_color = self._set_titlebar_colour
         self.root.title(TITLE)
         self.root.geometry(GEOMETRY)
         self.root.minsize(*MIN_SIZE)
@@ -374,6 +403,7 @@ class StatusWindow:
             self.root.iconbitmap(icons.window_icon_path())
         except tkinter.TclError:
             pass                        # an icon is cosmetic, never fatal
+        self._set_titlebar_colour(self.current_theme)
         self._build()
         self.root.withdraw()
         controller.subscribe(self.on_state_changed)
@@ -418,47 +448,77 @@ class StatusWindow:
     def drain(self):
         """Read the queue and repaint what changed; the ONLY place Tk is written."""
         self._assert_main_thread()
-        work = False
-        while True:
-            try:
-                kind = self.requests.get_nowait()
-            except queue.Empty:
-                break
-            work = True
-            if isinstance(kind, tuple):
-                # APPLY_THREAD's result, or any other worker's tuple payload.
-                if kind[0] == REQUEST_APPLIED:
-                    self._finish_apply(kind[1], kind[2])
-                elif kind[0] == REQUEST_DEVICES:
-                    self._finish_refresh(kind[1], kind[2])
-            elif kind == REQUEST_OPEN:
-                self.show()
-            elif kind == REQUEST_EXIT:
-                self._exit_requested = True
-        if work or self._dirty:
-            self._dirty = False
-            self._render()
-        if self._visible and self.current_tab == ACTIVITY_TAB:
-            # The meter and the age hint change WITHOUT an event (a level arrives
-            # up to 10 times a second), so they are polled here -- and only while
-            # the Activity tab is really on screen. Both are plain attribute
-            # reads plus a cached configure, never a whole repaint.
-            self._render_level()
-            self._render_age()
-        elif self._visible and self.current_tab == SETTINGS_TAB:
-            # The Settings tab's copy of the meter, polled on its OWN cache key
-            # and only while THAT tab is on screen (0 polls while hidden).
-            self._render_settings_level()
-        if self._exit_requested:
-            self._shutdown()
-        elif self._running:
-            self.root.after(self.drain_ms, self.drain)
+        if self._draining:
+            # show() calls root.update() from inside drain: an event pass must
+            # never start a second 100 ms chain (one re-arm per drain).
+            return
+        self._draining = True
+        try:
+            work = False
+            while True:
+                try:
+                    kind = self.requests.get_nowait()
+                except queue.Empty:
+                    break
+                work = True
+                if isinstance(kind, tuple):
+                    # APPLY_THREAD's result, or any other worker's tuple payload.
+                    if kind[0] == REQUEST_APPLIED:
+                        self._finish_apply(kind[1], kind[2])
+                    elif kind[0] == REQUEST_DEVICES:
+                        self._finish_refresh(kind[1], kind[2])
+                elif kind == REQUEST_OPEN:
+                    self.show()
+                elif kind == REQUEST_EXIT:
+                    self._exit_requested = True
+            if work or self._dirty:
+                self._dirty = False
+                self._render()
+            if self._visible and self.current_tab == ACTIVITY_TAB:
+                # The meter and the age hint change WITHOUT an event (a level arrives
+                # up to 10 times a second), so they are polled here -- and only while
+                # the Activity tab is really on screen. Both are plain attribute
+                # reads plus a cached configure, never a whole repaint.
+                self._render_level()
+                self._render_age()
+            elif self._visible and self.current_tab == SETTINGS_TAB:
+                # The Settings tab's copy of the meter, polled on its OWN cache key
+                # and only while THAT tab is on screen (0 polls while hidden).
+                self._render_settings_level()
+            if self._exit_requested:
+                self._shutdown()
+            elif self._running:
+                self.root.after(self.drain_ms, self.drain)
+        finally:
+            self._draining = False
 
     def show(self):
-        """The tray's "Open window" (on the main thread)."""
+        """The tray's "Open window" (on the main thread).
+
+        A withdrawn (or minimised) root is mapped FULLY TRANSPARENT, painted
+        (root.update(), the same prelude CTk runs at ctk_tk.py:96), and only
+        then made opaque, so an unpainted flash is impossible. A window that is
+        already visible is only lifted (no blink); `lift()` does NOT restore a
+        minimised window (measured: state stays "iconic"), which is why
+        "iconic" takes the deiconify branch too. Tk's `wm attributes -alpha` is
+        the per-toplevel opacity attribute (tkinter source `wm_attributes`,
+        C:\\Program Files\\Python312\\Lib\\tkinter\\__init__.py:2033-2054; Tk 8.6
+        `wm` manual, "-alpha").
+        """
         self._assert_main_thread()
-        self.root.deiconify()
-        self.root.lift()
+        if self.root.wm_state() in ("withdrawn", "iconic"):
+            try:
+                self.root.attributes("-alpha", 0.0)
+                self.root.deiconify()
+                self.root.lift()
+                self.root.update()
+            finally:
+                # A raise anywhere in the map/paint pass must never leave the
+                # window mapped and transparent: a later show() takes the
+                # visible branch and would leave it invisible until restart.
+                self.root.attributes("-alpha", 1.0)
+        else:
+            self.root.lift()
         self._visible = True
         self._sync_breathe()
 
@@ -549,12 +609,13 @@ class StatusWindow:
                                             font=ui_theme.font(ui_theme.FONT_SUB),
                                             text_color=ui_theme.MUTED)
         self.header_subtitle.grid(row=1, column=1, sticky="w")
-        # The design's .switch: 44 x 24, surface-3 rail when off, accent when on.
+        # The design's .switch: 44 x 24, the switch tracks when off/on (v3-01:
+        # readable in both themes), white knob.
         self.listening_switch = ctk.CTkSwitch(header, text="",
                                               width=44, switch_width=44,
                                               switch_height=24, corner_radius=12,
-                                              fg_color=ui_theme.SURFACE_3,
-                                              progress_color=ui_theme.ACCENT,
+                                              fg_color=ui_theme.SWITCH_OFF,
+                                              progress_color=ui_theme.SWITCH_ON,
                                               button_color="#ffffff",
                                               button_hover_color="#ffffff",
                                               command=self._on_switch)
@@ -608,7 +669,7 @@ class StatusWindow:
         tab.grid_columnconfigure(0, weight=1)
         tab.grid_rowconfigure(0, weight=1)
         # The design's .body scrolls: twenty Recent rows can outgrow the window.
-        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
         scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
         scroller.grid_columnconfigure(0, weight=1)
 
@@ -739,7 +800,7 @@ class StatusWindow:
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
         tab.grid_rowconfigure(0, weight=1)
-        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
         scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
         scroller.grid_columnconfigure(0, weight=1)
 
@@ -823,7 +884,7 @@ class StatusWindow:
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
         tab.grid_rowconfigure(0, weight=1)
-        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
         scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
         scroller.grid_columnconfigure(0, weight=1)
 
@@ -876,7 +937,7 @@ class StatusWindow:
         self.autostart_switch = ctk.CTkSwitch(
             autostart_row, text="", width=44, switch_width=44,
             switch_height=24, corner_radius=12,
-            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
+            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
             button_color="#ffffff", button_hover_color="#ffffff",
             command=self._on_autostart_switch)
         self.autostart_switch.grid(row=0, column=1, rowspan=2, sticky="e",
@@ -895,7 +956,7 @@ class StatusWindow:
         self.sound_switch = ctk.CTkSwitch(
             sound_row, text="", width=44, switch_width=44,
             switch_height=24, corner_radius=12,
-            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
+            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
             button_color="#ffffff", button_hover_color="#ffffff",
             command=self._on_sound_switch)
         self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
@@ -2865,10 +2926,39 @@ class StatusWindow:
         self._assert_main_thread()
         self.current_theme = theme
         ctk.set_appearance_mode(theme)
+        self._set_titlebar_colour(theme)
         if self.theme_selector is not None:
             self.theme_selector.set(THEME_LABELS.get(
                 theme, THEME_LABELS[settings.DEFAULT_THEME]))
 
+    def _set_titlebar_colour(self, theme):
+        """Colour the DWM titlebar without CTk's withdraw + deiconify.
+
+        The same call as customtkinter/windows/ctk_tk.py:300-320: attribute 20
+        (DWMWA_USE_IMMERSIVE_DARK_MODE), 19 before Win10 20H1; the class flag
+        set at import stops CTk's own withdraw (investigator: 561 -> 187 ms;
+        this PC, off-screen alpha-0 root: 321 -> 207 ms). It is also the root's
+        `_windows_set_titlebar_color`, which CTk calls with "Dark"/"Light" on a
+        live OS change in "system" mode, hence the case-insensitive read.
+        https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
+        """
+        self._assert_main_thread()
+        if not sys.platform.startswith("win"):
+            return
+        try:
+            mode = str(theme).lower()
+            if mode not in ("dark", "light"):
+                mode = str(ctk.get_appearance_mode()).lower()
+            value = ctypes.c_int(1 if mode == "dark" else 0)
+            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
+            for attribute in (20, 19):
+                if ctypes.windll.dwmapi.DwmSetWindowAttribute(
+                        ctypes.c_void_p(hwnd), ctypes.c_uint(attribute),
+                        ctypes.byref(value), ctypes.sizeof(value)) == 0:
+                    break
+        except Exception:                  # noqa: BLE001 - a titlebar is cosmetic
+            pass
+
     def _on_close(self):
         self.hide()
```

## Gate 1 decision (Architect)

APPROVE — accept the iconbitmap-time `state == "withdrawn"` test as proof that blocker 1 is fixed; the withdraw goes right after the root is obtained, not "before `_build`".

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests, and `controller.py::apply_settings` ONLY for a restart guard. The restart guard and its tests stay as in the original Gate 1 notes 1–2. The tests include the one-line fix at `tests/test_window.py:483+`. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, `app.py`, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Carry the original Gate 1 notes 1–7 (`.forge/items/v3-01-window-responsiveness/02-gate1.decision.md`).
2. Withdraw the root immediately after `StatusWindow` gets it, on BOTH paths: the root it creates and a root passed in. Do this before `title`, `geometry` and `iconbitmap`. Keep the trailing `withdraw()`.
3. Titlebar risk: on Windows, Tk can create the wrapper window handle only at the first map. A DWM write on a never-mapped root can then be lost.
   - Add a test: construct (withdrawn) → `show()` (off-screen, alpha 0) → `DwmGetWindowAttribute` on the real wrapper handle. Run it for dark and light.
   - If the value does not match the theme, re-apply the DWM attribute in `show()` before alpha goes to 1. Report which case you measured.
4. Read `app.py` and report whether anything maps the shared root before `StatusWindow` withdraws it. Do not edit `app.py`. If something maps it, report this under "OPEN" and do not hide it.
5. Regression tests as planned: `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` (own root and shared root, dark and light), `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises`, and `test_geometry_restore_round_trips`. For the geometry test, state that it cannot fail before the fix, and give the 600→750 measurement as the evidence.
6. Mapped tests: replace `geometry(saved)` with `wm_geometry(saved)` at all 5 sites. End every mapped root withdrawn at alpha 0, then destroy it.
7. Do not change the titlebar flag, the 48 px scroll step, the switch tokens, the no-restart theme guard, the drain or the meter.
8. Report the 5 findings as a list: finding → fix lines → test name → failure before the fix. Paste the full `pytest -q -rf` summary (baseline: 301 passed, 2 skipped). Paste the exe `--self-test` RESULT.

Recommendation: run the builder with these notes. Check the titlebar read-back after `show()` first, because it is the one open risk.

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
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)
  A silent cue is not an error: `PlaySound(SND_MEMORY)` returns OK for a 30 ms cue nobody hears. Gate cues on
  measurables (>= 120 ms, RMS vs a known-heard tone, raised-cosine edges) and confirm by ear. (v2-07)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)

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