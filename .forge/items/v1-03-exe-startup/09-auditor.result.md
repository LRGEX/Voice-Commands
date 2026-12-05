## Q1 — Does it fix the item completely? **PASS**

Root cause is confirmed in the pre-fix tree (`git show 02d7ca9`): no `autostart.py`, no Run-key code anywhere, and autostart was still the Startup-folder VBS → `Start.bat`. The fix removes that path on every route:

- Run key, quoted running-exe path: `autostart.py:115-127` (`enable` = `abspath` + `'"'+target+'"'` on `RUN_VALUE`), `:88-98` (`is_enabled` = value exists **and** `same_path(parse_path(data), running_exe())`, `same_path` = `normcase(abspath(...))` at `:66-70`) — N1 exactly. `reason()` `:101-112` emits `points at another copy: <path>` (`OTHER_COPY`, `:37`). The app never re-points by itself; only `migrate()` writes without a click.
- Frozen gate: `running_exe()`/`available()` `:54-63`; `enable()` raises `RuntimeError` from source (`:121-122`); window shows it disabled (`window.py:820-836`), tray item `enabled=autostart_available` (`tray.py:126-128`).
- Migration order (N3): `autostart.py:172-180` — read VBS, `enable()` first, `os.remove` only after it succeeded; a failed write returns `could not enable …` and keeps the VBS. One status line is a controller field (`controller.py:218-233`, `autostart_message`), rendered in the Status notice (`window.py:999-1000`), and it survives `_start_locked()`'s `warnings.clear()` (pinned by `test_the_migration_line_survives_a_listener_restart`).
- Wiring: the **only** production caller `app.py:81` (before tray/window, after the controller); the regression test drives the real `app.main()`.
- N2: no `menu`/`update_menu` call anywhere (`grep update_menu` → only the docstring). I checked pystray 0.19.5: every menu callback is wrapped by `_base.py:314-332` whose `finally` re-runs `update_menu()` on the loop thread (`_win32.py:283`), so the documented "next tray click" limit is real and the docstring (`tray.py:20-32`) matches the code. BUILD.md documents the same limit.
- N4: guard in `tests/conftest.py:103-185` — write only through guard-opened handles, `DeleteKey`/`DeleteKeyEx` child NAME checked (`:113-124`, `CHILD_KEY_WRITES` `:57`), real Startup folder blocked for `open`/`rmtree`/`remove`/`rename`/`move` (`:151-184`). Three tests prove it trips (assert `AssertionError`, not the `OSError`/`PermissionError` an unwritten guard would raise, so a deleted guard fails and damages nothing).
- Scope 5: `git ls-files | grep bat` = empty; requirements unchanged (`winreg` is stdlib, `test_packaging.py` scans all 9 product modules); BUILD.md gained "Start with Windows", from-source `py -3 app.py`, the tray limit, "batch files removed".
- Self-test: `self_test.py:122-129` reads only; `:175` registers `autostart`.

**Commands/results (my runs):**
- `py -3 -m pytest -q` → **175 passed, 1 skipped** (slow build) in 61.6 s. Includes `test_app_main_migrates_the_old_start_bat_vbs_V103_REG`.
- Subsets: autostart/app/tray/self_test → 32 passed 1 skipped (9.1 s); window/controller/packaging → 33 passed (21.8 s).
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report %TEMP%\vcv-audit-v103.txt` (built 08:19, after the last production commit) → exit 0, `OK imports -- 8 modules`, `OK autostart -- …\Run VoiceCommands: off`, `RESULT: ok`.
- Side effects after the suite: real Run key still has only the 11 pre-existing values (no `VoiceCommands`); real Startup folder untouched (`DiscordClipVoice.vbs` mtime unchanged); no `HKCU\Software\VoiceCommandsTest` leftover; `git status` clean apart from `.forge/`.

**Test quality:** fail-before (08) is valid — pre-fix the regression fails as a named assertion (`autostart.py is not built yet`, per L18) and the after-run passes; the test then asserts *artifacts* (`.vbs` gone, Run value == quoted `sys.executable`, status line) through the real `app.main()` (L24), so deleting the migration call re-breaks it. The new branch tests are behaviour assertions (unreadable VBS ⇒ file kept, key untouched; failed delete ⇒ key enabled, leftover reported) and each patches the real `open`/`os` seam, not a mock of the function under test. The guard tests pin the guard's mechanism, not its intent. No accept-anything fake.

## Q2 — Findings

**Blocker/major:** none.

**Minor**
1. `tests/conftest.py:104-107` claims "a write straight on `HKEY_CURRENT_USER` is refused", and `guarded_write` does refuse an untracked handle, but no test pins that branch or the `CreateKeyEx`→`SetValueEx`-on-the-real-Run-key route; only the opened-handle/`DeleteKey`-name branches are pinned.
2. `autostart_problem` (`controller.py:211-216`) is cleared only by the next successful `set_autostart()`; a `refresh_autostart()` that sees the registry fixed elsewhere leaves a stale "could not change Start with Windows…" reason on screen.
3. `window.py:999-1000` renders the migration line, but only the snapshot is asserted — no window test proves the Status tab label shows it.
4. `migrate()` re-enables the Run value on every frozen start as long as a `Start.bat` VBS survives (e.g. a previous delete failed, or a user turned the switch off afterwards). Narrow, but a user-visible re-enable.
5. A 64-bit-only assumption: the Run key is shared (not WOW64-redirected), so this is fine for the built 64-bit exe; worth a note if a 32-bit build is ever shipped.

Note (not the builder's): `CLAUDE.md` still describes `Start.bat`/`Enable-Startup.bat` (architect-owned path, forbidden to the builder) — needs the Architect's "DOCS" pass, and N5's install+migrate-before-logout still applies.

## LESSONS PROPOSED
- A registry test guard must check the child NAME passed to `DeleteKey`/`DeleteKeyEx`, not only the open handle: `DeleteKey(<handle at HKCU\Software>, "Microsoft\Windows\CurrentVersion\Run")` deletes the real key while the handle looks harmless (conftest.py:113-124).
- Pin both halves of a re-pointing decision: "value exists but names another copy ⇒ unchecked + reason" and "the app never re-points it at start" are separate behaviours; only a switch click or the migration may write (autostart.py:88-112, migration-only write at app.py:81).

VERDICT: ACCEPT
