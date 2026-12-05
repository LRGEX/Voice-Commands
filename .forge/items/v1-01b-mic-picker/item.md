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
