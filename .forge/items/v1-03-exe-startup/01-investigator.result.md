```
ITEM / TIER     v1-03 exe startup — "Start with Windows" in the app, 4 .bat files removed, old VBS migrated.
                Tier 1 · KIND code · risk high. Not a defect: a decided feature (I9/I10, roadmap v1.3).

SYMPTOM         Not reproduced as a defect. Measured today:
                - autostart lives OUTSIDE the app: `%APPDATA%\Microsoft\Windows\Start Menu\Programs\
                  Startup\DiscordClipVoice.vbs` = `CreateObject("WScript.Shell").Run """C:\Users\n1a1b1\
                  Documents\DiscordClipVoice\Start.bat"" /hidden", 0, False` (read, not touched); written by
                  Enable-Startup.bat:3. Startup folder exists; APPDATA=C:\Users\n1a1b1\AppData\Roaming.
                - `grep -rn "winreg|autostart" --include=*.py` → 0 hits in product code (only build/warn log,
                  BUILD.md, CLAUDE.md prose). No autostart.py.
                - Real Run key, READ-only: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` has 11 values,
                  no `VoiceCommands` → migration cannot collide.
                - Frozen build premise: `dist\VoiceCommands\VoiceCommands.exe --self-test --report %TEMP%\…`
                  → exit 0, report says `frozen: True`, `executable: …\dist\VoiceCommands\VoiceCommands.exe`.
                - From source: `sys.frozen` absent, `sys.executable` = C:\Program Files\Python312\python.exe.

ROOT CAUSE      No in-app autostart exists; the only switch is a .bat pair writing a VBS that needs Python on
                disk. MEASURED that the chosen mechanism works on this PC and is cheap:
                - winreg test-only key (HKCU\Software\VoiceCommandsTest\<uuid>), not elevated: CreateKeyEx+
                  SetValueEx `"C:\Users\a b\Programs\VoiceCommands\VoiceCommands.exe"` round-trips byte-exact
                  (REG_SZ=1), max 0.313 ms over 20 creates; OpenKey+QueryValueEx max 0.025 ms over 50 reads
                  → far under the 100 ms Tk budget (L31). DeleteValue/DeleteKey left nothing behind.
                - `winreg` ∈ sys.stdlib_module_names → requirements.txt unchanged.
                - pystray 0.19.5 (HYPOTHESIS→measured from source): the Win32 popup shows the menu built at the
                  LAST `_update_menu()` (_win32.py:214 uses the cached handle; text/checked/enabled are baked in
                  _create_menu_item, _win32.py:300-315); pystray's own docstring says dynamic state changed
                  outside a menu callback needs `icon.update_menu()` (_base.py:261-276). tray.py:114-121 never
                  calls it → a window-side toggle leaves the tray checkmark stale until the next tray click.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
 1. autostart.py: RUN_KEY/RUN_VALUE="VoiceCommands", `frozen()` seam (=bool(getattr(sys,"frozen",False)), so
    tests monkeypatch it and never fake sys.frozen, which listener.app_dir() also reads); is_enabled(key_path=,
    value_name=), enable(exe_path=None, …) quoting the absolute path and refusing when not frozen and no
    explicit exe_path, disable(…) no-op when absent, migrate(startup_folder=, exe_path=) → (changed, message):
    enable FIRST, then delete the VBS (a failed write must not lose autostart); VBS text without "Start.bat"
    → kept + warning; never the real key/folder from tests. Docs: winreg.html (present in
    C:\Program Files\Python312\Doc\html\library\) + learn.microsoft.com/windows/win32/setupapi/run-and-runonce-registry-keys.
 2. controller.py: autostart state + `set_autostart(bool)` on a worker, notify itself (L19); snapshot() (line 533)
    gains the key; do NOT park the migration line in `warnings` — controller.py:187 resets it on every start.
 3. tray.py: 5th item after "Listening", `checked`/`enabled` callables (pystray `_wrap`, _base.py:449), and
    `icon.update_menu()` only when the value changed (race with TrackPopupMenuEx is HYPOTHESIS, keep it out of
    the popup path).
 4. window.py: an "App" section in the Commands tab scroller at window.py:420 (row 7) with the switch + a muted
    reason label from source; repaint it exactly like the Listening switch (window.py:903: compare with the
    WIDGET so a refused/failed write reverts); worker + (REQUEST_*, …) tuple through drain() (window.py:200-226).
 5. app.py: call migration after controller creation, before tray/window (app.py:77-81); delete the 4 .bat files
    and tests/test_startup_bats.py; MOVE its `test_requirements_txt_covers_every_third_party_import` guard
    (test_startup_bats.py:202) into a new tests/test_packaging.py with autostart.py added to PRODUCT_MODULES
    (:34) — deleting it loses the only requirements-coverage check. Update BUILD.md:14/100 (+ "OK imports --
    8 modules") and self_test.py `_check_imports` names (self_test.py:59) plus a read-only autostart check.
 REGRESSION: `test_migration_moves_the_start_bat_vbs_to_the_run_key_REG` in tests/test_autostart.py
    → `py -3 -m pytest -q tests/test_autostart.py` (import autostart via app_helpers.tray_module so pre-fix
    fails as an assertion, not a load error — L18); the test key is deleted in a finally.
 MUST STAY GREEN: test_controller, test_window, test_commands_editor, test_mic_picker, test_app, test_settings,
    test_listener, test_multi_command, test_lock, test_model_path + updated test_tray.py:51 (asserts exactly 4
    menu items today — will fail by design, update it) and test_self_test.py:34 CHECK_NAMES (add "autostart";
    the slow build test compares the list by equality). Slow build test once: VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow.

ALTERNATIVES CONSIDERED  (1) keep Start.bat and point the VBS at the .exe: rejected — user I9 says no .bat, and
                two start paths can double-press Alt+C. (2) a Startup-folder .lnk instead of the Run key:
                rejected — needs pywin32/COM or a shell helper, no stdlib API, and the item binds the Run key.

RISK / BLAST RADIUS  Must NOT change: recognition, settings.json format, instance lock, model path, the VBS-free
                first run. Risks: a test writing the real Run key or real Startup folder (add an autouse
                conftest guard that fails any write whose key path contains "...\CurrentVersion\Run"); the tray
                checkmark staleness above; a stale value when the exe moves; the migration line disappearing
                (controller.py:187).

QUESTION FOR ARCHITECT  is_enabled() when the Run value points at a DIFFERENT path than the running exe (exe
                moved/reinstalled): report checked anyway (value exists) or unchecked + re-point on enable? The
                item says "checked = enabled" but the value is the RUNNING exe's path.

## LESSONS PROPOSED
- pystray 0.19.5 bakes `text`/`checked`/`enabled` into the Win32 menu at build time (_create_menu_item,
  _win32.py:300-315) and the popup uses the CACHED handle (_win32.py:214); state changed outside a menu callback
  needs `icon.update_menu()` (_base.py:261-276), which rebuilds the HMENU on the caller's thread. (v1-03)
- winreg HKCU writes need no elevation and cost 0.02-0.3 ms (measured 20 creates / 50 reads on a test-only key),
  so a registry toggle fits the L31 100 ms Tk budget; `winreg` is in sys.stdlib_module_names (requirements.txt
  unchanged). HKCU Run had no `VoiceCommands` value before this item. (v1-03)
```
