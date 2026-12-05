# Gate 1 request — item v1-03-exe-startup (2026-12-05T04:53:43.931Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v1-03 exe startup — "Start with Windows" switch inside the app (HKCU Run key → VoiceCommands.exe); remove Start.bat, Start-Console.bat, Enable-Startup.bat, Disable-Startup.bat; the app removes the old Startup VBS
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Design intake I9 ("everything moves to the exe no start bat"), I10 (per-user app layout, "approved") + Roadmap v1.3
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The user decided the .exe (v1-02) replaces the batch files. Today autostart is a VBS in the Startup folder that runs
`Start.bat /hidden`, and `Start.bat` needs Python + pip. With the .exe there is nothing to install, so the batch files
go, and autostart must point at the .exe.

FACTS (measured by the Architect, 2026-12-05):
- v1-02 is accepted: `py -3 build_exe.py` builds `dist\VoiceCommands\VoiceCommands.exe` (177 MB, ~30 s);
  `listener.app_dir()` / `resolve_model_path()` exist; `self_test.py` runs before the lock.
- The Architect will install the build to `%LOCALAPPDATA%\Programs\VoiceCommands\` (user I10) and start it from there,
  so the Run key must hold the path of the RUNNING exe, whatever folder it is in.
- The user's real Startup VBS today runs `<repo>\Start.bat /hidden` with window style 0.

DESIGN (binding):
1. New `autostart.py`: `is_enabled()`, `enable(exe_path)`, `disable()` on the registry value
   `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, name `VoiceCommands`, data = the quoted absolute
   path of the RUNNING .exe (`sys.executable` when frozen). Use the stdlib `winreg` (cite the Python docs and the
   Microsoft "Run and RunOnce Registry Keys" page). No admin needed. Every function takes an optional key path / value
   name so tests use a TEST-ONLY key under `HKCU\Software\VoiceCommandsTest\...` and never touch the real Run key.
2. From source (not frozen) the switch is shown DISABLED with the reason "available in VoiceCommands.exe" — a Run key
   must never point at python.exe/app.py.
3. UI: a "Start with Windows" checkbox in the tray menu (checked = enabled) and a switch in the window (Commands tab
   footer or a small "App" section). Both follow the real registry state after every change and after app start
   (L19). Registry calls are fast but run in the controller/a worker, never blocking the Tk thread > 100 ms (L31).
4. Migration of the old autostart: at app start (frozen only), if
   `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs` exists AND its text references
   `Start.bat`, delete it and enable the Run key for this .exe, once; log one line to the Status tab ("moved autostart
   to VoiceCommands.exe"). Any other VBS content is left alone with a warning. The Startup folder path is injectable
   for tests.
5. Remove `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat` and their tests; update
   `requirements*.txt` only if needed for development; `BUILD.md` (v1-02) gains "Start with Windows" and "run from
   source: `py -3 app.py`" lines.

TESTS (never the real Run key, never the real Startup folder, never start the .exe in normal mode):
- enable/disable/is_enabled round trip on the test-only key; enable writes the quoted path; disable on a missing value
  is a no-op;
- from source: the switch/menu item is disabled with the reason; enable() refuses a non-frozen path;
- migration: tmp Startup folder with a VBS referencing Start.bat → VBS deleted, test key enabled, one status line; a
  VBS without Start.bat → kept + warning; no VBS → nothing;
- tray checkbox and window switch follow the registry after toggling from either side (L19);
- `self_test.py` gains an `autostart` check (module imports; `is_enabled()` on the REAL Run key is READ-only and
  reported, never written); the slow build test from v1-02 still passes and the built exe's `--self-test` reports the
  autostart check OK (run once by the builder, output in the result);
- REGRESSION: the migration test (pre-fix has no migration).

OUT OF SCOPE: an installer, an uninstaller, Start-menu shortcuts, code signing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected). The ARCHITECT (not a role) performs the real migration on the user's PC
after accept.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27–L35): never write the real `...\CurrentVersion\Run` key or the real Startup folder; delete the test-only
registry key at the end of every test; never show a window or dialog on the desktop; never start app.py or the .exe in
normal mode (the user's tray app holds the lock); never open the real mic or send real keys.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-03-exe-startup/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
