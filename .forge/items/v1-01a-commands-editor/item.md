ITEM: v1-01a commands editor — in the window: add, edit and delete voice commands (phrase, hotkey, confidence, cooldown) with live validation incl. the model vocabulary; Save writes settings.json atomically and restarts the listener
TIER: 2
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1a + Design intake I4 (general app: "add other phrases and hotkeys") + I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
Commands can be changed only by editing `%APPDATA%\VoiceCommands\settings.json` by hand and restarting the app. The
window (v0-05) shows them read-only. The user wants to manage commands in the window.

DESIGN (binding; lessons L16–L28 apply, especially L18, L19, L22–L24):
- Window layout: a `CTkTabview` with two tabs — "Status" (everything v0-05 shows, unchanged) and "Commands".
- Commands tab: one row per command (phrase → hotkey, confidence, cooldown) with Edit and Delete buttons, and an
  "Add command" button. Edit/Add opens an inline form (in the tab, not a new top-level window): phrase entry, hotkey
  entry, confidence slider 0.50–1.00 (step 0.01, value shown), cooldown entry (seconds). Buttons: Save, Cancel.
  Delete asks for a confirm inside the tab (no OS dialog). The list may not become empty: Delete on the last command
  is disabled with a short reason.
- Validation is LIVE (on every change) and reuses `settings.py`'s rules — expose ONE public function in settings.py,
  e.g. `validate_command(command, others) -> list[str]`, built from the existing `_phrase_problem`,
  `_hotkey_problem`, `_confidence_problem`, `_cooldown_problem` and the duplicate rule; `load()` keeps using the same
  rules (no behaviour change for load). Each problem shows under its field; Save is disabled while any problem exists.
- Vocabulary check in the editor: the SAME rule as `Listener._known_commands` — move the word check into one public
  function (e.g. `listener.unknown_words(model, phrase) -> list[str]`) used by both; Listener behaviour unchanged.
  The editor needs a loaded Vosk `Model`: the controller loads it ONCE (lazy, off the main thread or at startup before
  `mainloop`) and shares it with the listener factory and the editor. The main thread must never block > 100 ms on a
  model load (measure and write the number). Unknown words show as a warning under the phrase and disable Save.
- Save: build the new `Settings` (other fields unchanged), `settings.save()` (atomic, v0-02), then ask the controller to
  apply it: if listening → stop the listener (join, L18: a refused/unjoined stop keeps the old run registered and the
  apply reports "could not restart, try again" — never two listeners), start a new one with the saved settings; if
  paused → stay paused, the next start uses the new settings. A save error (disk) shows in the tab and changes nothing.
- Threads: unchanged rules — only the main thread touches Tk (L22); the restart runs in the controller (the dispatcher
  or a worker), never inside a Tk callback that blocks the main thread > 100 ms. Status tab, tray title and controller
  agree after every apply (L19).

SCOPE: `window.py`, `controller.py` (shared model, apply-settings), `settings.py` (public validate function, no rule
change), `listener.py` (public unknown-words function, no behaviour change), tests. `app.py`/`tray.py` only if wiring
needs it.

TESTS (real CustomTkinter on the pytest main thread, root withdrawn; real settings files under tmp_path; real Vosk
model; real Listener on WAV fixtures with an injected sender; L1–L28):
- add a valid second command through the form → Save → settings.json holds 2 commands → the listener restarted with
  both (a WAV of phrase B fires B's hotkey through the injected sender);
- edit: change A's hotkey → after Save a WAV of A fires the NEW hotkey;
- delete: delete B → file and listener have only A; Delete on the last command is disabled;
- validation: each bad field (phrase rules, bad hotkey, duplicate phrase, unknown word) shows its message and Save is
  disabled; fixing it enables Save;
- restart safety: Save while listening, 10 times in a row fast → never more than ONE live listener thread (count
  threads, L18 pattern: one run that refuses to stop → apply reports the failure, still one listener);
- paused: Save while paused → still paused, settings saved, next toggle-on uses them;
- thread rule: no Tk call off the main thread during apply (the v0-05 guard pattern + grep of `root.` call sites, L22);
- `load()` behaviour unchanged: the v0-02 settings tests pass unchanged;
- REGRESSION: the add-second-command test (pre-fix window has no editor).

MANUAL CHECK (builder): `py -3 app.py --paused --show` is NOT allowed while the user's tray app runs (it holds the
lock — a second start exits "already running"). Use the real `StatusWindow` in a test-like script with a tmp settings
path and listening OFF; take a screenshot of the Commands tab with the form open to the TEMP folder (not the repo).
Never show OS dialogs (L27).

OUT OF SCOPE: mic picker (v1-01b), hotkey recording by pressing keys, actions other than hotkeys, .exe, recognition
changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (CTkTabview, CTkSlider, CTkEntry trace/bind); test-only helpers live under `tests/` (L15); never open the
real mic, send real keys, show OS dialogs, touch the real APPDATA settings, or start app.py with listening ON.
