# Gate 1 request — item v3-36-undo-duplicate (2026-12-12T14:03:16.553Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Probe done. Writing the report.

```
ITEM / TIER
v3-36-undo-duplicate · TIER 1 · KIND code (window.py + ui_icons.py + new test file; controller.py NOT needed)

SYMPTOM            MEASURED, console-only probe (temp settings file, own withdrawn root, no listener, no GUI):
                   `py -3 /tmp/v36probe/probe.py`
                     card keys: [... 'confirm', 'confirm_delete', 'confirm_keep', 'delete', 'edit', ...]
                     duplicate handler: None        undo attrs: []       notice before: ''
                     pending_delete: 1 -> saved phrases: ['discord clip that']
                     apply_running: False  apply_message: ''  rows after: 1
                     notice after: ''   delete_reason: 'Keep at least one command'
                   i.e. a confirmed delete writes the file, leaves NO notice and NO retained Command: it is
                   unrecoverable. `grep -in undo window.py ui_icons.py controller.py` -> 0 hits;
                   `py -3 -c "import ui_icons; print(ui_icons.NAMES)"` -> no copy/duplicate icon.
                   Existing delete tests stay green: `py -3 -m pytest -q tests/test_commands_cards.py
                   tests/test_commands_editor.py -k delete` -> 3 passed (git status unchanged).

ROOT CAUSE         MEASURED (absence, by source + probe): the delete path drops the Command and keeps nothing.
                   window.py:3643-3656 `confirm_delete_clicked` builds `commands` WITHOUT `state["commands"][index]`
                   (`[c for pos, c in enumerate(...) if pos != index]`) then window.py:3655
                   `self._start_apply(commands, state)` -> :4358 -> `controller.apply_settings` -> `settings.save`.
                   Nothing records (index, command): probe shows no attribute and `editor_notice_label` (window.py:1348)
                   is repainted by `_paint_editor_notice` (window.py:3274) from `errors`/`apply_message` ONLY, so after a
                   successful delete it is "" (:4414 `apply_message = "" if ok else message`). A toast cannot be a child
                   of `editor_list`: `_render_editor` sets `self.editor_rows = []` + `_clear(self.editor_list)`
                   (window.py:2205-2208) on every structural key change — exactly what a delete causes.
                   Card actions are built at window.py:2375-2470 (`actions_row`: Test col0, Edit col1, Delete col2);
                   the entry dict :2360 has no "duplicate" key -> nothing to click (probe).
                   Icon set: ui_icons.py:37 `NAMES` (:53 `SHAPES`) has 7 icons, no copy glyph; the mockup's
                   design/ui-v3-refine.html:306 is `<rect x=8 y=8 w=12 h=12 rx=2>` + `<path d="M16 8V5a1 1 0 0 0-1-1H5a1
                   1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>` — a ROUNDED rect, which `SHAPES` (polylines only) cannot express yet.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py (new constants next to LAST_FLASH_MS :470): `UNDO_MS = 8000`, `UNDO_DELETED = 'Deleted \u201c{phrase}\u201d'`,
  `UNDO_BUTTON = "Undo"`, `DUPLICATE_BUTTON = "Duplicate"`.
- window.py `_build_editor` (:1303): ONE persistent toast — `self.undo_toast` frame in `tab` at row 1 column 0 (the
  scroller is row 0 weight 1, so it is pinned bottom-centre, `grid_remove()`d while empty: no dead row, F11) holding
  `self.undo_label` + `self.undo_button` (CTkButton, `fg_color="transparent"`, ACCENT text, `hover_color=TEXT`;
  toast `fg_color=TEXT`, label `text_color=WIN`), plus `self.focus_rings.register(self.undo_button)` → Tab-reachable,
  v3-34 ring for free. New `_paint_undo_toast()` (show/hide from state, idempotent) called from `_paint_editor` (:2179).
- window.py delete path (:3624-3656): `_arm_undo(index, command)` sets `self._undo = (index, command)`; the toast is
  SHOWN only from `_finish_apply` when the save succeeded (`if ok and self._undo is not None: show + self.root.after(
  UNDO_MS, self._end_undo)`, next to the `_flash_card` call :4427); `_end_undo`/`_disarm_undo` cancel the job; a new
  `delete_command_clicked`, `_on_tab_changed` (:1892) and `close()` clear it (`close()` already cancels every `after` job,
  :1008). `undo_clicked()` re-inserts `commands.insert(min(index, len(commands)), command)` (only if that phrase is not
  already present) and calls the SAME `_start_apply(commands, state)` — one more atomic write, `_restart_fields` diff
  unchanged, controller.py untouched; returns early on `recording or form_open or apply_running`.
- window.py Duplicate: card button `text="Duplicate"`, `image=self._icon_image("copy", ui_theme.MUTED)`, placed in the
  existing else-branch (:2419) between Edit and Delete, `state="disabled" if broken else "normal"`, key `entry["duplicate"]`;
  `duplicate_command_clicked(index)` = `add_command_clicked`'s body (:3549-3577) with a prefill source: every field copied
  (hotkey, min_confidence, cooldown, apps, action_type/value/args, enabled → `_editing_enabled`,
  `_stored_confidence = command.min_confidence` for the honest 50 %-floor note, refire_on_silence, silence_delay_sec),
  `phrase_var=""`, `aliases_var=""`, `editing_index = None`, then `_open_form()` + `phrase_entry.focus_set()`; guards
  exactly like `edit_command_clicked` (:3579-3583) plus `self.recording`. Nothing written until Save (Save = the existing
  `form_save_clicked` path, `commands.append`).
- ui_icons.py: add `"copy"` to `NAMES` (:37) and `SHAPES["copy"]` (:53) = the mockup's back sheet + rounded 12x12 front
  square, corners built with the existing `_arc()` sampler (no new helper needed beyond a 4-corner loop).
- REGRESSION test: `tests/test_v36_undo_duplicate.py::test_V336_REG_undo_and_duplicate`, run from repo root
  `py -3 -m pytest -q tests/test_v36_undo_duplicate.py` — LEVEL B (real StatusWindow on the session root, real
  AppController + real Listener with the injected sender, real Vosk model, its own temp settings file). Pins: toast text
  `Deleted "…"` + `Undo` only AFTER `apply_running is False`; Undo restores `dataclasses.asdict` equality at the same index
  (3 commands, delete the middle one), ONE listener thread, file rewritten once; `UNDO_MS == 8000` and, with
  `monkeypatch.setattr(window_module, "UNDO_MS", 40, raising=False)`, the toast disappears on its own and a later click
  applies nothing; new delete / tab change clears it; undo is inert with a form open / recorder armed; Duplicate prefilled
  field-by-field with `phrase_var == ""` and `aliases_var == ""`, form title "New command", Save disabled until a unique
  phrase, Cancel writes nothing, Save appends the copy at the END; `form_open` blocks Duplicate like Edit; broken command
  → Duplicate disabled; `ui_icons.line_icon("copy", 16, MUTED)` non-empty alpha. Phrase-focus pin needs a MAPPED toplevel
  (measured: `focus_get()` is None on a withdrawn root) → borrow a module-scoped `shared_root` and map it off-screen like
  tests/test_v36_editor_keyboard.py:60-78; do NOT add MAPPED_ROOT_MODULES entries unless the module really creates a root
  (tests/test_suite_hygiene.py:18).
- Must stay green (risk-scaled): test_commands_cards, test_commands_editor, test_v36_editor_keyboard, test_v36_copy_icons,
  test_v36_layout, test_commands_v33_ui, test_v33_polish, test_app_filter_ui, test_commands_recorder, test_suite_hygiene,
  test_packaging; L71: window.py radius is the whole suite — the runner's `py -3 -m pytest -q` is the proof.

ALTERNATIVES CONSIDERED
- Reuse `editor_notice_label` (the "existing notice area"): rejected — it is a CTkLabel repainted by
  `_paint_editor_notice` (:3274) from errors/apply_message, so it cannot hold a button, cannot be Tab-reachable, and the
  next paint would wipe the text; it also lives INSIDE the scroller's row 3, so it scrolls away.
- Put the undo state in `controller.py` (an insert-at-index apply): rejected — `_start_apply(commands, state)` already
  takes the whole list, so an index insert is pure window-side; touching the controller widens the radius to the
  recognition/restart path for no gain.
- Reuse the `Add`/`Edit` handlers for Duplicate by faking `editing_index` = the source index: rejected — Save would then
  REPLACE that command instead of adding one, and `_update_form`'s `others` (:3352) would allow the same phrase twice.

RISK / BLAST RADIUS
- `editor_rows` gains a "duplicate" key and the actions row a 3rd button: no test pins the row's columns/geometry
  (grepped: no card `grid_info` column pins); the Tab-order pin (test_v36_editor_keyboard:668-690) is subset+ordered, so
  it survives. The toast is `grid_remove`d when empty so F11/F13/F31 layout pins and the scrollbar pin stay valid.
- `_finish_apply` now also arms the toast: must not change `apply_message`, `_close_form`, `_flash_card` or the
  enabled_only path; a failed save must NOT show the toast (the command is still in the file then).
- Must NOT change: icons.py (mark/tray/V→bars, I66), listener.py/settings.py format/recognition, ui_theme token values,
  the inline Delete?/Delete/Keep confirm, the last-command rule, the atomic save path, v3-31..v3-35 behaviour.

QUESTION FOR ARCHITECT
A form opening does not hide the toast, yet item 3 forbids Undo while an editor is open — within 8 s the user can see a
live Undo that does nothing. Recommendation: `_open_form()` disarms the toast (a dead control is worse than a missing
one), keeping the item's "never runs" rule; alternative = leave it visible but inert. Which do you want pinned?

## LESSONS PROPOSED
- The Commands tab has TWO writers for its bottom lines: `editor_notice_label`/`delete_reason_label` are painted in place by
  `_paint_editor_notice`/`_notice` from state, while everything inside `editor_list` is DESTROYED on any structural key
  change (window.py:2205-2208). Persistent UI state (a toast) must live outside `editor_list` and be repainted idempotently.
- A "field is focused" acceptance rule is only measurable on a MAPPED toplevel: on the withdrawn session root
  `focus_get()` is None (tests/test_v36_editor_keyboard.py:60-78 maps the shared root off-screen); the module still needs
  no MAPPED_ROOT_MODULES entry because it borrows `shared_root` instead of building one.

## Item

ITEM: v3-36-undo-duplicate — a deleted command can be restored with Undo for 8 s, and any command can be duplicated into a new editor (Impeccable F30, F39)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 3 and 6)
SYMPTOM (Impeccable critique 2026-12-12):
F30 (P3) Delete has an inline confirm ("Delete? Delete / Keep", window.py delete_command_clicked ~3624) but no undo: a
   wrong click loses the command, its aliases, app filter and thresholds.
F39 (P3) No way to duplicate a command: a variant (same action, other phrase) must be typed again from scratch.
EXPECTED (match the mockup):
1. After a confirmed delete is SAVED (settings.json written through the existing apply path), a notice shows
   'Deleted "<phrase>" · Undo' for 8 s (the window's existing notice area or a toast at the bottom of the Commands tab,
   keyboard-reachable, focus ring per v3-34). Undo re-inserts the SAME Command (all fields, same list position) through
   the same apply path (one more settings write + listener restart rule unchanged). After 8 s, a new delete, or a tab
   change, the Undo disappears. The last-command rule ("Keep at least one command") is unchanged.
2. Each command card gets a "Duplicate" action (drawn icon + label, same style as v3-35's Edit/Delete). It opens the NEW
   command editor prefilled with every field of that command EXCEPT the phrase (empty, focused) and aliases (empty), so
   validation forces a unique phrase. Cancel discards it; nothing is written until Save.
3. Undo and Duplicate never run while a recorder is armed or another editor is open with unsaved changes (Duplicate
   while an editor is open behaves like Edit does today).
GUARDS: no change to icons.py's mark/tray drawing or the V -> bars animation (user I66); v3-31..v3-35 behaviour
  unchanged; settings.json written only by the existing atomic save; recognition logic frozen. New test file with its
  own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, the v3-35 icon module (new Duplicate icon only), controller.py (only if Undo needs an insert-at-index
  apply), tests/test_v36_undo_duplicate.py (new). Existing tests only where they pin the old card actions. Do NOT touch
  icons.py, listener.py, settings.py (format), ui_theme.py token values, README.md, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-36-undo-duplicate/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
