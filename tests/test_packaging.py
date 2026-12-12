"""Packaging facts: requirements.txt covers every non-stdlib product import.

Moved here from tests/test_startup_bats.py when v1-03 removed the .bat files --
that module held the only requirements-coverage check, so deleting it wholesale
would have lost it. `autostart.py` is in the list: it imports only the stdlib
(`winreg`), which is exactly what this guard proves (no new dependency).
"""

import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
                    "customtkinter"]
# import name -> distribution name, only where they differ
IMPORT_TO_PACKAGE = {"PIL": "pillow"}
PRODUCT_MODULES = ["app.py", "actions.py", "self_test.py", "tray.py", "window.py", "widgets.py",
                   "controller.py", "listener.py", "settings.py",
                   "foreground_app.py", "global_hotkey.py",
                   "instance_lock.py", "autostart.py", "quit_request.py",
                   "version.py", "icons.py", "ui_icons.py", "ui_theme.py",
                   "sounds.py",
                   "updater.py", "error_log.py", "show_request.py"]
LOCAL_MODULES = {"app", "actions", "autostart", "controller", "foreground_app", "global_hotkey",
                 "icons", "instance_lock", "listener", "model_locator",
                 "quit_request", "self_test", "settings", "sounds", "tray",
                 "ui_icons", "ui_theme", "updater", "version", "widgets",
                 "window", "error_log", "show_request"}


def test_every_product_module_exists():
    """A name in the list below that is not a file would silently skip its imports."""
    missing = [name for name in PRODUCT_MODULES if not (REPO / name).is_file()]
    assert missing == []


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
