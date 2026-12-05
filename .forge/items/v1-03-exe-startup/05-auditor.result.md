## Audit — v1-03 exe startup (independent, read-only)

### Q1 — Does it fix the item? **PASS**

Claim: autostart was a Startup-folder `.vbs` running `Start.bat`; the fix replaces it with the HKCU Run value of the running .exe, exposes it in both UIs, and migrates the old .vbs. Verified in code, not from commit text:

- Registry model (N1): `autostart.py:88-98` `is_enabled` = value exists AND its unquoted path equals the running exe (`same_path` normalises case/path); `:101-112` `reason` returns "points at another copy: …"; `:115-127` `enable` writes `'"'+abspath+'"'` and refuses from source (`RuntimeError`). From source the checkmark is "value exists" only — matches N1.
- Frozen gate: `autostart.py:47-52` (`frozen()`/`running_exe()`); `app.py:78-81` calls `migrate_autostart()` at start (before tray/window); `autostart.py:151-183` returns early when no exe. A Run key can never point at python.exe.
- Migration (N3): `autostart.py:169-181` enables the value **first**, deletes the `.vbs` only after (`os.remove`), keeps it + message on a failed write; only deletes text containing `start.bat` (`:167-168`), other content kept. Called once per start (VBS gone afterwards).
- Status line survives a restart: a controller field, not `warnings` (`controller.py:116-118`, `:220-223`, snapshot `:629`), rendered in the Status notice area (`window.py:990-1007`).
- UI: tray item `tray.py:126-128` + handler `:144-146` (no `update_menu` — N2 obeyed; the docstring was rewritten to match, `tray.py:20-30`); window switch + reason `window.py:448-461`, render `:812-833`, worker `:1054-1066` (registry write off Tk). `CTkSwitch.toggle()` sets the variable **before** `_command()` (`ctk_switch.py:416-421`), so the click path is correct.
- Removal: the four `.bat` files and `tests/test_startup_bats.py` are gone; the requirements-coverage test was preserved in `tests/test_packaging.py` (stronger: it now includes `autostart.py` and a module-exists check). `BUILD.md` gained the "Start with Windows" and "run from source" sections. `requirements*.txt` unchanged (winreg is stdlib) — correct.
- `self_test.py:122-130` adds the read-only autostart check; `:175` runs it; `app.main` returns before the controller on `--self-test`, so the self-test never migrates/writes.

Commands + results I ran:
- `py -3 -m pytest -q tests/test_autostart.py tests/test_packaging.py tests/test_tray.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (19.90 s; the skip is the env-gated build test).
- `py -3 -m pytest -q tests/test_app.py tests/test_lock.py tests/test_controller.py` → **21 passed** (9.58 s) — covers `app.main`'s new `migrate_autostart()` call.
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow` → **1 passed** (30.39 s); this builds the real exe in tmp and its own `--self-test` reports all 8 checks including `autostart`. Afterwards the real `HKCU\...\Run` still had no `VoiceCommands` value, so the frozen self-test is genuinely read-only.

Fail-before: `04-failbefore.result.md` — before exit 1 (`autostart.py is not built yet`), after exit 0. Valid new-module fail per L18 (module-absence guard, no load-error text). The regression test drives the real `autostart.migrate` with a tmp Startup folder and a test-only key; if the migration body were deleted it fails on `changed is True` / the `.vbs` still existing / no value written — so it catches re-introduction.

Test-quality note: no fake of the module under test; real `winreg` against `HKCU\Software\VoiceCommandsTest\<uuid>` and a real tmp folder, cleaned up in fixture teardown; a real test proves the guard trips. Weak spots are only the loose `<0.2 s` "did not block Tk" timing pin (`tests/test_window.py`) and that the tray→window cross-update is only covered indirectly (external registry change + notify).

### Q2 — Findings

**minor**
1. `dist\VoiceCommands\VoiceCommands.exe` in the repo is **stale**: built 07:48, sources 07:57–08:02; its `--self-test` prints `OK imports -- 7 modules` and no autostart line. Gitignored build output and the fresh build passes (slow test above), but under gate N5 the Architect must run `py -3 build_exe.py` **before** installing — the current `dist/` is the v1-02 app, with no Start-with-Windows UI or migration.
2. `tests/conftest.py:108-123` guard inspects only the opened key's path. All product writes are covered (`enable`/`disable` open the Run key directly; the migration's one write is `os.remove`), but `winreg.DeleteKey(<parent>, "Run")` and any `open(...,'w')` under the real Startup folder would bypass it. Safety-net completeness, not a live hole.
3. `set_autostart`'s `(ok, message)` is discarded by both callers (`window.py:1064`, `tray.py:146`), so a failed registry write reverts the switch silently. Migration failures *are* surfaced (`autostart_message`), so the N3 warning requirement is met.
4. Rapid switch clicks spawn one `vcv-autostart` thread each with no in-flight guard (`window.py:1054-1066`); two writes can race.

**Note (Architect-owned):** `CLAUDE.md:15,24-27` still documents the four removed `.bat` files (builder forbidden from editing it). `BUILD.md` is correct; the Architect must update `CLAUDE.md` as part of N5.

## LESSONS PROPOSED
- A UI test that asserts "Start with Windows" unchecked must inject a test-only key path (or explicitly empty state); `test_the_autostart_switch_is_disabled_from_source`/the tray menu test only pass because the controller never calls `refresh_autostart()` with the default real Run key — after the Architect's real migration (`N5`) any fixture that starts refreshing that key turns them red.
- A `.gitignore`d build artifact can silently lag the source (`dist/` 18 min older than the change, self-test still lists 7 checks): re-run `build_exe.py` immediately before an install step, and treat a self-test report's check list (not its exit code) as the freshness proof.

VERDICT: ACCEPT
