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

ITEM: v3-17 Reliable layout-independent hotkey recording (Win32 keycode/VK + GetKeyState modifiers + live modifier feedback + Alt/F10 focus guard)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I53 (approved): fix fragile hotkey recording in both the Commands tab recorder and the Settings Pause hotkey recorder so Ctrl+key, F1-F24, Pause/Scroll Lock, Win modifier, and non-Latin (Arabic) active keyboard layouts record reliably without focus theft or silent drops.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on installed build):
Hotkey recording in `widgets.py` + `window.py` is fragile: `Ctrl+key` fails under Arabic/non-Latin keyboard layouts (where Tk sends `keysym='??'` / `'Arabic_...'` and non-printable `char='\x03'`), `Ctrl+symbol` fails, `F13–F24` and `Pause`/`Scroll_Lock` are rejected, `Win` modifier is unsupported, holding `Ctrl` gives no visual feedback, and pressing `Alt` or `F10` triggers Windows' system menu / `<FocusOut>` and disarms the recorder before the main key arrives.

WANTED:
1. Layout-independent key & modifier mapping in `widgets.py`:
   - Add Win32 Virtual-Key (`event.keycode`) mapping (`vk_key_name(keycode)`) used FIRST when `keycode` is provided (integer > 0), with existing `key_name(keysym, char)` as fallback (keeps all existing synthetic-event tests with `keycode=0` or omitted `keycode` working unchanged!):
     - `0x41`–`0x5A` → `"a"`–`"z"`, `0x30`–`0x39` → `"0"`–`"9"`, `0x70`–`0x87` → `"f1"`–`"f24"`, `0x20` → `"space"`, `0x09` → `"tab"`, `0x0D` → `"enter"`, `0x08` → `"backspace"`, `0x2E` → `"delete"`, `0x2D` → `"insert"`, `0x24` → `"home"`, `0x23` → `"end"`, `0x21` → `"page up"`, `0x22` → `"page down"`, `0x25`–`0x28` → `"left"`/`"up"`/`"right"`/`"down"`, `0x13` → `"pause"`, `0x91` → `"scroll lock"`.
     - OEM punctuation VKs (`0xBA`–`0xC0`, `0xDB`–`0xDF`, `0xE2`) mapped via explicit US-layout table or `user32.MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR)` (explicit `argtypes`/`restype`, MSDN URL cited) returning printable ASCII punctuation (e.g. `'-'`, `'='`, `'['`, `']'`, `';'`, `"'"`, `','`, `'.'`, `'/'`, ``'`'``, `'\\'`).
     - Also extend `key_name(keysym, char)` fallback to accept `F1`–`F24` (not just `F1`–`F12`), `"Pause"` → `"pause"`, and `"Scroll_Lock"` → `"scroll lock"`.
     - Recognize Win32 modifier VKs (`0x10`/`0xA0`/`0xA1` Shift, `0x11`/`0xA2`/`0xA3` Ctrl, `0x12`/`0xA4`/`0xA5` Alt, `0x5B`/`0x5C` Win) in `is_modifier_key(keysym, keycode=0)` so pressing a modifier alone never fails or stops recording regardless of layout.
   - Update `hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None)`:
     - Keep signature backward compatible (`keycode=0, pressed_modifiers=None` optional!).
     - Combine modifier bits from `state` (`MOD_CTRL`, `MOD_ALT`, `MOD_SHIFT`) with any extra modifiers reported by `pressed_modifiers` (iterable of `"ctrl"`, `"alt"`, `"shift"`, `"win"` — ordered `ctrl`, `alt`, `shift`, `win`, deduplicated).
   - Provide `win32_pressed_modifiers()` helper using `ctypes.windll.user32.GetKeyState` (`VK_CONTROL=0x11`, `VK_MENU=0x12`, `VK_SHIFT=0x10`, `VK_LWIN=0x5B`, `VK_RWIN=0x5C`, checking `& 0x8000`, explicit `argtypes`/`restype`, MSDN URL cited; never raises).
2. Robust window-only recording in `window.py` (BOTH Commands recorder and Settings Pause hotkey recorder):
   - Add injectable `read_modifiers=None` seam on `StatusWindow.__init__` (defaults in body to `widgets.win32_pressed_modifiers`, so tests can inject deterministic modifier sets without touching real OS key state!).
   - Pass `keycode=getattr(event, "keycode", 0)` and `pressed_modifiers=self._read_modifiers()` into `widgets.hotkey_from_event(...)` in both `_on_recorder_key` and `_on_pause_recorder_key`.
   - **Live held-modifier feedback:** when a modifier-only key is pressed while armed (`is_modifier_key(...)` is True), update the armed recorder's label to show the held modifiers (e.g. `"Ctrl + …"`, `"Ctrl + Alt + …"`) and return `"break"`, so the user immediately sees `Ctrl`/`Alt`/`Shift`/`Win` is detected! On `<KeyRelease>` of a modifier while still armed, refresh back to remaining held modifiers or `"Press keys…"` and return `"break"`.
   - **Prevent `Alt`/`F10` menu theft & premature disarm:**
     - Bind BOTH `<KeyPress>` AND `<KeyRelease>` while armed and return `"break"` on both (stops Windows' default `F10`/`Alt` menu activation from stealing focus!).
     - In `_on_pause_recorder_focus_out`, do NOT disarm when focus merely moved to a child widget of `pause_recorder_field` (or while a modifier key is currently held for `Alt`/`F10` combo entry).

SCOPE: `widgets.py`, `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`.

TESTS (real CustomTkinter + real `widgets.py` + injected `read_modifiers`; no visible window, no global hook, no real OS hotkeys):
- **REGRESSION**: `widgets.hotkey_from_event(keysym="??", char="\x03", state=widgets.MOD_CTRL, keycode=0x43)` (simulating Arabic layout `Ctrl+C`) returns `"ctrl+c"`, and `keycode=0x7B` (`VK_F12`) / `0x7C` (`VK_F13`) / `0x13` (`VK_PAUSE`) return `"f12"`, `"f13"`, `"pause"` (fails pre-fix: `keysym="??"` with `char="\x03"` returns `None`, `F13` returns `None`).
- `widgets.hotkey_from_event` with `pressed_modifiers=("ctrl", "win")` and `keycode=0x43` returns `"ctrl+win+c"`; `is_modifier_key("??", keycode=0x11)` returns `True`.
- Window recorder tests (Commands recorder + Pause hotkey recorder) with injected `read_modifiers`:
  - Pressing `Ctrl` alone updates armed text to show `"Ctrl + …"` and stays armed; pressing `C` with `keycode=0x43` and Arabic `keysym="??"` records `"ctrl+c"`.
  - Pressing `F12` (`keycode=0x7B`) and `F13` (`keycode=0x7C`) record `"f12"` / `"f13"`.
  - `<KeyRelease>` returns `"break"` while armed and updates held-modifier preview cleanly; unbinds `<KeyRelease>` on disarm.
  - Focus staying inside `pause_recorder_field` children (or modifier held during `Alt`/`F10`) does not prematurely disarm the pause recorder.
- Existing `tests/test_commands_recorder.py` and `tests/test_pause_hotkey_recorder.py` stay green.

OUT OF SCOPE: `v3.3` features, `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (d2466f09fba256a23c41edc5c30b87bacb896e10..27d4caa49069422e2e660907042e85d299fa7d59)

```
diff --git a/tests/test_commands_recorder.py b/tests/test_commands_recorder.py
index 4997068..ce3a8f7 100644
--- a/tests/test_commands_recorder.py
+++ b/tests/test_commands_recorder.py
@@ -238,17 +238,22 @@ def test_escape_cancels_and_keeps_the_old_hotkey(recorder):
 
 
 def test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint(recorder):
-    """Pause has no printable char and no `keyboard` name: nothing changes."""
+    """Execute has no printable char and no `keyboard` name; Pause now does."""
     window, root = recorder
     editor_helpers.require_recorder(window)
     window.hotkey_var.set("alt+m")
 
     arm(window)
-    press(root, "Pause")
+    press(root, "Execute")
 
     assert window.hotkey_var.get() == "alt+m"
     assert window.recorder_hint_label.cget("text") == \
         "That key cannot be recorded. Try another one, or type it instead."
+
+    # v3-17: Pause is a named Win32 VK now, so it records instead of hinting.
+    press(root, "Pause")
+    assert window.hotkey_var.get() == "pause"
+    assert window.recording is False
     no_hook_installed()
 
 
diff --git a/tests/test_hotkey_recorder_keys.py b/tests/test_hotkey_recorder_keys.py
new file mode 100644
index 0000000..3f73dae
--- /dev/null
+++ b/tests/test_hotkey_recorder_keys.py
@@ -0,0 +1,286 @@
+"""Layout-independent hotkey recording (v3-17).
+
+The pure mapper is exercised with the Win32 virtual-key codes Tk really puts in
+`event.keycode` (MEASURED with a Tk 8.6 `event_generate` round trip), and the
+two recorders with an injected `read_modifiers` seam, so no test reads the real
+OS key state or delivers a global hotkey.
+
+The window tests call the recorder handlers with a small event object: Tk cannot
+`event_generate` a keysym it has no keycode for ("no keycode for keysym"), which
+is exactly the Arabic-layout case (`keysym="??"`, `char="\\x03"`).
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import widgets
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+CTRL = widgets.MOD_CTRL
+
+
+class FakeEvent:
+    """The Tk KeyPress/KeyRelease attributes the recorders read."""
+
+    def __init__(self, keysym, char="", state=0, keycode=0):
+        self.keysym = keysym
+        self.char = char
+        self.state = state
+        self.keycode = keycode
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger):
+        self.hotkey = hotkey
+        self.registered = False
+
+    def start(self):
+        self.registered = True
+        return True, None
+
+    def stop(self):
+        self.registered = False
+
+
+class SilentPlayer:
+    def play_click(self):
+        pass
+
+    def play_pause(self):
+        pass
+
+    def play_resume(self):
+        pass
+
+
+def build_controller(path, model):
+    """A real AppController with every seam injected (no OS hotkey, no mic)."""
+    controller_module = app_helpers.tray_module("controller")
+
+    def listener_factory(config, events, stop_event):
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    def hotkey_factory(hotkey, on_trigger):
+        return FakeHotkey(hotkey, on_trigger)
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=hotkey_factory)
+    controller.use_model(model)
+    controller.use_sound_player(SilentPlayer())
+    return controller
+
+
+@pytest.fixture(scope="module")
+def recorder_root():
+    """The module's ONE root; the handlers run directly (no real key event)."""
+    root = app_helpers.tk_root()
+    try:
+        root.withdraw()
+        yield root
+    finally:
+        try:
+            root.destroy()
+        except Exception:                  # noqa: BLE001 - already destroyed
+            pass
+
+
+@pytest.fixture
+def make_window(recorder_root, tmp_path, model):
+    made = []
+
+    def build(**extra):
+        path = app_helpers.write_settings(
+            tmp_path / "settings.json", commands=ONE_COMMAND, **extra)
+        controller = build_controller(path, model)
+        window = app_helpers.make_window(controller, root=recorder_root)
+        window._read_modifiers = lambda: ()
+        made.append((window, controller))
+        return window, controller, path
+
+    try:
+        yield build
+    finally:
+        for window, controller in made:
+            window._stop_pause_recording()
+            window._stop_recording()
+            app_helpers.discard_window(window, recorder_root)
+            controller.exit()
+
+
+def body_texts(body):
+    return [child.cget("text") for child in body.winfo_children()]
+
+
+def open_commands(window):
+    window.show_commands_tab()
+    window.add_command_clicked()
+    assert window.form_open
+
+
+def open_settings(window):
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    window.drain()
+
+
+# ---- the pure mapper -----------------------------------------------------
+
+def test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record():
+    """REGRESSION: ARABIC_LAYOUT_REG - layout-independent names and modifiers.
+
+    The 3-argument fallback assertions run first (they fail today by assertion,
+    not by a TypeError), then the Win32 keycode path that fixes the Arabic
+    layout, F13-F24, Pause, Scroll_Lock and the Win modifier.
+    """
+    assert widgets.hotkey_from_event("F13", "", 0) == "f13"
+    assert widgets.hotkey_from_event("F24", "", 0) == "f24"
+    assert widgets.hotkey_from_event("Pause", "", 0) == "pause"
+    assert widgets.hotkey_from_event("Scroll_Lock", "", 0) == "scroll lock"
+
+    # Arabic layout Ctrl+C: Tk sends keysym "??" and the control char "\x03";
+    # the Win32 VK is the only layout-independent source.
+    assert widgets.hotkey_from_event(
+        "??", "\x03", widgets.MOD_CTRL, keycode=0x43) == "ctrl+c"
+    assert widgets.hotkey_from_event("??", "", 0, keycode=0x7B) == "f12"
+    assert widgets.hotkey_from_event("??", "", 0, keycode=0x7C) == "f13"
+    assert widgets.hotkey_from_event("??", "", 0, keycode=0x13) == "pause"
+    assert widgets.hotkey_from_event("??", "", 0, keycode=0x91) == "scroll lock"
+    # The OEM table's one alias: comma must parse through keyboard.parse_hotkey.
+    assert widgets.hotkey_from_event("??", "", 0, keycode=0xBC) == "comma"
+
+    # Win is not a Tk state bit; it comes from the pressed-modifier probe.
+    assert widgets.hotkey_from_event(
+        "c", "c", 0, keycode=0x43,
+        pressed_modifiers=("ctrl", "win")) == "ctrl+win+c"
+    assert widgets.is_modifier_key("??", keycode=0x11) is True
+    assert widgets.is_modifier_key("??", keycode=0x5B) is True
+    assert widgets.is_modifier_key("c", keycode=0x43) is False
+    assert widgets.win32_pressed_modifiers() == tuple(
+        widgets.win32_pressed_modifiers())      # never raises, stable type
+
+
+# ---- the Commands recorder ----------------------------------------------
+
+def test_commands_recorder_shows_held_ctrl_and_records_arabic_ctrl_c(
+        make_window):
+    window, controller, path = make_window()
+    open_commands(window)
+    held = ["ctrl"]
+    window._read_modifiers = lambda: tuple(held)
+    window.start_recording()
+
+    assert window._on_recorder_key(
+        FakeEvent("Control_L", keycode=0x11)) == "break"
+    assert window.recording is True
+    assert any("Ctrl + \u2026" in text
+               for text in body_texts(window.recorder_body))
+
+    assert window._on_recorder_key(
+        FakeEvent("??", "\x03", state=CTRL, keycode=0x43)) == "break"
+    assert window.hotkey_var.get() == "ctrl+c"
+    assert window.recording is False
+
+
+def test_commands_recorder_records_f12_and_f13(make_window):
+    window, controller, path = make_window()
+    open_commands(window)
+    window._read_modifiers = lambda: ()
+
+    window.start_recording()
+    assert window._on_recorder_key(
+        FakeEvent("??", "", keycode=0x7B)) == "break"
+    assert window.hotkey_var.get() == "f12"
+
+    window.start_recording()
+    assert window._on_recorder_key(
+        FakeEvent("??", "", keycode=0x7C)) == "break"
+    assert window.hotkey_var.get() == "f13"
+
+
+def test_commands_recorder_swallows_releases_and_unbinds_both(make_window):
+    window, controller, path = make_window()
+    open_commands(window)
+    held = ["ctrl"]
+    window._read_modifiers = lambda: tuple(held)
+    window.start_recording()
+
+    assert window.root.bind("<KeyRelease>") not in ("", None)
+    assert window._on_recorder_key(
+        FakeEvent("Control_L", keycode=0x11)) == "break"
+    held.clear()
+    assert window._on_recorder_release(
+        FakeEvent("Control_L", keycode=0x11)) == "break"
+    assert window.recording is True
+    assert any("Press the keys\u2026" in text
+               for text in body_texts(window.recorder_body))
+
+    window._stop_recording()
+    assert window.root.bind("<KeyPress>") in ("", None)
+    assert window.root.bind("<KeyRelease>") in ("", None)
+
+
+# ---- the Settings Pause recorder ----------------------------------------
+
+def test_pause_recorder_shows_held_ctrl_and_records_arabic_ctrl_c(make_window):
+    window, controller, path = make_window()
+    open_settings(window)
+    held = ["ctrl"]
+    window._read_modifiers = lambda: tuple(held)
+
+    assert window.pause_recorder_clicked() == "break"
+    assert window.pause_recording is True
+    assert window._on_pause_recorder_key(
+        FakeEvent("Control_L", keycode=0x11)) == "break"
+    assert window.pause_recording is True
+    assert any("Ctrl + \u2026" in text
+               for text in body_texts(window.pause_recorder_body))
+
+    assert window._on_pause_recorder_key(
+        FakeEvent("??", "\x03", state=CTRL, keycode=0x43)) == "break"
+    assert window.pause_recording is False
+    assert window.pause_hotkey_var.get() == "ctrl+c"
+    editor_helpers.wait_for_apply(window, controller)
+    assert json.loads(path.read_text(encoding="utf-8"))["pause_hotkey"] == \
+        "ctrl+c"
+
+
+def test_pause_recorder_keeps_armed_while_focus_moves_inside_or_alt_held(
+        make_window):
+    window, controller, path = make_window()
+    open_settings(window)
+    field = window.pause_recorder_field
+    original_focus_get = window.root.focus_get
+    try:
+        # Focus moved to a CHILD of the field: Tk still sends <FocusOut> to it.
+        window.root.focus_get = lambda: window.pause_recorder_body
+        assert window.pause_recorder_clicked() == "break"
+        window._on_pause_recorder_focus_out()
+        window.root.update()
+        assert window.pause_recording is True, "a child focus disarmed it"
+
+        # Focus is gone but Alt is down for an Alt+F10 combo.
+        window.root.focus_get = lambda: None
+        window._read_modifiers = lambda: ("alt",)
+        window._on_pause_recorder_focus_out()
+        window.root.update()
+        assert window.pause_recording is True, "a held modifier disarmed it"
+
+        # Really clicking away (no focus, no modifier) does disarm.
+        window._read_modifiers = lambda: ()
+        window._on_pause_recorder_focus_out()
+        window.root.update()
+        assert window.pause_recording is False
+    finally:
+        window.root.focus_get = original_focus_get
+        assert field is window.pause_recorder_field
diff --git a/widgets.py b/widgets.py
index 79144d6..9f952a8 100644
--- a/widgets.py
+++ b/widgets.py
@@ -149,7 +149,31 @@ NAMED_KEYSYMS = {"space": "space", "Return": "enter", "KP_Enter": "enter",
                  "Up": "up", "Down": "down", "Home": "home", "End": "end",
                  "Prior": "page up", "Next": "page down",
                  "Insert": "insert", "Delete": "delete",
-                 "BackSpace": "backspace"}
+                 "BackSpace": "backspace", "Pause": "pause",
+                 "Scroll_Lock": "scroll lock"}
+
+# Win32 Virtual-Key codes. Tk on Windows puts the Win32 VK in `event.keycode`,
+# which is layout-independent (a real Tk 8.6 `event_generate` round trip:
+# A=0x41, 0=0x30, minus=0xBD, F13=0x7C, Pause=0x13, Scroll_Lock=0x91,
+# Control_L=0x11, Win_L=0x5B).
+# https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
+VK_NAMES = {
+    0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x13: "pause",
+    0x20: "space", 0x21: "page up", 0x22: "page down", 0x23: "end",
+    0x24: "home", 0x25: "left", 0x26: "up", 0x27: "right",
+    0x28: "down", 0x2D: "insert", 0x2E: "delete", 0x91: "scroll lock",
+    # The explicit US-layout OEM table (MapVirtualKeyW(0xDF, MAPVK_VK_TO_CHAR)
+    # is 0, so the API alone cannot name every OEM key; measured).
+    0xBA: ";", 0xBB: "=", 0xBC: "comma", 0xBD: "-", 0xBE: ".",
+    0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]",
+    0xDE: "'", 0xE2: "\\",
+}
+for _vk in range(0x41, 0x5B):
+    VK_NAMES[_vk] = chr(_vk).lower()
+for _vk in range(0x30, 0x3A):
+    VK_NAMES[_vk] = chr(_vk)
+for _vk in range(0x70, 0x88):
+    VK_NAMES[_vk] = "f" + str(_vk - 0x6F)
 
 # A press of one of these changes no value: the recorder keeps waiting.
 MODIFIER_KEYSYMS = frozenset({
@@ -157,10 +181,28 @@ MODIFIER_KEYSYMS = frozenset({
     "Super_L", "Super_R", "Win_L", "Win_R", "Meta_L", "Meta_R",
     "Caps_Lock", "Num_Lock", "ISO_Level3_Shift"})
 
+# Win32 modifier VKs: Shift (0x10, left 0xA0, right 0xA1), Ctrl (0x11, 0xA2,
+# 0xA3), Alt (0x12, 0xA4, 0xA5) and Win (left 0x5B, right 0x5C).
+MODIFIER_VKS = frozenset({0x10, 0xA0, 0xA1, 0x11, 0xA2, 0xA3,
+                          0x12, 0xA4, 0xA5, 0x5B, 0x5C})
 
-def is_modifier_key(keysym):
+
+def _vk_int(keycode):
+    """`event.keycode` as an int, or 0 when Tk did not provide one."""
+    try:
+        return int(keycode)
+    except (TypeError, ValueError):
+        return 0
+
+
+def vk_key_name(keycode):
+    """The `keyboard` name for a Win32 virtual-key code, or None."""
+    return VK_NAMES.get(_vk_int(keycode))
+
+
+def is_modifier_key(keysym, keycode=0):
     """Is this KeyPress only a modifier (so the recorder keeps waiting)?"""
-    return keysym in MODIFIER_KEYSYMS
+    return _vk_int(keycode) in MODIFIER_VKS or keysym in MODIFIER_KEYSYMS
 
 
 def key_name(keysym, char):
@@ -181,28 +223,68 @@ def key_name(keysym, char):
         return keysym.lower() if keysym.isalpha() else keysym
     lower = keysym.lower()
     if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
-        if 1 <= int(lower[1:]) <= 12:
+        if 1 <= int(lower[1:]) <= 24:
             return lower
     return None
 
 
-def hotkey_from_event(keysym, char, state):
+def win32_pressed_modifiers():
+    """The modifiers currently down, from Win32 `GetKeyState`, never raises.
+
+    `GetKeyState` reflects the keyboard state of the message being handled, so
+    it is read on the Tk (window-owning) thread only.
+    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate
+    """
+    try:
+        import ctypes
+
+        user32 = ctypes.windll.user32
+        user32.GetKeyState.argtypes = [ctypes.c_int]
+        user32.GetKeyState.restype = ctypes.c_short
+        pressed = []
+        for name, vks in (("ctrl", (0x11, 0xA2, 0xA3)),
+                          ("alt", (0x12, 0xA4, 0xA5)),
+                          ("shift", (0x10, 0xA0, 0xA1)),
+                          ("win", (0x5B, 0x5C))):
+            if any(user32.GetKeyState(vk) & 0x8000 for vk in vks):
+                pressed.append(name)
+        return tuple(pressed)
+    except Exception:                      # noqa: BLE001 - never break recording
+        return ()
+
+
+def hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None):
     """A `keyboard` hotkey string for one Tk KeyPress, or None.
 
-    The design's modifier order (ctrl, alt, shift) then the one key. None means
-    "this press names no key": Esc and a modifier-only press are handled by the
-    caller, any other None is a key Tk cannot name.
+    The Win32 VK (`keycode`) names the key first, because it is independent of
+    the active keyboard layout; the Tk text is the fallback for a synthetic
+    event without one. The design's modifier order (ctrl, alt, shift, win) then
+    the one key; `pressed_modifiers` adds what `state` cannot carry (Win, and a
+    modifier Tk has already released). None means "this press names no key":
+    Esc and a modifier-only press are handled by the caller, any other None is
+    a key neither source can name.
     """
-    key = key_name(keysym, char)
+    key = vk_key_name(keycode) if _vk_int(keycode) > 0 else None
+    if key is None:
+        key = key_name(keysym, char)
     if key is None:
         return None
-    parts = []
-    if state & MOD_CTRL:
-        parts.append("ctrl")
-    if state & MOD_ALT:
-        parts.append("alt")
-    if state & MOD_SHIFT:
-        parts.append("shift")
+    try:
+        bits = int(state)
+    except (TypeError, ValueError):
+        bits = 0
+    held = set()
+    if bits & MOD_CTRL:
+        held.add("ctrl")
+    if bits & MOD_ALT:
+        held.add("alt")
+    if bits & MOD_SHIFT:
+        held.add("shift")
+    for name in pressed_modifiers or ():
+        name = str(name).lower()
+        if name in ("ctrl", "alt", "shift", "win"):
+            held.add(name)
+    parts = [name for name in ("ctrl", "alt", "shift", "win") if name in held]
     parts.append(key)
     return "+".join(parts)
 
diff --git a/window.py b/window.py
index ae1d12d..879943d 100644
--- a/window.py
+++ b/window.py
@@ -174,6 +174,20 @@ RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
 RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
 PAUSE_RECORDER_IDLE = "Click to record"
 PAUSE_RECORDER_ARMED = "Press keys\u2026"
+# The live held-modifier preview of an armed recorder ("●  Ctrl + …").
+MODIFIER_ORDER = ("ctrl", "alt", "shift", "win")
+
+
+def _ordered_modifiers(modifiers):
+    """The known modifier names in the design's order, deduplicated."""
+    held = {str(name).lower() for name in modifiers or ()}
+    return [name for name in MODIFIER_ORDER if name in held]
+
+
+def _modifier_preview_text(modifiers, hint=""):
+    """The armed field's label while modifiers are held down."""
+    names = [widgets.pretty_key(name) for name in _ordered_modifiers(modifiers)]
+    return "\u25cf  " + " + ".join(names) + " + \u2026" + hint
 TYPE_INSTEAD = "Type it instead"
 RECORD_INSTEAD = "Record it instead"
 CLEAR_HOTKEY = "Clear"
@@ -421,7 +435,7 @@ class StatusWindow:
 
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
                  open_settings=None, list_running_apps=None,
-                 browse_executable=None):
+                 browse_executable=None, read_modifiers=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
@@ -442,6 +456,11 @@ class StatusWindow:
         # `tkinter.filedialog.askopenfilename` in the click handler (L67), so a
         # test injects its own and no test can open an OS dialog.
         self._browse_executable = browse_executable
+        # v3-17: the Win32 modifier state the recorders read. Resolved in the
+        # body (L67) so a test injects a deterministic set and no test touches
+        # the real OS key state.
+        self._read_modifiers = (widgets.win32_pressed_modifiers
+                                if read_modifiers is None else read_modifiers)
         self.requests = queue.Queue()   # written from any thread, read by drain()
         # The Activity tab (v2-02): the banners on show, the Recent rows (built
         # once, then UPDATED in place), and the last trigger the card shows.
@@ -500,6 +519,8 @@ class StatusWindow:
         self._loading_form = False      # populating the form, not the user
         self._syncing_confidence = False
         self._recorder_binding = None
+        self._recorder_release_binding = None
+        self._recorder_held_modifiers = ()
         self._recorder_hint = ""
         # The Microphone section (v1-01b): the names last read, the label ->
         # saved value map, and whether a refresh is in flight.
@@ -552,7 +573,10 @@ class StatusWindow:
         self.pause_recording = False
         self.pause_hotkey_mode = "record"
         self._pause_recorder_binding = None
-        self._pause_recorder_key = None   # (hotkey, mode, armed) last drawn
+        self._pause_recorder_release_binding = None
+        self._pause_recorder_held_modifiers = ()
+        self._pause_focus_job = None      # the FocusOut after_idle re-check
+        self._pause_recorder_key = None   # (hotkey, mode, armed, held) last drawn
         self.pause_hotkey_message = ""
         self.pause_hotkey_message_color = None
         self._pause_hotkey_shown = None     # the saved value last displayed
@@ -2579,22 +2603,32 @@ class StatusWindow:
         self._unbind_recorder()
         self._recorder_binding = self.root.bind(
             "<KeyPress>", self._on_recorder_key, add="+")
+        # v3-17: consume the release too. Windows' F10/Alt system-menu
+        # activation is a KeyRelease default action; swallowing both while armed
+        # keeps focus on the recorder until the real key arrives.
+        self._recorder_release_binding = self.root.bind(
+            "<KeyRelease>", self._on_recorder_release, add="+")
 
     def _unbind_recorder(self):
-        """Remove the window's KeyPress binding; safe on every exit path."""
+        """Remove the window's key bindings; safe on every exit path."""
         self._assert_main_thread()
-        if self._recorder_binding is None:
-            return
-        try:
-            self.root.unbind("<KeyPress>", self._recorder_binding)
-        except tkinter.TclError:
-            pass
-        self._recorder_binding = None
+        for sequence, attr in (("<KeyPress>", "_recorder_binding"),
+                               ("<KeyRelease>", "_recorder_release_binding")):
+            binding = getattr(self, attr)
+            if binding is None:
+                continue
+            try:
+                self.root.unbind(sequence, binding)
+            except tkinter.TclError:
+                pass
+            setattr(self, attr, None)
 
     def _stop_recording(self):
-        if not self.recording and self._recorder_binding is None:
+        if (not self.recording and self._recorder_binding is None
+                and self._recorder_release_binding is None):
             return
         self.recording = False
+        self._recorder_held_modifiers = ()
         self._unbind_recorder()
         self._set_form_fields_enabled(True)
         self._refresh_recorder_ui()
@@ -2607,14 +2641,20 @@ class StatusWindow:
         if event.keysym == "Escape":
             self._stop_recording()
             return "break"
-        if widgets.is_modifier_key(event.keysym):
+        keycode = getattr(event, "keycode", 0)
+        if widgets.is_modifier_key(event.keysym, keycode):
+            # Live feedback: show the modifiers we can see are held, so the
+            # user knows Ctrl/Alt/Shift/Win was detected before the main key.
+            self._recorder_held_modifiers = tuple(self._read_modifiers())
+            self._refresh_recorder_ui()
             return "break"               # still waiting for the real key
         try:
             state = int(event.state)
         except (TypeError, ValueError):
             state = 0
-        hotkey = widgets.hotkey_from_event(event.keysym,
-                                           getattr(event, "char", ""), state)
+        hotkey = widgets.hotkey_from_event(
+            event.keysym, getattr(event, "char", ""), state,
+            keycode=keycode, pressed_modifiers=self._read_modifiers())
         if hotkey is None or not self._valid_hotkey(hotkey):
             self._recorder_hint = RECORDER_HINT
             if self.recorder_hint_label is not None:
@@ -2624,6 +2664,17 @@ class StatusWindow:
         self._stop_recording()
         return "break"
 
+    def _on_recorder_release(self, event):
+        """Swallow the release while armed and refresh the held-modifier text."""
+        self._assert_main_thread()
+        if not self.recording:
+            return None
+        if widgets.is_modifier_key(event.keysym,
+                                   getattr(event, "keycode", 0)):
+            self._recorder_held_modifiers = tuple(self._read_modifiers())
+            self._refresh_recorder_ui()
+        return "break"
+
     @staticmethod
     def _valid_hotkey(hotkey):
         """The REAL parser settings.py uses (keyboard/__init__.py:328)."""
@@ -2642,8 +2693,13 @@ class StatusWindow:
         hotkey = self.hotkey_var.get().strip()
         self.recorder_body.grid_columnconfigure(0, weight=1)
         if self.recording:
+            if self._recorder_held_modifiers:
+                text = _modifier_preview_text(
+                    self._recorder_held_modifiers, "  (Esc to cancel)")
+            else:
+                text = "\u25cf  " + RECORDER_ARMED
             created = ctk.CTkLabel(
-                self.recorder_body, text="\u25cf  " + RECORDER_ARMED,
+                self.recorder_body, text=text,
                 anchor="w", font=ui_theme.font(12), text_color=ui_theme.BAD)
             created.grid(row=0, column=0, sticky="w")
             self.recorder_placeholder = None
@@ -2724,30 +2780,86 @@ class StatusWindow:
         self._unbind_pause_recorder()
         self._pause_recorder_binding = self.root.bind(
             "<KeyPress>", self._on_pause_recorder_key, add="+")
+        # v3-17: swallow the release too (see _bind_recorder).
+        self._pause_recorder_release_binding = self.root.bind(
+            "<KeyRelease>", self._on_pause_recorder_release, add="+")
 
     def _unbind_pause_recorder(self):
-        """Remove the window's KeyPress binding; safe on every exit path."""
+        """Remove the window's key bindings; safe on every exit path."""
+        self._assert_main_thread()
+        for sequence, attr in (("<KeyPress>", "_pause_recorder_binding"),
+                               ("<KeyRelease>",
+                                "_pause_recorder_release_binding")):
+            binding = getattr(self, attr)
+            if binding is None:
+                continue
+            try:
+                self.root.unbind(sequence, binding)
+            except tkinter.TclError:
+                pass
+            setattr(self, attr, None)
+
+    def _cancel_pause_focus_job(self):
+        """Cancel a pending FocusOut re-check (it runs on a disarmed recorder)."""
         self._assert_main_thread()
-        if self._pause_recorder_binding is None:
+        if self._pause_focus_job is None:
             return
         try:
-            self.root.unbind("<KeyPress>", self._pause_recorder_binding)
+            self.root.after_cancel(self._pause_focus_job)
         except tkinter.TclError:
             pass
-        self._pause_recorder_binding = None
+        self._pause_focus_job = None
 
     def _stop_pause_recording(self):
-        if not self.pause_recording and self._pause_recorder_binding is None:
+        if (not self.pause_recording and self._pause_recorder_binding is None
+                and self._pause_recorder_release_binding is None):
             return
         self.pause_recording = False
+        self._pause_recorder_held_modifiers = ()
+        self._cancel_pause_focus_job()
         self._unbind_pause_recorder()
         self._refresh_pause_recorder()
 
     def _on_pause_recorder_focus_out(self, event=None):
-        """Clicking away cancels recording without touching the saved hotkey."""
+        """Clicking away cancels recording without touching the saved hotkey.
+
+        Tk sends <FocusOut> to the frame when the focus moves to one of its
+        CHILDREN (measured), and Alt/F10 takes it for Windows' menu while a
+        modifier is still down. Both would disarm the recorder before the main
+        key arrives, so the decision waits for the idle pass and re-checks the
+        real focus and the modifier state.
+        """
         self._assert_main_thread()
-        if self.pause_recording:
-            self._stop_pause_recording()
+        if not self.pause_recording:
+            return
+        self._cancel_pause_focus_job()
+        try:
+            self._pause_focus_job = self.root.after_idle(
+                self._recheck_pause_recorder_focus)
+        except tkinter.TclError:
+            pass
+
+    def _recheck_pause_recorder_focus(self):
+        """The idle FocusOut decision; safe if the widgets went away."""
+        self._pause_focus_job = None
+        self._assert_main_thread()
+        if not self.pause_recording:
+            return
+        field = self.pause_recorder_field
+        try:
+            if (field is None or not field.winfo_exists()
+                    or not self.root.winfo_exists()):
+                return
+            focused = self.root.focus_get()
+        except (KeyError, tkinter.TclError):
+            return
+        if focused is not None:
+            path = str(focused)
+            if path == str(field) or path.startswith(str(field) + "."):
+                return
+        if self._read_modifiers():
+            return                    # Alt/F10 combo entry is still in progress
+        self._stop_pause_recording()
 
     def _on_pause_recorder_key(self, event):
         """The armed pause recorder's one key: Esc/Tab cancels, else a combo."""
@@ -2757,14 +2869,18 @@ class StatusWindow:
         if event.keysym in ("Escape", "Tab", "ISO_Left_Tab"):
             self._stop_pause_recording()
             return "break"
-        if widgets.is_modifier_key(event.keysym):
+        keycode = getattr(event, "keycode", 0)
+        if widgets.is_modifier_key(event.keysym, keycode):
+            self._pause_recorder_held_modifiers = tuple(self._read_modifiers())
+            self._refresh_pause_recorder()
             return "break"               # still waiting for the real key
         try:
             state = int(event.state)
         except (TypeError, ValueError):
             state = 0
-        hotkey = widgets.hotkey_from_event(event.keysym,
-                                           getattr(event, "char", ""), state)
+        hotkey = widgets.hotkey_from_event(
+            event.keysym, getattr(event, "char", ""), state,
+            keycode=keycode, pressed_modifiers=self._read_modifiers())
         if hotkey is None:
             return self._refuse_pause_recording(RECORDER_HINT)
         problem = settings.validate_pause_hotkey(hotkey)
@@ -2774,6 +2890,17 @@ class StatusWindow:
         self._save_pause_hotkey(hotkey)
         return "break"
 
+    def _on_pause_recorder_release(self, event):
+        """Swallow the release while armed and refresh the held-modifier text."""
+        self._assert_main_thread()
+        if not self.pause_recording:
+            return None
+        if widgets.is_modifier_key(event.keysym,
+                                   getattr(event, "keycode", 0)):
+            self._pause_recorder_held_modifiers = tuple(self._read_modifiers())
+            self._refresh_pause_recorder()
+        return "break"
+
     def _refuse_pause_recording(self, message):
         """Show the rule's own sentence, disarm, and save nothing."""
         self._stop_pause_recording()
@@ -2788,15 +2915,18 @@ class StatusWindow:
                 or not self.pause_recorder_body.winfo_exists()):
             return
         hotkey = self.pause_hotkey_var.get().strip()
-        key = (hotkey, self.pause_hotkey_mode, self.pause_recording)
+        held = tuple(self._pause_recorder_held_modifiers)
+        key = (hotkey, self.pause_hotkey_mode, self.pause_recording, held)
         if key == self._pause_recorder_key:
             return
         self._pause_recorder_key = key
         self._clear(self.pause_recorder_body)
         self.pause_recorder_body.grid_columnconfigure(0, weight=1)
         if self.pause_recording:
+            text = (_modifier_preview_text(held) if held
+                    else "\u25cf  " + PAUSE_RECORDER_ARMED)
             created = ctk.CTkLabel(
-                self.pause_recorder_body, text="\u25cf  " + PAUSE_RECORDER_ARMED,
+                self.pause_recorder_body, text=text,
                 anchor="w", font=ui_theme.font(11), text_color=ui_theme.BAD)
             created.grid(row=0, column=0, sticky="w")
             self.pause_recorder_placeholder = None
```

## Gate 1 decision (Architect)

APPROVE — plan is well-measured and in scope; notes answer the comma question and flag three small builder pitfalls.

Notes for the builder:
- **Comma (`0xBC` / `VK_OEM_COMMA`):** Map `0xBC` to `"comma"` (not `","`) so `Ctrl+,` parses cleanly through `keyboard.parse_hotkey("ctrl+comma")` and is recordable in the Commands tab.
- **Regression test arity & fail-before:** In `test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record`, put the 3-arg fallback assertions (`hotkey_from_event("F13", "", 0) == "f13"`, `"Pause"` → `"pause"`, `"Scroll_Lock"` → `"scroll lock"`) **first** so pre-fix fails with `AssertionError` rather than `TypeError`, and then pass `keycode=0x43` for the Arabic case (`hotkey_from_event("??", "\x03", widgets.MOD_CTRL, keycode=0x43) == "ctrl+c"` — without `keycode`, `("??", "\x03", MOD_CTRL)` still returns `None`).
- **Modifier keycode & focus-out cleanup:** Pass `keycode=getattr(event, "keycode", 0)` to `widgets.is_modifier_key(...)` as well as `widgets.hotkey_from_event(...)` in both `_on_recorder_key` and `_on_pause_recorder_key`. In `_stop_recording()` and `_stop_pause_recording()`, reset any held-modifier preview state, unbind both `<KeyPress>` and `<KeyRelease>`, and cancel any pending `after_idle` focus-out callback (guarding `winfo_exists()` inside the callback).
- **Existing `Pause` test:** Updating `tests/test_commands_recorder.py::test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint` to use an unmapped key (`Execute`, VK `0x2B`) plus adding a positive `Pause` → `"pause"` assertion is approved.
- **MSDN citations:** Cite the MSDN URLs for `GetKeyState` and Virtual-Key Codes (and `MapVirtualKeyW` only if actually called; an explicit US-layout OEM table is preferred given the `0xDF` measurement).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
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
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)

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