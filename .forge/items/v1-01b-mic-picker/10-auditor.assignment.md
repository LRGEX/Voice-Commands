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

ITEM: v1-01b mic picker — choose the microphone in the window; saved by device NAME (stable) and resolved to an index at each listener start; Apply restarts the listener
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1b + Design intake I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`settings.mic_device` is an `int | None` index (settings.py:48) passed straight to `sd.RawInputStream(device=…)`
(listener.py:202). Nothing in the UI sets it. A Windows device INDEX changes when a headset is plugged in or after a
reboot, so a saved index can silently point at a different microphone.

DESIGN (binding; lessons L18, L19, L22–L24, L31–L35):
1. `mic_device` accepts: `null` (Windows default mic, today), an `int` (legacy index, still honoured), or a `str`
   (the device NAME as `sounddevice` reports it). The picker saves the NAME. `settings.load` validation: int >= 0 or a
   non-empty str or null; anything else → error + default (null), as the other rules do.
2. One public resolver, e.g. `listener.resolve_input_device(mic_device) -> (index | None, warning | None)`:
   null → (None, None); int → that index if it is an input device, else (None, warning); str → the index of the input
   device with that exact name on the chosen host API, else (None, "microphone '<name>' not found, using the Windows
   default"). The listener calls it at EACH start; a warning becomes a `warning` event (Status tab + tooltip) and the
   listener runs on the default mic instead of failing.
3. Host API: `sounddevice.query_devices()` lists one physical mic several times (MME, DirectSound, WASAPI, WDM-KS).
   The investigator MEASURES on this PC which host API lists each mic once and accepts 16000 Hz / 1 ch / int16 with
   `sounddevice.check_input_settings(...)` (it opens NO stream; cite the docs/installed source). Use that host API
   (expected: MME, `sd.default.hostapi`) for both the picker list and the resolver.
4. Picker UI in the Commands tab (or a small "Microphone" section under it): a `CTkOptionMenu` with "Windows default"
   + every input device name from the chosen host API; the current setting is preselected (a saved name that is
   missing shows as "<name> (not connected)"). A "Refresh" button re-reads the device list. Apply = save
   (`settings.save`, serialised, L32) + the same listener restart path as the editor's Save (one code path; never two
   listeners, L18). Applying while paused stays paused.
5. Device enumeration runs off the Tk thread if it takes > 100 ms (measure the first call in a fresh process, L31);
   the Tk thread never waits on it.

SCOPE: `settings.py` (mic_device type + validation), `listener.py` (resolver + call at start; no recognition change),
`controller.py` (apply path reuse, device list off the Tk thread if needed), `window.py` (picker), tests.

TESTS (real `sounddevice` for enumeration and `check_input_settings` only — NEVER open an input stream; real CTk on
the main thread with the root withdrawn; real settings files under tmp_path; L1–L35):
- resolver: null / valid int / int that is an OUTPUT-only device / name present / name missing → exact results; use
  names and indexes read from the REAL `query_devices()` of this PC (skip with a clear reason only if the PC has no
  input device);
- load: legacy int, str name, bad values (-1, "", 3.5, []) → validation as specified; save → load round trip of a name;
- picker: lists "Windows default" + the host API's input names, no duplicates; preselects the saved name; a missing
  saved name shows "(not connected)";
- apply while listening → settings.json holds the name, ONE listener thread afterwards, and the new Listener got the
  resolved index (assert on the constructed Listener / factory call, no stream opened); apply while paused → paused;
- a saved name that is missing → the listener start emits the warning event and uses the default (no crash);
- Tk thread never blocked > 100 ms by enumeration (time the main-thread call, cold, L31);
- REGRESSION: the "saved name resolves to its index at start" test (pre-fix has no name support).

OUT OF SCOPE: audio level meter, testing the mic by recording, model path editing, hotkey recording, .exe,
recognition changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (`sounddevice.query_devices`, `query_hostapis`, `check_input_settings`, `CTkOptionMenu`); NEVER open an input
stream or the real mic, never send real keys, never show OS dialogs (L27), never touch the real APPDATA settings;
the user's tray app runs and holds the lock — never start app.py.

## Builder diff (bccff1be4e2290531411548481377a2f5cbf637e..e345c16d8f8ac55cb5a733a21c49d795badf29d2)

```
diff --git a/discord_clip_voice.py b/discord_clip_voice.py
index 5acdbdc..09c38e1 100644
--- a/discord_clip_voice.py
+++ b/discord_clip_voice.py
@@ -64,7 +64,13 @@ def main(settings_path=None, lock_name=None):
                                         for command in event["commands"])
                     print(f"Listening for {listing}... (Ctrl+C to quit)")
                 elif kind == "warning":
-                    print(f'Skipped "{event["phrase"]}": {event["message"]}')
+                    # Not every warning names a command: the microphone warning
+                    # has no "phrase" (the tray's controller reads it the same way).
+                    phrase = event.get("phrase")
+                    if phrase is None:
+                        print(f"Warning: {event['message']}")
+                    else:
+                        print(f'Skipped "{phrase}": {event["message"]}')
                 elif kind == "triggered":
                     print(f'Clipped! "{event["phrase"]}" -> {event["hotkey"]} '
                           f"(confidence {event['confidence']:.2f})")
diff --git a/listener.py b/listener.py
index c2c5ee8..aa93b94 100644
--- a/listener.py
+++ b/listener.py
@@ -65,11 +65,18 @@ READ_TIMEOUT = 0.25
 MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
 
-# The one host API the picker lists and the resolver searches: this PC's MME
-# (sd.default.hostapi), the family `device=None` already opens. Measured here:
-# its every input accepts 16000 Hz / 1 ch / int16, while WASAPI refuses the rate
-# ("Invalid sample rate [-9997]") and WDM-KS the format ([-9994]).
-INPUT_HOST_API = sd.default.hostapi
+
+def input_host_api():
+    """The one host API the picker lists and the resolver searches: this PC's MME.
+
+    Read on demand, never at import: `sd.default.hostapi` ends in
+    `Pa_GetDefaultHostApi` + `_check` (sounddevice.py:2238-2240), which raises on
+    a machine that has no host API at all -- an import-time failure there would
+    stop the whole app before it could show the problem. Measured here: every
+    input of this host API accepts 16000 Hz / 1 ch / int16, while WASAPI refuses
+    the rate ("Invalid sample rate [-9997]") and WDM-KS the format ([-9994]).
+    """
+    return sd.default.hostapi
 
 
 @dataclasses.dataclass(frozen=True)
@@ -100,9 +107,9 @@ def default_commands():
 
 
 def _input_devices():
-    """(index, name) of every input device of INPUT_HOST_API, in list order."""
+    """(index, name) of every input device of input_host_api(), in list order."""
     devices = []
-    for index in sd.query_hostapis(INPUT_HOST_API)["devices"]:
+    for index in sd.query_hostapis(input_host_api())["devices"]:
         info = sd.query_devices(index)
         if info["max_input_channels"] > 0:
             devices.append((index, info["name"]))
@@ -110,7 +117,7 @@ def _input_devices():
 
 
 def input_device_names():
-    """The input device NAMES of INPUT_HOST_API, each name once.
+    """The input device NAMES of input_host_api(), each name once.
 
     MME truncates a name to 31 characters, so two identical microphones can
     share one name; the first match in list order wins, here and in the resolver.
@@ -127,7 +134,7 @@ def resolve_input_device(mic_device):
 
     None -> the Windows default (device=None, unchanged). An int is the legacy
     index: honoured on any host API while it is an input device. A str is an
-    exact input device NAME of INPUT_HOST_API -- first match in list order, so
+    exact input device NAME of input_host_api() -- first match in list order, so
     two microphones truncated to the same 31-character name pick the first.
     """
     if mic_device is None:
@@ -168,8 +175,9 @@ class Listener:
       {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float}
       {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
        "reason": "low-confidence" | "cooldown"}
-      {"type": "warning", "phrase": str, "message": str}   (phrase with a word
-       this model does not know: left out of the grammar)
+      {"type": "warning", "phrase": str | absent, "message": str}   (a
+       phrase with a word this model does not know: left out of the grammar;
+       the microphone warning has no phrase at all)
       {"type": "error", "message": str}
       {"type": "stopped"}                (always the last event of a run)
 
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 924d9d8..409adde 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -22,18 +22,24 @@ plain assertion ("not built yet"), never as a load error (L18).
 
 import json
 import queue
+import subprocess
+import sys
 import threading
 import time
+from pathlib import Path
 
 import pytest
 import sounddevice as sd
 
 import app_helpers
 import controller as controller_module
+import discord_clip_voice
 import editor_helpers
 import listener
 import settings
 
+REPO_ROOT = Path(__file__).resolve().parents[1]
+
 MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
@@ -73,6 +79,24 @@ def input_device_names():
     return names()
 
 
+def input_host_api():
+    """`listener.input_host_api()` with an L18 guard."""
+    accessor = getattr(listener, "input_host_api", None)
+    if accessor is None:
+        pytest.fail("the microphone picker is not built yet", pytrace=False)
+    return accessor()
+
+
+def wait_for_refresh(window, timeout=30.0):
+    """Drain the main thread until Refresh's result arrived and was painted."""
+    def finished():
+        window.drain()
+        return window.refreshing is False
+
+    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
+        "the device refresh never finished")
+
+
 def resolve_input_device(mic_device):
     """`listener.resolve_input_device()` with an L18 guard."""
     resolve = getattr(listener, "resolve_input_device", None)
@@ -283,15 +307,7 @@ def test_the_picker_lists_the_default_and_every_input_name_once(tmp_path, model,
         window.show_commands_tab()
         require_picker(window)
 
-        # The picker reads the list on the Tk thread: measured, the first
-        # query_devices() costs 0.2 ms (sounddevice's 262 ms import is paid when
-        # listener.py is imported, never in a Tk callback), so the call must stay
-        # well under the 100 ms budget (L31).
-        began = time.perf_counter()
         names_read = input_device_names()
-        enum_ms = (time.perf_counter() - began) * 1000
-        assert enum_ms < 100, f"enumeration took {enum_ms:.0f} ms"
-
         values = list(window.mic_menu.cget("values"))
 
         assert values[0] == MIC_DEFAULT
@@ -480,9 +496,9 @@ def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, wind
         assert app_helpers.wait_until(refreshed, timeout=15.0, step=0.02)
         assert click_ms < 100, f"the Refresh click blocked the Tk thread {click_ms:.0f} ms"
         assert longest[0] < 100, f"a drain blocked the Tk thread {longest[0]:.0f} ms"
-        # _terminate() + _initialize() balance out: sounddevice's counter is 1
-        # again (sounddevice.py:2938/2954)
-        assert sd._initialized == 1
+        # The _terminate()/_initialize() pair itself is pinned by a call count in
+        # test_refresh_terminates_and_reinitializes_portaudio_once below: the
+        # global counter is 1 again whether or not the pair ran.
         assert window.mic_names == input_device_names()
         assert list(window.mic_menu.cget("values"))[0] == MIC_DEFAULT
         assert window.mic_message == "microphones refreshed"
@@ -490,3 +506,241 @@ def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, wind
         assert len(app_helpers.listener_threads()) == 1
     finally:
         controller.exit()
+
+
+# ---- the host API and PortAudio's fixed device list -----------------------
+
+def test_the_listener_audio_format_is_valid_on_every_input_of_the_host_api():
+    """The premise the picker rests on: 16000/1/int16 works on every input.
+
+    `sd.check_input_settings` ends in `Pa_IsFormatSupported` and opens NO stream
+    (sounddevice.py:691-694): it returns None on success and raises otherwise.
+    """
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+
+    assert input_host_api() == sd.default.hostapi
+    for index, _ in inputs:
+        assert sd.check_input_settings(device=index, samplerate=16000,
+                                       channels=1, dtype="int16") is None
+
+
+def test_the_first_device_read_is_cheap_in_a_fresh_process():
+    """A cold first call, as the Tk thread makes it, stays far under 100 ms (L31).
+
+    `import listener` pays sounddevice's Pa_Initialize (pre-existing, at app
+    start); the read itself is what must be cheap, so it is timed here first.
+    """
+    script = (
+        "import time\n"
+        "import listener\n"
+        "started = time.perf_counter()\n"
+        "listener.input_device_names()\n"
+        "print((time.perf_counter() - started) * 1000)\n"
+    )
+    done = subprocess.run([sys.executable, "-c", script], cwd=str(REPO_ROOT),
+                          capture_output=True, text=True, timeout=120)
+
+    assert done.returncode == 0, "a fresh process could not read the devices"
+    cold_ms = float(done.stdout.strip().splitlines()[-1])
+    assert cold_ms < 100, f"a cold device read took {cold_ms:.0f} ms"
+
+
+def test_importing_listener_does_not_query_the_host_api():
+    """A box with no host API must still let the app start (no import-time read)."""
+    script = (
+        "import sounddevice as sd\n"
+        "class BrokenDefault:\n"
+        "    @property\n"
+        "    def hostapi(self):\n"
+        "        raise RuntimeError('no host api on this box')\n"
+        "sd.default = BrokenDefault()\n"
+        "import listener\n"
+        "print('imported')\n"
+    )
+    done = subprocess.run([sys.executable, "-c", script], cwd=str(REPO_ROOT),
+                          capture_output=True, text=True, timeout=120)
+
+    assert done.returncode == 0, "importing listener failed without a host API"
+    assert "imported" in done.stdout
+
+
+# ---- Refresh: stop -> re-initialize -> read -> restart if listening -------
+
+def test_refresh_stops_the_stream_before_it_reinitializes_portaudio(
+        tmp_path, model, windows, monkeypatch):
+    """Gate 1 note 3's order: the run is stopped BEFORE Pa_Initialize runs."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    reinitialized = []
+
+    def recording_reinitialize():
+        # the listener is stopped and its thread joined already
+        reinitialized.append((controller.listening,
+                              len(app_helpers.listener_threads())))
+        listener.reinitialize_audio()
+
+    monkeypatch.setattr(controller_module, "reinitialize_audio",
+                        recording_reinitialize)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: len(app_helpers.listener_threads()) == 1)
+        window.show_commands_tab()
+        require_picker(window)
+
+        window.refresh_microphones_clicked()
+        wait_for_refresh(window)
+
+        assert reinitialized == [(False, 0)]
+        assert controller.listening is True
+        assert len(app_helpers.listener_threads()) == 1
+    finally:
+        controller.exit()
+
+
+def test_refresh_terminates_and_reinitializes_portaudio_once(
+        tmp_path, model, windows, monkeypatch):
+    """The re-init pair runs exactly once per Refresh -- counting the calls.
+
+    The global `sd._initialized` counter is 1 again whether or not the pair ran,
+    so it cannot tell "ran" from "skipped"; the call counts can.
+    """
+    counts = {"terminate": 0, "initialize": 0}
+    real_terminate, real_initialize = sd._terminate, sd._initialize
+
+    def terminate():
+        counts["terminate"] += 1
+        real_terminate()
+
+    def initialize():
+        counts["initialize"] += 1
+        real_initialize()
+
+    monkeypatch.setattr(sd, "_terminate", terminate)
+    monkeypatch.setattr(sd, "_initialize", initialize)
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+
+        window.refresh_microphones_clicked()
+        wait_for_refresh(window)
+
+        assert counts == {"terminate": 1, "initialize": 1}
+        assert window.mic_message == "microphones refreshed"
+    finally:
+        controller.exit()
+
+
+def test_refresh_while_paused_never_starts_the_listener(tmp_path, model, windows):
+    """Refresh only restarts a run that was listening before it."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        assert controller.listening is False
+
+        window.refresh_microphones_clicked()
+        wait_for_refresh(window)
+
+        assert controller.listening is False
+        assert controller.snapshot()["state"] == "paused"
+        assert app_helpers.listener_threads() == []
+        assert window.mic_names == input_device_names()
+    finally:
+        controller.exit()
+
+
+def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
+        tmp_path, model, windows):
+    """A Refresh must not silently drop the selection the user just made."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json")      # mic_device: null
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        window.mic_menu.set(name)              # picked, not applied yet
+
+        window.refresh_microphones_clicked()
+        wait_for_refresh(window)
+
+        assert window.mic_menu.get() == name   # the pick survived the refresh
+        assert written(path).get("mic_device") is None
+        assert window.mic_message == "microphones refreshed"
+
+        window.mic_apply_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == name
+        assert window.mic_message == ""        # the old notice is stale
+    finally:
+        controller.exit()
+
+
+def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows):
+    """A mic Apply is not the form's Save: an open draft must survive it."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        editor_helpers.add_command(window, "clip that now", "ctrl+shift+k")
+        assert window.form_open is True
+
+        window.mic_apply_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert window.form_open is True
+        assert window.phrase_var.get() == "clip that now"
+        assert window.hotkey_var.get() == "ctrl+shift+k"
+        assert written(path)["commands"] == ONE_COMMAND
+    finally:
+        controller.exit()
+
+
+# ---- the console wrapper, the other consumer of a warning ----------------
+
+def test_the_console_wrapper_prints_a_phraseless_warning(tmp_path, unique_lock_name,
+                                                        monkeypatch, capsys):
+    """The mic warning has no "phrase": the console wrapper must not raise."""
+    message = "microphone 'Microphone (gone)' not found, using the Windows default"
+    events = queue.Queue()
+    events.put({"type": "warning", "phrase": "discord clip that",
+                "message": "ignoring this command"})
+    events.put({"type": "warning", "message": message})
+    events.put({"type": "stopped"})
+
+    class FakeListener:
+        def __init__(self):
+            self.events = events
+            self.stop_event = threading.Event()
+
+        def run(self):
+            pass
+
+    monkeypatch.setattr(discord_clip_voice, "build_listener",
+                        lambda config: FakeListener())
+    try:
+        code = discord_clip_voice.main(settings_path=tmp_path / "settings.json",
+                                       lock_name=unique_lock_name)
+    except KeyError as exc:
+        pytest.fail(f"the console wrapper raised {exc!r} on a warning without "
+                    "a phrase", pytrace=False)
+
+    out = capsys.readouterr().out
+    assert code == 0
+    assert 'Skipped "discord clip that": ignoring this command' in out
+    assert message in out
diff --git a/tests/test_settings.py b/tests/test_settings.py
index 5797e53..2329907 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -327,7 +327,7 @@ def test_mic_stream_uses_instance_mic_device(monkeypatch):
 
     inputs = [index
               for index in listener.sd.query_hostapis(
-                  listener.INPUT_HOST_API)["devices"]
+                  listener.input_host_api())["devices"]
               if listener.sd.query_devices(index)["max_input_channels"] > 0]
     if not inputs:
         pytest.skip("this PC has no input device")
diff --git a/window.py b/window.py
index e84002c..b31be25 100644
--- a/window.py
+++ b/window.py
@@ -146,6 +146,7 @@ class StatusWindow:
         self.mic_names = None
         self.mic_message = ""
         self.refreshing = False
+        self._apply_closes_form = True   # the form's own Save/Delete closes it
         self._mic_values = {}
         self._mic_key = None
         self._mic_notice = None
@@ -242,6 +243,7 @@ class StatusWindow:
         self._assert_main_thread()
         self._closed = True
         self._running = False
+        self.refreshing = False          # a refresh in flight will never report back
         for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
             try:
                 self.root.after_cancel(job)
@@ -706,10 +708,12 @@ class StatusWindow:
         self._close_form()
         self._paint_editor()
 
-    def _start_apply(self, commands, state, mic_device=_KEEP_MIC):
+    def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True):
         """Save + restart on a worker thread: stopping a run may take 2 s.
 
         mic_device: the picker's choice; omitted, the loaded setting is kept.
+        closes_form: the form's Save means "I'm done"; a microphone Apply must
+        not discard an unrelated draft that is open at the same time.
         """
         self._assert_main_thread()
         new_settings = settings.Settings(commands=commands,
@@ -719,6 +723,7 @@ class StatusWindow:
                                                      else mic_device),
                                          model_path=state["model_path"])
         self.apply_running = True
+        self._apply_closes_form = closes_form
         self.apply_message = ""
         self._paint_editor()
         threading.Thread(target=self._apply_worker, args=(new_settings,),
@@ -738,7 +743,9 @@ class StatusWindow:
         self.apply_running = False
         self.apply_message = "" if ok else (message or "")
         if ok:
-            self._close_form()
+            self.mic_message = ""          # the previous mic notice is stale now
+            if self._apply_closes_form:
+                self._close_form()
         self._editor_key = None                # the commands may have changed
         self._paint_editor()
         self._dirty = True
@@ -839,7 +846,7 @@ class StatusWindow:
         if state["errors"] or self.apply_running or self.refreshing:
             return
         self._start_apply(list(state["commands"]), state,
-                          mic_device=self._mic_choice())
+                          mic_device=self._mic_choice(), closes_form=False)
 
     def refresh_microphones_clicked(self):
         """Refresh: re-read the device list on a worker thread, never on Tk.
@@ -870,11 +877,14 @@ class StatusWindow:
         """On the main thread: adopt the new list and repaint the picker."""
         self._assert_main_thread()
         self.refreshing = False
+        previous = self.mic_menu.get()     # a half-made pick survives a Refresh
         if names is not None:
             self.mic_names = list(names)
         self.mic_message = message or MIC_REFRESHED
         self._mic_key = None                   # the list may have changed
         self._paint_editor()
+        if previous in self.mic_menu.cget("values"):
+            self.mic_menu.set(previous)
         self._dirty = True
 
     def _render_status(self, snapshot):
```

## Gate 1 decision (Architect)

APPROVE — MME host API with its truncated names; conditions below.

Notes for the builder:
1. **Architect's answer on names:** use MME names everywhere: the menu label, `settings.json` and the resolver. Do not use WASAPI names as labels. A 31-character name is only a cosmetic issue. Two lookup tables could give a different device than the one the user picked.
2. **"(not connected)" label:** this label is display only. Apply with this label selected must keep the saved name exactly as it is. Never save the label text. Add a test for this.
3. **Refresh and hot-plug:** PortAudio usually reads the device list once, at `Pa_Initialize`. Cite the installed sounddevice source that shows whether `query_devices()` sees a device plugged in after start.
   - If the list is fixed, Refresh must re-initialize PortAudio (`sd._terminate()` + `sd._initialize()`; cite the source lines).
   - Never re-initialize while a stream is open. Run it through the controller's one apply path, under `_toggle_lock`: stop the listener, re-initialize, read the list, then restart only if it was listening.
   - Run this off the Tk thread, because the measured cold init is 237 ms. Send the new list back through the queue or the snapshot.
   - Test it with the real sounddevice, and never open a stream. Assert one listener thread at the end and a Tk-thread block under 100 ms.
4. If note 3 cannot be done safely, stop. Report it under "DOCS FOR ARCHITECT". Do not ship a Refresh button that re-reads a list that cannot change.
5. **Legacy int:** resolve it with `sd.query_devices(i)`, wrapped against `PortAudioError` and `ValueError`. Use it only if `max_input_channels > 0`, on any host API, as the design says. Without a matching name in the list, the menu shows `"device <n> (legacy index)"`. Apply keeps the int until the user picks a name.
6. **Same name twice:** take the first match in list order. Document it in the resolver docstring.
7. `mic_device: null` must keep `device=None`, byte for byte, and the recognition logic must not change. Warning text with no phrase has no `"<phrase>: "` prefix.

Recommendation: run the builder with these notes. If note 4 applies, send the hot-plug Refresh back to the Architect.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L32 `AppController._toggle_lock` is non-reentrant: compose start/stop with `_stop_locked`/`_start_locked`, never
  nest the public methods (deadlock). `settings.save()` uses one fixed `.tmp` name: serialise saves. (v1-01a)
- L33 Tk finalizers: `tkinter.font.Font.__del__` makes a Tcl call on whichever thread runs GC — collect widget garbage
  on the main thread after destroying widgets. `CTkSlider.set()` does not run its command. (v1-01a)
- L34 Two WAV fixtures back to back merge into ONE utterance; put >= 1 s of silence between them. (v1-01a)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)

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