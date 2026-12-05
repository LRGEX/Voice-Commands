# Gate 2 request — item v1-03-exe-startup (2026-12-05T05:52:00.105Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — does it fix the item? **PASS**

Root cause verified at the pre-fix commit `02d7ca9`: no code touched the Run key; the only autostart was the Startup `.vbs` calling `Start.bat`. The fix is one module, one caller, no duplicate paths:

- `autostart.py:84,96,115,130` — `is_enabled/reason/enable/disable` on `HKCU\...\CurrentVersion\Run`, quoted `os.path.abspath(sys.executable)`, stdlib `winreg`; `same_path` (`:58`) = `normcase(abspath())` per N1.
- `autostart.py:42-49,122` — `frozen()` gate; from source `running_exe()` is `None`, `enable()` refuses, only "value exists" is reported.
- `autostart.py:151-183` — `migrate()` enables the Run value **first** (`:175`), deletes the `.vbs` after; non-`Start.bat` `.vbs` kept with a message. The user's real VBS (`...\Start.bat`, read this run) matches the detector.
- `app.py:81` — the single production call, before window/tray; `controller.py:176,194,218` own the state; `tray.py:126` and `window.py:813` follow the controller; `window.py:999` shows the line on the Status tab.
- `self_test.py:122-128,175` adds the read-only `autostart` check. Grep found no other `winreg`/`CurrentVersion`/Startup writer in product code.

## Tests I ran (this checkout, HEAD `0b4657e`)

- `py -3 -m pytest -q` → **176 passed, 1 skipped** (61 s; skip = the `slow` build).
- `py -3 -m pytest -q tests/test_autostart.py` → **17 passed**.
- `... tests/test_window.py tests/test_app.py tests/test_tray.py tests/test_self_test.py tests/test_packaging.py tests/test_autostart.py` → **54 passed, 1 skipped**.
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow tests/test_self_test.py::test_the_frozen_exe_passes_the_self_test` → **1 passed** (30.6 s): the frozen exe's `--self-test` exits 0 with all eight `OK` checks incl. `autostart`.

## Test-quality note

Fail-before is the L18 shape (pre-fix fails as `autostart.py is not built yet`, an assertion, not a load error) — acceptable for a new module, but it does not by itself prove the assertions target the behaviour. I mutated a detached worktree at `0b4657e` (removed afterwards; tree clean):

- delete `controller.migrate_autostart()` from `app.py:81` → `test_app_main_migrates_the_old_start_bat_vbs` **fails** (wiring, not tautology);
- drop the `os.remove` in `migrate()` → the labelled `_V103_REG` test **fails**;
- swap to delete-before-enable → `test_a_failed_write_keeps_the_vbs` **fails** (N3 order is real);
- delete `self._notify()` in `refresh_autostart` → the new `test_a_tray_side_toggle_shows_in_the_window_switch` **fails** (drain only renders on a queued request, so the notify is genuinely pinned).

The key/temp isolation holds: after the full suite the real `HKCU\...\Run` has its 11 original values and **no** `VoiceCommands`, the real Startup folder still holds `DiscordClipVoice.vbs`, and no `HKCU\Software\VoiceCommandsTest` key is left. The `DeleteKey` proof now uses a canary name (`tests/test_autostart.py:364`) and is harmless if the guard regresses, as the previous audit required.

## Q2 — findings

**Minor (coverage, proven):** the item's "one status line on the Status tab" is pinned only as `migrate()`'s return value and `snapshot["autostart_message"]`. Deleting the `window.py:999-1000` append leaves `tests/test_window.py tests/test_app.py tests/test_autostart.py` at **41 passed**. The behaviour itself is correct — a scratch test (temp worktree) drove migration → `notice_label` = `"moved autostart to VoiceCommands.exe"` — but no committed test protects it. Add one window-side assertion.
**Minor (N4 letter):** `tests/test_autostart.py:321` opens the **real** Run key (`KEY_READ`, skips if absent) and attempts `SetValueEx/DeleteValue` on the real value. N4 says the real Run key is read only in `self_test`. Harmless (a `KEY_READ` handle cannot write), but it is the one guard test that is not canary-based and it depends on the key existing; the canary trick cannot exercise the handle branch, so leave it and say why.
**Minor (guard breadth):** `conftest.py:169,179` now covers `os.open`/`os.mkdir`, but `os.rmdir` (the real Startup folder is removable when empty), `os.symlink`, `os.truncate` and `CreateKeyEx` on the real Run key are still unguarded; no product path uses them. The fixture docstring lists exactly what is covered — accurate; the per-test docstring's "every write form" overstates it.
**Minor (evidence):** moving the `_V103_REG` marker to the unit test leaves the `app.main` wiring pin unlabelled, so the runner's marker fail-before no longer covers it (I proved it by mutation instead).
**Note (Architect):** `CLAUDE.md:15,24-27` still documents `Start.bat`, `Start-Console.bat`, the two Startup `.bat`s and the VBS; the builder may not edit it, so the result's "DOCS FOR ARCHITECT" must replace those lines (and pending item 4 is now done by v1-02/03).
**Note (N5, measured):** nothing is migrated on this PC yet — the real VBS still points at `<repo>\Start.bat` and the Run key has no `VoiceCommands` value. Merging deletes `Start.bat`; the installed exe must run once **before** the next logout.

## LESSONS PROPOSED
- A safety guard's own test must stay harmless when the guard regresses: prove it with a nonexistent canary name (`tests/test_autostart.py:364`), never the user's real key/value.
- Mutation-test each user-visible requirement, not just the controller field: deleting `window.py:999-1000` kept 41 relevant tests green while the Status-tab line vanished.
- [runner] A `-k <MARKER>` fail-before only proves the labelled test; an unlabelled wiring pin (e.g. `test_app.py`'s `app.main` call) is outside it and needs a hand mutation or its own marker.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Audit — v1-03 exe startup (independent, read-only, round 3)

### Q1 — Does it fix the item completely? **PASS**

Gate N2 and N4 checked first, as the Gate 1 decision asked.

- **Root cause (verified on the pre-fix tree, `git show 02d7ca9`):** no `autostart.py`, no Run-key code; autostart was the Startup VBS → `Start.bat` (deleted files in `git diff --name-status 02d7ca9..HEAD`). Fix covers every path:
- **Run value (N1):** `autostart.py:31-32` (HKCU Run / `VoiceCommands`), `:56-58` `running_exe()` is None from source, `:88-99` `is_enabled` = value exists **and** `same_path(parse_path(data), exe)`, `:101-112` "points at another copy: <path>", `:115-127` `enable` writes `'"'+abspath+'"'` and raises `RuntimeError` from source, `:130-139` `disable` no-op on a missing value.
- **Wiring:** `app.py:81` is the only production `migrate_autostart()` caller (`grep` confirms); `controller.py:176-233` (read/write/migrate under `_run_lock`, one `_notify`), snapshot `:630-638`; `autostart.py:151-183` enables **before** `os.remove` (N3) and keeps the VBS on a failed write.
- **Status line survives a restart:** controller field `autostart_message` (`controller.py:118`), rendered `window.py:999-1000`, not in `warnings`.
- **N2 obeyed:** no `menu`/`update_menu` call anywhere (`grep` → docstring only); the docstring now states the "next tray click" limit (`tray.py:20-33`). I checked pystray 0.19.5: `_base.py:314-332` re-runs `update_menu` in the click wrapper (`_win32.py:283`), so the documented limit is real.
- **N4 obeyed:** `tests/conftest.py:103-198` denies untracked registry handles, checks the `DeleteKey/DeleteKeyEx` **child name**, and blocks `remove/unlink/rename/replace/open/os.open/os.mkdir/mkdirs/open(s)/rmtree/move` under the real Startup folder; three tests prove it trips against the **real** key/folder paths, read-only, harmlessly.
- **UI:** tray `tray.py:126-128,144-146`; window App section `window.py:447-462`, registry-driven repaint `:813-837`, write on a worker `:1058-1070` (never Tk).
- **Removals/scope 5:** `git ls-files | grep -i '\.bat$\|vbs'` empty; deleted `tests/test_startup_bats.py` was only .bat tests + the requirements check, which is preserved stronger (9 product modules incl. `autostart.py`) in `tests/test_packaging.py:1-69`; `requirements*.txt` unchanged (correct, `winreg` is stdlib); `BUILD.md` gained "Start with Windows", from-source `py -3 app.py`, the tray limit, "batch files removed".
- **self-test:** `self_test.py:122-130,175` reads the real Run value only; `--self-test` returns before the controller (`app.py:78-82`), so it never migrates.

**Commands + results (my runs):**
- `py -3 -m pytest -q` → **176 passed, 1 skipped** (slow build), 61.69 s.
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow` → **1 passed**, 29.83 s; it asserts `ok_checks == CHECK_NAMES` (`tests/test_self_test.py:32-56`), i.e. the freshly built frozen exe's report contains `OK autostart` and `RESULT: ok`.
- `py -3 -m pytest -q tests/test_autostart.py tests/test_window.py -k "autostart or tray_side or guard or migration"` → **20 passed**.
- Side effects checked after the suite: real `HKCU\...\CurrentVersion\Run` still has exactly its 11 pre-existing values (no `VoiceCommands`); real Startup `DiscordClipVoice.vbs` untouched; no `HKCU\Software\VoiceCommandsTest` residue.

**Fail-before (`12-failbefore.result.md`):** before exit 1 / after exit 0, and the before-side failure is the named assertion `autostart.py is not built yet` (L18 shape), not a load error. I mutated the **new guard** myself: on a `git archive HEAD` copy in OS temp I removed the `DeleteKey` name check → `tests/test_autostart.py::test_the_guard_checks_the_key_name_a_deletekey_names` fails (`DID NOT RAISE AssertionError` → `FileNotFoundError` for the canary) while the real Run key stayed intact; temp removed. So the previous round's blocker is genuinely pinned **and** fail-safe. The `app.py:81` call site is pinned by `tests/test_app.py:175-235`, which asserts the artifact (`.vbs` gone, `"<sys.executable>"` value, status line) rather than the call.

**Test-quality note:** no fake of the module under test — real `winreg` against a `HKCU\Software\VoiceCommandsTest\<uuid>` key (dropped in fixture teardown) and a real tmp Startup folder; only failure-**injecting** doubles (`autostart.enable` raises, `autostart.os.remove` raises) force the error branches, and `autostart.frozen` is the declared seam. No accept-anything fake.

### Q2 — Findings

**minor**
1. `controller.refresh_autostart` (`controller.py:176-192`) never clears `autostart_problem`: after a failed write the window keeps "could not change Start with Windows…" even if the value is fixed outside the app (only a later successful `set_autostart` clears it). Carried over, unchanged.
2. `autostart.migrate` (`autostart.py:151-183`) re-enables the value at every frozen start while a `Start.bat` VBS survives (delete failed, or the user switched it off afterwards) — a write with no new user action.
3. `tests/conftest.py:95-98` says "every write into the real Startup folder": `os.symlink`/`link` are not intercepted (product code cannot reach them — doc precision).
4. `tests/test_window.py:615` comment "exactly what a real menu click runs": `item(tray.icon)` runs the action without pystray's `_handler` wrapper (which only rebuilds the menu); the assertion is unaffected.
5. `tests/test_autostart.py:322-330` now skips when the PC has no HKCU Run key, so the real-key branch is untested there (this PC has it).

**Note (Architect-owned):** `CLAUDE.md` still documents the four removed `.bat` files and the Startup VBS — its DOCS pass is still due, and N5 still applies (installing the exe and letting the migration run before the next logout; merging removes `Start.bat`). The repo's `dist` exe (08:19) is newer than every production source (latest 08:17), so it does contain the feature — but rebuild before installing.

## LESSONS PROPOSED
- A guard test must stay harmless when the guard itself regresses: prove a `DeleteKey` refusal with a nonexistent canary ending in `...\CurrentVersion\Run` below the test key, never the user's real Run key (`tests/test_autostart.py:352-374`).
- "The tray follows after the next tray click" needs both directions: a window→tray pin does not prove the tray→window notify in `refresh_autostart` (`controller.py:192`, pinned by `tests/test_window.py:615`).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 0b4657e

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 63256 ms)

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
The runner writes .forge/items/v1-03-exe-startup/16-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 16)
