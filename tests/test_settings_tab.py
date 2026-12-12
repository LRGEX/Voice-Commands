"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): five cards (v3-26 adds UPDATES).

Real CustomTkinter on the pytest main thread with a withdrawn root, real files
under tmp_path, the real controller. The mic list is this PC's real one (a
query, never a stream) and About's "Show in folder" goes through an INJECTED
opener, so Explorer is never started (L27). A tree without the tab fails as a
plain assertion (L18), never as a load error.
"""

import json
import os
import threading
import time

import pytest

import app_helpers
import editor_helpers
import listener
import version

ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
SETTINGS_API = ("mic_menu", "mic_refresh_button", "settings_level_bar",
                "settings_level_db_label", "sound_switch", "sound_notice_label",
                "sound_test_button",
                "pause_hotkey_entry", "pause_hotkey_var",
                "pause_hotkey_save_button", "pause_hotkey_clear_button",
                "pause_hotkey_message_label",
                "about_version_label", "about_model_label", "about_path_label",
                "open_settings_button", "settings_file", "settings_titles",
                "setting_rows", "theme_selector", "autostart_switch")


write_settings = app_helpers.write_settings


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require_settings(window):
    """The window with the Settings tab, or a plain assertion (L18)."""
    for name in SETTINGS_API:
        if not hasattr(window, name):
            pytest.fail("the Settings tab is not built yet", pytrace=False)
    return window


class RecordingSoundPlayer:
    """The injected player (L27): records the thread and can sleep or refuse."""

    def __init__(self, sleep=0.0, error=None, block=None):
        self.calls = 0
        self.threads = []
        self.sleep = sleep
        self.error = error
        self.block = block
        self.finished = threading.Event()

    def play_click(self):
        self.calls += 1
        self.threads.append(threading.current_thread().name)
        if self.block is not None:
            self.block.wait()
        if self.sleep:
            time.sleep(self.sleep)
        self.finished.set()
        if self.error is not None:
            raise self.error


def open_settings_tab(window):
    """Click the Settings segment the way a real click does."""
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    return window


@pytest.fixture(scope="session")
def settings_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(settings_root):
    with app_helpers.windows_on(settings_root) as build:
        yield build


# ---- the four cards ------------------------------------------------------

def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                                                               windows):
    """MICROPHONE, GENERAL, BACKUP, UPDATES, ABOUT (v3-26), and the General
    rows' wording."""
    path = write_settings(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)

        assert [label.cget("text") for label in window.settings_titles] == [
            "MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]

        titles = {key: row[0].cget("text")
                  for key, row in window.setting_rows.items()}
        subtitles = {key: row[1].cget("text") if row[1] is not None else ""
                     for key, row in window.setting_rows.items()}
        assert titles == {"autostart": "Start with Windows",
                          "sound": "Sound on trigger",
                          "appearance": "Appearance",
                          "pause_hotkey": "Pause hotkey"}
        assert subtitles == {"autostart": "Runs in the tray after you sign in",
                             "sound": "A short click when a command fires",
                             "appearance": "",
                             "pause_hotkey": "Toggle listening globally"}
    finally:
        app_helpers.close_controller(controller)


def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
                                                             windows):
    """Version is version.VERSION; the model names the folder the app opens."""
    path = write_settings(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    opened = []
    window = windows(controller, open_settings=opened.append)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()

        assert window.about_version_label.cget("text") == version.VERSION
        expected = os.path.basename(
            listener.resolve_model_path(listener.MODEL_PATH))
        assert window.about_model_label.cget("text") == expected + " \u00b7 offline"

        # The path is the controller's own file; the label shows it or a MIDDLE
        # ellipsis that keeps the file name (v3-33/F33; CTk 6.0.0 has no tooltip).
        assert window.settings_file == str(path)
        shown = window.about_path_label.cget("text")
        assert shown == str(path) or (shown.endswith(os.path.basename(str(path)))
                                      and "\u2026" in shown)
        font = window.about_path_label.cget("font")
        assert font.measure(shown) <= app_helpers.tray_module(
            "window").ABOUT_PATH_WIDTH

        window.open_settings_folder_clicked()
        assert opened == [os.path.dirname(str(path))]
    finally:
        app_helpers.close_controller(controller)


def test_the_path_ellipsis_keeps_the_name_inside_the_column(tmp_path, model,
                                                           windows):
    """A long path is cut in the MIDDLE to the column width (v3-33, F33).

    The tail-only cut lost "settings.json" -- the one part a user looks up.
    """
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_settings(window)
        font = window.about_path_label.cget("font")
        short = "%APPDATA%\\VoiceCommands\\settings.json"   # the design's own line

        assert window._ellipsize_middle_px(
            short, font, window_module.ABOUT_PATH_WIDTH) == short

        long_text = "C:\\Users\\me\\" + ("a-very-long-folder-name\\" * 8) + "settings.json"
        shown = window._ellipsize_middle_px(
            long_text, font, window_module.ABOUT_PATH_WIDTH)

        assert shown.endswith("settings.json"), shown
        assert "\u2026" in shown, shown
        assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
        assert shown.startswith("C:"), shown
    finally:
        app_helpers.close_controller(controller)


# ---- General: sound on trigger ------------------------------------------

def test_the_sound_switch_follows_the_file_and_saves_through_the_one_apply(
        tmp_path, model, windows):
    """settled from settings.json; a click saves it and the controller obeys."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()
        assert window.sound_switch.get() == 1          # the saved true

        window.sound_switch.toggle()                   # what a real click runs
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["sound_on_trigger"] is False
        assert controller.editor_state()["sound_on_trigger"] is False
        assert window.sound_switch.get() == 0
        assert window.sound_notice_label.cget("text") == ""

        window.sound_switch.toggle()
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["sound_on_trigger"] is True
        assert controller.sound_on_trigger is True
    finally:
        app_helpers.close_controller(controller)


def test_a_sound_pick_over_a_broken_file_is_put_back_and_explained(
        tmp_path, model, windows):
    """No save over a broken file: the switch reverts and the notice says why."""
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    window_module = app_helpers.tray_module("window")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()
        assert controller.editor_state()["errors"]

        window.sound_switch.toggle()

        assert window.sound_switch.get() == 0
        assert window.sound_notice_label.cget("text") == (
            window_module.SOUND_BROKEN_SETTINGS)
        assert path.read_text(encoding="utf-8") == "{not json"
    finally:
        app_helpers.close_controller(controller)


# ---- the Test button (v2-07) --------------------------------------------

def test_the_sound_test_button_plays_the_cue_once_off_the_tk_thread(
        tmp_path, model, windows):
    """One press, one player call on `vcv-sound` -- with the switch OFF.

    The Test button reads no setting at all: it works whether the switch is on
    or off (the file here holds the default, false), and the blocking
    SND_MEMORY call happens on the controller's own thread, never on Tk's.
    """
    path = write_settings(tmp_path / "settings.json")      # sound_on_trigger off
    controller = app_helpers.make_controller(path, model)
    player = RecordingSoundPlayer()
    controller.use_sound_player(player)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()
        assert window.sound_switch.get() == 0
        assert window.sound_test_button.cget("text") == "Play sample"

        window._on_sound_test()                  # what a real press runs

        assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5), (
            "the Test button played nothing")
        time.sleep(0.2)                          # room for a second, wrong, call
        assert player.calls == 1
        assert player.threads == ["vcv-sound"]
        assert threading.main_thread().name not in player.threads
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_sound_test_explains_itself_in_the_sound_notice(
        tmp_path, model, windows):
    """A refusing player: the row's own notice carries the reason, once."""
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = app_helpers.make_controller(path, model)
    player = RecordingSoundPlayer(error=RuntimeError("no sound device"))
    controller.use_sound_player(player)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()
        assert window.sound_notice_label.cget("text") == ""

        window._on_sound_test()

        assert app_helpers.wait_until(
            lambda: controller.sound_test_error is not None, timeout=5)
        window.drain()
        assert window.sound_notice_label.cget("text") == "sound: no sound device"
        assert controller.sound_test_error is None       # shown, then cleared
    finally:
        app_helpers.close_controller(controller)


def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
                                                          windows):
    """A blocking player: the press returns while the cue still runs on Tk-free.

    Machine-independent: the player is held on an Event the test owns, so the
    press must return with the cue still blocked. The old 0.25 s budget against
    a 1 s sleep measured the same thing, but as a wall-clock bet.
    """
    release = threading.Event()
    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
    controller = app_helpers.make_controller(path, model)
    player = RecordingSoundPlayer(block=release)
    controller.use_sound_player(player)
    window = windows(controller)
    try:
        require_settings(window)
        open_settings_tab(window)
        window.drain()

        app_helpers.returns_while_blocked(
            release, window._on_sound_test,
            what="the Test press blocked Tk on the player")
        assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5)
        assert player.threads == ["vcv-sound"]
        window.drain()                           # Tk is still usable meanwhile
        assert window.sound_test_button.cget("text") == "Play sample"

        release.set()                            # positive control: the cue ends
        assert player.finished.wait(5.0), "the released cue never finished"
    finally:
        release.set()
        app_helpers.close_controller(controller)


# ---- the meter -----------------------------------------------------------

def test_the_settings_meter_polls_only_while_its_tab_is_visible(tmp_path, model,
                                                               windows):
    """Its own `level:settings` key: hidden = 0 polls, visible = the latest level."""
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_settings(window)
        calls = []
        real = window._render_settings_level

        def counting():
            calls.append(1)
            real()

        window._render_settings_level = counting

        # Hidden (never mapped, L27): an idle drain must not touch it, and the
        # first drain is the one that renders the controller's paused state.
        window.drain()
        assert calls == []
        assert window.settings_level_bar.get() == 0

        window._listening = True                 # the state the last render showed
        controller.level = 0.4

        # Visible on the Settings tab.
        window._visible = True
        window.current_tab = window_module.SETTINGS_TAB
        window.drain()
        assert calls == [1]
        assert abs(window.settings_level_bar.get() - 0.4) < 1e-6
        assert window.settings_level_db_label.cget("text") == "-8 dB"

        # Another tab: the Activity meter is polled, this one is not.
        window.current_tab = window_module.ACTIVITY_TAB
        controller.level = 0.6
        window.drain()
        assert len(calls) == 1
        assert abs(window.level_bar.get() - 0.6) < 1e-6
    finally:
        app_helpers.close_controller(controller)


# ---- opening the tab costs no model load and no registry read -----------

def test_opening_settings_loads_the_file_without_the_model_or_the_run_key(
        tmp_path, monkeypatch):
    """ensure_settings_ready: settings.json only -- no vcv-model, no Run key."""
    autostart = app_helpers.tray_module("autostart")
    settings_module = app_helpers.tray_module("settings")
    touched = []

    def forbidden(*args, **kwargs):
        touched.append(args)
        raise AssertionError("the Settings tab touched the autostart Run key")

    for name in ("is_enabled", "reason", "read_value", "enable", "disable"):
        monkeypatch.setattr(autostart, name, forbidden)

    # The real %APPDATA% path is never resolved: the controller was given one.
    appdata_reads = []

    def forbid_path(*args, **kwargs):
        appdata_reads.append(args)
        raise AssertionError("the Settings tab resolved the real APPDATA path")

    monkeypatch.setattr(settings_module, "default_path", forbid_path)

    controller_module = app_helpers.tray_module("controller")
    path = write_settings(tmp_path / "settings.json")
    controller = controller_module.AppController(settings_path=path)
    window = app_helpers.make_window(controller)
    try:
        require_settings(window)
        open_settings_tab(window)

        assert controller.settings is not None
        assert controller.settings_errors == []
        assert controller.model is None
        assert [thread for thread in threading.enumerate()
                if thread.name == "vcv-model"] == []
        assert touched == []
        assert appdata_reads == []
    finally:
        app_helpers.close_controller(controller)
        window.close()
