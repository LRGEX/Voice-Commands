# Gate 1 request — item v1-01a-commands-editor (2026-12-05T01:17:00.347Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER        v1-01a commands editor — Tier 2 · KIND code · risk high
SYMPTOM            Not a defect (feature gap). `grep -n "CTkEntry\|CTkSlider\|CTkTabview" window.py` → no output: window.py:165-206 builds only labels, a switch and a scroll frame, so the command list is read-only. Measured gap: with 2 commands on disk, a never-started (`--paused`) controller reports `snapshot()["commands"] == ()` (probe1). Baseline green: `py -3 -m pytest -q tests/test_settings.py` → 38 passed, exit 0 (RL8: only that file run).
ROOT CAUSE         Missing seams + three measured traps the fix must not walk into.
  1 MEASURED no shared validation seam: `hasattr(settings, "validate_command") == False`; the duplicate rule lives only inside `load()` (settings.py:148-153); `hasattr(listener, "unknown_words") == False`, the word check is inline in `Listener._known_commands` (listener.py:166-176). Vocab probe: `vosk_model_find_word` → "zzqx" -1, "banana" 103343, "smoothie" 65902, "kitchen" 38274.
  2 MEASURED model cost: `Model(path)` 0.51–0.58 s and +121 MB working set (33→154 MB; a second load →271 MB). Reuse is proven: one Model ran two sequential `Listener.run()`s on phrase.wav (alt+c twice) and other.wav → ctrl+f1; 200 `find_word` calls from the main thread while a recognizer decoded: 0.000 s, exactly the expected 50 unknowns, no crash (probe3/probe5). ⇒ load once, share, never twice; never on the Tk thread (>100 ms rule).
  3 MEASURED restart cost: 10 sequential stop+start cycles with a real Listener = 0.68 s total, worst cycle 109 ms, peak 1 live `vcv-listener` thread (probe8) ⇒ apply must run off the main thread.
  4 MEASURED DEADLOCK: `_toggle_lock` (controller.py:71) is a plain `threading.Lock` and BOTH `_start_listener` (controller.py:131) and `stop_listener` (controller.py:171) take it. `with c._toggle_lock: c.stop_listener(); c.start_listener()` never returns — probe2: apply thread still alive after 5 s, its only blocker is itself. Apply needs `_stop_locked`/`_start_locked` + ONE acquisition, or the editor freezes the app.
  5 MEASURED save race: `save()` writes a FIXED temp name (settings.py:181 `temp = target + ".tmp"`); two threads saving the same path → 599/600 `PermissionError [WinError 32]` on `os.replace` (probe6). File stayed valid JSON, no .tmp left ⇒ the editor's save must never overlap an apply's save/restart.
  6 MEASURED pin conflict: the editor list cannot be `controller.commands` — it stays `()` until a run starts (controller.py:155) and tests/test_window.py:128-136 pins the `NO_COMMANDS` placeholder. Keep `commands` as is; add a separate controller-side loaded settings object.
INVESTIGATOR AGREEMENT   "single investigator"
PLAN + TEST RADIUS
  • settings.py: extract `_duplicate_problem(phrase, others)` (message text unchanged, test_settings.py:159 pins "duplicate phrase"); add `validate_command(command, others) -> list[str]` = the four existing rules + that duplicate rule, each string field-prefixed ("phrase: …", "hotkey: …", "min_confidence: …", "cooldown_sec: …") so the tab can place it under its field. `load()`/`_parse_command` behaviour and messages untouched.
  • listener.py: `unknown_words(model, phrase) -> list[str]`; `_known_commands` calls it (identical grammar, warning text and event order).
  • controller.py: `__init__(..., model=None)`; load settings ONCE at construction into `self.settings`/`self.settings_errors` (leave `self.commands` and `self.errors` semantics exactly as now); `preload_model()` on a `vcv-model` thread for app.py (tests inject the session model); pass the model to the factory as a 4th arg defaulting to `None` (all 5 existing factories take `model=None`, so they keep working pre- and post-fix); `apply_settings(new_settings) -> (ok, message)` = save + `_stop_locked` + (`_start_locked` only if it was listening) in ONE lock section, `_notify()` at the end (L19), a refused join ⇒ "could not restart, try again" and no second start.
  • window.py: `CTkTabview` with "Status" (today's widgets, same attribute names, same pins) + "Commands" (rows, inline form, per-field messages, confirm-in-tab, Delete disabled on the last row, "checking the model…" + Save disabled until the model is ready, re-checked by a main-thread `after` timer — NOT in `drain`, which tests/test_window.py:152 pins as snapshot-free when idle); Save/Delete run on a worker thread ("vcv-apply") and report back through `requests`; every new Tk method starts with `_assert_main_thread` (window.py:335).
  • REGRESSION: `test_add_a_second_command_through_the_form_REG` in `tests/test_commands_editor.py` (+ `tests/editor_helpers.py`); run `py -3 -m pytest -q tests/test_commands_editor.py` from repo root. Pre-fix it must fail AS AN ASSERTION: the file imports only pre-existing names at module level and its first touch goes through a helper that does `pytest.fail("the commands editor is not built yet", pytrace=False)` (the app_helpers pattern), never a module-level import of `validate_command`.
  • Must stay green: the full suite `py -3 -m pytest -q` (108 today) — cross-cutting: controller lock refactor + a window restructure. Named risks: test_settings.py (all load/save pins, 38), test_controller.py:263 (join budget / never doubled), :84 and :105 (self-ended run, warnings), test_window.py:105-168 and :392 (list, idle drain, thread REG), test_tray.py, test_multi_command.py, test_listener.py.
ALTERNATIVES CONSIDERED
  1 Editor loads settings itself on tab open and calls the four private rule functions: rejected — the design wants one public rule function so load() and the editor cannot drift, and it would create a second owner of the settings state.
  2 Literal design reading (Save calls `settings.save()` on the main thread, then the controller restarts): rejected only as "unserialised" — two overlapping saves raise PermissionError (measured); either the save moves inside the locked apply, or Save must be disabled while an apply is in flight.
  3 `listener.model = model` after the factory instead of a 4th factory arg: rejected — implicit attribute poking on test fakes; the defaulted 4th arg keeps all existing factories valid on both trees.
RISK / BLAST RADIUS   Refactoring `_toggle_lock` into `_start_locked`/`_stop_locked` touches the v0-04 guarantees: at most one listener thread, a refused join never starts another, `stop_listener`/`_note_end` notify themselves, `_note_end` keeps an error — none of that may change. Eager settings load at construction creates settings.json when absent (settings.py:126-131) before Listening was ever on (harmless, same bytes the first start writes) and surfaces a broken file's errors earlier — keep them OUT of `self.errors` (test_controller.py:126 pins that they come from a start). Status tab: identical widgets/pins, but wrapping in a tabview moves `grid_rowconfigure` from root (window.py:168) to the tab frame; no `root.after` from a worker thread (L22). Geometry `440x560` (window.py:43) has no room for rows + form — grow to ≤ ~720 px tall or make the Commands tab scrollable. Keep exactly ONE Model (+121 MB each). Must NOT change: recognition logic (grammar, exact-text equality, confidence, cooldown), settings.json shape/version, atomic-save semantics, tray/status agreement (L19), `.bat` files, `CLAUDE.md`, `.forge/`.
QUESTION FOR ARCHITECT   When the Vosk model cannot be loaded (missing folder / bad `model_path` ⇒ `Model(...)` raises), the vocabulary check cannot run: should the Commands tab (a) keep Save disabled with "the model could not be loaded" until a model exists, or (b) allow Save and show the phrase as "vocabulary unchecked" (the listener reports the model error anyway)?

## LESSONS PROPOSED
- customtkinter 6.0.0: `CTkSlider.set()` does NOT run its `command` (only `_update_value` does, ctk_slider.py:340 vs :382) and quantizes exactly to `number_of_steps` (0.5–1.0/50 → 0.90/0.95/0.53/0.99 measured); `CTkTabview.add(name)` returns the tab frame (ctk_tabview.py:384). Safe for a form reset loop.
- `settings.save()` uses ONE fixed `.tmp` name (settings.py:181): two concurrent saves on the same path raise `PermissionError [WinError 32]` (599/600 measured). Serialise saves; never save from two threads.
- One Vosk `Model` = 0.51 s + 121 MB WS, and it is safe to call `vosk_model_find_word` from the main thread while a recognizer decodes on the listener thread (200 calls 0.000 s, correct). Share one instance; a second copy doubles that memory.
- `AppController._toggle_lock` is non-reentrant and both `_start_listener` and `stop_listener` acquire it: nesting them (the obvious "apply settings" shape) deadlocks permanently (measured: still blocked after 5 s). Use `_start_locked`/`_stop_locked` helpers.
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-01a-commands-editor/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
