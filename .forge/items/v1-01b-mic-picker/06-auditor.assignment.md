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

## Builder diff (dc073b732470d6f03dbe53abffd146d0620f1330..bccff1be4e2290531411548481377a2f5cbf637e)

```
diff --git a/controller.py b/controller.py
index 4c60591..7bb22e9 100644
--- a/controller.py
+++ b/controller.py
@@ -29,7 +29,7 @@ import threading
 import time
 
 import settings
-from listener import Listener, Model
+from listener import (Listener, Model, input_device_names, reinitialize_audio)
 
 POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
 JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
@@ -420,6 +420,35 @@ class AppController:
         self._notify()
         return (False, RESTART_MESSAGE) if failed else (True, None)
 
+    def refresh_input_devices(self):
+        """Re-read PortAudio's device list; (names, message) for the picker.
+
+        PortAudio reads the list inside Pa_Initialize and keeps it, so a mic
+        plugged in after start is invisible until Pa_Terminate + Pa_Initialize
+        (listener.reinitialize_audio), which must never run under an open stream:
+        this is the one apply path's own order -- stop, re-initialize, read,
+        restart only if the app was listening. One _toggle_lock section, so no
+        other start/stop interleaves and there is never a second listener. The
+        window calls it on a worker thread (a cold re-init is measured 57 ms to
+        262 ms).
+        """
+        with self._toggle_lock:
+            if self._closed:
+                return None, CLOSED_MESSAGE
+            with self._run_lock:
+                listening = self.listening
+                # A stop that missed its budget (v0-04) leaves a run registered
+                # and its stream possibly open: never re-initialize under it.
+                stale = (not listening and self._listener_thread is not None
+                         and self._listener_thread.is_alive())
+            if (listening or stale) and not self._stop_locked():
+                return None, RESTART_MESSAGE
+            reinitialize_audio()
+            names = input_device_names()
+            failed = listening and not self._start_locked()
+        self._notify()
+        return names, (RESTART_MESSAGE if failed else None)
+
     # ---- the listener thread ---------------------------------------------
     def _run_listener(self, listener):
         try:
@@ -481,7 +510,13 @@ class AppController:
             self.state = STATE_ERROR
             self.message = event["message"]
         elif kind == "warning":
-            self.warnings.append(f'{event["phrase"]}: {event["message"]}')
+            # Not every warning names a command: the microphone warning has no
+            # "phrase" key, so the prefix is added only when there is one.
+            phrase = event.get("phrase")
+            if phrase is None:
+                self.warnings.append(event["message"])
+            else:
+                self.warnings.append(f'{phrase}: {event["message"]}')
         # "stopped" changes nothing here: a paused run is already recorded by
         # stop_listener / _note_end, which notify the subscribers themselves
         # (this event arrives before that change is made). "ignored" only adds a
diff --git a/listener.py b/listener.py
index f81f758..c2c5ee8 100644
--- a/listener.py
+++ b/listener.py
@@ -24,6 +24,18 @@ Model.vosk_model_find_word) is the installed package:
 vosk_model_find_word (:62) returns the model's word id, or -1 when the model does
 not know the word -- Vosk then silently drops it from the grammar, so a phrase
 with such a word could never match; run() checks every word and warns instead.
+
+sounddevice API used for the microphone (installed 0.5.6,
+%APPDATA%\\Python\\Python312\\site-packages\\sounddevice.py):
+  query_hostapis (:615) -> {'devices': [device indexes], ...}
+  query_devices (:462)  -> {'name', 'max_input_channels', ...} (raises
+    PortAudioError for an index PortAudio does not have, :598-608)
+  _initialize (:2918) / _terminate (:2946): PortAudio reads the device list
+  inside Pa_Initialize and keeps it, so only this pair refreshes it (a mic
+  plugged in after start is invisible until then). Neither opens a stream.
+A device NAME can never be passed to RawInputStream: `sd.query_devices("<name>")`
+raises ValueError "Multiple input/output devices found" as soon as the mic is
+listed by more than one host API (:2882-2895), which is the case on this PC.
 """
 
 import dataclasses
@@ -42,7 +54,7 @@ HOTKEY = "alt+c"                       # Discord clip shortcut
 MIN_CONFIDENCE = 0.90                  # raise if it still false-triggers, lower if it misses you
 COOLDOWN_SEC = 3                       # ignore repeats within this many seconds
 MODEL_PATH = "vosk-model-small-en-us-0.15"
-MIC_DEVICE = None                      # None = Windows default mic; or set an index from sd.query_devices()
+MIC_DEVICE = None                      # None = Windows default mic; or a device name / legacy index
 # ------------------
 
 SetLogLevel(-1)
@@ -53,6 +65,12 @@ READ_TIMEOUT = 0.25
 MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
 
+# The one host API the picker lists and the resolver searches: this PC's MME
+# (sd.default.hostapi), the family `device=None` already opens. Measured here:
+# its every input accepts 16000 Hz / 1 ch / int16, while WASAPI refuses the rate
+# ("Invalid sample rate [-9997]") and WDM-KS the format ([-9994]).
+INPUT_HOST_API = sd.default.hostapi
+
 
 @dataclasses.dataclass(frozen=True)
 class Command:
@@ -81,6 +99,67 @@ def default_commands():
                     cooldown_sec=COOLDOWN_SEC)]
 
 
+def _input_devices():
+    """(index, name) of every input device of INPUT_HOST_API, in list order."""
+    devices = []
+    for index in sd.query_hostapis(INPUT_HOST_API)["devices"]:
+        info = sd.query_devices(index)
+        if info["max_input_channels"] > 0:
+            devices.append((index, info["name"]))
+    return devices
+
+
+def input_device_names():
+    """The input device NAMES of INPUT_HOST_API, each name once.
+
+    MME truncates a name to 31 characters, so two identical microphones can
+    share one name; the first match in list order wins, here and in the resolver.
+    """
+    names = []
+    for _, name in _input_devices():
+        if name not in names:
+            names.append(name)
+    return names
+
+
+def resolve_input_device(mic_device):
+    """(device index | None, warning | None) for one saved mic_device setting.
+
+    None -> the Windows default (device=None, unchanged). An int is the legacy
+    index: honoured on any host API while it is an input device. A str is an
+    exact input device NAME of INPUT_HOST_API -- first match in list order, so
+    two microphones truncated to the same 31-character name pick the first.
+    """
+    if mic_device is None:
+        return None, None
+    if isinstance(mic_device, int) and not isinstance(mic_device, bool):
+        try:
+            info = sd.query_devices(mic_device)
+        except (sd.PortAudioError, ValueError):
+            return None, (f"microphone device {mic_device} not found, "
+                          "using the Windows default")
+        if info["max_input_channels"] > 0:
+            return mic_device, None
+        return None, (f"microphone device {mic_device} is not an input device, "
+                      "using the Windows default")
+    for index, name in _input_devices():
+        if name == mic_device:
+            return index, None
+    return None, (f"microphone {mic_device!r} not found, "
+                  "using the Windows default")
+
+
+def reinitialize_audio():
+    """Make PortAudio re-read its device list (a microphone plugged in later).
+
+    PortAudio builds the list inside Pa_Initialize and keeps it, so only
+    Pa_Terminate + Pa_Initialize refreshes it (sounddevice.py:2918/2946). Never
+    call this while a stream is open: the controller stops the listener first.
+    """
+    sd._terminate()
+    sd._initialize()
+
+
 class Listener:
     """The recognition loop, with injectable key sender / audio source / events.
 
@@ -98,8 +177,9 @@ class Listener:
     today's single default command.
     audio_source: iterable of bytes chunks (the tests), or None for the real
     microphone. send_key: called with the hotkey string.
-    mic_device / model_path: the real microphone and the model directory
-    (settings.py supplies them per run; the defaults are today's values).
+    mic_device / model_path: the real microphone (None = Windows default, a
+    device name, or a legacy index -- resolved at every start) and the model
+    directory (settings.py supplies them per run; the defaults are today's values).
     """
 
     def __init__(self, events=None, stop_event=None, send_key=None,
@@ -198,8 +278,14 @@ class Listener:
 
     def _open_source(self, audio, source_done):
         if self.audio_source is None:
+            # Resolved at EVERY start: a saved name survives a replug or reboot
+            # (an index does not), and a missing one falls back to the default
+            # with a warning instead of failing the run.
+            device, warning = resolve_input_device(self.mic_device)
+            if warning is not None:
+                self.events.put({"type": "warning", "message": warning})
             return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCKSIZE,
-                                     dtype="int16", channels=1, device=self.mic_device,
+                                     dtype="int16", channels=1, device=device,
                                      callback=lambda indata, frames, time_info, status:
                                      audio.put(bytes(indata)))
         return _IterableSource(self.audio_source, audio, source_done)
diff --git a/settings.py b/settings.py
index 4522e34..b7c337d 100644
--- a/settings.py
+++ b/settings.py
@@ -45,7 +45,7 @@ class Settings:
 
     commands: list[Command] = dataclasses.field(default_factory=default_commands)
     version: int = DEFAULT_VERSION
-    mic_device: int | None = MIC_DEVICE
+    mic_device: int | str | None = MIC_DEVICE
     model_path: str = MODEL_PATH
 
 
@@ -96,6 +96,21 @@ def _cooldown_problem(value):
     return None
 
 
+def _mic_problem(value):
+    """The one mic_device rule: null, an index >= 0, or a device name.
+
+    A name is the durable form (a Windows device INDEX changes when a headset is
+    plugged in); an int is the legacy setting and is still honoured.
+    """
+    if value is None:
+        return None
+    if isinstance(value, str) and value:
+        return None
+    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
+        return None
+    return "must be a device name, a device index or null"
+
+
 def _duplicate_problem(phrase, phrases):
     """The one duplicate rule: a phrase belongs to exactly one command."""
     for other in phrases:
@@ -192,11 +207,9 @@ def load(path=None):
                         version=data.get("version", DEFAULT_VERSION),
                         mic_device=data.get("mic_device", MIC_DEVICE),
                         model_path=data.get("model_path", MODEL_PATH))
-    if not (settings.mic_device is None
-            or (isinstance(settings.mic_device, int)
-                and not isinstance(settings.mic_device, bool))):
-        errors.append("mic_device must be an integer device index or null, "
-                      "using the default")
+    mic_problem = _mic_problem(settings.mic_device)
+    if mic_problem is not None:
+        errors.append(f"mic_device {mic_problem}, using the default")
         settings.mic_device = MIC_DEVICE
     if not isinstance(settings.model_path, str) or not settings.model_path:
         errors.append("model_path must be a non-empty string, using the default")
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
new file mode 100644
index 0000000..924d9d8
--- /dev/null
+++ b/tests/test_mic_picker.py
@@ -0,0 +1,492 @@
+"""The microphone picker (v1-01b): a saved device NAME, resolved at every start.
+
+`mic_device` may be null (the Windows default mic, unchanged), a legacy index
+(int) or a device name (str). The picker lists the input devices of ONE host API
+-- `sounddevice`'s default one, MME on this PC -- because MME is the only host
+API whose every input takes the listener's 16000 Hz / 1 channel / int16
+(measured: WASAPI raises "Invalid sample rate [-9997]", WDM-KS "Sample format not
+supported [-9994]") and it is the family `device=None` already opens.
+
+Everything here is real: sounddevice's own device list and `check` calls (which
+open NO stream: `check_input_settings` ends in `Pa_IsFormatSupported`,
+sounddevice.py:691-694), real CustomTkinter on the pytest main thread with a
+withdrawn root, real settings files under tmp_path, the session's real Vosk model
+and a real Listener on an injected audio source. tests/conftest.py forbids the
+real keyboard, microphone and APPDATA path, so no stream is ever opened.
+
+A test file is copied onto the pre-fix tree as it is, so nothing here imports a
+name this item adds at module level: `input_device_names()` / `resolve_input_device()`
+/ the window's `mic_menu` are reached through `_require` guards that fail as a
+plain assertion ("not built yet"), never as a load error (L18).
+"""
+
+import json
+import queue
+import threading
+import time
+
+import pytest
+import sounddevice as sd
+
+import app_helpers
+import controller as controller_module
+import editor_helpers
+import listener
+import settings
+
+MIC_DEFAULT = "Windows default"
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+MIC_COLUMNS = ("mic_menu", "mic_apply_button", "mic_refresh_button",
+               "mic_notice_label")
+
+
+# ---- what this PC really has ---------------------------------------------
+
+def mme_inputs():
+    """(index, name) of every real INPUT device of the picker's host API.
+
+    Read from the real `query_devices()` / `query_hostapis()`
+    (sounddevice.py:462, :615; both are plain PortAudio queries: no stream).
+    """
+    devices = []
+    for index in sd.query_hostapis(sd.default.hostapi)["devices"]:
+        info = sd.query_devices(index)
+        if info["max_input_channels"] > 0:
+            devices.append((index, info["name"]))
+    return devices
+
+
+def output_only_index():
+    """The index of a real OUTPUT-only device (any host API), or None."""
+    for index, info in enumerate(sd.query_devices()):
+        if info["max_input_channels"] == 0:
+            return index
+    return None
+
+
+def input_device_names():
+    """`listener.input_device_names()` with an L18 guard."""
+    names = getattr(listener, "input_device_names", None)
+    if names is None:
+        pytest.fail("the microphone picker is not built yet", pytrace=False)
+    return names()
+
+
+def resolve_input_device(mic_device):
+    """`listener.resolve_input_device()` with an L18 guard."""
+    resolve = getattr(listener, "resolve_input_device", None)
+    if resolve is None:
+        pytest.fail("the microphone picker is not built yet", pytrace=False)
+    return resolve(mic_device)
+
+
+def require_picker(window):
+    """The window with its Microphone section, or a plain assertion (L18)."""
+    for name in MIC_COLUMNS:
+        if not hasattr(window, name):
+            pytest.fail("the microphone picker is not built yet", pytrace=False)
+    return window
+
+
+# ---- files ----------------------------------------------------------------
+
+def write_settings(path, **extra):
+    data = {"commands": ONE_COMMAND}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def make_controller(settings_path, model, chunks=app_helpers.never_ending_audio):
+    """A real AppController that records every Listener's settings object.
+
+    The factory keeps `config`, so a test can assert what the ONE apply path
+    handed the restarted run -- and resolve it exactly as the run would.
+    """
+    made = []
+
+    def factory(config, events, stop_event):
+        made.append(config)
+        return listener.Listener(events=events, stop_event=stop_event,
+                                 send_key=app_helpers.Sender(),
+                                 audio_source=chunks(), model=model,
+                                 commands=config.commands,
+                                 mic_device=config.mic_device)
+
+    controller = controller_module.AppController(settings_path=settings_path,
+                                                 listener_factory=factory)
+    controller.use_model(model)
+    controller.made_configs = made
+    return controller
+
+
+def seen_device(config):
+    """The device index a run built from `config` opens (no stream: a recorder)."""
+    seen = {}
+
+    class Recorder:
+        def __init__(self, **kwargs):
+            seen.update(kwargs)
+
+    original = sd.RawInputStream
+    sd.RawInputStream = Recorder
+    try:
+        run = controller_module.build_listener(config, queue.Queue(),
+                                               threading.Event())
+        run._open_source(queue.Queue(), threading.Event())
+    finally:
+        sd.RawInputStream = original
+    return seen.get("device", "<no device passed>")
+
+
+# ---- the regression -------------------------------------------------------
+
+def test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG(tmp_path):
+    """REGRESSION: MICNAME_REG - a saved NAME is loaded and resolved at start.
+
+    A settings.json holding a real MME device name must load with no error and
+    keep the name; the run's audio source then opens that name's INDEX, never the
+    name itself: `sd.query_devices("<name>")` raises "Multiple input/output
+    devices found" here (4 host APIs list the same mic), and a WASAPI index
+    cannot open 16000 Hz at all.
+    """
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    index, name = inputs[-1]              # a real MME mic, not the Sound Mapper
+    path = write_settings(tmp_path / "settings.json", mic_device=name)
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.mic_device == name
+
+    assert type(seen_device(config)) is int
+    assert seen_device(config) == index
+
+
+# ---- the resolver (real device list of this PC) ---------------------------
+
+def test_the_resolver_answers_every_form_of_the_setting():
+    """null / an input index / an output-only index / a name / an unknown name."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    index, name = inputs[-1]
+    output_only = output_only_index()
+    if output_only is None:
+        pytest.skip("this PC has no output-only device")
+
+    assert resolve_input_device(None) == (None, None)
+    assert resolve_input_device(index) == (index, None)
+    assert resolve_input_device(output_only) == (
+        None, f"microphone device {output_only} is not an input device, "
+              "using the Windows default")
+    assert resolve_input_device(999999) == (
+        None, "microphone device 999999 not found, using the Windows default")
+    assert resolve_input_device(name) == (index, None)
+    assert resolve_input_device("Microphone (gone)") == (
+        None, "microphone 'Microphone (gone)' not found, "
+              "using the Windows default")
+
+
+def test_the_device_list_is_each_input_of_the_one_host_api_once():
+    """Every input device of the picker's host API, and no name twice."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+
+    expected = []
+    for _, name in inputs:
+        if name not in expected:
+            expected.append(name)
+
+    assert input_device_names() == expected
+
+
+# ---- settings.json --------------------------------------------------------
+
+@pytest.mark.parametrize("value, expected_errors, expected_mic", [
+    (None, [], None),
+    (2, [], 2),
+    ("Microphone (test device)", [], "Microphone (test device)"),
+    (-1, ["mic_device must be a device name, a device index or null, "
+          "using the default"], None),
+    ("", ["mic_device must be a device name, a device index or null, "
+          "using the default"], None),
+    (3.5, ["mic_device must be a device name, a device index or null, "
+           "using the default"], None),
+    ([], ["mic_device must be a device name, a device index or null, "
+          "using the default"], None),
+])
+def test_mic_device_validation(tmp_path, value, expected_errors, expected_mic):
+    """null | an index >= 0 | a non-empty name; anything else = error + default."""
+    path = write_settings(tmp_path / "settings.json", mic_device=value)
+    before = path.read_text(encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert errors == expected_errors
+    assert config.mic_device == expected_mic
+    assert path.read_text(encoding="utf-8") == before      # never rewritten
+
+
+def test_a_saved_name_round_trips_through_the_file(tmp_path):
+    """save() writes the name as JSON text and load() gives it back unchanged."""
+    path = tmp_path / "settings.json"
+
+    settings.save(settings.Settings(mic_device="Microphone (test device)"), path)
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.mic_device == "Microphone (test device)"
+    assert written(path)["mic_device"] == "Microphone (test device)"
+
+
+# ---- the picker in the window --------------------------------------------
+
+@pytest.fixture(scope="session")
+def mic_root():
+    """ONE withdrawn CTk root for this module (a fresh interpreter per test flakes)."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(mic_root):
+    made = []
+
+    def build(made_controller, **kwargs):
+        window = app_helpers.make_window(made_controller, root=mic_root, **kwargs)
+        made.append(window)
+        return window
+
+    yield build
+    for window in made:
+        app_helpers.discard_window(window, mic_root)
+
+
+def test_the_picker_lists_the_default_and_every_input_name_once(tmp_path, model,
+                                                               windows):
+    """The menu is "Windows default" + this host API's input names, no duplicates."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+
+        # The picker reads the list on the Tk thread: measured, the first
+        # query_devices() costs 0.2 ms (sounddevice's 262 ms import is paid when
+        # listener.py is imported, never in a Tk callback), so the call must stay
+        # well under the 100 ms budget (L31).
+        began = time.perf_counter()
+        names_read = input_device_names()
+        enum_ms = (time.perf_counter() - began) * 1000
+        assert enum_ms < 100, f"enumeration took {enum_ms:.0f} ms"
+
+        values = list(window.mic_menu.cget("values"))
+
+        assert values[0] == MIC_DEFAULT
+        assert values[1:] == names_read
+        assert values[1:] == input_device_names()
+        assert len(values) == len(set(values))
+        assert window.mic_menu.get() == MIC_DEFAULT      # the saved null
+    finally:
+        controller.exit()
+
+
+def test_the_picker_preselects_the_saved_name(tmp_path, model, windows):
+    """A saved name that this PC still has is the menu's selected value."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json", mic_device=name)
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+
+        assert window.mic_menu.get() == name
+        assert name in window.mic_menu.cget("values")
+    finally:
+        controller.exit()
+
+
+def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, model,
+                                                                    windows):
+    """The "(not connected)" label is display only: Apply saves the NAME again."""
+    saved = "Microphone (gone)"
+    path = write_settings(tmp_path / "settings.json", mic_device=saved)
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        label = saved + " (not connected)"
+
+        assert window.mic_menu.get() == label
+        assert label in window.mic_menu.cget("values")
+        assert label not in input_device_names()
+
+        window.mic_apply_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == saved
+        assert controller.snapshot()["listening"] is False   # paused stays paused
+        assert app_helpers.listener_threads() == []
+        assert window.mic_message == ""                      # a clean apply
+    finally:
+        controller.exit()
+
+
+def test_a_legacy_index_is_shown_as_a_label_and_apply_keeps_it(tmp_path, model,
+                                                              windows):
+    """A legacy int is not a name: it shows as such and stays that int."""
+    path = write_settings(tmp_path / "settings.json", mic_device=4)
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+
+        assert window.mic_menu.get() == "device 4 (legacy index)"
+        assert window.mic_menu.get() in window.mic_menu.cget("values")
+
+        window.mic_apply_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == 4
+    finally:
+        controller.exit()
+
+
+def test_apply_while_listening_restarts_one_listener_with_that_microphone(tmp_path,
+                                                                        model,
+                                                                        windows):
+    """A pick + Apply saves the name and restarts ONE run that opens its index."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    index, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json")     # mic_device: null
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: len(app_helpers.listener_threads()) == 1)
+        window.show_commands_tab()
+        require_picker(window)
+        assert window.mic_menu.get() == MIC_DEFAULT
+
+        # a dropdown pick writes the shown value and runs no command; set() is
+        # the same write without the command (ctk_optionmenu.py:365-395)
+        window.mic_menu.set(name)
+        window.mic_apply_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == name
+        assert controller.listening is True
+        assert len(app_helpers.listener_threads()) == 1     # never two listeners
+        assert window.mic_menu.get() == name
+        config = controller.made_configs[-1]
+        assert config.mic_device == name
+        assert seen_device(config) == index                 # resolved at start
+    finally:
+        controller.exit()
+
+
+def test_a_missing_microphone_warns_and_the_run_uses_the_default(monkeypatch):
+    """No name match: a warning event and device=None, never a crash."""
+    seen = {}
+
+    class Recorder:
+        def __init__(self, **kwargs):
+            seen.update(kwargs)
+
+    monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)
+    events = queue.Queue()
+    run = listener.Listener(events=events, mic_device="Microphone (gone)")
+
+    run._open_source(queue.Queue(), threading.Event())
+
+    assert seen["device"] is None
+    assert events.get_nowait() == {
+        "type": "warning",
+        "message": "microphone 'Microphone (gone)' not found, "
+                   "using the Windows default"}
+
+
+def test_a_phraseless_warning_reaches_the_status_tab_and_the_tooltip(tmp_path,
+                                                                     model):
+    """The mic warning has no "phrase": it must not be swallowed as an error."""
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    try:
+        controller.events.put({"type": "warning",
+                               "message": "microphone 'gone' not found"})
+        assert app_helpers.wait_until(
+            lambda: bool(controller.snapshot()["warnings"]))
+        snapshot = controller.snapshot()
+        assert snapshot["warnings"] == ("microphone 'gone' not found",)
+        assert snapshot["errors"] == ()
+        assert "microphone 'gone' not found" in controller.tooltip
+
+        # a warning that DOES name a command keeps its prefix
+        controller.events.put({"type": "warning", "phrase": "discord clip that",
+                               "message": "ignoring this command"})
+        assert app_helpers.wait_until(
+            lambda: len(controller.snapshot()["warnings"]) == 2)
+        assert controller.snapshot()["warnings"][1] == (
+            "discord clip that: ignoring this command")
+    finally:
+        controller.exit()
+
+
+def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, windows):
+    """Refresh re-initializes PortAudio with the listener stopped, on a worker."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: len(app_helpers.listener_threads()) == 1)
+        window.drain()      # the first paint (new rows) is the window's, not Refresh's
+
+        began = time.perf_counter()
+        window.refresh_microphones_clicked()
+        click_ms = (time.perf_counter() - began) * 1000
+
+        longest = [0.0]
+
+        def refreshed():
+            started = time.perf_counter()
+            window.drain()
+            longest[0] = max(longest[0], (time.perf_counter() - started) * 1000)
+            return window.refreshing is False
+
+        assert app_helpers.wait_until(refreshed, timeout=15.0, step=0.02)
+        assert click_ms < 100, f"the Refresh click blocked the Tk thread {click_ms:.0f} ms"
+        assert longest[0] < 100, f"a drain blocked the Tk thread {longest[0]:.0f} ms"
+        # _terminate() + _initialize() balance out: sounddevice's counter is 1
+        # again (sounddevice.py:2938/2954)
+        assert sd._initialized == 1
+        assert window.mic_names == input_device_names()
+        assert list(window.mic_menu.cget("values"))[0] == MIC_DEFAULT
+        assert window.mic_message == "microphones refreshed"
+        assert controller.listening is True
+        assert len(app_helpers.listener_threads()) == 1
+    finally:
+        controller.exit()
diff --git a/tests/test_settings.py b/tests/test_settings.py
index 8f155d3..5797e53 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -229,9 +229,9 @@ def test_non_object_entry_is_dropped(tmp_path):
 def test_wrong_type_mic_device_and_model_path_use_defaults(tmp_path):
     """A bad device/path falls back field by field, adds one error, rewrites nothing."""
     config, errors = load_broken(tmp_path, None,
-                                 mic_device="0", model_path=42)
+                                 mic_device=3.5, model_path=42)
 
-    assert errors == ["mic_device must be an integer device index or null, "
+    assert errors == ["mic_device must be a device name, a device index or null, "
                       "using the default",
                       "model_path must be a non-empty string, using the default"]
     assert config.mic_device is listener.MIC_DEVICE
@@ -313,19 +313,30 @@ def test_run_uses_instance_model_path_not_the_global(monkeypatch):
 
 
 def test_mic_stream_uses_instance_mic_device(monkeypatch):
-    """_open_source passes the instance's device index, never the module global."""
+    """_open_source passes the instance's legacy device index (a real INPUT).
+
+    The old value here was 4, an OUTPUT-only MME device: a legacy index is only
+    honoured while it is an INPUT, so that value now falls back to the Windows
+    default with a warning (see tests/test_mic_picker.py).
+    """
     seen = {}
 
     class Recorder:
         def __init__(self, **kwargs):
             seen.update(kwargs)
 
+    inputs = [index
+              for index in listener.sd.query_hostapis(
+                  listener.INPUT_HOST_API)["devices"]
+              if listener.sd.query_devices(index)["max_input_channels"] > 0]
+    if not inputs:
+        pytest.skip("this PC has no input device")
     monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)
-    listen = listener.Listener(mic_device=4)
+    listen = listener.Listener(mic_device=inputs[0])
 
     listen._open_source(queue.Queue(), threading.Event())
 
-    assert seen["device"] == 4
+    assert seen["device"] == inputs[0]
 
 
 def drain_events(events):
diff --git a/window.py b/window.py
index 62b0a0d..e84002c 100644
--- a/window.py
+++ b/window.py
@@ -48,6 +48,19 @@ Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
     variable's trace, never on the command alone.
   * `CTkSlider` quantizes to `number_of_steps` (:375-381); 0.50-1.00 in 50 steps
     gives the 0.01 step the design asks for.
+
+Microphone picker (v1-01b), same installed CustomTkinter 6.0.0:
+  * `CTkOptionMenu.cget("values")` returns a copy of the list (:331-332) and
+    `configure(values=...)` replaces it WITHOUT touching the selection
+    (:271-273); `set(value)` writes the shown value but does not validate it
+    against `values` and does not run the command (:385-395), while a real
+    dropdown pick runs it (:365-375). So a label that is not a device ("Windows
+    default", "<name> (not connected)", "device <n> (legacy index)") is
+    display-only and the window maps it back to the saved value itself.
+  * The list is read on the Tk thread: `import sounddevice` costs 262 ms and
+    happens when this module is imported (listener.py imports it at line 48),
+    while the first `query_devices()` is measured 0.2 ms. Refresh re-initializes
+    PortAudio (57-262 ms), so it runs on DEVICES_THREAD through the controller.
 """
 
 import gc
@@ -61,7 +74,7 @@ import customtkinter as ctk
 
 import settings
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
-from listener import unknown_words
+from listener import input_device_names, unknown_words
 
 TITLE = "Voice Commands"
 GEOMETRY = "460x700"       # the whole inline form fits (item cap ~720)
@@ -70,6 +83,7 @@ DRAIN_MS = 100           # the drain timer: idle drain does no work at all
 HISTORY_ROWS = 20        # newest first, out of the controller's 50
 TOGGLE_THREAD = "vcv-toggle"
 APPLY_THREAD = "vcv-apply"
+DEVICES_THREAD = "vcv-devices"
 MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
 
 STATUS_TAB = "Status"
@@ -94,6 +108,16 @@ REQUEST_REFRESH = "refresh"
 REQUEST_OPEN = "open"
 REQUEST_EXIT = "exit"
 REQUEST_APPLIED = "applied"      # (REQUEST_APPLIED, ok, message) from APPLY_THREAD
+REQUEST_DEVICES = "devices"      # (REQUEST_DEVICES, names, message) from DEVICES_THREAD
+_KEEP_MIC = object()             # "use the loaded mic_device" for _start_apply
+
+# The Microphone section's labels; only "Windows default" and a real device name
+# can be saved -- the other two map back to the setting they show.
+MIC_DEFAULT = "Windows default"
+MIC_NOT_CONNECTED = "{name} (not connected)"
+MIC_LEGACY = "device {index} (legacy index)"
+MIC_REFRESHED = "microphones refreshed"
+MIC_UNREADABLE = "could not read the microphones: {}"
 
 
 class StatusWindow:
@@ -117,6 +141,14 @@ class StatusWindow:
         self.apply_running = False
         self.apply_message = ""
         self.editor_notice = ""
+        # The Microphone section (v1-01b): the names last read, the label ->
+        # saved value map, and whether a refresh is in flight.
+        self.mic_names = None
+        self.mic_message = ""
+        self.refreshing = False
+        self._mic_values = {}
+        self._mic_key = None
+        self._mic_notice = None
         self._poll_job = None
         self._editor_key = None
         self._rendered = {}
@@ -178,6 +210,8 @@ class StatusWindow:
                 # APPLY_THREAD's result, or any other worker's tuple payload.
                 if kind[0] == REQUEST_APPLIED:
                     self._finish_apply(kind[1], kind[2])
+                elif kind[0] == REQUEST_DEVICES:
+                    self._finish_refresh(kind[1], kind[2])
             elif kind == REQUEST_OPEN:
                 self.show()
             elif kind == REQUEST_EXIT:
@@ -379,6 +413,29 @@ class StatusWindow:
         self.form_message_label.grid(row=12, column=0, columnspan=2, sticky="ew")
         self.form_frame.grid_remove()
 
+        # The Microphone section (v1-01b): one host API's input devices, the
+        # Windows default, and an Apply that goes through the SAME apply path.
+        microphone = ctk.CTkFrame(scroller, fg_color="transparent")
+        microphone.grid(row=6, column=0, sticky="ew", pady=(10, 2))
+        microphone.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(microphone, text="Microphone", anchor="w",
+                     font=ctk.CTkFont(size=12, weight="bold")).grid(
+            row=0, column=0, columnspan=3, sticky="ew")
+        self.mic_menu = ctk.CTkOptionMenu(microphone, values=[MIC_DEFAULT],
+                                          width=250, dynamic_resizing=False)
+        self.mic_menu.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 4))
+        self.mic_refresh_button = ctk.CTkButton(
+            microphone, text="Refresh", width=70, fg_color="transparent",
+            border_width=1, command=self.refresh_microphones_clicked)
+        self.mic_refresh_button.grid(row=1, column=2, padx=(4, 0))
+        self.mic_apply_button = ctk.CTkButton(microphone, text="Apply", width=70,
+                                             command=self.mic_apply_clicked)
+        self.mic_apply_button.grid(row=2, column=0, sticky="w")
+        self.mic_notice_label = ctk.CTkLabel(microphone, text="", anchor="w",
+                                             justify="left", wraplength=260,
+                                             text_color=MUTED)
+        self.mic_notice_label.grid(row=2, column=1, columnspan=2, sticky="ew")
+
         # Live validation: every write to a field (typed, insert()ed, set() on
         # the slider) runs _on_form_change (CTkEntry traces its variable,
         # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
@@ -405,13 +462,24 @@ class StatusWindow:
         if self.tabs.get() != COMMANDS_TAB:
             return
         self.controller.ensure_editor_ready()   # settings now, model on vcv-model
+        if self.mic_names is None:
+            # Measured: sounddevice's 262 ms import is paid when this module is
+            # imported, the first query_devices() is 0.2 ms -- so the list is
+            # read here and the Tk thread never waits on a device query (L31).
+            try:
+                self.mic_names = input_device_names()
+            except Exception as exc:              # noqa: BLE001 - shown in the tab
+                self.mic_names = []
+                self.mic_message = MIC_UNREADABLE.format(exc)
         self._paint_editor()
         self.check_model()
 
     def _paint_editor(self):
-        """Repaint the rows and the form from the controller's loaded settings."""
+        """Repaint the rows, the picker and the form from the loaded settings."""
         self._assert_main_thread()
-        self._render_editor(self.controller.editor_state())
+        state = self.controller.editor_state()
+        self._render_editor(state)
+        self._render_microphone(state)
         self._update_form()
 
     def _render_editor(self, state):
@@ -638,12 +706,17 @@ class StatusWindow:
         self._close_form()
         self._paint_editor()
 
-    def _start_apply(self, commands, state):
-        """Save + restart on a worker thread: stopping a run may take 2 s."""
+    def _start_apply(self, commands, state, mic_device=_KEEP_MIC):
+        """Save + restart on a worker thread: stopping a run may take 2 s.
+
+        mic_device: the picker's choice; omitted, the loaded setting is kept.
+        """
         self._assert_main_thread()
         new_settings = settings.Settings(commands=commands,
                                          version=state["version"],
-                                         mic_device=state["mic_device"],
+                                         mic_device=(state["mic_device"]
+                                                     if mic_device is _KEEP_MIC
+                                                     else mic_device),
                                          model_path=state["model_path"])
         self.apply_running = True
         self.apply_message = ""
@@ -704,8 +777,105 @@ class StatusWindow:
         self._render_commands(snapshot["commands"])
         self._render_history(snapshot["history"])
         self._render_notice(snapshot)
-        self._render_editor(self.controller.editor_state())
-        self._update_form()
+        self._paint_editor()
+
+    def _render_microphone(self, state):
+        """(Re)build the picker's list only when the saved mic or the list changed.
+
+        A repaint on every drain must NOT rebuild it: that would silently reset a
+        half-made choice. The labels that are not device names map back to the
+        setting they display, so Apply can never save a label as a device name.
+        """
+        self._assert_main_thread()
+        self._set_mic_notice(self.mic_message)
+        wanted = "disabled" if (bool(state["errors"]) or self.apply_running
+                                or self.refreshing) else "normal"
+        for widget in (self.mic_menu, self.mic_apply_button,
+                       self.mic_refresh_button):
+            # Only on a change: an option menu redraws on every configure (:225-230)
+            # and an idle drain must stay free.
+            if widget.cget("state") != wanted:
+                widget.configure(state=wanted)
+        if self.mic_names is None:
+            return
+        saved = state["mic_device"]
+        names = list(self.mic_names)
+        key = (saved, tuple(names))
+        if key == self._mic_key:
+            return
+        self._mic_key = key
+        labels = [MIC_DEFAULT] + names
+        self._mic_values = {MIC_DEFAULT: None, **{name: name for name in names}}
+        selected = MIC_DEFAULT
+        if isinstance(saved, str) and saved not in names:
+            selected = MIC_NOT_CONNECTED.format(name=saved)
+            labels.append(selected)
+            self._mic_values[selected] = saved
+        elif isinstance(saved, str):
+            selected = saved
+        elif isinstance(saved, int) and not isinstance(saved, bool):
+            selected = MIC_LEGACY.format(index=saved)
+            labels.append(selected)
+            self._mic_values[selected] = saved
+        self.mic_menu.configure(values=labels)
+        self.mic_menu.set(selected)
+
+    def _set_mic_notice(self, text):
+        if text == self._mic_notice:
+            return
+        self._mic_notice = text
+        self.mic_notice_label.configure(text=text)
+
+    def _mic_choice(self):
+        """The setting the picker's shown label means (a label is display only)."""
+        self._assert_main_thread()
+        label = self.mic_menu.get()
+        return self._mic_values.get(label, label)
+
+    def mic_apply_clicked(self):
+        """The Microphone section's Apply: save this choice via the one apply path."""
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if state["errors"] or self.apply_running or self.refreshing:
+            return
+        self._start_apply(list(state["commands"]), state,
+                          mic_device=self._mic_choice())
+
+    def refresh_microphones_clicked(self):
+        """Refresh: re-read the device list on a worker thread, never on Tk.
+
+        A microphone plugged in after start is only visible after PortAudio is
+        re-initialized (listener.reinitialize_audio), a measured 57-262 ms, and
+        the controller does that with the listener stopped (one apply path).
+        """
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if self.refreshing or self.apply_running or state["errors"]:
+            return
+        self.refreshing = True
+        self.mic_message = ""
+        self._render_microphone(state)
+        threading.Thread(target=self._refresh_worker, name=DEVICES_THREAD,
+                         daemon=True).start()
+
+    def _refresh_worker(self):
+        """On DEVICES_THREAD: no Tk at all; the result goes through the queue."""
+        try:
+            names, message = self.controller.refresh_input_devices()
+        except Exception as exc:               # noqa: BLE001 - shown in the tab
+            names, message = None, MIC_UNREADABLE.format(exc)
+        self.requests.put((REQUEST_DEVICES, names, message))
+
+    def _finish_refresh(self, names, message):
+        """On the main thread: adopt the new list and repaint the picker."""
+        self._assert_main_thread()
+        self.refreshing = False
+        if names is not None:
+            self.mic_names = list(names)
+        self.mic_message = message or MIC_REFRESHED
+        self._mic_key = None                   # the list may have changed
+        self._paint_editor()
+        self._dirty = True
 
     def _render_status(self, snapshot):
         if self._rendered.get("status") != snapshot["status_text"]:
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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