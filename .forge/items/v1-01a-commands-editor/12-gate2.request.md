# Gate 2 request — item v1-01a-commands-editor (2026-12-05T03:29:58.873Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — does it fix the item?

**Claim (round-2 REJECT: the Tk thread waited on an in-flight model load and a second 121 MB `Model` was built) · PASS.**

- One registration: `controller.py:333-353` `_request_model` returns the in-flight `vcv-model` thread or `None` when loaded, holds `_model_lock` only briefly, never builds on the caller. The Tk path `_start_model_load` (`:324-331`) only registers. `_load_model` (`:371-382`) joins and is only reached from `_start_locked` (`:190`) on `vcv-start`/`vcv-apply`.
- Measured myself (real model, 0.5 s load already in flight): `ensure_editor_ready()` on the caller thread **0.56 ms**, loader constructed **1×**. Pre-fix worktree at 34e568f: **501 ms, 2×** (see tests below). Sibling paths: the only other `Model(...)` is the listener's failed-load fallback (`listener.py:122`), unchanged.
- Gate-1 corrections re-checked: broken file never saved over (`window.py:497-521`, byte-equality test); retry stops the stale run (`controller.py:407-419`); poll cancels the job it replaces and arms none after a load error (`window.py:682-686`); a failed load is retried (`controller.py:362-368`); Tk fonts finalized on the main thread (`window.py:786-801`; `tkinter/font.py:118-123` verified — `__del__` does issue a Tcl call).

## Tests

- `py -3 -m pytest -q` → **124 passed** (52.2 s).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **16 passed ×3** (20.2/20.8/20.8 s) — stable.
- `test_window + test_app + test_controller + test_settings + test_listener` → **74 passed**.
- Independent pre-fix check (temp worktree at 34e568f, the 3 changed test files copied, removed afterwards): **5 failed / 11 deselected**, each for the right defect: `the Tk thread waited 501 ms…`, `'' == 'could not restart, try again'` (stale run reported success), stacked `after#`, retry timeout, `fonts were never finalized`. No load-error text, no fixture accident.

**Test-quality note.** Real widgets/vars, real model/WAV/settings files; the fakes wrap the real model and are non-vacuous (each new assertion flips pre-fix). Gaps below.

## Q2 — findings

- **minor (reproduced)** — `window.py:612-631`: the form keeps `editing_index` from when it opened and Save writes `commands[self.editing_index]` without re-bounding it. The delete-confirm and the form can be open at once, and a failed apply saves the shorter list, so the form survives with a stale index. My probe (stuck listener, delete B + edit B, confirm → "could not restart", then Save): **`IndexError: list assignment index out of range`** inside the Tk callback (invisible under `pyw`); delete-0 + edit-0 instead silently edits the wrong row. Would be major only if a path existed without the refused stop / external file edit; I found none.
- **minor** — first `ensure_editor_ready()` blocks the Tk thread **123–136 ms** (3 fresh processes, idle, model warm): `settings.load` + cold `keyboard.parse_hotkey`. `controller.py:295-297` claims "a few ms, measured: 1 ms". Gate 1 puts `settings.load` on the caller, so no violation, but the only >100 ms Tk block and its documented number are both wrong.
- **minor** — `window.py:801` `gc.collect()` per `_clear`: measured **78–84 ms** for a 20-row clear, of which **18–20 ms** is the collect (vs 12 ms reported earlier); a drain can clear three lists. Under the item cap and it closes a real cross-thread `Font.__del__`, but it is a new Tk-thread cost outside the model-load blast radius (one collect at the end of `drain` would be cheaper).
- **minor (coverage)** — production model sharing is unpinned: every suite controller injects a factory, so `_make_listener`'s `model=model` (`controller.py:197-200`) can be dropped and the suite still passes — a second 121 MB copy per start. Same for app.py's new `START_THREAD`: no test drives `app.main(start_listening=True)`.
- **minor (coverage)** — design's slider 0.50–1.00 / 0.01 step / value shown has no test (`window.py:354-366`), nor an assertion that Add/Edit open no `Toplevel`.
- **minor** — `SlowModel`/`FlakyModel` ignore `model_path`; only call counts are asserted.
- **minor** — `controller.py:20-23` claims `_model_lock` is never taken under another lock, but `_start_locked → _load_model → _request_model` takes it under `_toggle_lock` (no reverse order, so no deadlock).
- Scope/protection: only `controller.py`, `window.py`, `tests/app_helpers.py`, `tests/test_commands_editor.py`; no `CLAUDE.md`/`.forge` edits, no new deps, no weakened tests, no protected paths, no real mic/keys/GUI/APPDATA in my runs; temp worktree removed.

## LESSONS PROPOSED

- An editor's Save must re-check its target at click time: a failed apply (or a reloaded file) can shrink the list under an open form, and a stored index then raises or edits the wrong row (reproduced IndexError).
- Pin the production wiring, not just controller state: model sharing is asserted only through an injected listener factory, leaving `build_listener(model=…)` and app.py's start thread free to regress.
- Measure the first click in a fresh process: a cold `settings.load`/`keyboard.parse_hotkey` cost 123–136 ms on the Tk thread while the doc claimed 1 ms.
- [runner] Fail-before at the item's first commit never covers tests added by a fix round; those must be measured at the fix's parent (5/5 failed at 34e568f for the right defect).

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — does it fix the item?

**Claim: the model-load race (both prior REJECTs) · PASS.**

- One registration for every path: `controller.py:331` (`_start_model_load`) and `controller.py:378` (`_load_model`) both go through `_request_model` (`controller.py:333-353`), which returns the in-flight `vcv-model` thread or `None` when loaded — it never builds on the caller and holds `_model_lock` for microseconds only. `_load_model` (`:371-382`) only `join`s, when called from a start on `vcv-start`/`vcv-apply` (`:190`), never from Tk.
- Measured myself (real model, real controller, load in flight behind a 0.5 s wrapper): `ensure_editor_ready()` on the Tk thread **0.3–0.5 ms**, `Model()` constructed **1×**, `controller.model` is the listener's model (shared `True`). Pre-fix commit 34e568f in a temp worktree: **501 ms** blocked.
- Sibling paths: `grep` shows one `Model(...)` build site in the controller (`:359`) plus the listener's failure fallback (`listener.py:122`); `use_model` is the test seam. Hence "remove it on every path" holds.
- Other prior findings fixed and pinned: retry after a refused stop now stops the stale run (`:405-417`, `stale`); `check_model` cancels the job it replaces and arms none after a load error (`window.py:673-699`); a failed load is retried (`:364-368`, `_model_loaded = False`); `_clear` finalizes Tk fonts on the main thread (`window.py:786-801`, citation verified: `C:\Program Files\Python312\Lib\tkinter\font.py:121`).

## Tests I ran

- `py -3 -m pytest -q` → **124 passed** (43.3 s; 120 + the 4 new).
- `py -3 -m pytest -q tests/test_commands_editor.py` → **16 passed**, 3 consecutive runs (17 s each) — stable.
- `py -3 -m pytest -q tests/test_settings.py tests/test_window.py tests/test_app.py tests/test_controller.py` → **68 passed** (`load()` and the `NO_COMMANDS` pins unchanged).
- Fail-before for THIS round (the runner's `08` file is the item's first commit, 47eceec): I copied the three changed test files onto a **temp worktree at 34e568f** (removed) and ran the 5 touched tests → **5 failed / 11 deselected**, each for the right defect: `assert '' == 'could not restart, try again'` (stale run reported success), `the Tk thread waited 501 ms…`, `assert 'after#5' is None` (stacked timer), retry never happens (`wait_until` timeout), `the destroyed labels' fonts were never finalized`. No load-error text, no fixture accident.

**Test-quality note.** Real widgets/vars, real model/WAV/settings files; the seams wrap the real objects (`SlowModel`/`FlakyModel` return the session's real `Model` and count constructions) and the new assertions pin the measured contract (ms budget, construction count, one pending `after` id). Gap: `SlowModel.__call__` ignores `model_path` and only its call count is asserted, so a swapped path would pass here (covered elsewhere by the broken-model test). `test_a_repaint_finalizes_tk_fonts_on_the_main_thread` is gc-timing dependent but failed pre-fix and passed 3/3 post-fix.

## Q2 — findings

- **minor** — `window.py:786-801`: a full `gc.collect()` per repaint. Measured: `_clear` of 20 rows costs 43 ms (destroy only) → 55 ms (+12 ms), max 67 ms; under the 100 ms cap, and it is the L22 guard for `font.__del__` on a worker. No behaviour change.
- **minor** — `controller.py:333-353` + `:378-382`: `_request_model` returns an in-flight thread for *any* path and `_load_model` then returns `self._model` without re-checking `_model_path`, so a start asking for a different `model_path` than a load in flight would receive the other model. Only reachable by hand-editing `model_path` in `settings.json` mid-load (the editor never changes it); the string in the error mixes paths.
- **minor** — `controller.py:386-417` + `listener.py:122`: after a failed load the start's fallback builds its own Model; if the editor then retries (`:293-310`) and succeeds, two 121 MB models exist (failure path only, same path/vocabulary, no behaviour break).
- **minor** — `controller.py:295-297` docstring still claims `ensure_editor_ready` takes "a few ms, measured: 1 ms"; the first call measured **105 ms** (`settings.load`, cold `keyboard.parse_hotkey`; 0.5 ms after). One-time hitch on the first Commands click, pre-existing and untouched by this diff.
- **minor** — no tray-title assertion after a *listening* apply (only `window.status_text == controller.status_text`); L19 coverage gap carried from round 1.
- Scope: `controller.py`, `window.py`, `tests/app_helpers.py`, `tests/test_commands_editor.py` only; no CLAUDE.md/`.forge` edits, no new deps, no protected paths, no weakened tests (the `discard_window` change is additive), no real mic/keys/GUI/APPDATA in my runs.

## LESSONS PROPOSED

- A "load once" helper must be the only entry point, and its pin must run with a load **already in flight** while timing the caller's thread and counting constructions — two rounds shipped the race because only the idle path was tested (v1-01a 05/06).
- Tk objects are touched by finalizers too: `tkinter.font.Font.__del__` issues a Tcl call on whichever thread collects the cycle, so every widget-destroy site needs a collect on the Tk thread (measured: `vcv-apply` stuck in `settings.save()`).
- [runner] A fix round's fail-before still runs at the item's FIRST commit, so tests added by the fix commit have no runner fail-before; run them against the fix's parent (here 5/5 failed for the right defect at 34e568f).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 5c2c50b

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 53366 ms)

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
The runner writes .forge/items/v1-01a-commands-editor/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
