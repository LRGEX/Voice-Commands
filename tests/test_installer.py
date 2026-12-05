"""The installer: one binding script, one version, and a silent install/uninstall.

Two fast tests read the files that the build uses -- `installer/VoiceCommands.iss`
(parsed, never compiled here) and `build_installer.iscc_args()` -- so the settings
the item binds (AppId, the per-user dir, the Start-menu shortcut, the one Run
value, the settings question) are pinned without a build. The version test runs
the self-test CLI once and compares its header with version.py.

The slow test (`VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`) builds the app and
the setup and then installs and uninstalls it SILENTLY into tmp. It can never
touch the user's real install, Run value, shortcuts or Apps & features entry
(L42): the AppId, the Run value name, the quit event and the shortcut/settings
folders are all overridden with `/D` for this one run, and the real state (HKCU
Run values, HKCU Uninstall subkeys in BOTH registry views, the Start-menu
Programs folder, the Desktop and the real settings folder) is snapshotted before
and compared after. `quit_request` and `build_installer` are imported inside the
tests: on a tree without them the failure is a plain assertion, not a load error.
"""

import os
import re
import shutil
import site
import subprocess
import sys
import time
import uuid
import winreg
from pathlib import Path

import pytest

import app_helpers
import build_exe
import settings

REPO = Path(__file__).resolve().parent.parent
ISS = REPO / "installer" / "VoiceCommands.iss"
APP = REPO / "app.py"
GUID_RE = re.compile(r"\A\{\{[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"
                     r"[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}\Z")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"
CLI_TIMEOUT = 600
SETUP_TIMEOUT = 1800
GONE_TIMEOUT = 30.0


# ---- reading the installer script (no compiler needed) ----------------------
def iss_text():
    """The .iss text, or a plain assertion failure when it is not built yet."""
    if not ISS.is_file():
        pytest.fail("installer/VoiceCommands.iss is not built yet", pytrace=False)
    return ISS.read_text(encoding="utf-8")


def iss_defines(text):
    """`#define Name value` lines (inside the #ifndef defaults too): name -> value."""
    found = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#define "):
            name, _, value = line[len("#define "):].partition(" ")
            found[name.strip()] = value.strip()
    return found


def iss_string(text, name):
    """A define's quoted string value, without the quotes."""
    value = iss_defines(text)[name]
    assert value.startswith('"') and value.endswith('"'), value
    return value[1:-1]


def test_the_installer_script_holds_the_binding_settings():
    """Every setting the item binds is in the .iss, and nowhere twice."""
    text = iss_text()

    # One fixed AppId (the Apps & features entry), overridable only for tests.
    assert GUID_RE.match(iss_string(text, "AppId")), iss_string(text, "AppId")
    assert "AppId={#AppId}" in text

    assert iss_string(text, "AppName") == "Voice Commands"
    assert "AppName={#AppName}" in text

    # Per-user: no elevation, %LOCALAPPDATA%, one Start-menu shortcut.
    assert "PrivilegesRequired=lowest" in text
    assert r"DefaultDirName={localappdata}\Programs\VoiceCommands" in text
    assert 'Name: "{#ProgramsFolder}\\{#AppName}"; Filename: "{app}\\{#ExeName}"' in text
    assert iss_string(text, "ProgramsFolder") == "{userprograms}"

    # The app folder, recursively, from the build's output.
    assert '[Files]' in text
    assert 'Source: "{#SourceDir}\\*"; DestDir: "{app}"; ' \
           'Flags: ignoreversion recursesubdirs createallsubdirs' in text

    # The optional desktop icon starts UNCHECKED, the finish page launches the
    # app, and a silent install does not launch anything.
    assert 'Name: "desktopicon"' in text and "Flags: unchecked" in text
    assert 'Filename: "{app}\\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; ' \
           'Flags: nowait postinstall skipifsilent' in text

    # The uninstall entry's icon/name and no Restart Manager (WM_CLOSE only
    # hides the window to the tray).
    assert "UninstallDisplayIcon={app}\\{#ExeName}" in text
    assert "CloseApplications=no" in text

    # The ONE autostart value, removed only at uninstall: install writes nothing
    # (ValueType: none), and the names are the app's own (autostart.py).
    assert iss_string(text, "RunKey") == r"Software\Microsoft\Windows\CurrentVersion\Run"
    assert iss_string(text, "RunValue") == "VoiceCommands"
    assert 'Subkey: "{#RunKey}"; ValueType: none; ValueName: "{#RunValue}"; ' \
           'Flags: uninsdeletevalue' in text

    # The settings question defaults to No, and /SILENT keeps them.
    assert iss_string(text, "SettingsFolder") == settings.SETTINGS_FOLDER
    assert r"ExpandConstant('{userappdata}\{#SettingsFolder}')" in text
    assert "SuppressibleMsgBox(" in text and "MB_YESNO, IDNO" in text

    # The quit request runs before files are replaced and before they are
    # removed; its arguments are built inside the .iss (a /D value cannot hold a
    # space: measured "Unknown option: --quit-event").
    assert "function PrepareToInstall(var NeedsRestart: Boolean): String;" in text
    assert "procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);" in text
    assert "CurUninstallStep = usUninstall" in text
    assert text.count("QuitRunningInstance();") == 3      # declaration + 2 calls
    assert 'Exec(Exe, \'{#QuitArgs}\', \'\', SW_HIDE, ewWaitUntilTerminated, ResultCode)' in text
    assert '#if QuitEvent != ""' in text
    assert '#define QuitArgs QuitArgs + " --quit-event " + QuitEvent' in text
    assert '#ifndef AppVersion' in text and '#error' in text


def self_test_report(tmp_path):
    """Run the CLI self-test once (tmp APPDATA): its report text.

    `site.USER_SITE` follows APPDATA, and the runtime packages here are
    installed --user (L41), so PYTHONPATH keeps them importable.
    """
    appdata = tmp_path / "appdata"
    appdata.mkdir()
    settings_path = tmp_path / "settings.json"
    report = tmp_path / "report.txt"
    env = dict(os.environ, APPDATA=str(appdata),
               PYTHONPATH=site.getusersitepackages())
    completed = subprocess.run(
        [sys.executable, str(APP), "--self-test", "--settings", str(settings_path),
         "--report", str(report)],
        cwd=str(REPO), capture_output=True, text=True, timeout=CLI_TIMEOUT, env=env)
    assert completed.returncode == 0, completed.stdout[-2000:] + completed.stderr[-2000:]
    return report.read_text(encoding="utf-8")


def test_one_version_in_version_py_the_iscc_call_and_the_report(tmp_path):
    """version.py is the only number: no literal in the .iss, and the /D carries it."""
    version = app_helpers.tray_module("version").VERSION
    installer = app_helpers.tray_module("build_installer")

    assert re.fullmatch(r"\d+\.\d+\.\d+", version), version
    text = iss_text()
    assert version not in text, "the .iss must hold no version literal"

    args = installer.iscc_args(installer.find_iscc())
    assert args[0].lower().endswith("iscc.exe"), args
    assert args[1] == str(ISS)
    assert f"/DAppVersion={version}" in args
    assert f"/DOutputBaseFilename=VoiceCommandsSetup-{version}" in args

    report = self_test_report(tmp_path)
    assert f"version: {version}" in report.splitlines()
    assert "RESULT: ok" in report


# ---- main()'s wiring, without a build ---------------------------------------
def fake_main_builds(tmp_path, monkeypatch):
    """Replace main()'s build + ISCC with recorders; returns (installer, calls).

    `build_exe.build` is faked (a real one runs PyInstaller), `find_iscc` returns
    a string (no Inno Setup needed) and `build_installer.build_installer` writes a
    stub setup file, because main() calls os.path.getsize on its return value.
    """
    installer = app_helpers.tray_module("build_installer")
    calls = []

    def fake_build(dist=None, work=None, spec=None, model=None, entry=None):
        root = Path(dist) if dist is not None else tmp_path / "dist"
        app_dir = root / build_exe.NAME
        app_dir.mkdir(parents=True, exist_ok=True)
        exe = app_dir / (build_exe.NAME + ".exe")
        exe.write_bytes(b"MZ")
        return str(exe)

    def fake_installer(exe=None, iscc=None, version=None, source_dir=None,
                       output_dir=None, output_base=None, defines=None):
        calls.append({"exe": exe, "source_dir": source_dir,
                      "output_dir": output_dir})
        base = (f"{build_exe.NAME}Setup-{version}" if output_base is None
                else output_base)
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, base + ".exe")
        Path(path).write_bytes(b"setup")
        return path

    monkeypatch.setattr(build_exe, "build", fake_build)
    monkeypatch.setattr(installer, "build_installer", fake_installer)
    monkeypatch.setattr(installer, "find_iscc", lambda explicit=None: "ISCC.exe")
    return installer, calls


# REGRESSION: v2-04b -- no-option main() put the setup in the app folder
# (ISCC packs SourceDir\* recursively, so the next setup would sweep it in).
def test_main_writes_the_setup_beside_the_app_folder_V204B_REG(tmp_path,
                                                               monkeypatch):
    """The setup goes into the --dist folder; the app folder stays the SOURCE."""
    installer, calls = fake_main_builds(tmp_path, monkeypatch)

    assert installer.main([]) == 0
    default = calls[-1]
    assert default["output_dir"] == str(tmp_path / "dist")
    assert default["source_dir"] == str(tmp_path / "dist" / build_exe.NAME)

    # An explicit --dist: the setup sits beside ITS app folder, not inside it.
    assert installer.main(["--dist", str(tmp_path / "other")]) == 0
    other = calls[-1]
    assert other["output_dir"] == str(tmp_path / "other")
    assert other["source_dir"] == str(tmp_path / "other" / build_exe.NAME)

    # --setup-dir still wins outright; the source is untouched.
    assert installer.main(["--setup-dir", str(tmp_path / "out")]) == 0
    explicit = calls[-1]
    assert explicit["output_dir"] == str(tmp_path / "out")
    assert explicit["source_dir"] == str(tmp_path / "dist" / build_exe.NAME)


# ---- the silent install / uninstall (slow) ---------------------------------
def run_key_values():
    """The real HKCU Run key's (name, data) pairs -- READ only."""
    pairs = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_READ) as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                name, data, _kind = winreg.EnumValue(key, index)
                pairs.append((name, data))
    except FileNotFoundError:
        pass
    return sorted(pairs)


def uninstall_subkeys():
    """HKCU Uninstall subkeys in BOTH registry views (Inno may pick either)."""
    names = set()
    for view in (0, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0,
                                winreg.KEY_READ | view) as key:
                for index in range(winreg.QueryInfoKey(key)[0]):
                    names.add(winreg.EnumKey(key, index))
        except FileNotFoundError:
            pass
    return sorted(names)


def listing(folder):
    """The file/folder names in `folder` (empty when it does not exist)."""
    try:
        return sorted(os.listdir(folder))
    except FileNotFoundError:
        return []


def appdata_folder(*parts):
    return os.path.join(os.environ.get("APPDATA", ""), *parts)


def real_state():
    """Everything the user's own install owns; compared before and after."""
    return {
        "run": run_key_values(),
        "uninstall": uninstall_subkeys(),
        "programs": listing(appdata_folder(r"Microsoft\Windows\Start Menu\Programs")),
        "desktop": [listing(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")),
                    listing(os.path.join(os.environ.get("USERPROFILE", ""), "OneDrive",
                                         "Desktop"))],
        "settings": listing(appdata_folder(settings.SETTINGS_FOLDER)),
    }


def delete_test_uninstall_key(guid):
    """Remove the TEST Uninstall key if the uninstaller left it (name-checked)."""
    name = guid + "_is1"
    for view in (0, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0,
                                winreg.KEY_ALL_ACCESS | view) as key:
                winreg.DeleteKey(key, name)
        except OSError:
            pass


def wait_until(predicate, timeout=GONE_TIMEOUT, step=0.1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return predicate()


@pytest.mark.slow
@pytest.mark.skipif(not BUILD_RUN, reason="set VCV_BUILD_TEST=1 to build the installer")
def test_the_installer_installs_and_uninstalls_cleanly(tmp_path):
    """Build, silent install into tmp, self-test, silent uninstall, all gone.

    The generated uninstaller repeats the Run value name and the quit arguments
    compiled into it, so a "test install" under the real AppId would delete the
    user's real autostart value and quit his running app (L42). Test-unique AppId,
    Run value, quit event, shortcut folder and settings folder instead, and the
    real state must be identical afterwards.
    """
    installer = app_helpers.tray_module("build_installer")
    version = app_helpers.tray_module("version").VERSION
    test_id = uuid.uuid4().hex[:12]
    guid = "{" + str(uuid.uuid4()).upper() + "}"          # the TEST AppId
    run_value = "VoiceCommandsSetupTest" + test_id
    quit_event = "Local\\VoiceCommandsSetupTest.Quit." + test_id
    settings_folder = "VoiceCommandsSetupTest" + test_id
    programs = tmp_path / "programs"
    install = tmp_path / "install"
    setup_dir = tmp_path / "out"
    before = real_state()

    install_rc = uninstall_rc = None
    try:
        exe = build_exe.build(dist=str(tmp_path / "dist"), work=str(tmp_path / "build"),
                              spec=str(tmp_path / "spec"))
        defines = {
            "AppId": "{{" + guid[1:],         # the doubled brace AppId expects
            "RunValue": run_value,
            "QuitEvent": quit_event,
            "ProgramsFolder": str(programs),
            "SettingsFolder": settings_folder,
        }
        # Test-unique ids for everything the uninstaller would otherwise aim at
        # the user's real install (AppId, Run value, quit event, folders).
        setup = installer.build_installer(
            exe=exe, iscc=installer.find_iscc(), source_dir=os.path.dirname(exe),
            output_dir=str(setup_dir), output_base="VoiceCommandsSetup-Test",
            defines=defines)
        print(f"setup: {setup} ({os.path.getsize(setup) / (1024 * 1024):.0f} MB)")

        install_rc = subprocess.run(
            [setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
             "/NOICONS", "/DIR=" + str(install)],
            capture_output=True, text=True, timeout=SETUP_TIMEOUT).returncode
        assert install_rc == 0, f"setup exit code {install_rc}"

        installed_exe = install / "VoiceCommands.exe"
        assert installed_exe.is_file()
        assert (install / "vosk-model-small-en-us-0.15").is_dir()
        assert (programs / "Voice Commands.lnk").is_file(), listing(programs)
        assert guid + "_is1" in uninstall_subkeys()
        # Gate 1 note 3: installing never creates the autostart value.
        run_names = [name for name, _data in run_key_values()]
        assert run_value not in run_names, run_names

        report = tmp_path / "report.txt"
        appdata = tmp_path / "appdata"
        appdata.mkdir()
        env = dict(os.environ, APPDATA=str(appdata))
        completed = subprocess.run(
            [str(installed_exe), "--self-test", "--report", str(report)],
            cwd=str(tmp_path), capture_output=True, text=True,
            timeout=CLI_TIMEOUT, env=env)
        text = report.read_text(encoding="utf-8")
        assert completed.returncode == 0, text
        assert "RESULT: ok" in text
        assert "frozen: True" in text.splitlines()
        assert f"version: {version}" in text.splitlines()
        assert not (appdata / "VoiceCommands").exists()

        unins = install / "unins000.exe"
        assert unins.is_file()
        uninstall_rc = subprocess.run(
            [str(unins), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
            capture_output=True, text=True, timeout=SETUP_TIMEOUT).returncode
        assert uninstall_rc == 0, f"uninstaller exit code {uninstall_rc}"

        # The uninstaller deletes itself a moment after it returns (measured
        # 0.61 s), so the folder is polled, not assumed.
        assert wait_until(lambda: not install.exists()), listing(str(install))
        assert guid + "_is1" not in uninstall_subkeys()
        assert not os.path.exists(appdata_folder(settings_folder))
    finally:
        # A failed run must still leave no install, shortcut, key or folder.
        unins = install / "unins000.exe"
        if unins.is_file():
            subprocess.run([str(unins), "/VERYSILENT", "/SUPPRESSMSGBOXES",
                            "/NORESTART"], capture_output=True, text=True,
                           timeout=SETUP_TIMEOUT)
            wait_until(lambda: not install.exists(), timeout=10.0)
        delete_test_uninstall_key(guid)
        shutil.rmtree(appdata_folder(settings_folder), ignore_errors=True)
        for folder in (install, setup_dir, programs, tmp_path / "dist",
                       tmp_path / "build", tmp_path / "spec"):
            shutil.rmtree(folder, ignore_errors=True)

    assert install_rc == 0 and uninstall_rc == 0
    after = real_state()
    for name in before:
        assert before[name] == after[name], (name, before[name], after[name])
