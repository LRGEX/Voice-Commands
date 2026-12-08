"""The in-app updater (v3-25): version math, the GitHub release check, the
streaming SHA-256 download, the suspended-process handoff, the installer's
`/RELAUNCH` entry and the AppController workflow.

Every external call is injected: `opener=` for HTTP, `process_factory=` for the
Win32 CreateProcessW handoff, and the controller's `update_*` seams. The autouse
conftest guards refuse a real urlopen and the real `SuspendedProcess.create`, so
a forgotten seam fails loudly instead of hitting GitHub or running the user's
real setup (L42).
"""

import hashlib
import os
import threading
import time
import urllib.request
from pathlib import Path

import pytest

import app_helpers

REPO = Path(__file__).resolve().parent.parent
ISS = REPO / "installer" / "VoiceCommands.iss"


@pytest.fixture(autouse=True)
def no_real_os_exit(monkeypatch):
    """Never let a forgotten exit_fn kill the pytest process."""

    def forbidden(code, *args, **kwargs):
        raise AssertionError("tests must inject exit_fn (no real os._exit)")

    monkeypatch.setattr(os, "_exit", forbidden)


def updater_module():
    return app_helpers.tray_module("updater")


class Headers(dict):
    def get(self, key, default=None):
        for name, value in self.items():
            if name.lower() == key.lower():
                return value
        return default


class FakeResponse:
    """A minimal urlopen response: chunked .read(), headers, context manager."""

    def __init__(self, chunks, headers=None):
        self._chunks = [bytes(chunk) for chunk in chunks]
        self.headers = Headers(headers or {})

    def read(self, size=-1):
        if not self._chunks:
            return b""
        if size is None or size < 0:
            data = b"".join(self._chunks)
            self._chunks = []
            return data
        data = b""
        while self._chunks and len(data) < size:
            chunk = self._chunks[0]
            need = size - len(data)
            if len(chunk) <= need:
                data += chunk
                self._chunks.pop(0)
            else:
                data += chunk[:need]
                self._chunks[0] = chunk[need:]
        return data

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def release_payload(tag="v2.4.0", *, assets=None, html_url="https://github.com/x/y/releases/v2.4.0"):
    import json

    if assets is None:
        assets = [{
            "name": f"VoiceCommandsSetup-{tag.lstrip('v')}.exe",
            "browser_download_url": "https://example.invalid/setup.exe",
            "digest": "sha256:" + "ab" * 32}]
    return json.dumps({"tag_name": tag, "html_url": html_url,
                       "assets": assets}).encode("utf-8")


def release_opener(payload, seen=None):
    def opener(request, timeout=None):
        if seen is not None:
            seen.append((request, timeout))
        return FakeResponse([payload])
    return opener


def download_opener(content, chunks=None, total=True, seen=None):
    parts = chunks if chunks is not None else [content]

    def opener(url, timeout=None):
        if seen is not None:
            seen.append((url, timeout))
        headers = {"Content-Length": str(len(content))} if total else {}
        return FakeResponse(parts, headers)
    return opener


class FakeProcess:
    def __init__(self, log):
        self.log = log

    def resume(self):
        self.log.append("resume")

    def terminate(self):
        self.log.append("terminate")


# ---- pure logic ------------------------------------------------------------
def test_version_parsing_and_comparison():
    updater = updater_module()
    assert updater.parse_version("v2.3.0") == (2, 3, 0)
    assert updater.parse_version("V2.3") == (2, 3, 0)
    assert updater.parse_version(" 3 ") == (3, 0, 0)
    assert updater.parse_version("2.3.0-beta") == (2, 3, 0)
    assert updater.is_newer("v2.4.0", "2.3.0") is True
    assert updater.is_newer("2.3.0", "2.3.0") is False
    assert updater.is_newer("2.2.9", "2.3.0") is False


def test_constants_match_the_release_contract():
    updater = updater_module()
    assert updater.REPO == "LRGEX/Voice-Commands"
    assert updater.LATEST_RELEASE_URL == (
        "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest")
    assert updater.INSTALLER_ARGS == ("/SILENT", "/SUPPRESSMSGBOXES",
                                      "/NORESTART", "/RELAUNCH")
    assert updater.SETUP_PREFIX == "vcv-update-"
    assert updater.SETUP_SUFFIX == "-setup.exe"
    assert updater.SuspendedProcess.CREATE_SUSPENDED == 0x00000004
    assert updater.build_command_line(r"C:\Temp\a b\setup.exe") == (
        '"C:\\Temp\\a b\\setup.exe" /SILENT /SUPPRESSMSGBOXES /NORESTART '
        '/RELAUNCH')


def test_is_installed_requires_frozen_exe_and_uninstaller(tmp_path):
    updater = updater_module()
    exe = tmp_path / "VoiceCommands.exe"
    exe.write_bytes(b"")
    assert updater.is_installed(str(exe)) is False
    (tmp_path / "unins000.exe").write_bytes(b"")
    assert updater.is_installed(str(exe)) is True
    # A source run is never "installed", whatever sits next to sys.executable.
    assert updater.is_installed() is False


def test_sweep_leftovers_deletes_only_this_items_temp_setups(tmp_path):
    updater = updater_module()
    stale = tmp_path / "vcv-update-abc123-setup.exe"
    stale.write_bytes(b"x")
    keep = tmp_path / "vcv-update--setup.exe"        # empty token: not ours
    keep.write_bytes(b"x")
    other = tmp_path / "other-setup.exe"
    other.write_bytes(b"x")
    folder = tmp_path / "vcv-update-dir-setup.exe"
    folder.mkdir()

    updater.sweep_leftovers(str(tmp_path))

    assert stale.exists() is False
    assert keep.exists() is True
    assert other.exists() is True
    assert folder.is_dir() is True


# ---- check_latest ----------------------------------------------------------
def test_check_latest_reports_an_available_release():
    updater = updater_module()
    seen = []
    info = updater.check_latest("2.3.0", opener=release_opener(
        release_payload(), seen))
    request, timeout = seen[0]
    assert request.full_url == updater.LATEST_RELEASE_URL
    assert request.get_header("User-agent") == "VoiceCommands/2.3.0"
    assert timeout == 10.0
    assert info.current_version == "2.3.0"
    assert info.latest_version == "v2.4.0"
    assert info.update_available is True
    assert info.download_url == "https://example.invalid/setup.exe"
    assert info.sha256 == "ab" * 32
    assert info.release_url == "https://github.com/x/y/releases/v2.4.0"


def test_check_latest_up_to_date_without_digest():
    updater = updater_module()
    payload = release_payload("v2.3.0", assets=[{
        "name": "VoiceCommandsSetup-2.3.0.exe",
        "browser_download_url": "https://example.invalid/setup.exe"}])
    info = updater.check_latest("2.3.0", opener=release_opener(payload))
    assert info.update_available is False
    assert info.sha256 is None


@pytest.mark.parametrize("opener", [
    lambda request, timeout=None: (_ for _ in ()).throw(OSError("offline")),
    release_opener(b"not json"),
    release_opener(release_payload("v2.4.0", assets=[])),
    release_opener(release_payload("v2.4.0", assets=[{
        "name": "notes.txt", "browser_download_url": "https://example.invalid/x"}])),
])
def test_check_latest_raises_update_error_on_every_failure(opener):
    updater = updater_module()
    with pytest.raises(updater.UpdateError):
        updater.check_latest("2.3.0", opener=opener)


# ---- download_installer ----------------------------------------------------
def test_download_streams_reports_progress_and_verifies_sha(tmp_path):
    updater = updater_module()
    content = b"setup-payload" * 6000
    digest = hashlib.sha256(content).hexdigest()
    progress = []
    path = updater.download_installer(
        "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
        expected_sha256="sha256:" + digest.upper(),
        on_progress=lambda done, total: progress.append((done, total)),
        opener=download_opener(content,
                               chunks=[content[:65536], content[65536:]]))
    assert Path(path).read_bytes() == content
    assert Path(path).name.startswith("vcv-update-")
    assert Path(path).name.endswith("-setup.exe")
    assert progress[-1] == (len(content), len(content))
    assert [done for done, _ in progress] == [65536, len(content)]


def test_download_without_content_length_reports_none_total(tmp_path):
    updater = updater_module()
    progress = []
    updater.download_installer(
        "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
        on_progress=lambda done, total: progress.append((done, total)),
        opener=download_opener(b"abc", total=False))
    assert progress == [(3, None)]


def test_download_sha_mismatch_deletes_the_temp_file(tmp_path):
    updater = updater_module()
    with pytest.raises(updater.UpdateError):
        updater.download_installer(
            "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
            expected_sha256="00" * 32,
            opener=download_opener(b"wrong"))
    assert list(tmp_path.glob("vcv-update-*-setup.exe")) == []


def test_download_cancel_deletes_the_partial_file(tmp_path):
    updater = updater_module()
    cancel = threading.Event()

    def on_progress(done, total):
        cancel.set()

    with pytest.raises(updater.UpdateError):
        updater.download_installer(
            "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
            on_progress=on_progress, cancel_event=cancel,
            opener=download_opener(b"a" * 10, chunks=[b"a" * 5, b"a" * 5]))
    assert list(tmp_path.glob("vcv-update-*-setup.exe")) == []


# ---- launch_update ---------------------------------------------------------
def test_launch_update_creates_suspended_then_tears_down_resumes_exits():
    updater = updater_module()
    log = []
    created = []

    def factory(setup_path, args):
        created.append((setup_path, tuple(args)))
        log.append("create")
        return FakeProcess(log)

    updater.launch_update(
        r"C:\Temp\vcv-update-x-setup.exe",
        teardown=lambda: log.append("teardown"),
        exit_fn=lambda code: log.append(("exit", code)),
        process_factory=factory)
    assert created == [(r"C:\Temp\vcv-update-x-setup.exe",
                        updater.INSTALLER_ARGS)]
    assert log == ["create", "teardown", "resume", ("exit", 0)]


def test_launch_update_failed_create_never_tears_down_or_exits():
    updater = updater_module()
    log = []

    def factory(setup_path, args):
        raise OSError("antivirus blocked it")

    with pytest.raises(updater.UpdateError):
        updater.launch_update(
            "x.exe", teardown=lambda: log.append("teardown"),
            exit_fn=lambda code: log.append("exit"), process_factory=factory)
    assert log == []


def test_launch_update_slow_teardown_is_bounded():
    updater = updater_module()
    log = []
    release = threading.Event()

    def teardown():
        log.append("teardown-start")
        release.wait(2.0)
        log.append("teardown-end")

    started = time.time()
    try:
        updater.launch_update(
            "x.exe", teardown=teardown,
            exit_fn=lambda code: log.append(("exit", code)),
            process_factory=lambda path, args: FakeProcess(log),
            teardown_timeout=0.05)
    finally:
        release.set()
    assert time.time() - started < 1.0
    assert ("exit", 0) in log
    assert "resume" in log


# ---- the installer script --------------------------------------------------
def test_installer_has_the_relaunch_code_and_second_run_entry():
    text = ISS.read_text(encoding="utf-8")
    assert "function HasRelaunchSwitch(): Boolean;" in text
    assert "Uppercase(ParamStr(I)) = '/RELAUNCH'" in text
    assert 'Filename: "{app}\\{#ExeName}"; Flags: nowait postinstall; ' \
           'Check: HasRelaunchSwitch' in text
    # The original finish-page entry and the quit calls stay untouched.
    assert 'Flags: nowait postinstall skipifsilent' in text
    assert text.count("QuitRunningInstance();") == 3


# ---- guard canaries --------------------------------------------------------
def test_network_guard_refuses_a_real_urlopen():
    with pytest.raises(AssertionError):
        urllib.request.urlopen("https://example.invalid")


def test_process_guard_refuses_the_real_setup_launch():
    updater = updater_module()
    with pytest.raises(AssertionError):
        updater.SuspendedProcess.create("nonexistent-canary-setup.exe")


def test_os_exit_guard_refuses_a_real_exit():
    with pytest.raises(AssertionError):
        os._exit(0)


# ---- AppController ---------------------------------------------------------
def make_controller(**kwargs):
    controller_module = app_helpers.tray_module("controller")
    try:
        return controller_module.AppController(**kwargs)
    except TypeError as exc:
        # Pre-fix the controller has no update seams: a plain assertion, not an
        # unhandled TypeError, so fail-before reads as a test failure.
        pytest.fail(f"AppController lacks the update seams: {exc}", pytrace=False)


def available_info(updater, sha256=None):
    return updater.UpdateInfo(
        current_version="2.3.0", latest_version="v2.4.0",
        update_available=True, download_url="https://example.invalid/setup.exe",
        sha256=sha256, release_url="https://github.com/x/y/releases/v2.4.0")


def test_controller_check_sets_available_and_can_install():
    updater = updater_module()
    controller = make_controller(
        update_checker=lambda current: available_info(updater),
        is_installed=lambda: True)
    try:
        assert controller.check_for_update() is True
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "available")
        update = controller.snapshot()["update"]
        assert update["latest_version"] == "v2.4.0"
        assert update["current_version"] == "2.3.0"
        assert update["can_install"] is True
        assert update["release_url"].endswith("/v2.4.0")
        assert update["message"] == ""
    finally:
        app_helpers.close_controller(controller)


def test_controller_silent_offline_check_resets_quietly():
    def offline(current):
        raise OSError("offline")

    controller = make_controller(update_checker=offline, is_installed=lambda: True)
    try:
        assert controller.check_for_update(silent=True) is True
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "idle")
        update = controller.snapshot()["update"]
        assert update["message"] == ""
        assert update["can_install"] is True
    finally:
        app_helpers.close_controller(controller)


def test_controller_manual_offline_check_reports_the_error():
    def offline(current):
        raise OSError("offline")

    controller = make_controller(update_checker=offline, is_installed=lambda: True)
    try:
        assert controller.check_for_update(silent=False) is True
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "error")
        assert "offline" in controller.snapshot()["update"]["message"]
    finally:
        app_helpers.close_controller(controller)


def test_controller_install_refuses_a_source_run():
    updater = updater_module()
    controller = make_controller(
        update_checker=lambda current: available_info(updater),
        is_installed=lambda: False)
    try:
        controller.check_for_update()
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "available")
        assert controller.install_update() is False
        update = controller.snapshot()["update"]
        assert update["status"] == "error"
        assert update["message"]
    finally:
        app_helpers.close_controller(controller)


def test_controller_install_downloads_then_tears_down_and_exits(tmp_path):
    updater = updater_module()
    calls = []

    def downloader(url, expected_sha256=None, on_progress=None,
                   cancel_event=None):
        on_progress(5, 5)
        path = tmp_path / "vcv-update-test-setup.exe"
        path.write_bytes(b"setup")
        return str(path)

    def launcher(setup_path, teardown=None, exit_fn=None):
        calls.append(("launch", setup_path, callable(exit_fn)))
        teardown()

    controller = make_controller(
        update_checker=lambda current: available_info(updater),
        update_downloader=downloader, update_launcher=launcher,
        is_installed=lambda: True)
    try:
        controller.check_for_update()
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "available")
        assert controller.install_update(on_teardown=lambda: calls.append("teardown")) is True
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "installing")
        assert app_helpers.wait_until(lambda: "teardown" in calls)
        assert calls[0][0] == "launch"
        assert calls[0][1] == str(tmp_path / "vcv-update-test-setup.exe")
        assert calls[0][2] is True
        assert controller._closed is True
        assert controller.snapshot()["update"]["progress"] == 1.0
    finally:
        controller.exit()


def test_V325_REG_end_to_end_check_download_suspended_launch_and_failures(tmp_path):
    """The whole workflow: check -> streaming SHA download -> suspended handoff.

    Phase 1 pins the order create -> teardown -> resume -> exit. Phase 2 pins
    that a failed create leaves the app running with no teardown and no exit.
    Phase 3 pins that a SHA-256 mismatch deletes the temp file and reports an
    error instead of installing anything.
    """
    updater = updater_module()
    content = b"setup-bytes" * 64
    digest = hashlib.sha256(content).hexdigest()

    # Phase 1: real check data -> real download_installer -> real launch_update.
    log = []

    def factory(setup_path, args):
        log.append("create")
        return FakeProcess(log)

    def downloader(url, expected_sha256=None, on_progress=None,
                   cancel_event=None):
        return updater.download_installer(
            url, dest_dir=str(tmp_path), expected_sha256=expected_sha256,
            on_progress=on_progress, cancel_event=cancel_event,
            opener=download_opener(content, chunks=[content[:200], content[200:]]))

    def launcher(setup_path, teardown=None, exit_fn=None):
        return updater.launch_update(
            setup_path, teardown=teardown,
            exit_fn=lambda code: log.append(("exit", code)),
            process_factory=factory)

    controller = make_controller(
        update_checker=lambda current: available_info(updater, "sha256:" + digest),
        update_downloader=downloader, update_launcher=launcher,
        is_installed=lambda: True)
    try:
        assert controller.check_for_update() is True
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "available")
        assert controller.install_update(
            on_teardown=lambda: log.append("teardown")) is True
        assert app_helpers.wait_until(lambda: ("exit", 0) in log)
        assert log == ["create", "teardown", "resume", ("exit", 0)]
        assert controller._closed is True
        downloaded = list(tmp_path.glob("vcv-update-*-setup.exe"))
        assert len(downloaded) == 1
        assert downloaded[0].read_bytes() == content
        assert controller.snapshot()["update"]["status"] == "installing"
    finally:
        controller.exit()

    # Phase 2: create fails -> no teardown, no exit, the app stays open.
    failed_log = []

    def blocked(setup_path, args):
        raise OSError("antivirus blocked it")

    def failed_launcher(setup_path, teardown=None, exit_fn=None):
        return updater.launch_update(
            setup_path, teardown=teardown,
            exit_fn=lambda code: failed_log.append("exit"),
            process_factory=blocked)

    controller2 = make_controller(
        update_checker=lambda current: available_info(updater, "sha256:" + digest),
        update_downloader=downloader, update_launcher=failed_launcher,
        is_installed=lambda: True)
    try:
        controller2.check_for_update()
        assert app_helpers.wait_until(
            lambda: controller2.snapshot()["update"]["status"] == "available")
        controller2.install_update(
            on_teardown=lambda: failed_log.append("teardown"))
        assert app_helpers.wait_until(
            lambda: controller2.snapshot()["update"]["status"] == "error")
        assert failed_log == []
        assert controller2._closed is False
        assert controller2.snapshot()["update"]["message"]
    finally:
        app_helpers.close_controller(controller2)

    # Phase 3: a SHA-256 mismatch deletes the file and reports the error.
    mismatch_dir = tmp_path / "mismatch"
    mismatch_dir.mkdir()

    def bad_downloader(url, expected_sha256=None, on_progress=None,
                       cancel_event=None):
        return updater.download_installer(
            url, dest_dir=str(mismatch_dir), expected_sha256=expected_sha256,
            on_progress=on_progress, cancel_event=cancel_event,
            opener=download_opener(content))

    def never_launch(setup_path, teardown=None, exit_fn=None):
        raise AssertionError("a checksum mismatch must never launch the setup")

    controller3 = make_controller(
        update_checker=lambda current: available_info(updater, "00" * 32),
        update_downloader=bad_downloader, update_launcher=never_launch,
        is_installed=lambda: True)
    try:
        controller3.check_for_update()
        assert app_helpers.wait_until(
            lambda: controller3.snapshot()["update"]["status"] == "available")
        controller3.install_update()
        assert app_helpers.wait_until(
            lambda: controller3.snapshot()["update"]["status"] == "error")
        update = controller3.snapshot()["update"]
        assert update["status"] == "error"
        assert list(mismatch_dir.glob("vcv-update-*-setup.exe")) == []
        assert controller3._closed is False
    finally:
        app_helpers.close_controller(controller3)
