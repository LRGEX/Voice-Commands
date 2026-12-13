# Spot check v3-38-no-default-commands (risk: high) — 2026-12-13, Architect

- Diff 883961f..21b00c3: settings.py, controller.py, listener.py (+6), window.py, tray.py, README.md, 15 test files adapted (they relied on the shipped default) + new test file.
- settings.py: `Settings.commands` default_factory = list (fresh install = 0 commands); the "no usable command left, using the default" fallback removed; validation accepts `[]` for save/export/import. A file WITHOUT a `commands` key: unchanged error "'commands' must be a JSON list" + `Settings()` (now 0 commands instead of the old default); the file is never overwritten.
- controller.py: `no_commands` state; no listener start with 0 commands (never the "no enabled command" error, no mic); status "No commands yet".
- User's real %APPDATA% settings.json: 2 commands, loads unchanged (read-only check).
- Note: the investigator took ~2 min for a Tier 2 item; Gate 1 approved and the diff matches the item point by point.
- Leaks: none.
