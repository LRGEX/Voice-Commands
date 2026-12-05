The plan is approved with conditions. Two things needed a ruling: how the tray menu gets refreshed, and what happens when the Run value points at a different copy of the exe.

- **Gate rules:** The root `CLAUDE.md` has no gate rules. I judged the plan against the item, the ledger and the code.
- **Tray refresh:** The plan calls `icon.update_menu()` from outside pystray's own thread. The `tray.py:21-25` docstring rules this out on purpose. The "Listening" checkmark has the same staleness today, and I could not read the pystray source to check the race.

APPROVE — with conditions N1–N5 below; the item scope is unchanged.

N1 (answer to the investigator's question): `is_enabled()` returns True only when the Run value exists AND its unquoted path equals the running exe's path. Compare with `os.path.normcase(os.path.abspath(...))`. A value that points at a different path shows unchecked, and the reason label says "points at another copy: <path>". `enable()` overwrites that value with the running exe's path. The app never re-points the value on its own at start. Only the migration writes the value without a user action. From source, the switch stays disabled, and the checkmark only shows whether the value exists.

N2 (tray refresh): `tray.py:21-25` forbids `update_menu()` from a foreign thread. Do not add that call unless the builder shows from the pystray 0.19.5 source that the call cannot destroy an HMENU that `TrackPopupMenuEx` is using. Cite file:line for that proof. Without that proof, keep the docstring rule. A window-side toggle then shows in the tray after the next tray action, the same as "Listening" today. Report this limit in the result under DOCS FOR ARCHITECT. Either way, rewrite the `tray.py` docstring so it matches the code.

N3 (migration): Enable the Run value first, then delete the VBS. If the write fails, keep the VBS and add a warning. Store the status line in a field that survives the listener restart, not in `warnings` (`controller.py:187` clears that list). `self_test` never runs the migration.

N4 (safety): The autouse conftest guard must fail any write to `...\CurrentVersion\Run` and any write under the real Startup folder. Test it with one test that proves the guard trips. Read the real Run key only in `self_test`'s read-only check.

N5 (sequence for the Architect, not the builder): The VBS still runs `<repo>\Start.bat` until the migration runs. Merging this item to `dev` removes Start.bat, so the next login would fail. Install the exe and run the migration right after accept, before any logout.

Recommendation: Run the builder with N1–N5. The auditor must check N2 and the conftest guard first.
