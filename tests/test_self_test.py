"""`--self-test`: the frozen app's proof that every part loads, with no window.

The .exe is windowed (no stdout), so the `--report` file is the evidence; these
tests read it. Nothing here starts the app in normal mode, opens a microphone
stream, presses a key or writes the real settings file: the CLI runs in a
subprocess with APPDATA pointed at tmp_path, and the in-process run gets an
explicit settings path (tests/conftest.py forbids the real one).

`self_test` is a new module, so it is never imported at module level: the
fail-before run copies this file onto the pre-fix tree, where a module-level
import would be a load error instead of an assertion (app_helpers.tray_module).
The slow build test builds the real .exe with PyInstaller and runs it; it is
env-gated because a build is minutes, not milliseconds:

  VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow
"""

import inspect
import os
import shutil
import site
import subprocess
import sys
from pathlib import Path

import pytest

import app_helpers
import instance_lock

REPO = Path(__file__).resolve().parent.parent
APP = REPO / "app.py"
RUN_TIMEOUT = 600
CHECK_NAMES = ("imports", "settings", "model", "grammar", "devices", "tk", "tray",
               "assets", "autostart")
BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"


def ok_checks(report_text):
    """The `OK <name>` checks a report contains, in order."""
    return [line.split(" -- ")[0][len("OK "):]
            for line in report_text.splitlines() if line.startswith("OK ")]


def assert_report_ok(report_text):
    """Every check passed: no FAIL line, the RESULT line, all nine checks."""
    assert [line for line in report_text.splitlines() if line.startswith("FAIL")] == []
    assert ok_checks(report_text) == list(CHECK_NAMES)
    assert "RESULT: ok" in report_text


def run_self_test_cli(command, settings_path, report_path, cwd, env=None):
    """Run `--self-test` as a process: no console assumption, exit code only."""
    return subprocess.run(
        [*command, "--self-test", "--settings", str(settings_path),
         "--report", str(report_path)],
        cwd=str(cwd), capture_output=True, text=True, timeout=RUN_TIMEOUT, env=env)


def test_cli_self_test_runs_from_a_foreign_cwd(tmp_path):
    """`py -3 app.py --self-test` from another cwd: exit 0, report, nothing written.

    The cwd is where a shortcut or the autostart entry starts the app; the model
    must still be found. APPDATA points at tmp_path, so a real-APPDATA write
    could not go unnoticed: the folder must stay absent.
    """
    appdata = tmp_path / "appdata"
    appdata.mkdir()
    settings_path = tmp_path / "settings.json"
    report = tmp_path / "report.txt"
    env = dict(os.environ, APPDATA=str(appdata))
    # site.USER_SITE is derived from APPDATA at interpreter start, and the runtime
    # packages here are installed --user: keep that folder importable.
    env["PYTHONPATH"] = site.getusersitepackages()

    completed = run_self_test_cli([sys.executable, str(APP)],
                                  settings_path, report, tmp_path, env)

    assert completed.returncode == 0
    assert report.is_file()
    assert_report_ok(report.read_text(encoding="utf-8"))
    assert settings_path.exists() is False, "the self-test created a settings file"
    assert (appdata / "VoiceCommands").exists() is False, "it wrote the real APPDATA"


def test_self_test_runs_before_the_lock(
        tmp_path, unique_lock_name, unique_quit_event_name, capsys):
    """Both lock orders: free, then held by this test -- the self-test never waits.

    app.py takes the mutex as its first act; the `--self-test` branch is above it,
    so an already-running tray app (this PC: the user's) does not block the check.
    The mutex name is test-unique: the real name belongs to that running app.
    """
    app = app_helpers.tray_module("app")
    assert "self_test" in inspect.signature(app.main).parameters
    settings_path = tmp_path / "settings.json"
    free_report = tmp_path / "free.txt"
    held_report = tmp_path / "held.txt"

    assert app.main(self_test=True, lock_name=unique_lock_name,
                    quit_event_name=unique_quit_event_name,
                    settings_path=settings_path, report_path=free_report) == 0
    assert_report_ok(free_report.read_text(encoding="utf-8"))

    # The self-test released nothing it did not take: the lock is still free.
    probe = instance_lock.InstanceLock(unique_lock_name)
    assert probe.acquire() is True
    probe.release()

    holder = instance_lock.InstanceLock(unique_lock_name)
    assert holder.acquire() is True
    try:
        code = app.main(self_test=True, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name,
                        settings_path=settings_path, report_path=held_report)
    finally:
        holder.release()

    assert code == 0
    assert_report_ok(held_report.read_text(encoding="utf-8"))
    assert "already running" not in capsys.readouterr().out
    assert settings_path.exists() is False, "the self-test created a settings file"


@pytest.mark.slow
@pytest.mark.skipif(not BUILD_RUN, reason="set VCV_BUILD_TEST=1 to build the .exe")
def test_the_frozen_exe_passes_the_self_test(tmp_path):
    """Build dist/ in tmp, then run the built VoiceCommands.exe's own self-test.

    The .exe is started from another cwd (tmp_path), so the copied model is found
    the way it is on the user's PC, beside the .exe. The build folders are
    removed in the finally, whatever the outcome.
    """
    dist = tmp_path / "dist"
    work = tmp_path / "build"
    spec = tmp_path / "spec"
    try:
        built = subprocess.run(
            [sys.executable, str(REPO / "build_exe.py"),
             "--dist", str(dist), "--work", str(work), "--spec", str(spec)],
            cwd=str(REPO), capture_output=True, text=True, timeout=RUN_TIMEOUT)
        assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-3000:]

        exe = dist / "VoiceCommands" / "VoiceCommands.exe"
        assert exe.is_file()
        assert (exe.parent / "vosk-model-small-en-us-0.15").is_dir()

        settings_path = tmp_path / "settings.json"
        report = tmp_path / "report.txt"
        completed = run_self_test_cli([str(exe)], settings_path, report, tmp_path)

        assert completed.returncode == 0
        assert_report_ok(report.read_text(encoding="utf-8"))
        assert settings_path.exists() is False

        size = sum(path.stat().st_size
                   for path in (dist / "VoiceCommands").rglob("*") if path.is_file())
        print(f"frozen dist: {size / (1024 * 1024):.0f} MB")
    finally:
        for folder in (dist, work, spec):
            shutil.rmtree(folder, ignore_errors=True)
