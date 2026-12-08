# Gate 1 request — item v3-27-v34-polish (2026-12-08T18:46:38.975Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-27-v34-polish (I60) · TIER 1 · KIND code · single investigator

SYMPTOM            (1) No periodic update check: `grep -rn "start_update_polling|vcv-update-poll|UPDATE_CHECK_INTERVAL" --include=*.py .` → no output;
                   `py -3 -c "...hasattr(controller.AppController,'start_update_polling')"` → False. app.py:131-132 calls the check exactly once.
                   (2) Measurement on a real withdrawn window at GEOMETRY 480x660 (CTk ×1.25 → 600px): subtitle label reqwidth 303 px in a 286 px
                   column (row reqwidth 515 > actual 498) → text cut before `(empty = off)`; `pause_type_instead_button` grid row=2 column=1
                   columnspan=3 sticky="e" x=386, i.e. under Save/Clear, while the recorder/entry is at x=301.
                   (3) Walking `commands_tab` found a label with text "Say the phrase exactly. Anything else, in any language, is ignored.".
                   (4) Toggling card 0's switch and draining the apply: `[row["card"] for row in editor_rows]` before/after → "same cards: False"
                   (both cards new objects), saved `enabled` False, phrase color MUTED, "Off" shown.

ROOT CAUSE         (1) MEASURED: no poll loop exists; controller.py:53 has only UPDATE_THREAD, `check_for_update` (controller.py:572) is
                   called once by app.py:132 and never re-armed.
                   (2) MEASURED: window.py:401 `PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"`; the label has no wraplength
                   and column 0 gets 286 px (grid weight) while reqwidth is 303 px; window.py:1400-1401 puts the type-instead button at
                   row=2, column=1, columnspan=3, sticky="e".
                   (3) MEASURED: window.py:228 `COMMANDS_FOOTER` + window.py:1157-1161 render it at row=4 of the commands scroller.
                   (4) MEASURED: window.py:1886 `key = (state["commands"], ...)` — `enabled` is a Command field, so a toggle changes the key;
                   window.py:3681 `self._editor_key = None` in `_finish_apply` forces the rebuild even if the key matched. The rebuild path
                   (window.py:1892-1943) calls `_clear(self.editor_list)`, destroying every card frame.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS fix (≤5 bullets):
 1. controller.py: `UPDATE_CHECK_INTERVAL = 6 * 3600`, `UPDATE_POLL_THREAD = "vcv-update-poll"`; `__init__(..., update_check_interval=UPDATE_CHECK_INTERVAL)`
    storing `self.update_check_interval`, `_update_poll_thread=None`, `_update_poll_cancel=None`. `start_update_polling(interval=None)`: under
    `_update_lock`, refuse when `_closed` or a live poll exists, spawn ONE daemon thread that loops `while not cancel.wait(interval)`, skipping
    (under the lock, before calling) when `_closed` / `_update_busy_locked()` / `_update["status"] == "available"`, else `check_for_update(silent=True)`.
    `exit()` (controller.py:690): after the update-thread join, read `_update_poll_cancel`/`_update_poll_thread` under `_update_lock`, `cancel.set()`,
    `join(timeout=JOIN_TIMEOUT)` unless it is the current thread.
 2. app.py: one line after app.py:132 → `controller.start_update_polling()` (never reached by `--self-test`/`--quit`, which return above it).
 3. window.py:401 `PAUSE_SUBTITLE = "Toggle listening globally"`; window.py:1400-1401 → `grid(row=2, column=1, sticky="w", padx=(12, 0))`.
 4. window.py: delete `COMMANDS_FOOTER` (228) and its label (1157-1161); project `enabled` out of the structural key at 1886
    (`tuple(dataclasses.replace(c, enabled=True) for c in state["commands"])`); add `_apply_enabled_only` (init 576, set by
    `_start_apply(..., enabled_only=True)` at 3643, cleared/consumed in `_finish_apply` 3681 so `_editor_key = None` is skipped only for a switch
    apply — `command_switch_clicked` at 2164 passes it); add `_sync_command_card_enabled(entry, command)` (phrase `text_color` guarded by
    `cget("text_color") != ui_theme.TEXT/MUTED`, `status.grid()/grid_remove()` guarded by `grid_info()`, switch `select()/deselect()` guarded by
    `.get()`, refresh `entry["command"]`) and call it per entry in `_render_command_switches` (2139-2148), which runs on BOTH `_render_editor` paths.
 5. Tests: new `tests/test_v34_polish.py` (module-scoped `StatusWindow` on `shared_root` + `close_controller()`; polling test builds only a controller).
    Update `tests/test_settings_tab.py:117-118` subtitle string to `"Toggle listening globally"`.
 REGRESSION (KIND code → test file): three tests selected by `-k V327_REG` in `tests/test_v34_polish.py`
    `test_V327_REG_periodic_update_poll`: real AppController with injected `update_checker`/`is_installed` and `update_check_interval≈0.02`, two
    `threading.Event` barriers (first check done, release-to-available); asserts `start_update_polling()` True then False, ≥2 checks, status
    "available", no further checker calls while available, and after `exit()` no `vcv-update-poll` in `threading.enumerate()`.
    `test_V327_REG_command_toggle_keeps_cards`: `before=[row["card"]...]`, `switch.toggle()`, `editor_helpers.wait_for_apply`, `assert all(a is b)`,
    phrase color MUTED, `status.grid_info()` truthy, saved `enabled` False.
    `test_V327_REG_pause_row_layout_and_footer`: `PAUSE_SUBTITLE == "Toggle listening globally"`, `int(pause_type_instead_button.grid_info()["column"]) == 1`
    and its `winfo_x()` equals `pause_recorder_field.winfo_x()` (301 == 301 measured), and no `commands_tab` descendant label contains "Say the phrase exactly".
    Pre-fix all three fail by assertion (guarded `hasattr`→`pytest.fail`, differing text, differing widget identities).
 RUN CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`
 MEASURED the fix works (scratch copy of the tree in %TEMP%, repo untouched): same cards True; subtitle reqwidth 303→165 (fits 286), row reqwidth
 515→377; type-instead x 386→301 = recorder x; poll called twice → "available", no further calls while available, zero `vcv-update-poll` after exit().
 Must stay green: tests/test_settings_tab.py, test_pause_hotkey_ui.py, test_pause_hotkey_recorder.py, test_commands_v33_ui.py, test_commands_cards.py,
 test_commands_editor.py, test_actions_ui.py, test_self_update_ui.py, test_self_update_core.py, test_app.py, test_quit.py, test_window.py,
 test_window_polish.py, test_suite_hygiene.py; builder runs the full suite once.

ALTERNATIVES CONSIDERED  (a) Arm the check from the window's Tk `after` chain — rejected: the window can be hidden/destroyed and the tray-only
                   instance must still poll, plus it puts I/O scheduling on the Tk thread. (b) Delete `self._editor_key = None` in `_finish_apply`
                   outright and rely on the new structural key — works for the measured paths but silently drops the forced refresh for every other
                   apply (refused save, import) whose key coincides; the per-apply flag keeps all other paths byte-identical.

RISK / BLAST RADIUS  Every non-enabled apply (add/delete/edit/import/form save) must still rebuild (`_apply_enabled_only` false ⇒ unchanged); cards'
                   opinion of `entry["command"]` must not go stale (refreshed in the sync). The poll thread must never spawn in `--self-test`/`--quit`
                   and must not stretch the 5 s `--quit` budget (test_quit VC200_REG) — cancel event + bounded join. Update/download/install code
                   (updater.py) and the v3-26 banner wiring must NOT change; `--paused` must still not load settings.

QUESTION FOR ARCHITECT   The polling REG can only reach `start_update_polling` on the pre-fix tree via `hasattr`/`pytest.fail` (pre-fix it raises
                   AttributeError instead of an assertion) — confirm that guard style is acceptable per L18, or must the test drive polling through a
                   pre-existing observable (e.g. only the `snapshot()["update"]` transition)?

## LESSONS PROPOSED
- A Command field that is painted in place must be projected OUT of window.py's `_editor_key` (`(state["commands"], ...)`, window.py:1886) — otherwise
  one toggle rebuilds every card twice (key change + `_editor_key = None` at 3681). Measured: identities differ pre-fix, stable with the projection.
- `cget("text_color")` returns the raw `ui_theme` tuple (`("#1b1e24", "#e9ebf0")`), so in-place color guards compare against that tuple
  (precedent window.py:1802), never a hex string.
- [runner] On this machine `/tmp` is `C:\Users\<user>\AppData\Local\Temp`: a scratch copy must be added to `sys.path` with the Windows form, not `/tmp/...`.
```

## Item

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I60 (locked)
SYMPTOM: Four user-reported polish items during `v3.4.CP`:
1. The app only checks GitHub Releases once at startup; a long-running tray instance never checks periodically to surface the Activity update banner when a new release is published.
2. In Settings → GENERAL → Pause hotkey, `"Toggle listening from anywhere (empty = off)"` is horizontally clipped (`(empty = o`) next to the recorder box, and `"Type it instead"` drifts awkwardly to the right under Clear instead of aligning cleanly beneath the recorder box.
3. At the bottom of the Commands tab, `"Say the phrase exactly. Anything else, in any language, is ignored."` (`COMMANDS_FOOTER`) floats alone in empty space and is unneeded.
4. Toggling a single command's ON/OFF switch destroys and rebuilds all command cards on the Commands tab (visible full-page refresh/flash) because `enabled` is inside `_editor_key` and `_finish_apply` sets `self._editor_key = None`.
REPRO:
1. Inspect `controller.py` / `app.py`: there is no periodic update-check loop (`vcv-update-timer` / interval check).
2. Open Settings → GENERAL at default window width: `PAUSE_SUBTITLE` clips before `(empty = off)` and `pause_type_instead_button` spans columns 1–3 aligned right (`sticky="e"`).
3. Open the Commands tab: `COMMANDS_FOOTER` label is rendered at the bottom.
4. Toggle one command's ON/OFF switch on the Commands tab: `_rebuild_command_cards` destroys every card frame and constructs new card widgets instead of updating that card in place.
SCOPE: controller.py, app.py, window.py, tests/test_v34_polish.py (new), tests/test_settings_tab.py (if `PAUSE_SUBTITLE` text assertion updates), tests/test_commands_v33_ui.py / tests/test_window.py (only if a `COMMANDS_FOOTER` or rebuild assertion needs updating). Do NOT touch updater.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Periodic background update check (`controller.py`, `app.py`):
   - Add `UPDATE_CHECK_INTERVAL = 6 * 3600` (6 hours) and injectable `update_check_interval=UPDATE_CHECK_INTERVAL` on `AppController.__init__` (tests pass a small interval + `threading.Event` barriers — never fixed sleeps).
   - Add `controller.start_update_polling(interval=None)`: spawns at most ONE daemon thread (`vcv-update-poll`) that waits `interval` seconds on a cancel `threading.Event` (never blocking shutdown!), then calls `self.check_for_update(silent=True)` while not closed (skipping cleanly if a check/download/install is already in flight or if an update is already `"available"`).
   - `controller.exit()` sets the poll cancel event and joins `vcv-update-poll` (bounded by `JOIN_TIMEOUT`) so no thread leaks on exit.
   - `app.py`: calls `controller.start_update_polling()` after startup (never in `--self-test` or `--quit`, and keep `tests/test_app.py` / `tests/test_quit.py` safe with no real network hits).
   - When a periodic check finds a newer release, `snapshot()["update"]["status"]` becomes `"available"` and `window.py` automatically surfaces the Activity tab update banner (already wired in `v3-26`).
2. Pause hotkey row layout fix (`window.py`):
   - Shorten `PAUSE_SUBTITLE` to `"Toggle listening globally"` (unclipped at default window width, zero truncation).
   - Align `pause_type_instead_button` cleanly directly under the recorder / entry widget (`column=1`, `sticky="w"` or centered under `column=1`, NOT spanning across `Save`/`Clear` with `sticky="e"`).
3. Remove Commands tab bottom hint (`window.py`):
   - Remove the `COMMANDS_FOOTER` label (`"Say the phrase exactly. Anything else, in any language, is ignored."`) from the Commands tab so nothing floats at the bottom.
4. In-place command ON/OFF toggle (`window.py`):
   - Toggling a single command's ON/OFF switch MUST NOT destroy or recreate existing command card widgets (`entry["card"]` widget identities stay identical before and after the toggle!).
   - Exclude `enabled` from the structural rebuild key `_editor_key` (and when a command toggle completes via `_finish_apply`, do NOT force `self._editor_key = None` if only `enabled` changed!).
   - Instead, update each card's enabled presentation **in place** (`_sync_command_card_enabled` / in `_paint_editor` when the structural key matches): update phrase label color (`ui_theme.TEXT` vs `ui_theme.MUTED`), `"Off"` status label visibility (`grid()`/`grid_remove()`), and switch state (`select()`/`deselect()`, guarded by `.get()` so no redundant redraw).
   - Still rebuild cards normally when commands are added, deleted, edited (phrase/action/apps/aliases/refire changed), or imported.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v34_polish.py`:
     - Test periodic update polling with an injected `update_checker` + small `update_check_interval` + `threading.Event` barriers: verifies it polls more than once while up-to-date, transitions to `"available"` when a release appears, and `exit()` cancels & joins `vcv-update-poll` cleanly with zero leaked threads.
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`:
       - Assert `PAUSE_SUBTITLE == "Toggle listening globally"` and `pause_type_instead_button` is placed in `column=1` (directly under the recorder/entry).
       - Assert no widget on the Commands tab displays `"Say the phrase exactly"`.
       - Toggle a command's ON/OFF switch and assert `entry["card"]` widget objects are IDENTICAL (`is`) before and after the toggle (zero card rebuild!), while the phrase color, `"Off"` label, and saved `settings.json` `enabled` value all update properly.
   - Never hit the real network, open real microphones/dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v34_polish.py` includes a `V327_REG` test that toggles a command's ON/OFF switch on the Commands tab and asserts the card frame widget identity (`entry["card"]`) is UNCHANGED (`is`) after the apply completes (fails pre-fix because `_editor_key` includes `enabled` and `_finish_apply` sets `_editor_key = None`, destroying and rebuilding every card), AND verifies periodic update polling fires and cancels cleanly on `exit()`, AND verifies `COMMANDS_FOOTER` is absent from the Commands tab.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-27-v34-polish/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
