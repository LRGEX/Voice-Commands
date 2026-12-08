# Gate 1 request — item v3-22-import-export-settings (2026-12-08T02:31:19.346Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-22-import-export-settings · TIER 1 · KIND code · single investigator

SYMPTOM            MEASURED (py -3 -c on HEAD a7a49e7, repo read-only):
  hasattr(settings,'export_settings')/('import_settings') -> False, False
  hasattr(AppController,'export_settings')/('import_settings') -> False, False
  StatusWindow.__init__ params: (controller, root, on_exit, drain_ms, open_settings,
    list_running_apps, browse_executable, read_modifiers)  -> no export/import seams
  grep: zero Export/Import widgets in the About card (window.py:1345-1362), zero
    `asksaveasfilename` anywhere. Baseline green: 47 passed
    (tests/test_settings.py + tests/test_suite_hygiene.py, 1.26 s).

ROOT CAUSE         MEASURED: the feature does not exist (no helper, no controller method, no
  UI, no seam). Three traps that decide the fix:
  (a) settings.load() WRITES defaults when the path is missing — settings.py:430-437
      `if not os.path.exists(target): settings = Settings(); save(settings, target)`.
      Measured: load(<missing>) -> errors=[] and `file created= True`. A naive
      import_settings built on load() therefore "imports" defaults and creates the
      user's chosen file at the bad path.
  (b) load() returns a PARTIAL Settings plus errors on a bad entry. Measured: a 2-command
      file with one bad phrase -> commands ['ok phrase'], errors ['commands[1]: phrase
      may only use…']. Any non-empty error list must reject the import.
  (c) settings.save() does NOT validate (settings.py:510 `def save(settings, path=None)`,
      body is makedirs/temp/os.replace only; no ValueError in settings.py). So the
      item's "refusing invalid Settings with ValueError, matching save()" has no
      referent — export_settings must define its rule (see QUESTION).
  HYPOTHESIS (from code, not run): export/import on the Tk thread would freeze the UI —
  apply_settings joins the listener stop (controller.py:391-417, JOIN_TIMEOUT 2 s).

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- settings.py: `export_settings(config, path)` -> ValueError when config is not a
  `Settings` / any command or scalar rule fails (reuse validate_command + the load()
  field rules), then `save(config, path)` (already atomic, 510-528). `import_settings(path)`
  -> `os.path.exists(path)` FIRST (else `(None, [f"{path}: no such file"])`, nothing
  created), then `load(path)`; any `errors` or empty command list -> `(None, errors)`;
  else `(config, [])`.
- controller.py: `export_settings(path)`: `ensure_settings_ready()` (559, no model) when
  `self.settings is None`; refuse on `self.settings_errors`; call settings.export_settings;
  catch OSError -> `(False, ...)`; else `(True, "")`. `import_settings(path)`: settings.
  import_settings FIRST, no state touched on failure; on success `self.apply_settings(
  imported)` (719-778 already saves atomically, sets sound_on_trigger, restarts only when
  listening, stays paused) and return that pair with None normalised to "".
- window.py: seams `browse_export_path=None, browse_import_path=None` stored raw and
  resolved in the click handlers as `self._browse_export_path or tkinter.filedialog.
  asksaveasfilename` (asksaveasfilename needs `defaultextension=".json"` + JSON
  filetypes; stdlib https://docs.python.org/3/library/dialog.html#tkinter.filedialog.asksaveasfilename),
  exactly like action_browse_clicked (2408-2419, L67). About card rows 5/6: Export…,
  Import…, one notice label (leave rows 1-4 and the LRGEX row untouched). New worker
  thread per click + NEW tuple kinds in `drain` (407-412 / 731-737) — an unknown kind is
  silently dropped there, so without a branch the buttons stay disabled forever.
  Disable both buttons while in flight; on completion set the notice, `apply_theme(
  controller.theme)` (else `_render_theme` 3633-3637 prints "the theme was not saved"
  on the adoption), `self._editor_key = None`, repaint; cancel ("",None) = no-op.
- tests/test_import_export_settings.py: module-scoped StatusWindow on `shared_root` +
  `app_helpers.make_controller(path, model)` + `close_controller`/`discard_window` (L68;
  no CTk()/tk_root() call — test_suite_hygiene pins that), injected seams, no real dialog.
REGRESSION: `test_V322_REG_import_refuses_and_roundtrip` in tests/test_import_export_settings.py.
  Start it with `assert callable(getattr(controller,"import_settings",None))` (+ settings
  module pair): pre-fix that is a plain AssertionError, never AttributeError/load text
  (RL10). Then: missing path and corrupt/invalid JSON -> (False, msg), `settings.json`
  bytes identical, missing path still absent; export+import round-trip keeps enabled,
  aliases, apps, action_type/value/args, refire_on_silence, silence_delay_sec, mic_device,
  model_path, theme, sound_on_trigger, pause_hotkey, version.
RUN: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`
Stay green: tests/test_settings.py, test_settings_tab.py, test_controller.py,
  test_window.py, test_app.py, test_suite_hygiene.py, test_packaging.py.

ALTERNATIVES CONSIDERED
- Write the imported file into `settings_path` first, then `load()` it: rejected — it
  mutates the active file before validation, so a corrupt import is not byte-identical
  (acceptance 2) and a missing path would be created (trap a).
- Put the validation into `save()`: rejected — every existing save path (controller apply,
  load's default creation) would start refusing inputs load() still accepts; large
  blast radius for no gain.
- Synchronous export/import in the click handler: rejected — the import restarts a
  listener (≤2 s join) on the Tk thread.

RISK / BLAST RADIUS
  Things that could change behaviour: (1) `_render_theme`'s "theme was not saved" line on
  import adoption — fix by calling apply_theme explicitly; (2) a new worker kind without a
  `drain` branch; (3) `apply_settings` clears `settings_errors` (749) — an export right
  after a failed import would then succeed (correct, but pin it); (4) import while paused
  with a stale `_restart_pending` run can start a listener — keep the paused test on a
  cleanly paused controller; (5) tests/conftest.py:107-126 guards only
  `tkinter.filedialog.askopenfilename`, so a forgotten `browse_export_path` seam would
  open a REAL save dialog — either inject it in every UI test or extend that guard.
  Must NOT change: load()/save() semantics, listener.py, apply_settings' restart rules,
  About rows 1-4 and the LRGEX logo, the byte-identity of settings.json on a refused import.

QUESTION FOR ARCHITECT
  settings.save() validates nothing (settings.py:510), so "invalid Settings -> ValueError,
  matching save()" is undefined. Is the intended rule: not a `Settings` instance, OR any
  `settings.validate_command` problem on any command (including duplicate phrases/aliases
  across commands), OR a bad theme / sound_on_trigger / mic_device / model_path /
  pause_hotkey per load()'s field rules?

## LESSONS PROPOSED
- settings.load() CREATES the target with defaults when it is missing (settings.py:430-437; measured:
  errors=[] and file created). Any "open a file the user picked" helper must os.path.exists first.
- window.drain silently drops tuple request kinds it does not know (window.py:731-737): a new worker's
  completion must add its own branch or the UI never re-enables.
- tests/conftest.py's no_real_filedialog rails only `askopenfilename` (:111-121); `asksaveasfilename`
  has no safety net yet.
```

## Item

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Users cannot back up, share, or restore their Voice Commands configuration from the app; there is no Export or Import settings JSON workflow.
REPRO: Open the Settings tab in `window.StatusWindow`. There are no Export or Import buttons, and `settings.py` / `controller.py` provide no validated `export_settings` / `import_settings` helpers that refuse corrupt or invalid JSON files without touching active settings.
SCOPE: settings.py, controller.py, window.py, tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. `settings.py` export & import helpers:
   - `export_settings(config, path)` validates `config` (refusing invalid `Settings` with `ValueError`, matching `save()`) and writes it atomically to `path` via `save(config, path)` (temp file + `os.replace`, UTF-8 JSON).
   - `import_settings(path)` reads and validates the file strictly:
     - Missing file, unreadable file, invalid JSON, non-object JSON, or any settings/command validation error returns `(None, errors)` where `errors` is a non-empty list of human-readable strings (note: `settings.load()` returns defaults when a file does not exist — `import_settings()` MUST treat a missing file as an error, NOT silently import defaults!).
     - Valid file returns `(Settings, [])` with every field preserved (`commands` including `enabled`, `aliases`, `apps`, `action_type`/`action_value`/`action_args`, `refire_on_silence`, `silence_delay_sec`; plus `mic_device`, `model_path`, `theme`, `sound_on_trigger`, `pause_hotkey`, `version`).
2. `controller.py` export & import methods:
   - `controller.export_settings(path) -> tuple[bool, str]`: loads current settings if needed; if current settings have load errors (`self.settings_errors`), refuses with `(False, ...)` instead of exporting broken defaults; otherwise writes atomically to `path` via `settings.export_settings(...)` and returns `(True, "")` (or `(False, error_message)` on OS/write failure).
   - `controller.import_settings(path) -> tuple[bool, str]`: validates `path` via `settings.import_settings(path)` FIRST; on any error, leaves active in-memory settings, the active `settings.json`, and the running listener completely untouched and returns `(False, error_message)`. On success, applies the imported `Settings` through `self.apply_settings(imported)` (atomic save to `self.settings_path`, updates theme/sound/pause_hotkey, restarts listener if listening, stays paused if paused) and returns `(ok, message)`.
3. `window.py` Settings tab UI:
   - Add **Export…** and **Import…** buttons (and an inline status/error notice label) in the Settings tab's About card (near Settings file / Open folder, without disturbing existing About rows or the LRGEX developer logo).
   - Add optional injectable seams `browse_export_path=None` and `browse_import_path=None` on `StatusWindow.__init__`, resolved AT CLICK TIME (never bound in `__init__`, matching `action_browse_clicked` / L67) to `tkinter.filedialog.asksaveasfilename` (defaultextension `.json`, filetypes JSON) and `tkinter.filedialog.askopenfilename` (filetypes JSON).
   - Cancelling the dialog (`""` or `None`) is a clean no-op (no file written, no error).
   - Export and Import run off the Tk main thread (worker thread → `requests` queue, like `_start_apply`) so Tk never blocks on disk I/O or listener restart; buttons disable while an operation is in flight; completion shows a clear success or error message in the notice label and refreshes theme / Commands / Settings state on Import.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_import_export_settings.py`, cover core round-trip, missing/corrupt/invalid JSON refusal (active `settings.json` byte-identical after failed import), controller pause-stays-paused / listening-restarts behavior, and UI Export/Import + cancel + error notice using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and injected `browse_export_path` / `browse_import_path` seams (NEVER open real OS dialogs, real mic streams, or touch real `%APPDATA%`).
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_import_export_settings.py` includes a `V322_REG` test that calls `controller.import_settings(bad_path)` on both a missing file and a corrupt/invalid JSON file, asserting `(False, msg)` is returned and the active `settings.json` is byte-identical afterward, AND calls `export_settings` + `import_settings` round-trip preserving all v3.3 command fields (`enabled`, `aliases`, `refire_on_silence`, `silence_delay_sec`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-22-import-export-settings/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
