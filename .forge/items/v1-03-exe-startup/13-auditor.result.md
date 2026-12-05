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
