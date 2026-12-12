"""
The app's own proof that the frozen build loads every part -- no window, no mic.

Run:
  VoiceCommands.exe --self-test --report %TEMP%\\vcv-self-test.txt
  py -3 app.py --self-test [--settings PATH] [--report PATH]

A `--windowed` PyInstaller build has `sys.stdout = None`, and `print()` there is a
silent no-op (measured), so the `--report` file is the evidence a windowed .exe
leaves behind; the same lines also go to stdout when there is one.

What it proves, one line each:
  imports   every product module imports (a module PyInstaller missed fails HERE,
            not in the user's app). `keyboard` is imported, never hooked.
  settings  the given file, else the real %APPDATA% one (READ only: this never
            creates a settings file, and with no --settings path it never writes)
  model     the Vosk model, found through listener.resolve_model_path
  grammar   a KaldiRecognizer over the configured phrases + "[unk]"
  devices   sounddevice.query_devices(): the device list only, NO stream opened
  tk        a WITHDRAWN CustomTkinter root, created, checked, destroyed
  tray      pystray + the tray icon image (never icon.run())
  assets    both LRGEX PNGs beside the app (assets/, never the cwd): a frozen
            build without them FAILS here, so a missing logo cannot ship
  autostart the HKCU Run value, READ only: this check never writes it

`app.main` calls this BEFORE the single-instance lock, so it works while the
user's tray app holds the lock. Exit code 0 = every check OK, 1 = any FAIL. The
report's header names the build's version (`version.py`'s VERSION).
"""

import gc
import json
import os
import sys


def _load_settings(settings_path):
    """The settings to check: the given file, else the real one; never creates one."""
    import settings

    path = settings.default_path() if settings_path is None else os.fspath(settings_path)
    if not os.path.exists(path):
        # A first run has no file yet; the defaults are exactly what the app uses.
        return settings.Settings(), f"{path} (missing, defaults)"
    config, errors = settings.load(path)
    if errors:
        raise RuntimeError("; ".join(errors))
    return config, f"{path} ({len(config.commands)} command(s))"


def _write_report(target, lines):
    """Write the report text; the folder of the target is created if needed."""
    folder = os.path.dirname(os.path.abspath(target))
    os.makedirs(folder, exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def _check_imports():
    """Import every product module by name: the frozen build must carry each one."""
    import importlib

    names = ("listener", "settings", "controller", "tray", "window",
             "foreground_app", "global_hotkey", "actions",
             "instance_lock", "autostart", "keyboard", "quit_request",
             "error_log", "show_request",
             "version", "icons", "ui_icons", "ui_theme", "sounds", "updater")
    for name in names:
        importlib.import_module(name)
    return f"{len(names)} modules"


def _check_model(config):
    """Load the real model from the app folder (the resolver, not the cwd)."""
    import listener
    from vosk import Model

    folder = listener.resolve_model_path(config.model_path)
    if not os.path.isdir(folder):
        raise RuntimeError(f"model folder not found: {folder}")
    return Model(folder), folder


def _check_grammar(model, config):
    """The recognizer the listener builds: every phrase plus "[unk]"."""
    from vosk import KaldiRecognizer

    phrases = [command.phrase for command in config.commands]
    KaldiRecognizer(model, 16000, json.dumps([*phrases, "[unk]"])).SetWords(True)
    return f"{len(phrases)} phrase(s) + [unk]"


def _check_devices():
    """PortAudio's device list (the frozen _sounddevice_data); opens no stream."""
    import sounddevice as sd

    devices = sd.query_devices()
    return f"{len(devices)} device(s)"


def _check_tk():
    """A withdrawn CustomTkinter root: its theme/asset data must be in the build."""
    import customtkinter

    root = customtkinter.CTk()
    try:
        root.withdraw()
        if root.winfo_ismapped():
            raise RuntimeError("the root became visible")
        return "withdrawn root created and destroyed"
    finally:
        root.destroy()
        gc.collect()          # Tk objects are finalized on THIS (main) thread (L33)


def _check_tray():
    """pystray imports and the tray icon's image is drawn; icon.run() is not called."""
    import pystray                                  # noqa: F401 - import is the check
    from controller import STATE_LISTENING
    from tray import COLOURS, ICON_SIZE, icon_image

    image = icon_image(COLOURS[STATE_LISTENING])
    if image.size != (ICON_SIZE, ICON_SIZE):
        raise RuntimeError(f"icon image is {image.size}, expected {ICON_SIZE}x{ICON_SIZE}")
    return f"pystray {ICON_SIZE}x{ICON_SIZE} icon image"


ASSET_NAMES = ("lrgex-logo-light-theme.png", "lrgex-logo-dark-theme.png")
ASSET_SIZE = (1039, 215)          # the two committed source PNGs, exact


def _check_assets():
    """Both LRGEX theme PNGs load from <app folder>/assets (never the cwd)."""
    from PIL import Image

    import listener

    folder = os.path.join(listener.app_dir(), "assets")
    for name in ASSET_NAMES:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            raise RuntimeError(f"missing: {path}")
        with Image.open(path) as handle:
            handle.load()
            if handle.size != ASSET_SIZE:
                raise RuntimeError(
                    f"{name} is {handle.size[0]}x{handle.size[1]}, "
                    f"expected {ASSET_SIZE[0]}x{ASSET_SIZE[1]}")
    return f"{len(ASSET_NAMES)} logo(s) in {folder}"


def _check_autostart():
    """winreg + autostart import and the Run value READS; nothing is written."""
    import autostart

    saved = autostart.read_value()
    state = "on" if autostart.is_enabled() else "off"
    detail = f"{autostart.RUN_KEY} {autostart.RUN_VALUE}: {state}"
    return detail + (f" ({saved})" if saved else "")


def run_self_test(settings_path=None, report_path=None):
    """Run every check, report it, return the process exit code (0 = all OK)."""
    import listener
    from version import VERSION

    lines = ["Voice Commands self-test",
             f"version: {VERSION}",
             f"frozen: {bool(getattr(sys, 'frozen', False))}",
             f"executable: {sys.executable}",
             f"app folder: {listener.app_dir()}"]
    failed = False
    state = {}

    def check(name, step):
        nonlocal failed
        try:
            detail = step()
        except Exception as exc:                    # noqa: BLE001 - the report names it
            failed = True
            lines.append(f"FAIL {name}: {exc.__class__.__name__}: {exc}")
            return
        lines.append(f"OK {name}" + (f" -- {detail}" if detail else ""))

    def settings_step():
        state["settings"], detail = _load_settings(settings_path)
        return detail

    def model_step():
        state["model"], folder = _check_model(state["settings"])
        return folder

    def grammar_step():
        return _check_grammar(state["model"], state["settings"])

    # The settings/model/grammar checks depend on each other; a failure is
    # reported once and the checks that needed it are skipped, not retried.
    check("imports", _check_imports)
    check("settings", settings_step)
    if "settings" in state:
        check("model", model_step)
        if "model" in state:
            check("grammar", grammar_step)
    check("devices", _check_devices)
    check("tk", _check_tk)
    check("tray", _check_tray)
    check("assets", _check_assets)
    check("autostart", _check_autostart)

    lines.append(f"RESULT: {'failed' if failed else 'ok'}")
    text = "\n".join(lines) + "\n"

    if report_path is not None:
        try:
            _write_report(os.fspath(report_path), lines)
        except Exception as exc:                    # noqa: BLE001 - reported, not raised
            failed = True
            lines.append(f"FAIL report: {exc.__class__.__name__}: {exc}")
            lines.append("RESULT: failed")
            text = "\n".join(lines) + "\n"

    if sys.stdout is not None:                     # a windowed .exe has no stdout
        sys.stdout.write(text)
        sys.stdout.flush()

    return 1 if failed else 0
