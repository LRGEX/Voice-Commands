"""v3.4.CP polish (v3-27, I60): the four user-reported items during v3.4.

1. The app only checked GitHub Releases at startup; a long-running tray instance
   now polls every `UPDATE_CHECK_INTERVAL` (6 h) on ONE daemon thread that waits
   on a cancel event (so exit() never blocks for an interval).
2. Settings -> GENERAL's pause hotkey subtitle clipped `(empty = off)` and the
   "Type it instead" button drifted under Save/Clear; the subtitle is shorter
   and the button sits in the recorder's column.
3. The Commands tab's bottom hint floated alone in empty space: it is gone.
4. A card's ON/OFF switch destroyed and rebuilt every command card: `enabled`
   is now painted in place, so `entry["card"]` keeps its widget identity.

The update check is injected (`update_checker`) and the controller built with a
tiny `update_check_interval` bounded by `threading.Event` barriers: no real
network, no fixed sleeps for synchronization. The UI uses ONE module-scoped
StatusWindow on the session `shared_root` (L68).
"""

import json
import threading

import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
           "action_value": "", "action_args": "", "enabled": True,
           "aliases": [], "refire_on_silence": False,
           "silence_delay_sec": 2.0}
SECOND_COMMAND = dict(COMMAND, phrase="second phrase", hotkey="alt+v")


@pytest.fixture(scope="module")
def polish_window(shared_root, model, tmp_path_factory):
    """ONE real StatusWindow on the shared root, with its own settings file."""
    folder = tmp_path_factory.mktemp("v327")
    path = folder / "settings.json"
    path.write_text(json.dumps({"commands": [COMMAND, SECOND_COMMAND]}),
                    encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = app_helpers.make_window(controller, root=shared_root)
    try:
        yield window, controller, path
    finally:
        app_helpers.close_controller(controller)
        app_helpers.discard_window(window, shared_root)


def find_labels(widget):
    """Every CTkLabel under `widget` (all tabs' frames are built up front)."""
    found = []
    for child in widget.winfo_children():
        found.extend(find_labels(child))
        if type(child).__name__ == "CTkLabel":
            found.append(child)
    return found


def row_for(window, index):
    return next(row for row in window.editor_rows if row["index"] == index)


# ---- 1. periodic update polling -------------------------------------------

def test_V327_REG_periodic_update_poll(tmp_path):
    """REGRESSION: V327_REG - a long-running instance checks again, then stops."""
    controller_module = app_helpers.tray_module("controller")
    controller_class = controller_module.AppController
    if not hasattr(controller_class, "start_update_polling"):
        pytest.fail("periodic update polling is not built yet", pytrace=False)
    updater = app_helpers.tray_module("updater")
    checks = []
    release_available = threading.Event()
    two_checks = threading.Event()

    def info(available):
        return updater.UpdateInfo(
            current_version="2.3.0",
            latest_version="v2.4.0" if available else "2.3.0",
            update_available=available,
            download_url=("https://example.invalid/setup.exe"
                          if available else None),
            sha256=None,
            release_url="https://github.com/x/y/releases/latest")

    def checker(current):
        checks.append(current)
        if len(checks) >= 2:
            two_checks.set()
        return info(release_available.is_set())

    try:
        controller = controller_class(
            settings_path=tmp_path / "settings.json",
            update_checker=checker, is_installed=lambda: False,
            update_check_interval=0.02)
    except TypeError as exc:
        pytest.fail(f"AppController lacks the poll interval seam: {exc}",
                    pytrace=False)

    try:
        assert controller.start_update_polling() is True
        assert controller.start_update_polling() is False, (
            "a second poll thread was spawned")
        assert two_checks.wait(5.0), (
            f"the poll checked {len(checks)} time(s), expected more than once")
        assert release_available.is_set() is False
        assert controller.snapshot()["update"]["status"] == "up_to_date"

        release_available.set()
        assert app_helpers.wait_until(
            lambda: controller.snapshot()["update"]["status"] == "available",
            timeout=5.0), "a periodic check never surfaced the new release"
        counted = len(checks)
        # An available update must stop the checks; observation is bounded and
        # returns at once if the poll keeps calling the checker.
        assert app_helpers.wait_until(lambda: len(checks) > counted,
                                      timeout=0.2) is False, (
            "the poll kept checking after an update was available")
    finally:
        controller.exit()

    leaked = [thread for thread in threading.enumerate()
              if thread.name == "vcv-update-poll"]
    assert leaked == [], "exit() left a vcv-update-poll thread behind"


# ---- 2 + 3. the pause row layout and the removed Commands footer -----------

def test_V327_REG_pause_row_layout_and_footer(shared_root, polish_window):
    """REGRESSION: V327_REG - subtitle fits, button aligns, footer is gone."""
    window, controller, path = polish_window
    window_module = app_helpers.tray_module("window")

    assert window_module.PAUSE_SUBTITLE == "Toggle listening globally"
    assert window.setting_rows["pause_hotkey"][1].cget("text") == (
        "Toggle listening globally")

    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    window.drain()
    shared_root.update_idletasks()

    assert int(window.pause_type_instead_button.grid_info()["column"]) == 1
    assert (window.pause_type_instead_button.winfo_x()
            == window.pause_recorder_field.winfo_x()), (
        "the type-instead button is not under the recorder")

    texts = [label.cget("text") for label in find_labels(window.commands_tab)]
    assert not any("Say the phrase exactly" in text for text in texts)


# ---- 4. the ON/OFF switch keeps every card --------------------------------

def test_V327_REG_command_toggle_keeps_cards(polish_window):
    """REGRESSION: V327_REG - a switch toggle must not rebuild any card."""
    window, controller, path = polish_window
    tokens = app_helpers.tray_module("ui_theme")
    editor_helpers.open_commands(window)
    window.drain()
    assert len(window.editor_rows) == 2
    before = [entry["card"] for entry in window.editor_rows]

    entry = row_for(window, 0)
    assert entry["switch"].get() == 1
    entry["switch"].toggle()                    # the user's click
    assert window.apply_running is True, "the switch started no apply"
    editor_helpers.wait_for_apply(window, controller)

    after = [row["card"] for row in window.editor_rows]
    assert len(after) == len(before)
    assert all(now is old for now, old in zip(after, before)), (
        "the ON/OFF toggle destroyed and rebuilt the command cards")

    entry = row_for(window, 0)
    assert entry["switch"].get() == 0
    assert entry["status"].grid_info()
    assert entry["phrase"].cget("text_color") == tokens.MUTED
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["commands"][0]["enabled"] is False
