# Gate 2 request — item v3-36-undo-duplicate (2026-12-12T15:12:15.981Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? PASS

**F30 (undo of a saved delete)** — root cause verified in code, not the message: before this change `confirm_delete_clicked` built `commands` without the deleted entry and called `_start_apply(commands, state)`, keeping no copy of the Command (`git show 1c9bd96:window.py` → confirm_delete_clicked). Now:
- The delete carries the whole object with THIS apply: `window.py:3759-3773` (`undo_deleted=(index, command)`), stored per-apply at `window.py:4582`, consumed only on success at `window.py:4603-4627` (`if ok and undo_deleted is not None: self._arm_undo(*undo_deleted)`). A failed save arms nothing (test-verified), so no stale toast for a later apply.
- Toast is built outside `editor_list` (`window.py:1375-1394`), so the delete's structural repaint cannot destroy it; hidden by `grid_remove` (no dead row), shown by `_paint_undo_toast` (`window.py:3776-3794`) only from a pending `_undo`.
- Undo (`window.py:3823-3842`) inserts the SAME frozen `Command` at `min(index, len)` and goes through the same `_start_apply` path (one write, same restart rule), after `_disarm_undo()`. Guards: `_undo is None`, `state["errors"]`, `self.recording or self.form_open or self.apply_running`, phrase-already-present.
- Expiry: `_arm_undo` schedules `UNDO_MS` (8000, `window.py:252`) → `_end_undo`; new delete disarms (`window.py:3744`), tab change disarms (`window.py:1939`), recorder/editor open: `_open_form` disarms (`window.py:3584`) plus the defensive guard.
- Last-command rule unchanged (`window.py:3770-3771`).

**F39 (duplicate)** — `duplicate_command_clicked` (`window.py:3682-3740`) opens a NEW editor (`editing_index = None`), copies every `Command` field (`hotkey`, `min_confidence`, `cooldown_sec`, `apps`, `refire_on_silence`, `silence_delay_sec`, `action_type/value/args`, `enabled` via `_editing_enabled`, `_stored_confidence/_stored_silence_delay`), and blanks `phrase`/`aliases`; nothing is written until Save (`form_save_clicked` appends when `editing_index is None`). Card button drawn icon + label, same style/order as Edit/Delete (`window.py:2482-2499`), disabled on a broken file (`window.py:2510-2512`), confirm row bumped to `columnspan=4` (`window.py:2446`). New icon is the mockup's exact `<rect x8 y8 …>` + back-sheet path (`ui_icons.py:63-71`, design/ui-v3-refine.html:306) — I traced every arc endpoint/corner; faithful.

Scope/guards: `git diff --name-only 1c9bd96..db97cae` = `window.py`, `ui_icons.py`, `tests/test_v36_undo_duplicate.py` only; `icons.py`, `listener.py`, `settings.py`, `ui_theme.py`, README/CLAUDE/.forge untouched. No existing test weakened or deleted.

**Tests I ran** (builder commit `db97cae`, clean tracked tree):
- `py -3 -m pytest -q tests/test_v36_undo_duplicate.py tests/test_suite_hygiene.py` → **3 passed** (19 s).
- `py -3 -m pytest -q tests/test_commands_cards.py tests/test_commands_editor.py tests/test_commands_v33_ui.py tests/test_v36_contrast.py tests/test_v36_copy_icons.py tests/test_v36_editor_keyboard.py tests/test_v36_layout.py tests/test_v36_state_cues.py tests/test_v34_polish.py` → **69 passed** (227 s).
- `py -3 -m pytest -q tests/test_v36_undo_duplicate.py tests/test_window.py tests/test_window_polish.py tests/test_ui_shell.py tests/test_activity.py` → **64 passed** (122 s) — confirms the module's temporary mapping of the shared root leaks nothing into later modules.

Fail-before (`04-failbefore.result.md`): `-k V336_UNDO_REG` fails before at `window.UNDO_MS is not built yet` (a plain `pytest.fail`, L18-safe) and passes after; the whole-file NEW-TESTS-CMD run fails both tests before (`UNDO_MS` absent; `KeyError: 'duplicate'` at the card entry) — both fail for THIS defect, no import/load error, no tautology.

**Test-quality note:** Level B (real `StatusWindow` + real `AppController`, injected model/listener seams) is the right level for a Tk toast/focus claim; the one `mapped()` stretch is restored in a `finally` with `wm_geometry` (L56). Fakes are honest (`maybe_failing` delegates to the REAL `settings.save`); the icon is pinned by pixel alpha, and `FocusRings.register` really sets `takefocus=1` on the inner label, so that assertion is not vacuous. The module calls no root constructor, so `MAPPED_ROOT_MODULES` correctly needs no entry (guard's intent — no new Tcl interpreter — is met; the item's wording "with its own mapped root" does not apply). Pre-fix failure for both tests verified.

## Q2 — Does it introduce anything?

Minors (no behaviour impact / coverage holes, all ACCEPT-worthy):
1. **`enabled` copy is unpinned.** `window.py:3701` carries `_editing_enabled`, but all fixture commands are `enabled: true`; dropping that line would silently re-enable a duplicated disabled command and every test would still pass. Same for the "a NEW delete replaces the pending toast text" case (the second delete in the test happens after the first undo expired).
2. **Undo visibility is broader than the item's list.** `_open_form` disarms the Undo, so opening Add/Edit and then Cancel also loses it; the item names only 8 s / new delete / tab change. This is exactly Gate 1's instruction ("disarm and hide in `_open_form`"), so it is reported, not graded.
3. Style only: unused helper `toast_shown()` in the test; duplicated comment "`register_tree(self.root)` in `_build` in `_build`" (`window.py:1372-1373`); no test pins the new toast/Undo contrast values (the chosen reversed `ACCENT_TEXT` on the inverted `TEXT` fill is the Gate-approved pair and measures ≥4.9:1).

No scope creep, no new deps, no destructive git/file operations, no protection violation, no Windows-specific hazard (single-shot `after`, cancelled in `_disarm_undo`, restored in the test's `finally`).

## LESSONS PROPOSED
- Pin a duplicated field with a source value that DIFFERS from the default (a disabled command for Duplicate's `enabled`): with every fixture row enabled, a silently flipped field is invisible.
- [runner] A fail-before `-k <item marker>` deselects a new test that lacks the marker (here `test_a_broken_settings_file_disables_duplicate`) — only the NEW-TESTS-CMD whole-file run proved its before-mode.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE db97cae

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 1106176 ms)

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
The runner writes .forge/items/v3-36-undo-duplicate/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
