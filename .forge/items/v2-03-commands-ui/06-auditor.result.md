## Q1 — Does it fix the item completely? — **FAIL** (one real gap)

The v1-01a rows/form are gone: `_build_editor` now builds header + cards + an editor card, and `_render_editor` is the only list-building path (`window.py:656-762`, `903-965`), so nothing of the old UI survives on another path. Cards, inline confirm, add-at-top / edit-in-place, slider, stepper, footer and the Save/apply path all match DESIGN 1–4 and the gate notes (evidence: `window.py:966-1063`, `1065-1225`, `1400-1517`; tests below).

But the recorder mis-maps **Space**, a key the DESIGN explicitly has the investigator measure:
- `widgets.py:118-119` returns `ev.char` for any single printable char **before** the named table (`:122`). A real Tk Space press carries `char=' '` (measured: `event_generate(keysym="space")` → `e.char == ' '`), so `key_name("space"," ")` returns `' '`, never the `NAMED_KEYSYMS["space"]` entry (`widgets.py:91`).
- Reproduced through the real recorder (mapped off-screen root, real Tk event): `hotkey_var == ' '`, `recording == False`, and because `_refresh_recorder_ui` strips the value (`window.py:1630`) the field shows the idle placeholder `"Click, then press the keys"` while `keyboard.parse_hotkey(" ")` succeeds, so **Save stays enabled** — the form looks empty but saves a hidden space hotkey.
- `ctrl+space` / `alt+space` → `"ctrl+ "` / `"alt+ "` → `parse_hotkey` ValueError → `_on_recorder_key` shows the "cannot be recorded" hint (`window.py:1603-1610`); value unchanged. A common hotkey is unrecordable even though the named-key table covers it.

Fail-before (`04-failbefore.result.md`): before exit 1 "the commands recorder is not built yet", after exit 0 — a valid absence guard for the recorder regression, but it does not exercise the mapping.

## Tests I ran
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py` → **14 passed**, 24.4 s.
- `py -3 -m pytest -q -rf tests/test_commands_editor.py tests/test_window.py tests/test_ui_shell.py tests/test_activity.py` → **74 passed**, 78.8 s.
- `py -3 -m pytest -q -rf` (item TEST-CMD) → **233 passed, 2 skipped**, 144.7 s, no failures.
- Repros in OS temp only (no repo writes): stored `cooldown_sec=90` on Edit → `cooldown_problem_label == "seconds"`, Save disabled, file untouched; Space/Ctrl+Space as above.

**Test-quality note:** the recorder tests arm via `recorder_clicked()` directly (documented; the clipped 1×1 root cannot take a real click) and assert the canvas binding — acceptable but the click path is not end-to-end. Events are generated on the root, so "the key never lands in the phrase entry" rests on the `state == "disabled"` assertion, not on delivery. The private pins (`keyboard._hotkeys == {}`, `_listener.listening` falsy) are real (verified against installed 0.13.5). The decisive gap: **no Space case**, which is exactly why the mapping defect shipped.

## Q2 — Findings
- **major** — Space mapping (above): recorder saves a hidden `" "` hotkey with an apparently empty field and cannot record `ctrl/alt+space`; no test covers it.
- **major** — Gate note 2 is half-implemented: a stored `cooldown_sec > 60` shows the help `"seconds"`, not the field error, because `_set_field_message` suppresses pre-touch problems (`window.py:1276-1280`); verified with a 90 s file: Save disabled, no error, no notice (contrast the stored-confidence notice `window.py:1286-1297`). No test for the stored-90 case. (`settings.py` untouched, file never silently rewritten — those parts hold.)
- **minor** — the card's phrase is ellipsized at `RECENT_PHRASE_MAX = 24` (`window.py:196`, `2303`), a Recent-tab constant, regardless of width: "the weather is nice today" renders as "the weather is nice tod…". Design `.cmd .phrase` ellipsizes on overflow.
- **minor** — style-only deviations: quote glyphs use `TEXT` not `FAINT`; recorder border is not dashed / accent-tinted while armed; stepper is three widgets, not one pill. No behaviour impact.
- **minor** — `tests/editor_helpers.py:172-175` `states()` raises KeyError for a card in inline-confirm (rows then have no `edit`/`delete`); not hit today, but the helper is fragile.
- **minor** — the "Clear" link and the `hide()/close()/apply` unbind paths have no test (gate only required Esc/Cancel/tab-switch, which are covered). Scope is clean: no `settings.py`/`listener.py`/`controller.py` edits, no new deps, no forbidden paths.

## LESSONS PROPOSED
- A Tk Space KeyPress carries `ev.char == ' '`; a keysym→name mapper must consult the named-key table before a printable `char`, or `space`/`ctrl+space` mis-map (`widgets.py:118`). Evidence: measured event + Ctrl+Space hint.
- A "stored value violates a window-only rule" case needs its own up-front error/notice plus a test; the touched-only error line hides it. Evidence: stored `cooldown_sec=90`.
- [runner] The item's fail-before ran only the REG test; the other 13 new tests were never fail-before checked per test (all would fail on `require_cards`/`require_form` guards by inspection).

VERDICT: REJECT: recorder mis-maps Space (hidden " " hotkey, ctrl/alt+space unrecordable, untested) and stored cooldown >60 shows no field error (gate note 2, untested)
