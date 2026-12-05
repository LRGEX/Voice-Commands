## Q1 — Does it fix the item?

**Claim: PASS**, verified at file:line, not from the commit message.

Root cause at pre-fix `fbabc99:window.py:1938-1946` — `_finish_apply` wrote the failure text only into `apply_message` (painted solely by `_render_editor`, `window.py:1166-1167`, and the form label, `:1560`), and `_render_microphone:2051-2053` early-returned on the unchanged `_mic_key` (a failed save never changes `editor_state()["mic_device"]`, `controller.py:553-555` returns before `self.settings = new_settings`). Both halves are removed in the fix: origin flag set at `window.py:1926`, failure branch at `:1944-1954` (`apply_message=""`, `mic_message=message`, `_mic_key=None`), and `_paint_editor:1096` → `_render_microphone` rebuilds from the *saved* device because the key is `None`.

Sibling/caller sweep (every `_start_apply`, `window.py:1904`): `:1702`/`:1724` (form Save / Delete confirm, `_apply_mic=False`, `closes_form=True`), `:2108` (`mic_apply_clicked` only, passes `_mic_choice()` → `None|str|int`, never the sentinel), `:2680` (theme, no mic arg), `:2717` (sound, no mic arg). The item's "confirm theme/sound do not use this path" holds: they keep `_apply_mic=False` and their own `THEME_NOT_SAVED`/`SOUND_NOT_SAVED` notices (`:2192`, `:2729`). All callers sit behind `apply_running`, so the flag cannot be overwritten mid-flight; `_start_apply` re-sets it on every apply, so no stale leak (verified `:1628-1636`, `:1673-1690`, `:1719-1725`, `:2657-2662`, `:2698-2700`).

Wanted 1-5: 1 ✔ (`:1953`), 2 ✔ (`:1954`), 3 ✔ (origin flag as Gate 1 note 1 mandated — `closes_form` would collide with theme/sound), 4 ✔ unchanged `ok` branch, 5 ✔ Gate 1 note 4 (Commands tab shows no mic error).

## Test runs (commands + counts)

- `py -3 -m pytest -q -rf tests/test_mic_picker.py tests/test_commands_editor.py tests/test_settings_tab.py` → **55 passed**, 74.85s
- `py -3 -m pytest -q -rf tests/test_ui_shell.py tests/test_window.py tests/test_activity.py tests/test_commands_cards.py tests/test_sound.py` → **74 passed, 1 failed**: `tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk`
- `py -3 -m pytest -q -rf tests/test_activity.py` → **26 passed**; re-run with `test_commands_editor.py` → **42 passed**. The perf test (`tests/test_activity.py:162-181`, `max(timings) < 0.001`) is load-sensitive and `listener.input_level` is untouched by this diff (3 files, 111+/1−). Pre-existing flake, not attributable; the runner's full-suite rerun is the tiebreak.
- Fail-before (read from `04-failbefore.result.md`, not re-run): before exit 1 at `tests/test_mic_picker.py:868 assert '' == 'could not sa...'`, after exit 0. Valid — assertion, not a load error, and it fails for *this* defect.

Test-quality: real CTk/real settings/real `settings` module; the failure is injected where the product calls it (`controller.py:554 settings.save`, same module object — verified the product uses `settings.save`, not a re-import), so the code under test is not mocked. Expected text is the controller's own f-string, not a constant. Both halves of the fix are pinned: dropping `mic_message` fails assertion 1, dropping `_mic_key=None` fails `mic_menu.get() == MIC_DEFAULT`. The listening test was **not** in the runner's `-k MICERR_REG` fail-before; its first post-apply assertion is the identical `mic_message` one, which pre-fix code never sets — same failure reason (not measured by hand, repo read-only).

## Q2 — New findings

- **minor** `tests/test_mic_picker.py:836-878` only pins saved = `null`; the "revert to a saved device NAME / `(not connected)` label" branch is only covered by the pre-existing success-path tests. A name-saved variant would pin wanted 2 more tightly.
- **minor** `open_settings_tab` (`tests/test_mic_picker.py:115-118`) duplicates `tests/test_settings_tab.py:50-53`; the CTk API itself is already measured (`tests/test_ui_shell.py:6,89`), so no new external-API risk.
- **minor (intended by Gate 1 note 4, but a real behaviour change)** with a Commands form open, a failed *mic* pick no longer writes the error into `form_message_label` (`window.py:1560` previously showed it). Nothing pins that the form's message line stays empty in that combination.
- **observation** a failed theme/sound save still lands in `apply_message` (Commands tab) — the Gate 1 note 5 backlog line; the diff does not claim otherwise and does not touch it.
- No scope creep: 3 files, no deps, no edits to `CLAUDE.md`, `.forge/**`, `vosk-model-*`, listener/recognition/installer; no test weakened (only one assertion **added** at `tests/test_commands_editor.py:460`); working tree clean.

## LESSONS PROPOSED
- An apply/commit path shared by several origins needs an explicit origin flag, not an existing one: `closes_form=False` cannot distinguish a mic pick from a theme/sound switch (`window.py:2680,2717`). (v2-05)
- [runner] Fail-before `-k` selects tests by name: when a diff adds a second test, that test is never before-measured — derive each new test's pre-fix failure mode from code instead (v2-05's listening test).

VERDICT: ACCEPT
