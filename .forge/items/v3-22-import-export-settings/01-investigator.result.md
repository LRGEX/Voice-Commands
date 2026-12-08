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
