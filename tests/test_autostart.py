"""Start with Windows: the HKCU Run value, and the migration of the old .vbs.

Every test uses a throwaway key under `HKCU\\Software\\VoiceCommandsTest\\<uuid>`
(the `autostart_test_key` fixture) and, for the migration, a tmp folder instead of
the user's Startup folder. tests/conftest.py fails any write to the real Run key
or the real Startup folder, and one test here proves that guard trips.

`autostart` is this item's module, so it is imported through
`app_helpers.tray_module` inside each test: on the pre-fix tree that reads as a
plain assertion ("not built yet"), never as an interpreter load error.

Measured on this PC (winreg, not elevated): CreateKeyEx + SetValueEx round-trips
`"C:\\...\\VoiceCommands.exe"` byte-exact; OpenKey + QueryValueEx 0.03 ms.
"""

import os
import sys
import types
import winreg

import pytest

import app_helpers
import conftest

EXE = r"C:\Users\test user\AppData\Local\Programs\VoiceCommands\VoiceCommands.exe"
OTHER = r"D:\old\VoiceCommands.exe"
VBS_TEXT = ('CreateObject("WScript.Shell").Run """C:\\repo\\Start.bat"" '
            '/hidden", 0, False\r\n')


def make_vbs(tmp_path, text=VBS_TEXT, name="DiscordClipVoice.vbs"):
    """A Startup folder in tmp_path with one .vbs, as Enable-Startup.bat wrote it."""
    folder = tmp_path / "Startup"
    folder.mkdir(exist_ok=True)
    vbs = folder / name
    vbs.write_text(text, encoding="utf-8")
    return folder, vbs


# ---- the Run value -------------------------------------------------------

def test_enable_disable_round_trip_on_the_test_key(autostart_test_key):
    """enable() writes the QUOTED absolute path; disable() removes it, twice-safe."""
    autostart = app_helpers.tray_module("autostart")
    key = autostart_test_key

    assert autostart.RUN_VALUE == "VoiceCommands"
    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False

    assert autostart.enable(exe_path=EXE, key_path=key) == EXE
    assert autostart.read_value(key) == f'"{EXE}"'
    assert autostart.is_enabled(exe_path=EXE, key_path=key) is True

    assert autostart.disable(key_path=key) is True
    assert autostart.read_value(key) is None
    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False
    assert autostart.disable(key_path=key) is False, "a missing value is a no-op"


def test_a_value_that_points_at_another_copy_is_not_enabled(autostart_test_key):
    """N1: checked only for THIS .exe; the reason names the other copy."""
    autostart = app_helpers.tray_module("autostart")
    key = autostart_test_key

    autostart.enable(exe_path=OTHER, key_path=key)

    assert autostart.is_enabled(exe_path=OTHER, key_path=key) is True
    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False
    assert autostart.reason(exe_path=OTHER, key_path=key) == ""
    reason = autostart.reason(exe_path=EXE, key_path=key)
    assert "points at another copy" in reason and OTHER in reason

    autostart.enable(exe_path=EXE, key_path=key)          # the switch's ON
    assert autostart.is_enabled(exe_path=EXE, key_path=key) is True


def test_from_source_the_switch_is_unavailable_and_enable_refuses(
        autostart_test_key, monkeypatch):
    """A Run key must never point at python.exe/app.py (design 2)."""
    autostart = app_helpers.tray_module("autostart")
    key = autostart_test_key
    monkeypatch.setattr(autostart, "frozen", lambda: False)

    assert autostart.available() is False
    assert autostart.running_exe() is None
    assert autostart.reason() == "Only in the installed app"

    with pytest.raises(RuntimeError):
        autostart.enable(key_path=key)
    assert autostart.read_value(key) is None, "a refused enable wrote the key"

    # From source the checkmark only says whether a value exists (N1).
    autostart.enable(exe_path=EXE, key_path=key)
    assert autostart.is_enabled(key_path=key) is True


# ---- the migration -------------------------------------------------------

def test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG(
        autostart_test_key, tmp_path):
    """REGRESSION: V103_REG - the old .vbs becomes this .exe's Run value.

    The migration writes the Run value for this .exe and deletes the .vbs.

    Before v1-03 the login entry was a Startup-folder .vbs that ran Start.bat and
    nothing in the app looked at the Run key: the .vbs stayed and no value was
    written. Now the value is enabled for this .exe, the .vbs is deleted, and one
    status line reports it.
    """
    autostart = app_helpers.tray_module("autostart")
    folder, vbs = make_vbs(tmp_path)

    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
                                         key_path=autostart_test_key)

    assert changed is True
    assert message == "moved autostart to VoiceCommands.exe"
    assert not vbs.exists(), "the old login script must be gone"
    assert autostart.read_value(autostart_test_key) == f'"{EXE}"'
    assert autostart.is_enabled(exe_path=EXE, key_path=autostart_test_key) is True


def test_migration_keeps_a_vbs_that_does_not_start_start_bat(autostart_test_key,
                                                             tmp_path):
    """Somebody else's login script: kept, and the message says so."""
    autostart = app_helpers.tray_module("autostart")
    folder, vbs = make_vbs(tmp_path, text='Run "something-else.exe", 0, False\n')

    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
                                         key_path=autostart_test_key)

    assert changed is False
    assert vbs.exists()
    assert "left alone" in message
    assert autostart.read_value(autostart_test_key) is None


def test_migration_without_a_vbs_does_nothing(autostart_test_key, tmp_path):
    """A first run (or a fresh folder): no message, no key."""
    autostart = app_helpers.tray_module("autostart")

    changed, message = autostart.migrate(startup_folder=str(tmp_path / "Startup"),
                                         exe_path=EXE,
                                         key_path=autostart_test_key)

    assert (changed, message) == (False, "")
    assert autostart.read_value(autostart_test_key) is None


def test_migration_never_runs_from_source(autostart_test_key, tmp_path, monkeypatch):
    """Nothing to start from source: the .vbs is left where it is."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: False)
    folder, vbs = make_vbs(tmp_path)

    changed, message = autostart.migrate(startup_folder=str(folder),
                                         key_path=autostart_test_key)

    assert (changed, message) == (False, "")
    assert vbs.exists()
    assert autostart.read_value(autostart_test_key) is None


def test_a_failed_write_keeps_the_vbs(autostart_test_key, tmp_path, monkeypatch):
    """N3: enable FIRST, delete after -- a failed write must not lose autostart."""
    autostart = app_helpers.tray_module("autostart")
    folder, vbs = make_vbs(tmp_path)

    def refuse(**kwargs):
        raise OSError("access denied")

    monkeypatch.setattr(autostart, "enable", refuse)

    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
                                         key_path=autostart_test_key)

    assert changed is False
    assert vbs.exists(), "the .vbs is the only autostart left; keep it"
    assert "could not enable" in message


def test_an_unreadable_vbs_is_reported_and_the_key_stays_untouched(
        autostart_test_key, tmp_path, monkeypatch):
    """The read can fail (a locked file): keep it, write nothing, say why."""
    autostart = app_helpers.tray_module("autostart")
    folder, vbs = make_vbs(tmp_path)

    def refuse(*args, **kwargs):
        raise OSError("locked by another program")

    # autostart.py's module-level `open` shadows the builtin for one test.
    monkeypatch.setattr(autostart, "open", refuse, raising=False)

    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
                                         key_path=autostart_test_key)

    assert changed is False
    assert "could not read" in message and "locked by another program" in message
    assert vbs.exists(), "an unreadable script is never deleted"
    assert autostart.read_value(autostart_test_key) is None


def test_a_vbs_that_cannot_be_removed_keeps_the_run_value(
        autostart_test_key, tmp_path, monkeypatch):
    """Enable succeeded but the delete failed: autostart still works via the key."""
    autostart = app_helpers.tray_module("autostart")
    folder, vbs = make_vbs(tmp_path)

    def refuse(path, *args, **kwargs):
        raise OSError("access denied")

    # autostart's own `os` object is replaced, so the suite-wide guard on
    # os.remove stays installed for every other path.
    monkeypatch.setattr(autostart, "os", types.SimpleNamespace(
        path=os.path, remove=refuse))

    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
                                         key_path=autostart_test_key)

    assert changed is True
    assert "could not be removed" in message and "access denied" in message
    assert vbs.exists()
    assert autostart.read_value(autostart_test_key) == f'"{EXE}"'


def test_the_tray_item_follows_the_registry_both_ways(autostart_test_key, tmp_path,
                                                     model, monkeypatch):
    """L19: the menu's checked state is read from the controller, never cached."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()
    tray = app_helpers.make_tray(controller)
    try:
        item = next(item for item in tray.icon.menu
                    if item.text == "Start with Windows")
        assert item.enabled is True
        assert item.checked is False

        item(tray.icon)                     # what a click on the menu runs
        assert app_helpers.wait_until(lambda: controller.autostart_enabled)
        assert item.checked is True
        saved = autostart.parse_path(autostart.read_value(autostart_test_key))
        assert saved == sys.executable
        assert autostart.is_enabled(exe_path=sys.executable,
                                    key_path=autostart_test_key) is True

        item(tray.icon)                     # and off again, from the same place
        assert app_helpers.wait_until(lambda: not controller.autostart_enabled)
        assert item.checked is False
        assert autostart.read_value(autostart_test_key) is None
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


def test_a_failed_write_says_why_and_clears_on_the_next_success(
        autostart_test_key, tmp_path, model, monkeypatch):
    """Minor 3: a refused/failed write is not silent, and a success clears it."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    controller.refresh_autostart()

    def refuse(**kwargs):
        raise OSError("access denied")

    monkeypatch.setattr(autostart, "enable", refuse)
    try:
        ok, message = controller.set_autostart(True)
        assert ok is False
        assert "access denied" in message
        snapshot = controller.snapshot()
        assert snapshot["autostart_enabled"] is False, "the registry is the truth"
        assert snapshot["autostart_problem"] == message

        ok, message = controller.set_autostart(False)     # disable still works
        assert (ok, message) == (True, None)
        assert controller.snapshot()["autostart_problem"] is None
    finally:
        app_helpers.close_controller(controller)


# ---- the controller's one status line (N3) --------------------------------

def test_the_migration_line_survives_a_listener_restart(autostart_test_key, tmp_path,
                                                        model, monkeypatch):
    """N3: the status line is a controller field, not `warnings` (a start clears those)."""
    autostart = app_helpers.tray_module("autostart")
    monkeypatch.setattr(autostart, "frozen", lambda: True)
    folder, vbs = make_vbs(tmp_path)
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      app_helpers.ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    controller.autostart_key_path = autostart_test_key
    controller.autostart_value_name = autostart.RUN_VALUE
    try:
        changed, message = controller.migrate_autostart(startup_folder=str(folder))

        assert changed is True
        assert message == "moved autostart to VoiceCommands.exe"
        assert not vbs.exists()
        snapshot = controller.snapshot()
        assert snapshot["autostart_message"] == message
        assert snapshot["autostart_enabled"] is True

        assert controller.start_listener() is True
        snapshot = controller.snapshot()
        assert snapshot["warnings"] == (), "a start clears the warnings"
        assert snapshot["autostart_message"] == message
    finally:
        controller.stop_listener()
        app_helpers.close_controller(controller)


# ---- the conftest guard (N4) ---------------------------------------------

def test_the_guard_refuses_a_write_to_the_real_run_key(autostart_test_key):
    """A real Run key write fails the test, and proves the guard itself trips.

    The real key is only ever OPENED (KEY_READ), which cannot modify a value even
    without the guard; a PC without a Run key skips instead of failing, so this
    test never depends on the key existing (audit v1-03, minor 3).
    """
    autostart = app_helpers.tray_module("autostart")
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, autostart.RUN_KEY, 0,
                             winreg.KEY_READ)
    except FileNotFoundError:
        pytest.skip("this PC has no HKCU Run key to open read-only")
    with key:
        with pytest.raises(AssertionError):
            winreg.SetValueEx(key, autostart.RUN_VALUE, 0, winreg.REG_SZ,
                              '"C:\\fake\\VoiceCommands.exe"')
        with pytest.raises(AssertionError):
            winreg.DeleteValue(key, autostart.RUN_VALUE)
    # The test-only key still works, so the guard is not simply a blanket ban.
    assert autostart.enable(exe_path=EXE, key_path=autostart_test_key) == EXE


def test_the_guard_refuses_a_write_to_the_real_startup_folder():
    """The migration's one write is a delete: it may never hit the real folder."""
    target = os.path.join(conftest.real_startup_folder(), "no-such-file-v1-03.vbs")
    with pytest.raises(AssertionError):
        os.remove(target)
    with pytest.raises(AssertionError):
        os.rename(target, target + ".moved")

def test_the_guard_checks_the_key_name_a_deletekey_names(autostart_test_key):
    """N4 is literal: an ancestor handle + a Run key NAME is refused too.

    Without the name check `DeleteKey(<handle at HKCU\\Software>, <a path ending
    in ...\\CurrentVersion\\Run>)` deletes that key while the opened handle itself
    looks harmless -- measured: KEY_READ does not protect the child.

    The proof uses a CANARY name below the throwaway test key, never the real Run
    key: the guard decides on the name alone, so this test stays harmless when
    the guard regresses (it could then only raise FileNotFoundError for a key
    that cannot exist). audit v1-03 blocker.
    """
    canary = autostart_test_key + r"\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Software", 0,
                        winreg.KEY_READ) as key:
        with pytest.raises(AssertionError,
                           match="deleted the real autostart key"):
            winreg.DeleteKey(key, canary)
        with pytest.raises(AssertionError,
                           match="deleted the real autostart key"):
            winreg.DeleteKeyEx(key, canary)


def test_the_guard_refuses_a_file_write_in_the_real_startup_folder():
    """N4: every write form inside the real Startup folder trips the guard.

    The paths only ever exist for the guard, so a broken guard cannot damage the
    user's Startup folder: the folder itself is a directory (open() / os.open()
    would raise, never write; os.mkdir would raise, never create) and the
    rmtree/mkdir targets do not exist.
    """
    import shutil

    real = conftest.real_startup_folder()
    with pytest.raises(AssertionError):
        open(real, "w")                     # without the guard: a real OSError
    with pytest.raises(AssertionError):
        shutil.rmtree(os.path.join(real, "no-such-dir-v1-03"))
    with pytest.raises(AssertionError):
        os.open(real, os.O_WRONLY | os.O_CREAT)
    with pytest.raises(AssertionError):
        os.mkdir(os.path.join(real, "no-such-dir-v1-03"))
    with pytest.raises(AssertionError):
        os.makedirs(os.path.join(real, "no-such-dir-v1-03", "deeper"))
