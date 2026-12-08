"""In-app update check and in-place install (v3-25, I59).

The app asks GitHub Releases for the newest `VoiceCommandsSetup-<version>.exe`,
downloads it to the temp folder while hashing it, then hands it to the installer
with a safe suspended-process handoff:

  create the setup SUSPENDED -> tear the running app down -> resume the setup
  -> leave the process.

Everything here is the Python standard library only (urllib.request, json,
hashlib, tempfile, os, sys, ctypes, pathlib, threading), so the frozen build
gains no dependency (`tests/test_packaging.py`).

Win32 API docs for the handoff (Microsoft):
  CreateProcessW          https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw
  CREATE_SUSPENDED        https://learn.microsoft.com/windows/win32/procthread/process-creation-flags
  ResumeThread            https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread
  TerminateProcess        https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess
  CloseHandle             https://learn.microsoft.com/windows/win32/api/handleapi/nf-handleapi-closehandle
  STARTUPINFOW / PROCESS_INFORMATION
                          https://learn.microsoft.com/windows/win32/api/processthreadsapi/ns-processthreadsapi-startupinfow
                          https://learn.microsoft.com/windows/win32/api/processthreadsapi/ns-processthreadsapi-process_information
GitHub REST "Get the latest release":
  https://docs.github.com/en/rest/releases/releases#get-the-latest-release
The release asset's `digest` field is GitHub's `sha256:<hex>` checksum.
"""

import ctypes
import hashlib
import http.client
import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from ctypes import wintypes
from dataclasses import dataclass

REPO = "LRGEX/Voice-Commands"
LATEST_RELEASE_URL = "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest"
SETUP_PREFIX = "vcv-update-"
SETUP_SUFFIX = "-setup.exe"
INSTALLER_ARGS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH")
UNINSTALLER_NAME = "unins000.exe"
CREATE_SUSPENDED = 0x00000004
CHUNK_SIZE = 64 * 1024

_NETWORK_ERRORS = (OSError, urllib.error.URLError, http.client.HTTPException,
                   json.JSONDecodeError, ValueError, KeyError, TypeError)


class UpdateError(Exception):
    """An update check, download or launch failed; the message is user-facing."""


@dataclass(frozen=True)
class UpdateInfo:
    """One release check's result."""

    current_version: str
    latest_version: str
    update_available: bool
    download_url: str
    sha256: "str | None"
    release_url: "str | None"


def parse_version(text):
    """`"v2.3.0"` -> `(2, 3, 0)`; fewer parts are padded, junk stops a part."""
    parts = []
    for part in str(text).strip().lstrip("vV").split(".")[:3]:
        digits = ""
        for character in part:
            if not character.isdigit():
                break
            digits += character
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer(latest, current):
    """Is `latest` a higher version than `current`?"""
    return parse_version(latest) > parse_version(current)


def is_installed(executable=None):
    """True only for a frozen exe that has Inno's `unins000.exe` beside it."""
    if executable is None:
        if not getattr(sys, "frozen", False):
            return False
        executable = sys.executable
    folder = os.path.dirname(os.path.abspath(os.fspath(executable)))
    return os.path.isfile(os.path.join(folder, UNINSTALLER_NAME))


def sweep_leftovers(temp_dir=None):
    """Delete only `vcv-update-*-setup.exe` files, ignoring IO errors."""
    folder = tempfile.gettempdir() if temp_dir is None else os.fspath(temp_dir)
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return
    for entry in entries:
        name = entry.name
        if not (name.startswith(SETUP_PREFIX) and name.endswith(SETUP_SUFFIX)):
            continue
        if len(name) <= len(SETUP_PREFIX) + len(SETUP_SUFFIX):
            continue
        try:
            if not entry.is_file(follow_symlinks=False):
                continue
        except OSError:
            continue
        try:
            os.remove(entry.path)
        except OSError:
            pass


def _digest_hex(value):
    """GitHub's `sha256:<hex>` (or a bare hex) -> lower-case hex, or None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.lower().startswith("sha256:"):
        text = text[len("sha256:"):]
    return text.lower() or None


def check_latest(current_version=None, opener=None, timeout=10.0):
    """Fetch the newest release and compare it with `current_version`."""
    if current_version is None:
        import version
        current_version = version.VERSION
    opener = urllib.request.urlopen if opener is None else opener
    request = urllib.request.Request(
        LATEST_RELEASE_URL,
        headers={"User-Agent": f"VoiceCommands/{current_version}"})
    try:
        with opener(request, timeout=timeout) as response:
            raw = response.read()
        payload = json.loads(raw.decode("utf-8"))
        latest_version = payload["tag_name"]
        assets = payload.get("assets") or []
        download_url = None
        sha256 = None
        for asset in assets:
            name = asset.get("name") or ""
            if name.startswith("VoiceCommandsSetup-") and name.endswith(".exe"):
                download_url = asset["browser_download_url"]
                sha256 = _digest_hex(asset.get("digest"))
                break
        if download_url is None:
            raise UpdateError(
                f"release {latest_version} has no VoiceCommandsSetup-*.exe asset")
        return UpdateInfo(current_version=str(current_version),
                          latest_version=str(latest_version),
                          update_available=is_newer(latest_version, current_version),
                          download_url=download_url,
                          sha256=sha256,
                          release_url=payload.get("html_url"))
    except UpdateError:
        raise
    except _NETWORK_ERRORS as exc:
        raise UpdateError(f"could not check for updates: {exc}") from None


def download_installer(url, dest_dir=None, expected_sha256=None, on_progress=None,
                       opener=None, cancel_event=None, timeout=30.0):
    """Stream the setup to a temp file, hash it, verify it, return its path."""
    folder = tempfile.gettempdir() if dest_dir is None else os.fspath(dest_dir)
    token = os.urandom(8).hex()
    path = os.path.join(folder, f"{SETUP_PREFIX}{token}{SETUP_SUFFIX}")
    opener = urllib.request.urlopen if opener is None else opener
    expected = _digest_hex(expected_sha256)
    digest = hashlib.sha256()
    downloaded = 0
    total = None
    try:
        with opener(url, timeout=timeout) as response:
            headers = getattr(response, "headers", None)
            raw_length = headers.get("Content-Length") if headers is not None else None
            try:
                total = int(raw_length) if raw_length is not None else None
            except (TypeError, ValueError):
                total = None
            with open(path, "wb") as handle:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise UpdateError("the update download was cancelled")
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    handle.write(chunk)
                    digest.update(chunk)
                    downloaded += len(chunk)
                    if on_progress is not None:
                        on_progress(downloaded, total)
    except UpdateError:
        _remove_quietly(path)
        raise
    except _NETWORK_ERRORS as exc:
        _remove_quietly(path)
        raise UpdateError(f"could not download the update: {exc}") from None
    if expected is not None and digest.hexdigest().lower() != expected:
        _remove_quietly(path)
        raise UpdateError("the downloaded update failed its checksum check")
    return path


def _remove_quietly(path):
    try:
        os.remove(path)
    except OSError:
        pass


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD),
                ("lpReserved", wintypes.LPWSTR),
                ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR),
                ("dwX", wintypes.DWORD),
                ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD),
                ("dwYSize", wintypes.DWORD),
                ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD),
                ("dwFillAttribute", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("wShowWindow", wintypes.WORD),
                ("cbReserved2", wintypes.WORD),
                ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE),
                ("hStdError", wintypes.HANDLE)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE),
                ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD),
                ("dwThreadId", wintypes.DWORD)]


def build_command_line(setup_path, args=INSTALLER_ARGS):
    """Quote the setup path and append its arguments."""
    return " ".join([f'"{os.fspath(setup_path)}"', *args])


class SuspendedProcess:
    """A Win32 process started with CREATE_SUSPENDED, then resumed or killed."""

    CREATE_SUSPENDED = CREATE_SUSPENDED

    def __init__(self, kernel32, process_handle, thread_handle):
        self._kernel32 = kernel32
        self._process_handle = process_handle
        self._thread_handle = thread_handle
        self._resumed = False

    @classmethod
    def create(cls, setup_path, args=INSTALLER_ARGS):
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateProcessW.restype = wintypes.BOOL
        kernel32.CreateProcessW.argtypes = [
            wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
            wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
            ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]
        kernel32.ResumeThread.restype = wintypes.DWORD
        kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
        kernel32.TerminateProcess.restype = wintypes.BOOL
        kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

        command_line = ctypes.create_unicode_buffer(
            build_command_line(setup_path, args))
        startup = STARTUPINFOW()
        startup.cb = ctypes.sizeof(STARTUPINFOW)
        info = PROCESS_INFORMATION()
        created = kernel32.CreateProcessW(
            None, command_line, None, None, False, CREATE_SUSPENDED, None, None,
            ctypes.byref(startup), ctypes.byref(info))
        if not created:
            error = ctypes.get_last_error()
            raise UpdateError(
                f"could not start the installer (WinError {error})")
        return cls(kernel32, info.hProcess, info.hThread)

    def resume(self):
        """Resume the suspended setup; on failure terminate and close it."""
        if self._thread_handle is None:
            raise UpdateError("the installer process is not running")
        previous = self._kernel32.ResumeThread(self._thread_handle)
        if previous == 0xFFFFFFFF:
            error = ctypes.get_last_error()
            self.terminate()
            raise UpdateError(
                f"could not resume the installer (WinError {error})")
        self._resumed = True
        self._close_handles()

    def terminate(self):
        """Kill the installer (if still alive) and close both handles."""
        if self._process_handle is not None:
            try:
                self._kernel32.TerminateProcess(self._process_handle, 1)
            except Exception:                # noqa: BLE001 - cleanup is best effort
                pass
        self._close_handles()

    def close(self):
        """Release the process: terminate it if it was never resumed."""
        if not self._resumed:
            self.terminate()
        else:
            self._close_handles()

    def _close_handles(self):
        for attribute in ("_thread_handle", "_process_handle"):
            handle = getattr(self, attribute)
            if handle is not None:
                try:
                    self._kernel32.CloseHandle(handle)
                except Exception:            # noqa: BLE001 - cleanup is best effort
                    pass
                setattr(self, attribute, None)

    def __del__(self):
        try:
            self.close()
        except Exception:                    # noqa: BLE001 - never raise in __del__
            pass


def launch_update(setup_path, teardown=None, exit_fn=None, process_factory=None,
                  teardown_timeout=8.0):
    """Create the setup suspended, tear the app down, resume it, then exit."""
    if process_factory is None:
        process_factory = SuspendedProcess.create
    if exit_fn is None:
        exit_fn = os._exit
    try:
        process = process_factory(setup_path, INSTALLER_ARGS)
    except AssertionError:
        raise
    except UpdateError:
        raise
    except Exception as exc:                 # noqa: BLE001 - e.g. antivirus refused
        raise UpdateError(f"could not start the installer: {exc}") from None

    if teardown is not None:
        def run_teardown():
            try:
                teardown()
            except Exception:                # noqa: BLE001 - never block the update
                pass

        thread = threading.Thread(target=run_teardown, name="vcv-update-teardown",
                                  daemon=True)
        thread.start()
        thread.join(timeout=teardown_timeout)

    process.resume()
    exit_fn(0)
    return process
