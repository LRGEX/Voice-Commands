# Gate 2 request — item v3-22-import-export-settings (2026-12-08T03:01:56.431Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

Q1 — Does it fix the item completely? **PASS**

- Root cause (feature absent) verified myself: before the diff `settings.py` had only `load`/`save` (no export/import helpers), `controller.AppController` had no `export_settings`/`import_settings`, and the About card built only version/model/path rows (`window.py:1360-1390`, before commit). The diff removes that absence on all three layers and nowhere else:
  - `settings._settings_problem` / `export_settings` / `import_settings` (`settings.py:532,567,580`): missing file is checked with `os.path.exists` **before** `load()` so the default-file creation never runs; `load()` supplies strict validation (unreadable → `OSError` caught at `settings.py:454-461`, invalid/non-object JSON, bad commands/fields → errors); `export_settings` raises `ValueError` with no write, then delegates to the atomic `save()` temp+`os.replace` (`settings.py:483-500`).
  - Controller (`controller.py:581,604`): export lazy-loads via `ensure_settings_ready()` and refuses on `settings_errors` before writing; import validates **first** and only then calls `apply_settings` (`controller.py:756`), which is the existing atomic save + pause/restart path.
  - UI (`window.py:458,4753-4849`): both seams stored raw and resolved inside the click handlers (never bound in `__init__`), cancel is a bare `return`, both buttons disabled during `SETTINGS_THREAD`, worker posts a tuple consumed in `drain` (no Tk off-thread), import adopts the theme **before** the next `_render` (so `_render_theme` cannot emit a false `THEME_NOT_SAVED`), clears `_editor_key` and repaints editor+settings.

Test commands/results (run by me):
- `py -3 -m pytest -q tests/test_import_export_settings.py` → **12 passed** (4.18 s).
- `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG` → **1 passed**.
- `py -3 -m pytest -q tests/test_settings.py tests/test_controller.py tests/test_settings_tab.py` → **68 passed** (re-run 5×: 67/68 pass; see minor 1).
- `py -3 -m pytest -q tests/test_ui_shell.py tests/test_window_polish.py tests/test_logo_mark.py tests/test_settings_tab.py` → **48 passed**.
- Read `04-failbefore.result.md`: before commit fails on the missing controller/settings methods and wrong `StatusWindow` arity, after passes; NEW-TESTS-CMD covers the whole new file (both test-bearing files were copied). The before-mode is genuine absence of the requested feature, and the post-assert checks (byte-identical active file, field-preserving round trip, paused/listening behaviour) mean a re-introduction would be caught, not just a missing name.

Test-quality: no fakes of external systems; real controller, real files under `tmp_path`, one module-scoped `StatusWindow` on `shared_root` with both dialog seams injected and `discard_window`/`close_controller` teardown (L68). `tests/conftest.py` now also forbids `tkinter.filedialog.asksaveasfilename` and the stdlib dialog docs are cited in the module docstring.

Q2 — Findings:
- **minor** — UI test coverage is slightly asymmetric: cancel is tested only for Export, and the export OS/write-failure `(False, …)` branch has no test (the import error branch is covered). Both code paths are the trivial symmetric `if not path: return` / `except (OSError, ValueError)`, so no behaviour risk.
- **minor (not attributable)** — `tests/test_settings_tab.py::test_opening_settings_loads_the_file_without_the_model_or_the_run_key` failed once in my first combined run and passed in 5 subsequent identical runs and alone; it asserts no `vcv-model` thread and the diff does not touch model/autostart paths. Flagging as a pre-existing suite flake for the runner, not a finding against this change.
- No scope creep: diff is exactly `settings.py`, `controller.py`, `window.py`, `tests/conftest.py` (Gate-1-amended) and the new test file; no deps, no docs/ledger edits, no weakened tests, no protection violations.

## LESSONS PROPOSED
- A settings import/test that must never create a file should prove it: `settings.load()` creates a missing file, so guard with an existence check first and pin "target still absent" (this item does: `tests/test_import_export_settings.py`, missing-file case).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE e9dbb4f

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 660139 ms)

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
The runner writes .forge/items/v3-22-import-export-settings/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
