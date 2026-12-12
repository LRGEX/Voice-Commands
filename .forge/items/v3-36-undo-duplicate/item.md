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
