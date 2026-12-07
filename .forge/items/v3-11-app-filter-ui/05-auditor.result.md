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
