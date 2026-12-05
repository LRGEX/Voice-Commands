## AUDIT — v1-03 exe startup (second auditor, adversarial)

### Q1 — Does it fix the item completely? **PASS (code)** / **FAIL (production wiring unpinned)**

- Mechanism is right: `autostart.py:31-32` (HKCU Run / `VoiceCommands`), `:115-128` `enable()` writes `'"' + os.path.abspath(sys.executable) + '"'`, `:56-58` `running_exe()` is `None` from source, `:130-139` `disable()` is a no-op on a missing value, `:88-99` `is_enabled()` compares the unquoted path (`same_path`, `:66-69`) exactly as N1 requires, `:101-113` produces the "points at another copy: <path>" reason.
- Gate notes: N1 obeyed (`autostart.py:88-99`, from-source checkmark = value exists); N2 obeyed — no `menu`/`update_menu` call was added and the docstring was rewritten (`tray.py:21-30`); N3 obeyed — `migrate()` enables first (`autostart.py:192-196`) and deletes only after (`:197-203`), message kept in a controller field (`controller.py:210-223`, `:626-631`) not in `warnings`; N4 implemented (`tests/conftest.py:63-190`) but see minors; N5 is the Architect's.
- Integration exists but is **unverified by any test**: `app.py:81` `controller.migrate_autostart()` is the *only* production caller (`grep migrate_autostart` → app.py:81, controller.py:210, tests/test_autostart.py:225). No test drives `app.main()` with `autostart.frozen()=True` + tmp Startup folder + test key; `tests/test_app.py:72,155` run the real `app.main()`/real controller but non-frozen, so `migrate()` returns `(False, "")`. **Deleting `app.py:81` leaves the entire suite green** while the user's VBS is never migrated — the item's headline behaviour ("the app removes the old Startup VBS") would regress silently. Binding L24/L35 require pinning the real `app.py` wiring.

Verified the item's build requirement myself (not taken on trust): built in OS temp with `build_exe.py --dist/--work/--spec` (exit 0, 177 MB), then ran the frozen exe `--self-test --settings <tmp>/settings.json --report <tmp>/report.txt` → exit 0, `OK imports -- 8 modules … OK autostart -- …\Run VoiceCommands: off`, `RESULT: ok` (read-only on the real Run key; temp removed). Test key left no residue under `HKCU\Software\VoiceCommandsTest`.

### Tests run (this tree, `ee01f7d`, clean tracked tree)
| command | result |
|---|---|
| `py -3 -m pytest -q tests/test_autostart.py tests/test_packaging.py tests/test_tray.py` | 23 passed |
| `py -3 -m pytest -q tests/test_window.py tests/test_self_test.py` | 19 passed, 1 skipped (slow) |
| `py -3 -m pytest -q tests/test_app.py tests/test_controller.py` | 15 passed |
| `py -3 -m pytest -q tests/test_settings.py tests/test_lock.py` | 44 passed |
| built exe `--self-test` (above) | exit 0, 8/8 checks OK |

Fail-before (`04-failbefore.result.md`): `-k V103_REG` alone, exit 1 → 0; the before-side failure is `app_helpers.tray_module("autostart")` → "autostart.py is not built yet", i.e. a new-module guard (L18-sanctioned), not a behavioural assertion — acceptable, but it only proves the module, not `app.py:81`.

### Test-quality note
Fakes are honest: tests hit the real `winreg` on a throwaway key, a real tmp Startup folder, the real `TrayIcon`/`StatusWindow`/`Controller`; only `autostart.frozen` is patched (declared seam, `autostart.py:42-48`). `test_the_guard_refuses_a_write_to_the_real_run_key` is non-vacuous: without the guard the write raises `PermissionError`, not `AssertionError`, so a removed guard fails the test. The gap is coverage of the app-level call site (Q1), and `set_autostart`'s failure path is untested.

### Q2 findings
**Major**
1. `app.py:81` migration wiring unpinned (above). Cheap fix: one `tests/test_app.py` case — patch `autostart.frozen`→True, `autostart.RUN_KEY`→test key before `AppController()`, `autostart.startup_folder`→tmp, run the real `app.main(...)`, assert VBS gone + test value written. Deleting the call must fail it.

**Minor**
2. `tests/conftest.py:108-118` guard keys on the *opened handle's* path only; the name passed to `DeleteKey` is not checked, so `winreg.DeleteKey(<handle at `Software`>, r"Microsoft\Windows\CurrentVersion\Run")` deletes the real key unguarded (a `shutil.rmtree`/`open(...,"w")` inside the real Startup folder also slips through). N4's "fail any write" is therefore not literal. (`_drop_key_tree` relies on this loose rule — a name-aware check can keep working.)
3. `controller.py:46,190-208` builds `AUTOSTART_FAILED`/returns `(ok, message)`, but both callers discard it (`tray.py:145-146`, `window.py:1061-1067`) and it never reaches the snapshot/notice: a failed or refused write silently flips the switch back with no explanation. Untested.
4. Untested `migrate()` branches: unreadable VBS (`autostart.py:189-191`) and delete-failure message (`:198-201`); also the window's "points at another copy" reason is never rendered in a test.
5. `window.py:124` re-declares `"available in VoiceCommands.exe"` instead of importing `autostart.AVAILABLE_IN_EXE` — two copies of one user-visible string.
6. `.gitignore:3,7` still say "Start.bat downloads it" / `start-error.log` — stale after the removal (BUILD.md itself is consistent).
7. `enable(exe_path=…)` bypasses the frozen gate by design (`autostart.py:135-138`); the item's "enable() refuses a non-frozen path" holds only for the default argument. Not exploitable from the app (`controller.py:198` never passes it) — noting for the record.
8. Operational (for N5): the repo's `dist\VoiceCommands\VoiceCommands.exe` is from 07:48, **older than every v1-03 file** (07:56-08:02) and does not contain this feature (the slow test builds into `tmp_path`, so it never refreshes `dist/`). Rebuild before installing, or the Architect installs the v1-02 exe and the migration never runs.

## LESSONS PROPOSED
- When a feature's only trigger is "at app start", pin the `app.main()` call, not just the module: patch `frozen`→True, a tmp Startup folder and a test key, then assert the artifact — this item's suite is green with `app.py:81` deleted.
- A `dist/` folder is not evidence of a fresh build: the slow build test writes to `tmp_path`, so check the exe's mtime against the change before the Architect installs it.

VERDICT: REJECT: no test pins app.py:81, the only production caller of the migration — removing it leaves the suite green and the old Startup VBS never migrated.
