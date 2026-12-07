# Gate 2 request — item v3-11-app-filter-ui (2026-12-07T12:16:28.623Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Auditor report — v3-11-app-filter-ui

**Q1 — Does it fix the item completely? · PASS**

Claim: `_form_command()` now carries the `apps` field through Save, and the Commands tab gains the badge, the inline field with live validation, and the injectable running-app picker.

- Root cause (verified at code, not commit): `window.py:1768-1783` — `_form_command()` builds `settings.Command(..., apps=self._parsed_apps())`; `_parsed_apps()` (1785-1793) splits on `,`, strips, drops empties, and deliberately keeps invalid/duplicate tokens so `settings.validate_command` → `validate_apps` (settings.py:152-177, prefixed `apps: ` at settings.py:225) names each one. Grep shows `settings.Command(` has exactly ONE construction site in product code (window.py:1779); both save paths (`form_save_clicked` window.py:2059, `_update_form` window.py:1845) go through it. Sibling check: no other file builds/rewrites commands.
- Badge: `window.py:1491-1509` — no widget at all for `apps=()` (`row.get("apps") is None`, meta pady byte-identical: `not skipped and not command.apps` at 1468), `"Only in: A, B"` in `ui_theme.MUTED` at row 2, `warn` shifts to row 3, `actions` rowspan 4 (1516). Matches Gate 1 note 3 exactly.
- Editor: `apps_var` + trace (979, 992), field/picker/problem label built at rows 17-21 between Cooldown and buttons (1692-1726), populated `", ".join(command.apps)` on Edit (2012) / `""` on Add (1984), `_set_field_message(..., help_text=APPS_HELP)` (1882-1884), Save blocked via `problems` (1894-1897).
- Picker: constructor seam `list_running_apps` (383, 397-399, defaults to `foreground_app.running_app_names`, which exists at foreground_app.py:177); inline `grid_remove()` panel, no `tk_popup` (2263-2296), empty/raising probe → muted notice, case-insensitive dedup in `pick_app` (2299-2311), both methods guarded by `_assert_main_thread()`. Recorder disarms entry + pick button (2119-2125). Picker attrs reset in `__init__`, `_render_editor` (1411-1416), `_close_form` (1964-1971) — Gate 1 notes 1-4 all honored.

**Test commands + results (run by me):**
- `py -3 -m pytest -q -rf tests/test_app_filter_ui.py tests/test_commands_cards.py tests/test_commands_editor.py` → **34 passed** (8 new + 26 existing), 0 failed.
- Full TEST-CMD `py -3 -m pytest -q -rf` → **384 passed, 2 skipped, 0 failed** (4:06). No failing test by name.
- Fail-before (read `04-failbefore.result.md`, not re-run): REG fails pre-fix at `assert on_disk["apps"] == ["Wow.exe"]` → `[] == ['Wow.exe']` — exactly this defect (the wiped filter), on a pre-existing observable (settings.json content), not a missing-attribute tautology; passes post-fix. NEW-TESTS-CMD ran the whole new file at a0f1ffa: 7 failed / 1 passed — the pass is the *absence* test (`apps=()` shows no badge), which by nature passes pre-fix; every other test fails pre-fix via named `pytest.fail` guards or real assertions (L18-safe).

**Test-quality note:** real CTk + real `settings.validate_apps` + real AppController/Listener/Vosk; only the item-specified `list_running_apps` seam is injected; no fake of any external contract. conftest's no-key/no-mic guard active; no visible window, no `tk_popup`. New tests live only in the copied file `tests/test_app_filter_ui.py`.

**Q2 findings:**
- Scope: diff touches only `window.py` + `tests/test_app_filter_ui.py` (git diff --stat confirms); no listener/settings/controller/foreground_app/tray changes, no `CLAUDE.md`/`.forge` edits, no deps, no test deletions or weakenings (existing test files untouched: 0-line diff).
- Theme/scrollbar/knob code untouched; card layout changes gated on `command.apps`/`skipped`, so today's cards are unchanged.
- Minor: if the picker panel is open when `_render_editor` rebuilds the list (any key change), the open panel/notice silently closes — cosmetic, matches Gate note 3's "reset in `_render_editor`".
- Minor: per-app buttons inside an already-open picker panel are not disabled while the recorder is armed (only the entry + pick button are, per the note); clicking one while armed only edits text — no key-capture path.
- Minor: the spec's "shows the error … on Save" branch is unreachable (Save is disabled while invalid, and invalid only arises from typing, which marks touched) — no behaviour gap in practice.

No blocker or major.

## LESSONS PROPOSED
- (none)

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 4098f16

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 245066 ms)

## Item

ITEM: v3-11 Per-command foreground app filter UI (Commands tab cards + inline editor + running-app picker)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I46 (locked): Commands tab displays each command's optional foreground app filter and lets the user edit it (comma-separated exe names or pick from running apps; empty = any app).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-10-app-filter-core` added `Command.apps`, `settings.validate_apps`, `foreground_app.running_app_names()`, and `controller.snapshot()["commands"][i]["apps"]`, but `window.py` has no UI for `apps`. Worse, `window.py:1697 _form_command()` constructs `settings.Command(...)` without `apps`, so editing and saving a command that already has `apps` silently wipes `apps` back to `()`.

WANTED:
1. Command cards on the Commands tab (`window.py`):
   - When `command["apps"]` is non-empty, display a subtle muted badge/label on the card showing the app filter (e.g. `"Only in: Wow.exe"` or `"Only in: Wow.exe, Discord.exe"`).
   - When `command["apps"]` is empty, show no extra badge (keep today's clean card layout unchanged).
2. Inline command editor (`window.py`):
   - Add an optional **"Only in apps"** field (between Cooldown and Cancel/Save buttons):
     - A `CTkEntry` (`self.apps_entry`, bound to `self.apps_var`) where the user can enter comma-separated executable names (e.g. `Wow.exe, Cyberpunk2077.exe`); empty = any app.
     - A **"Pick running app"** control (`self.pick_app_button` or `CTkOptionMenu` / popup menu) that reads `self._list_running_apps()` (an injectable seam on `StatusWindow.__init__` defaulting to `foreground_app.running_app_names`, so tests never depend on live desktop windows) and appends the chosen exe name to `apps_var` (skipping case-insensitive duplicates). When no running apps are returned, handle gracefully (e.g. show a muted status/disabled option, never crash).
     - A validation message label (`self.apps_problem_label`) using `settings.validate_apps(...)` on the parsed comma-separated list (live validation: disables Save when invalid, shows the error once touched or on Save, shows subtle help text `"Empty = any app (e.g. Wow.exe)"` when valid/empty).
   - Opening the editor for an existing command populates `apps_var` with `", ".join(command["apps"])`. Opening for a new command starts empty `""`.
   - `_form_command()` parses `apps_var` (split on `,`, strip each non-empty token; note: if a token is invalid or there are duplicates, pass the parsed list/tuple through `settings.Command(..., apps=...)` so `settings.validate_command` / `validate_apps` catches every invalid entry cleanly!) and preserves `apps` on Save.
3. Theme & layout hygiene:
   - Use existing `ui_theme` tokens (`SURFACE_2`, `SURFACE_3`, `BORDER`, `TEXT`, `MUTED`, `FAINT`, `BAD`, `RADIUS_S`, `font(...)`).
   - Do not break existing theme-switch speed, scrollbar drag, or switch knob behaviour.

SCOPE: `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `foreground_app.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_apps`, injected `list_running_apps`; no visible window, no mic, no real keys):
- **REGRESSION**: editing and saving an existing command that has `apps=("Wow.exe",)` preserves `apps=("Wow.exe",)` in `settings.json` (fails pre-fix: `_form_command` drops `apps` to `[]`).
- Card display: a command with `apps=("Wow.exe", "Discord.exe")` renders the app-filter label on its card; a command with `apps=()` renders no app-filter label.
- Editor live validation: invalid entry (e.g. `C:\Wow.exe` or duplicate `Wow.exe, wow.exe`) shows error on `apps_problem_label` and disables `form_save_button`; valid input enables Save and persists `apps` atomically to `settings.json` + restarts the listener.
- Running-app picker (with injected `list_running_apps=lambda: ["Discord.exe", "Wow.exe"]`): picking `"Wow.exe"` appends it to `apps_var`; picking `"Wow.exe"` a second time does not duplicate it; empty running-app list does not raise.
- Existing `tests/test_commands_cards.py` and `tests/test_commands_editor.py` stay green.

OUT OF SCOPE: pause hotkey (`v3-12`/`v3-13`), recognition logic, tray menu, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-11-app-filter-ui/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
