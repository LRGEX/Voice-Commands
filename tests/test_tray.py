"""The tray icon: state images, a five-entry menu and the two checked toggles.

Real pystray objects (no mocks) and real Pillow images, but `run()` /
`run_detached()` is NEVER called: the tests must not put an icon into the user's
tray. pystray only talks to the shell once the icon is visible, and every test
here keeps it hidden, so nothing reaches Explorer.
"""

import pytest

import app_helpers
import tray as tray_module

TrayIcon = tray_module.TrayIcon
IMAGES = tray_module.IMAGES


@pytest.fixture
def controller(tmp_path, model):
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      app_helpers.ONE_COMMAND)
    made = app_helpers.make_controller(path, model)
    yield made
    app_helpers.close_controller(made)


@pytest.fixture
def tray(controller):
    made = app_helpers.make_tray(controller)
    yield made
    made.stop()


def test_images_are_64_square_and_differ_per_state():
    """Green, grey and red on the mark's body -- the STILL icon says its state.

    The v3-05 mark (icons.py) cuts the V/bars out of the body, so the state
    colour is sampled at (size//2, size//8): inside the square and above every
    stroke of both shapes.
    """
    colours = {}
    for state in ("listening", "paused", "error"):
        image = IMAGES[state]
        assert image.size == (tray_module.ICON_SIZE, tray_module.ICON_SIZE)
        assert image.mode == "RGBA"
        colours[state] = image.getpixel((tray_module.ICON_SIZE // 2,
                                         tray_module.ICON_SIZE // 8))

    assert len(set(colours.values())) == 3
    assert colours["listening"][1] > colours["listening"][0]      # green dominates
    assert colours["error"][0] > colours["error"][1]              # red dominates


def test_menu_has_status_listening_autostart_open_and_exit(tray, controller):
    """The design's order: status, rule, Open window, the two toggles, rule, Exit.

    `pystray.Menu.__iter__` keeps INTERIOR separators and drops head/tail or
    consecutive ones (_base.py:657-691), so the two rules survive here exactly
    as Explorer draws them (MFT_SEPARATOR, _win32.py:301-305).
    """
    import pystray

    items = list(tray.icon.menu)

    assert [item.text for item in items] == ["paused", "- - - -", "Open window",
                                             "Listening", "Start with Windows",
                                             "- - - -", "Exit"]
    assert [index for index, item in enumerate(items)
            if item is pystray.Menu.SEPARATOR] == [1, 5]
    # "Start with Windows" is disabled here because this process is not the
    # frozen .exe (autostart.py: a Run key must never point at python.exe).
    assert [item.enabled for item in items] == [False, True, True, True, False,
                                               True, True]
    assert items[4].checked is False
    # A left click on the icon runs the default item: "Open window" (pystray's
    # Menu.__call__ picks the item whose `default` is true).
    assert [item.default for item in items] == [False, False, True, False, False,
                                                False, False]


def test_open_window_calls_the_injected_callback(controller):
    """The default item hands the request to the app: a callback, no widget here."""
    calls = []
    tray = app_helpers.make_tray(controller, on_open=lambda: calls.append("open"))
    try:
        defaults = [item for item in tray.icon.menu if item.default]
        assert [item.text for item in defaults] == ["Open window"]

        defaults[0](tray.icon)                    # what a left click runs

        assert calls == ["open"]
    finally:
        tray.stop()


def test_exit_hands_the_shutdown_to_the_injected_callback(controller):
    """Exit's callback runs on the tray thread: it must only ASK for the shutdown."""
    assert controller.start_listener() is True
    assert app_helpers.wait_until(lambda: controller.listening)
    calls = []
    tray = app_helpers.make_tray(controller, on_exit=lambda: calls.append("exit"))
    try:
        list(tray.icon.menu)[-1](tray.icon)

        assert calls == ["exit"]
        # Nothing was stopped from this thread: the main thread does the join.
        assert controller.listening is True
    finally:
        controller.stop_listener()
        tray.stop()


def test_checked_follows_the_controller(tray, controller):
    """The checked state tracks `listening` without anyone rebuilding the menu."""
    def item(text):
        return [entry for entry in tray.icon.menu if entry.text == text][0]

    listening_item = item("Listening")
    status_item = list(tray.icon.menu)[0]
    assert listening_item.checked is False

    listening_item(tray.icon)                    # the menu's own action: toggle on
    assert app_helpers.wait_until(lambda: controller.state == "listening")
    assert listening_item.checked is True
    assert status_item.text == "listening (1 command)"

    listening_item(tray.icon)                    # and off again
    assert app_helpers.wait_until(lambda: controller.listening is False)
    assert listening_item.checked is False


def test_refresh_maps_the_error_state_to_the_red_image(controller, tray, tmp_path):
    """A real error event repaints the icon red; the title stays within szTip."""
    path = tmp_path / "error.json"
    path.write_text('{"commands": [{"phrase": "zorbulon clip that", '
                    '"hotkey": "alt+c", "min_confidence": 0.9, "cooldown_sec": 3}]}',
                    encoding="utf-8")
    controller.settings_path = path
    controller.start_listener()

    assert app_helpers.wait_until(lambda: tray._image is IMAGES["error"], timeout=5)
    assert controller.state == "error"
    assert tray.icon.icon is IMAGES["error"]
    # The tooltip follows the state; the tray title is its szTip-safe prefix.
    assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
    assert len(tray.icon.title) <= tray_module.TITLE_MAX


def test_title_is_capped_below_the_128_char_tip(tray):
    """szTip is WCHAR*128; 129 chars raise inside pystray's title setter."""
    assert tray_module.TITLE_MAX < 128
    assert len(TrayIcon._cap("t" * 200)) == tray_module.TITLE_MAX
    assert TrayIcon._cap("short") == "short"


def test_tray_follows_a_listener_that_ends_on_its_own(tmp_path, model):
    """EOF: the icon turns grey and the title matches the controller (no stale icon)."""
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      app_helpers.ONE_COMMAND)
    controller = app_helpers.make_controller(
        path, model, chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
    tray = None
    try:
        tray = app_helpers.make_tray(controller)
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        assert app_helpers.wait_until(lambda: controller.last_trigger is not None, timeout=5)
        assert app_helpers.wait_until(lambda: controller.state == "paused", timeout=5)

        agreed = app_helpers.wait_until(
            lambda: tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX])
        assert agreed, f"the tray still shows {tray.icon.title!r}"
        assert tray.icon.icon is IMAGES["paused"]
        assert tray._image is IMAGES["paused"]
        assert "paused (listener ended)" in tray.icon.title
    finally:
        if tray is not None:
            tray.stop()
        app_helpers.close_controller(controller)


def test_stop_without_run_is_safe(controller):
    """Never started: stop() does not block and cannot leak a tray thread."""
    tray = app_helpers.make_tray(controller)
    tray.stop()
    tray.stop()
    assert tray._stopped is True
