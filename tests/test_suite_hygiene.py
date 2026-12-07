"""Static guard on the suite's ONE shared Tk root (v3-18 test hygiene).

Each test module used to build its own session-scoped CTk root: 18 Tcl
interpreters per run and the measured intermittent `Can't find a usable
init.tcl` flake. The session now shares the single root from
tests/conftest.py; a new module that calls `app_helpers.tk_root()` (or
`customtkinter.CTk()`) would silently grow the interpreter count again.

The three recorder modules keep their own MODULE-scoped MAPPED 1x1 root
(L27/L56: a mapped root breaks the withdrawn-root assumption), so they are
the documented exception.
"""

import ast
from pathlib import Path

TESTS = Path(__file__).parent
MAPPED_ROOT_MODULES = {
    "test_commands_recorder.py",
    "test_hotkey_recorder_keys.py",
    "test_pause_hotkey_recorder.py",
}


def _creates_a_tk_root(path):
    """Does this test module CALL a Tk root constructor anywhere?"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(
            func, "id", "")
        if name in ("tk_root", "Tk", "CTk"):
            return True
    return False


def test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root():
    """REGRESSION: V3_18_SUITE_REG - only conftest.py and the mapped recorders."""
    offenders = sorted(
        path.name for path in TESTS.glob("test_*.py")
        if path.name not in MAPPED_ROOT_MODULES and _creates_a_tk_root(path))
    assert offenders == [], (
        "these test modules build their own Tk root instead of using the "
        f"session shared_root fixture: {offenders}")
