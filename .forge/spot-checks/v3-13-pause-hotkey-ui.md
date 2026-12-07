# Spot check: v3-13-pause-hotkey-ui (2026-12-07)

- **Trigger:** runner `spot check due: v3-13-pause-hotkey-ui` (5 accepted items since `v3-05-new-logo-r-r`).
- **Commit checked:** `76d653e` (`window.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_settings_tab.py`).
- **Root cause verified directly:** `window.py:2383-2391` `_start_apply()` rebuilt `settings.Settings(...)` without `pause_hotkey`; fixed by passing `pause_hotkey=state["pause_hotkey"]`. Settings → General card gained `pause_hotkey` row (`window.py:1163-1200`), Save/Clear handlers (`window.py:3542-3587`) validating with real `settings.validate_pause_hotkey()`, and `_render_pause_hotkey()` surfacing registration errors from `snapshot()["errors"]`.
- **Scope:** Strictly inside blast radius (`window.py` + 2 test files); no out-of-scope modules touched.
- **REGRESSION test:** `test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG` asserts on the pre-existing `settings.json` observable (`written(path)["pause_hotkey"] == "ctrl+alt+p"`) after toggling `sound_switch`, with `FakeHotkey` calling real `global_hotkey.parse_pause_hotkey` and `no_real_hotkey` guard active.
- **Comparison with packet & audit:** Accurate; auditor caught the stale `CLAUDE.md:17` Settings-tab inventory (fixed by Architect in the post-item record commit).
- **Leaks:** None.
