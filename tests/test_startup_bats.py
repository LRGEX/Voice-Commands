"""Real cmd.exe runs of the startup .bat files: no mock of the scripts.

Three things are load-bearing here:

* `py` and `pyw` are replaced by SHIMS first on PATH that only log their
  arguments. Pre-fix `Start.bat` probes `py -3 --version`, and a .bat invoked
  from a .bat without `call` never returns to the caller (measured on this PC:
  the probe line completed, the lines after it did not run). So a pre-fix run
  cannot pip-install, download the speech model into the before-tree, or start a
  real listener that would press Alt+C. Post-fix the dry-run block exits BEFORE
  the launcher probe, so no shim is called at all.
* `\\.\\` is not used: this PC sets `NoDefaultCurrentDirectoryInExePath=1`, so
  `cmd /c Some.bat` in the cwd is "not recognized". Every script is run by its
  absolute path.
* `stdin=DEVNULL` + a timeout: `pause` returns at once and a hang fails loudly
  instead of blocking the suite.

The real Startup folder is never touched: `Enable-Startup.bat` reads `%APPDATA%`,
so each test points it at `tmp_path`.
"""

import ast
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
                    "customtkinter"]
# import name -> distribution name, only where they differ
IMPORT_TO_PACKAGE = {"PIL": "pillow"}
PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
                   "listener.py", "settings.py", "instance_lock.py"]
LOCAL_MODULES = {"app", "controller", "instance_lock", "listener", "model_locator",
                 "self_test", "settings", "tray", "window"}
TIMEOUT_SEC = 60


def run_bat(path, extra_env, args=(), timeout=TIMEOUT_SEC):
    """Run one real .bat in cmd.exe with the given environment additions."""
    assert path.exists(), f"script is missing: {path.name}"
    env = os.environ.copy()
    env.update(extra_env)
    return subprocess.run([str(path), *args], cwd=str(REPO), env=env,
                          stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=timeout)


def copy_start_bat(tmp_path):
    """A copy of the repo's Start.bat, so `%~dp0start-error.log` lands in tmp_path."""
    copy = tmp_path / "Start.bat"
    copy.write_bytes((REPO / "Start.bat").read_bytes())
    return copy


def python_shim_dir(tmp_path):
    """`py`/`pyw` on PATH that log their arguments and do nothing else."""
    shims = tmp_path / "shims"
    shims.mkdir()
    log = tmp_path / "python-calls.log"
    for name in ("py", "pyw"):
        (shims / f"{name}.bat").write_text(
            f'@echo off\r\n>> "{log}" echo {name} %*\r\nexit /b 0\r\n',
            encoding="utf-8")
    return shims, log


def with_shims(shims):
    """The shim folder FIRST: cmd resolves py.exe/pyw.exe from PATH, in order."""
    return str(shims) + os.pathsep + os.environ.get("PATH", "")


def test_enable_startup_writes_hidden_vbs_and_disable_removes_it(tmp_path):
    appdata = tmp_path / "appdata"
    startup = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    startup.mkdir(parents=True)
    vbs = startup / "DiscordClipVoice.vbs"

    enabled = run_bat(REPO / "Enable-Startup.bat", {"APPDATA": str(appdata)})

    assert enabled.returncode == 0, enabled.stdout + enabled.stderr
    assert vbs.exists(), "Enable-Startup.bat must write the login script"
    text = vbs.read_text(encoding="utf-8")
    # window style 0 = hidden, False = do not wait for the app (WSH Run)
    assert ", 0, False" in text
    assert ", 7," not in text
    assert "Start.bat" in text
    assert str(REPO).lower() in text.lower(), "the VBS must use the repo path"
    run_line = next(line for line in text.splitlines() if ".Run" in line)
    assert 'Start.bat"" /hidden"' in run_line, run_line
    assert run_line.index("Start.bat") < run_line.index("/hidden"), run_line

    disabled = run_bat(REPO / "Disable-Startup.bat", {"APPDATA": str(appdata)})

    assert disabled.returncode == 0, disabled.stdout + disabled.stderr
    assert not vbs.exists()
    assert not (startup / "DiscordClipVoice.vbs").exists()


def test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG(tmp_path):
    """REGRESSION: Start.bat installs the tray dependencies and starts the tray
    app without a console (pyw), and the dry run performs none of it."""
    shims, log = python_shim_dir(tmp_path)
    result = run_bat(REPO / "Start.bat", {
        "VCV_DRY_RUN": "1",
        "PATH": with_shims(shims),
        "APPDATA": str(tmp_path / "appdata"),
    })
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    for package in RUNTIME_PACKAGES:
        assert package in output, f"dry run does not name {package}: {output}"
    assert "pyw -3 app.py" in output, output
    assert "discord_clip_voice.py" not in output, output
    # the dry run is inert: no Python ran, nothing was installed or started
    assert not log.exists()
    assert not (REPO / "start-error.log").exists()


def test_start_bat_hidden_failure_exits_without_pause_REG(tmp_path):
    """REGRESSION: start_bat_hidden_failure_exits_without_pause_REG.

    At login the VBS runs `Start.bat /hidden` with window style 0, so a
    `pause` waits forever in a console nobody reads or closes. A failure in
    hidden mode must log, print the one dialog command (never shown here) and
    exit non-zero well within the timeout.
    """
    copy = copy_start_bat(tmp_path)
    result = run_bat(copy, {
        "VCV_DRY_RUN": "1",
        "VCV_FORCE_FAIL": "pip",
        "APPDATA": str(tmp_path / "appdata"),
    }, args=["/hidden"], timeout=10)
    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert "powershell" in output.lower(), output
    assert "MessageBox" in output, output
    assert "Press any key" not in output, "hidden mode must never wait at pause"
    log = tmp_path / "start-error.log"
    assert log.exists(), output
    assert "the package install failed" in log.read_text(
        encoding="utf-8", errors="replace")
    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"


def test_start_bat_hidden_dry_run_prints_message_command(tmp_path):
    copy = copy_start_bat(tmp_path)
    result = run_bat(copy, {
        "VCV_DRY_RUN": "1",
        "APPDATA": str(tmp_path / "appdata"),
    }, args=["/hidden"])
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert "pyw -3 app.py" in output, output
    assert "MessageBox" in output, output
    assert "start-error.log" in output, output
    assert not (tmp_path / "start-error.log").exists(), "the dry run writes no log"
    assert not (REPO / "start-error.log").exists()


def test_start_bat_visible_failure_still_pauses(tmp_path):
    """Double-click (no /hidden) keeps today's echo + log + pause."""
    copy = copy_start_bat(tmp_path)
    result = run_bat(copy, {
        "VCV_DRY_RUN": "1",
        "VCV_FORCE_FAIL": "pip",
        "APPDATA": str(tmp_path / "appdata"),
    })
    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert "Press any key" in output, output
    assert "MessageBox" not in output, output
    log = tmp_path / "start-error.log"
    assert log.exists(), output
    assert "the package install failed" in log.read_text(
        encoding="utf-8", errors="replace")
    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"


def test_start_console_bat_dry_run_names_console_wrapper(tmp_path):
    shims, log = python_shim_dir(tmp_path)
    result = run_bat(REPO / "Start-Console.bat", {
        "VCV_DRY_RUN": "1",
        "PATH": with_shims(shims),
        "APPDATA": str(tmp_path / "appdata"),
    })
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert "discord_clip_voice.py" in output, output
    assert "pyw" not in output, output
    assert not log.exists()
    assert not (REPO / "start-error.log").exists()


def test_requirements_txt_covers_every_third_party_import():
    requirements = REPO / "requirements.txt"
    assert requirements.exists(), "requirements.txt lists the runtime packages"

    names = []
    for line in requirements.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        for sep in ("==", ">=", "<=", "~=", ">", "<", "["):
            line = line.split(sep)[0]
        names.append(line.strip().lower())

    assert sorted(names) == sorted(RUNTIME_PACKAGES)

    # every non-stdlib, non-local root imported by the product code
    imported = set()
    for module in PRODUCT_MODULES:
        tree = ast.parse((REPO / module).read_text(encoding="utf-8"), filename=module)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif (isinstance(node, ast.ImportFrom) and node.level == 0
                  and node.module):
                roots = [node.module.split(".")[0]]
            else:
                continue
            for root in roots:
                if root in sys.stdlib_module_names or root in LOCAL_MODULES:
                    continue
                imported.add(IMPORT_TO_PACKAGE.get(root, root.lower()))

    assert imported == set(RUNTIME_PACKAGES)

    dev = REPO / "requirements-dev.txt"
    dev_lines = [line.strip() for line in dev.read_text(encoding="utf-8").splitlines()
                 if line.strip()]
    assert "-r requirements.txt" in dev_lines
    assert "pytest" in dev_lines
