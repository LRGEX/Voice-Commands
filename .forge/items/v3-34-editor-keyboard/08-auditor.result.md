## Q1 — does it fix the item?

**F4 (editor order + "More options"): PASS at code level.** `window.py:2619-2634` builds the disclosure, summary and the one container; `2831-2892` computes defaults/summary and toggles with `grid()/grid_remove()`; `3271-3276` opens on any hidden-field problem (`confidence/cooldown/apps/alias/refire/delay` + stored-confidence note), never closes a user-opened section; `3332`/`3341` set `more_open` in `_open_form`/`_close_form` only, so `_render_editor` (`2117-2120`) keeps it across a rebuild; summary text hidden while open (`2884`). Order pinned by test (`test_v36_editor_keyboard.py:293-297`).

**F5 (focus ring + recorder keys): PASS at code level.** `widgets.py` `focus_target`/`FocusRings.register`/`register_tree`/`_entry_for` implement one root `<FocusIn>/<FocusOut>` dispatcher with baseline restore and stale-path/identity guard; `SelectedTextSegmented._create_button` re-registers rebuilt segments; `window.py:3699-3711` carrier for the CTk widgets that reject `border_color`; `3713-3750` arm keys bound on the recorder frame's own tag, returning `None` while armed (recordable). Recorder/pause recorder takefocus proven (`test:390`, `:535`).

**F23: PASS at code level.** `3754-3852`: Esc/Ctrl+n/Ctrl+N/Ctrl+1-3 on the root, gated by `_visible`; recorders unbind them on arm (`3557-3560`, `3893`) and rebind on disarm (`3575`); Enter on all 10 entries (`2806-2811`, `3840`); cleanup in `close()` (`968-970`) and `_on_body_destroy` (`784`, `3799-3811`). Guards untouched (only 3 files in the diff; icons/header/animation, recorder VK logic, tokens unchanged).

**But the deliverable is not shippable: the project's own suite fails.**

## Test commands + results
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **9 passed** (46.23 s).
- targeted neighbouring suites (`test_window_switch_ring, test_commands_editor, test_commands_recorder, test_commands_v33_ui, test_v36_layout, test_v36_state_cues`) → **48 passed** (130 s).
- **`py -3 -m pytest -q` (the item's TEST-CMD) → 1 failed, 632 passed, 2 skipped, 884.76 s.**
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → **1 failed** (0.69 s).

## Test-quality note
Fakes model real seams (`FakeHotkey` honours `start()->(bool, msg)`; `SilentPlayer`), no accept-anything external fake; the real `StatusWindow`/`AppController` + real Tk events are level B (not a level-C program run), so no `E2E because` is needed. Fail-before is per-test: all 9 tests fail at `df59e2c9` (`06-failbefore.result.md`), the REG test at the F4 assertion and the F5/F23 tests at their own observables. Coverage gaps (minor): the mic/media menu **carrier** rings and the pause recorder's Esc are untested; `more_open` across a tab switch (as opposed to a structural rebuild) is unpinned; Ctrl+Space on an idle recorder is a silent no-op (the modifier guard) with no test.

## Q2 — findings

**blocker — the full suite fails on the project's own static guard.** `tests/test_v36_editor_keyboard.py:57` calls `app_helpers.tk_root()`, i.e. it creates a **19th Tcl root**, which `tests/test_suite_hygiene.py:18-22,36-44` forbids for every module except the three documented recorder modules. The module is the only offender (`test_suite_hygiene.py` is unchanged by the diff; the file does not exist at `df59e2c9`, so the guard passed pre-fix). This is exactly the flake class the guard exists for, and it also contradicts gate note 7 ("reuse `shared_root` … (L68)"). Fix needs either the session `shared_root` or an explicit `MAPPED_ROOT_MODULES` entry with its reason — the latter edits an existing test outside the item's stated SCOPE, so the Architect must widen the note.

**minor — test-time cost.** 9 fresh windows/controllers (~46 s of the file's 46 s) instead of a module-scoped window (L68 / gate note 7); the suite is now 884.76 s against the 560 s budget (825 s was already recorded at `df59e2c9`).

**minor — unverified ring surfaces.** The two new carrier frames for `mic_menu` (`window.py:1390-1401`) and `media_key_menu` (`2536-2544`) are registered but no test focuses them, so "every control has a ring" is proven only for the action menu.

## LESSONS PROPOSED
- A new test module that genuinely needs a mapped root must also join `MAPPED_ROOT_MODULES` (tests/test_suite_hygiene.py:18), or the static guard turns the full suite red; reusing `shared_root` (L27/L56) is the alternative. Evidence: v3-34 `app_helpers.tk_root()` → `V3_18_SUITE_REG` fail.
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` alone passing is not evidence for a window.py item: L71's radius is the full suite, and this item's only red test lives outside its own file.

VERDICT: REJECT: new tests/test_v36_editor_keyboard.py creates its own Tk root, failing tests/test_suite_hygiene.py (full suite 1 failed, 632 passed) — needs shared_root or a documented MAPPED_ROOT_MODULES entry; also 46 s of fresh-window bloat.
