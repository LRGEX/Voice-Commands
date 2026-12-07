APPROVE — auditor verified every item requirement at file:line, fail-before and NEW-TESTS-CMD are clean, and the runner's full suite passed (483 passed, 2 skipped).

- All layout-independent VK mappings, `GetKeyState` modifier reading, live held-modifier preview, `<KeyRelease>` swallowing/unbinding, and pause-recorder `<FocusOut>` guards are in place across both recorders with backward-compatible signatures.
- Scope is strictly limited to `widgets.py`, `window.py`, and the two recorder test files; the three minor auditor notes (`VK_OEM_8`, out-of-scope `global_hotkey.py` punctuation, widget-teardown guard) are non-blocking.
