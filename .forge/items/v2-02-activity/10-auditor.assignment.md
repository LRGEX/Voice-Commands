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

## Builder diff (b9b9763fc3d9f498ab3bbf6f37b7f7cd42b65e1e..df560ce6d4574e3ed14bdfb6b68aa24a348a62a6)

```
diff --git a/tests/test_activity.py b/tests/test_activity.py
index 5ece053..d6b2ee6 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -144,8 +144,27 @@ def test_the_level_events_leave_the_recognition_result_alone(model):
     assert sender.calls == ["alt+c"]
 
 
+def test_the_rate_cap_counts_audio_frames_not_chunks(model):
+    """0.05 s chunks would report 20 levels a second; the frame cap holds 10."""
+    audio = b"".join(wav_chunks("phrase.wav"))
+    small = [audio[start:start + 1600]
+             for start in range(0, len(audio), 1600)]   # 800 frames each
+    assert len(small) > 10 * PHRASE_WAV_SECONDS     # per chunk would break the cap
+
+    levels = level_events(model, iter(small))
+
+    assert levels, "the split run reported no input level"
+    assert len(levels) <= 10 * PHRASE_WAV_SECONDS, (
+        f"{len(levels)} levels from {len(small)} chunks exceeds 10/s")
+    assert len(levels) < len(small), "one level per chunk: the cap did nothing"
+
+
 def test_the_level_work_is_under_a_millisecond_per_chunk():
-    """The RMS of one real 8000-frame chunk costs well under the 1 ms budget."""
+    """The RMS of one real 8000-frame chunk costs well under the 1 ms budget.
+
+    The WORST case is asserted: a min-only bound passes a regression whose mean
+    crosses the budget while one fast run stays under it.
+    """
     listener = app_helpers.tray_module("listener")
     chunk = next(iter(wav_chunks("phrase.wav")))
     assert len(chunk) == 16000              # 8000 int16 samples, the mic block
@@ -157,7 +176,9 @@ def test_the_level_work_is_under_a_millisecond_per_chunk():
         timings.append(time.perf_counter() - started)
 
     assert 0.0 < level < 1.0
-    assert min(timings) < 0.001, f"level work took {min(timings) * 1000:.2f} ms"
+    assert max(timings) < 0.001, f"level work took {max(timings) * 1000:.2f} ms"
+    assert sum(timings) / len(timings) < 0.001, (
+        f"level work averaged {sum(timings) / len(timings) * 1000:.2f} ms")
 
 
 # ---- the controller keeps the latest level, and never notifies ------------
@@ -414,16 +435,54 @@ def test_one_banner_per_skipped_phrase_names_the_unknown_word(tmp_path, model,
         controller.exit()
 
 
+def test_the_microphone_card_names_the_device_actually_in_use(tmp_path, model,
+                                                              windows):
+    """Saved "Microphone (X)" shows as "X"; after the fallback, the default.
+
+    design:497 micName = micMissing ? "Windows default" : the stripped name, and
+    design:374's subtitle = micMissing ? "Windows default mic" : the same name.
+    Naming the saved (missing) device would be a lie.
+    """
+    import json
+
+    path = tmp_path / "mic.json"
+    path.write_text(json.dumps({"commands": ONE_COMMAND,
+                                "mic_device": "Microphone (Gone Mic)"}),
+                    encoding="utf-8")
+    controller = make_quiet_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True     # loads the saved mic
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.status_text == controller.status_text)
+
+        # Positive control: with no fallback the SAVED device is named, without
+        # the "Microphone (" wrapper (design:374/497).
+        assert window.mic_name_label.cget("text") == "Gone Mic"
+        assert window.header_subtitle.cget("text") == (
+            "1 command \u00b7 Gone Mic")
+
+        controller.events.put({"type": "warning", "message": MIC_WARNING})
+
+        assert drained(window, lambda: window.mic_name_label.cget("text")
+                       == "Windows default")
+        assert window.header_subtitle.cget("text") == (
+            "1 command \u00b7 Windows default mic")
+    finally:
+        controller.exit()
+
+
 # ---- the Last-trigger card ----------------------------------------------
 
 def test_the_last_trigger_card_is_empty_before_any_trigger(controller, windows):
     """Before a trigger: the design's invitation, no detail row, no age."""
-    window_module = app_helpers.tray_module("window")
     window = windows(controller)
     window.drain()
 
     assert window.last_empty_label.grid_info() != {}
-    assert window.last_empty_label.cget("text") == window_module.LAST_EMPTY
+    # The design's own words (ui-v2.html:396), not the module constant that drew it.
+    assert window.last_empty_label.cget("text") == (
+        "Say one of your commands. It shows here.")
     assert window.last_detail.grid_info() == {}
     assert window.last_age_label.cget("text") == ""
 
@@ -452,6 +511,11 @@ def test_a_fired_wav_fills_the_last_trigger_card(tmp_path, model, windows):
         assert window.keys_frame is not None
         assert widgets.keycap_texts(window.keys_frame) == ["Alt", "C"]
         assert window.last_age_label.cget("text") == "just now"
+        # The design's type sizes (ui-v2.html:98-99: 22px big %, 11px caption).
+        assert window.last_phrase_label.cget("font").cget("size") == 16
+        assert window.last_pct_label.cget("font").cget("size") == 22
+        assert window.last_conf_caption.cget("text") == "confidence"
+        assert window.last_conf_caption.cget("font").cget("size") == ui_theme.FONT_LABEL
     finally:
         controller.exit()
 
@@ -499,7 +563,6 @@ def test_the_recent_chips_name_the_outcome_and_its_colour(controller, windows):
 
 def test_clear_empties_the_recent_card(controller, windows):
     """The Clear link empties the controller's history and the rows go away."""
-    window_module = app_helpers.tray_module("window")
     window = windows(controller)
     with controller._run_lock:
         controller.history.append({"time": time.time(), "phrase": PHRASE,
@@ -516,7 +579,8 @@ def test_clear_empties_the_recent_card(controller, windows):
     assert controller.snapshot()["history"] == ()
     assert window.recent_rows[0]["frame"].grid_info() == {}
     assert window.recent_empty.grid_info() != {}
-    assert window.recent_empty.cget("text") == window_module.RECENT_EMPTY
+    # The design's own words (ui-v2.html:408), not the module constant.
+    assert window.recent_empty.cget("text") == "No activity yet"
 
 
 def test_twenty_one_events_show_twenty_rows_newest_first_and_reuse_them(controller,
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index c815a69..939b63d 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -676,7 +676,10 @@ def test_a_repaint_finalizes_tk_fonts_on_the_main_thread(tmp_path, model, window
         gc.collect()                   # a clean heap: only this test's fonts
         labels = [window._label(window.recent_frame, f"row {index}")
                   for index in range(5)]
-        window._place(labels)
+        # The old `_place` helper was only ever used HERE (dead in the app): grid
+        # the probe labels directly, so a repaint still has widgets to destroy.
+        for index, label in enumerate(labels):
+            label.grid(row=index, column=0, sticky="w", pady=1)
         del labels                     # the only reference to the new widgets
 
         finalized = []
diff --git a/widgets.py b/widgets.py
index 8f6bfae..33e0d97 100644
--- a/widgets.py
+++ b/widgets.py
@@ -46,8 +46,9 @@ def keycaps(parent, hotkey):
     """A frame of keycap labels for one hotkey ("alt+c" -> Alt + C).
 
     One shared CTkFont for every cap (a font per label would be 2 Tk objects per
-    key); the CTkLabel pads its text by min(corner_radius, height/2), which is the
-    design's `padding: 0 7px` (ctk_label.py `_create_grid`).
+    key); the CTkLabel pads its text by min(corner_radius, height/2) -- 5 px here,
+    so a cap is slightly narrower than the design's `padding: 0 7px`
+    (ctk_label.py `_create_grid`: `padx=min(corner_radius, round(height / 2))`).
     """
     frame = ctk.CTkFrame(parent, fg_color="transparent")
     font = ui_theme.font(12, "bold")          # design: 11.5px semibold
diff --git a/window.py b/window.py
index af00eea..7090924 100644
--- a/window.py
+++ b/window.py
@@ -174,6 +174,22 @@ _KEEP_MIC = object()             # "use the loaded mic_device" for _start_apply
 # The Microphone section's labels; only "Windows default" and a real device name
 # can be saved -- the other two map back to the setting they show.
 MIC_DEFAULT = "Windows default"
+MIC_DEFAULT_MIC = "Windows default mic"   # the header subtitle's wording (design:374)
+
+
+def mic_display_name(name):
+    r"""A device name as the design shows it: "Microphone (X)" -> "X".
+
+    design:374/497 strip the wrapper with replace(/^Microphone \(|\)$/g, ""):
+    the prefix and the closing bracket are removed independently.
+    """
+    if name.startswith("Microphone ("):
+        name = name[len("Microphone ("):]
+    if name.endswith(")"):
+        name = name[:-1]
+    return name
+
+
 MIC_NOT_CONNECTED = "{name} (not connected)"
 MIC_LEGACY = "device {index} (legacy index)"
 MIC_REFRESHED = "microphones refreshed"
@@ -521,10 +537,10 @@ class StatusWindow:
             font=ui_theme.font(22, "bold"), text_color=ui_theme.OK)
         self.last_pct_label.grid(row=0, column=1, rowspan=2, sticky="ne",
                                  padx=(8, 0))
-        ctk.CTkLabel(self.last_detail, text="confidence", anchor="e",
-                     font=ui_theme.font(ui_theme.FONT_LABEL),
-                     text_color=ui_theme.FAINT).grid(row=1, column=1,
-                                                     sticky="ne", padx=(8, 0))
+        self.last_conf_caption = ctk.CTkLabel(
+            self.last_detail, text="confidence", anchor="e",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
+        self.last_conf_caption.grid(row=1, column=1, sticky="ne", padx=(8, 0))
         self.last_meta = ctk.CTkFrame(self.last_detail, fg_color="transparent")
         self.last_meta.grid(row=1, column=0, sticky="w", pady=(4, 0))
         self.keys_holder = ctk.CTkFrame(self.last_meta, fg_color="transparent")
@@ -1179,7 +1195,7 @@ class StatusWindow:
         self._render_status(snapshot)
         self._render_banners(snapshot)
         self._render_last(snapshot)
-        self._render_mic_card()
+        self._render_mic_card(snapshot)
         self._render_recent(snapshot["history"])
         self._render_autostart(snapshot)
         self._sync_commands_tab(self._count_commands(snapshot))
@@ -1384,15 +1400,22 @@ class StatusWindow:
             return HEADER_PAUSED_HINT
         count = snapshot["command_count"]
         suffix = "" if count == 1 else "s"
-        return f"{count} command{suffix} \u00b7 {self._mic_label()}"
+        return (f"{count} command{suffix} \u00b7 "
+                f"{self._mic_label(snapshot, MIC_DEFAULT_MIC)}")
+
+    def _mic_label(self, snapshot, fallback=MIC_DEFAULT):
+        """The device IN USE (design:374/497), from the loaded settings.
 
-    def _mic_label(self):
-        """The saved microphone as the subtitle names it (no device query)."""
+        After the v1-01b mic fallback (`mic_warning`) the device actually in use
+        is the Windows default: naming the saved, missing one would be a lie.
+        """
+        if snapshot["mic_warning"]:
+            return fallback
         device = self.controller.editor_state()["mic_device"]
         if device is None:
             return MIC_DEFAULT
         if isinstance(device, str):
-            return device
+            return mic_display_name(device)
         return MIC_LEGACY.format(index=device)
 
     # ---- the breathe (v2-01) ----------------------------------------------
@@ -1588,10 +1611,10 @@ class StatusWindow:
             return f"{age} s ago"
         return f"{age // 60} min ago"
 
-    def _render_mic_card(self):
-        """The device the app listens on (the same label the header shows)."""
+    def _render_mic_card(self, snapshot):
+        """The device in use (the same label the header's subtitle shows)."""
         self._assert_main_thread()
-        name = self._mic_label()
+        name = self._mic_label(snapshot)
         if name == self._rendered.get("mic_name"):
             return
         self._rendered["mic_name"] = name
@@ -1758,11 +1781,6 @@ class StatusWindow:
             children.pop().destroy()       # no loop variable keeps the last one
         gc.collect()
 
-    @staticmethod
-    def _place(labels):
-        for row, label in enumerate(labels):
-            label.grid(row=row, column=0, sticky="w", pady=1)
-
     @staticmethod
     def _clock(seconds):
         return time.strftime("%H:%M:%S", time.localtime(seconds))
```

## Gate 1 decision (Architect)

APPROVE — plan accepted; `ui_theme.py` may gain the precomputed tint tokens (scope amended below).

AMENDED SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state), `window.py` (Activity tab), a small new `widgets.py` (keycaps, chip, tint lookup), `ui_theme.py` (ADD ONLY: the banner background 12 %, chip background 14 % and banner border 35 % tint constants for `ok`/`warn`/`bad`, dark and light, precomputed from the design's `color-mix` values; no existing token changes), tests. Everything else in OUT OF SCOPE and FORBIDDEN PATHS stays as in item.md.

Notes for the builder:
- Put a comment next to each tint constant that gives its `color-mix` source (base token, mix token, percentage). Add a test that recomputes each tint from the base tokens and compares the result.
- Normalise RMS by 32768 and clamp it to 0..1. `array('h')` uses native byte order, which is little-endian on Windows. Pin that with a comment or with `sys.byteorder`.
- Clear `controller.level` (meter shows "off") when the listener stops, errors or pauses. Test it.
- Clear the mic warning, the warning dismissal and the level in `_start_locked`.
- Keep the intent of each rewritten v1 assertion (`test_window.py` lines, `test_commands_editor.py:677`). Do not delete any of them. In the result, list each old assertion beside its new one.
- Keep the level test non-vacuous. Count the level events from `phrase.wav` (the plan gives 6 events in 3 s). Assert at least 1 event and at most 10 per second of audio. Assert that silence chunks are below speech chunks.
- Prove that a level event causes zero `_render` calls with a counter on the real window. Prove that row reuse keeps the same widget ids.
- Add the four proposed lessons to the result under "LESSONS PROPOSED". The Architect files them.

Recommendation: Run the builder on this plan with the amended scope.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L48 A mutation prints that it APPLIED before its test result is read (a CRLF mismatch silently skipped one). The
  Architect cannot screenshot CTk off-screen (PrintWindow shows stale/white canvases) or on a locked screen. (spot v1-02)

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