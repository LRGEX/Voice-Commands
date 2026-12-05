"""The v2 UI shell (v2-01): header, segmented tabs, theme, logo and breathe.

Real CustomTkinter on the pytest main thread, with the root WITHDRAWN before it
is ever mapped: no test here calls `deiconify()` / `show()` (L27), so nothing
reaches the user's screen. The panels are selected the way a click selects them
(`CTkSegmentedButton.set(value, from_button_callback=True)`, measured in
customtkinter 6.0.0: only that flag runs the command), and the theme is read back
from the real settings file under tmp_path.

The modules this item ADDS (`ui_theme`, `icons`) are imported through
`app_helpers.tray_module`, never at module level: the runner copies this file onto
the pre-fix tree, where a module-level import would be a load error instead of an
assertion (L18). The header test therefore fails there as
"the v2 header is not built yet".
"""

import json
import os
import subprocess
import sys
import threading
import tkinter
from pathlib import Path

import pytest
from PIL import Image

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
BAD_COMMAND = [{"phrase": "zorbnic clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
ADDED_PHRASE = "the weather is nice today"
# Everything a pre-fix window does not have: the v2 shell itself.
SHELL_API = ("header_title", "header_subtitle", "status_orb", "orb_core",
             "listening_switch", "tabs", "activity_tab", "commands_tab",
             "settings_tab", "theme_selector", "current_theme", "breathe_tick",
             "theme_notice_label", "_breathe_job")
TOKEN_API = ("WIN", "SURFACE", "SURFACE_2", "SURFACE_3", "BORDER", "TEXT",
             "MUTED", "ACCENT", "ACCENT_2", "RADIUS", "RADIUS_S",
             "FONT_SUB")


def write_settings(path, commands, **extra):
    data = {"commands": commands}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def require_shell(window):
    """The window with the v2 header, or a plain assertion (never a load error)."""
    for name in SHELL_API:
        if not hasattr(window, name):
            pytest.fail("the v2 header is not built yet", pytrace=False)
    module = app_helpers.tray_module("window")
    for name in ("ACTIVITY_TAB", "COMMANDS_TAB", "SETTINGS_TAB",
                 "HEADER_PAUSED_HINT", "CORE_SIZE", "BREATHE_MS",
                 "BREATHE_FRAMES", "BREATHE_MIN", "THEME_NOT_SAVED",
                 "THEME_BROKEN_SETTINGS"):
        if not hasattr(module, name):
            pytest.fail("the v2 header is not built yet", pytrace=False)
    return window


def require_tokens():
    """The design tokens, or a plain assertion on a tree without them."""
    module = app_helpers.tray_module("ui_theme")
    for name in TOKEN_API:
        if not hasattr(module, name):
            pytest.fail("the design tokens are not built yet", pytrace=False)
    return module


def drained(window, predicate, timeout=10.0):
    """Drain on the main thread until `predicate()` holds."""
    def check():
        window.drain()
        return predicate()

    return app_helpers.wait_until(check, timeout=timeout, step=0.02)


def select_tab(window, index):
    """Click a segment the way a real click does (measured: the flag runs it)."""
    window.tabs.set(window.tabs.cget("values")[index], from_button_callback=True)
    return window


@pytest.fixture(scope="session")
def shared_root():
    """ONE CTk root for this module: never mapped, destroyed with the session."""
    return app_helpers.tk_root()


@pytest.fixture
def windows(shared_root):
    made = []

    def build(made_controller, own_root=False, **kwargs):
        window = app_helpers.make_window(
            made_controller, root=None if own_root else shared_root, **kwargs)
        made.append((window, own_root))
        return window

    yield build
    for window, own_root in made:
        if own_root:
            window.close()
        else:
            app_helpers.discard_window(window, shared_root)


@pytest.fixture(autouse=True)
def dark_by_default():
    """set_appearance_mode is process-wide: leave every test in the default."""
    yield
    import customtkinter

    customtkinter.set_appearance_mode("dark")


# ---- the regression: the header follows the real state --------------------

def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
                                                              windows):
    """REGRESSION: V2_01_UI_SHELL_REG -- the header orb/title/switch per state.

    Pre-fix the window has no header at all (a CTkTabview, no orb, no title and
    no master switch there), so this fails as an assertion, never a load error.
    """
    window_module = app_helpers.tray_module("window")
    ui_theme = app_helpers.tray_module("ui_theme")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        # paused: the design's title/subtitle, the warn orb, the switch OFF
        assert window.header_title.cget("text") == "Paused"
        assert window.header_subtitle.cget("text") == window_module.HEADER_PAUSED_HINT
        assert window.orb_colour == ui_theme.ORB_WARN
        assert window.orb_core.cget("fg_color") == ui_theme.WARN
        assert window.listening_switch.get() == 0
        assert window.listening_switch.cget("state") == "normal"
        assert window.status_text == controller.status_text

        # listening: "n commands · <mic>", the ok orb, the switch ON
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.header_title.cget("text")
                       == "Listening")
        assert window.header_subtitle.cget("text") == "1 command · Windows default"
        assert window.orb_colour == ui_theme.ORB_OK
        assert window.orb_core.cget("fg_color") == ui_theme.OK
        assert window.listening_switch.get() == 1
        assert window.status_text == controller.status_text

        # paused again, this time from the CONTROLLER (not the switch)
        assert controller.stop_listener() is True
        assert drained(window, lambda: window.header_title.cget("text") == "Paused")
        assert window.listening_switch.get() == 0
        assert window.status_text == controller.status_text

        # the master switch turns it on: a click flips the widget at once and
        # the worker thread starts the listener, so wait for BOTH (L19).
        window.listening_switch.toggle()
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.listening_switch.get() == 1
                       and window.header_title.cget("text") == "Listening")
        assert window.status_text == controller.status_text
    finally:
        controller.exit()

    # an error state: the bad title/subtitle, the bad orb, the switch DISABLED
    bad_path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
    error_controller = app_helpers.make_controller(bad_path, model)
    error_window = windows(error_controller)
    try:
        require_shell(error_window)
        assert error_controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: error_controller.state == "error", timeout=5)
        assert drained(error_window, lambda: error_window.header_title.cget("text")
                       == "Microphone problem")
        assert error_window.header_subtitle.cget("text")
        assert error_window.orb_colour == ui_theme.ORB_BAD
        assert error_window.orb_core.cget("fg_color") == ui_theme.BAD
        assert error_window.listening_switch.cget("state") == "disabled"
        assert error_window.status_text == error_controller.status_text

        # A disabled CTkSwitch ignores toggle() (measured): the switch is not a
        # retry path while the error stands (Gate 1 note 1).
        error_window.listening_switch.toggle()
        error_window.drain()
        assert error_window.listening_switch.get() == 0
        assert error_controller.listening is False

        # The tray's Listening item is the retry path: fix the file, toggle from
        # the tray, and the header follows the recovery (L19, L23).
        write_settings(bad_path, ONE_COMMAND)
        tray = app_helpers.make_tray(error_controller)
        try:
            item = next(entry for entry in tray.icon.menu
                        if entry.text == "Listening")
            worker = threading.Thread(target=item, args=(tray.icon,))
            worker.start()
            worker.join(timeout=15)
            assert app_helpers.wait_until(lambda: error_controller.listening,
                                          timeout=15)
            assert drained(error_window,
                           lambda: error_window.header_title.cget("text")
                           == "Listening")
            assert error_window.listening_switch.cget("state") == "normal"
            assert error_window.listening_switch.get() == 1
            assert error_window.orb_colour == ui_theme.ORB_OK
            assert error_window.status_text == error_controller.status_text
        finally:
            tray.stop()
    finally:
        error_controller.exit()


# ---- the segmented tabs ---------------------------------------------------

def test_the_segmented_tabs_swap_the_panels_and_count_the_commands(tmp_path, model,
                                                                  windows):
    """Activity/Commands/Settings swap three frames; "Commands (n)" follows."""
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        values = list(window.tabs.cget("values"))
        assert values[0] == window_module.ACTIVITY_TAB
        # The settings file is read lazily (the Commands tab / a start), so
        # before either the app knows no commands.
        assert values[1] == "Commands (0)"
        assert values[2] == window_module.SETTINGS_TAB
        assert window.current_tab == window_module.ACTIVITY_TAB
        assert window.activity_tab.grid_info() != {}
        assert window.commands_tab.grid_info() == {}
        assert window.settings_tab.grid_info() == {}

        select_tab(window, 2)                       # a click on Settings
        assert window.current_tab == window_module.SETTINGS_TAB
        assert window.settings_tab.grid_info() != {}
        assert window.activity_tab.grid_info() == {}
        assert window.commands_tab.grid_info() == {}

        select_tab(window, 0)                       # back to Activity
        assert window.activity_tab.grid_info() != {}
        assert window.settings_tab.grid_info() == {}

        select_tab(window, 1)                       # Commands: loads the file
        assert window.current_tab == window_module.COMMANDS_TAB
        assert window.commands_tab.grid_info() != {}
        assert window.activity_tab.grid_info() == {}
        assert window.editor_rows[0]["phrase"].cget("text").strip(
            "\u201c\u201d").startswith(PHRASE)
        window.request("refresh")
        window.drain()
        assert window.tabs.cget("values")[1] == "Commands (1)"

        # an editor Save adds a command: the segment carries the new count
        editor_helpers.add_command(window, ADDED_PHRASE, "ctrl+f1")
        assert editor_helpers.save_form(window, controller) == ""
        assert drained(window, lambda: window.tabs.cget("values")[1]
                       == "Commands (2)")
        # the selection survives the re-label (configure() leaves it stale)
        assert window.tabs.get() == "Commands (2)"
        assert window.current_tab == window_module.COMMANDS_TAB
        assert window.commands_tab.grid_info() != {}
    finally:
        controller.exit()


# ---- the design tokens on the real widget tree ----------------------------

def test_the_segmented_control_starts_on_the_activity_segment(tmp_path, model,
                                                             windows):
    """Right after build one segment IS selected (audit M2).

    MEASURED (customtkinter 6.0.0): a fresh CTkSegmentedButton has
    `_current_value == ""` (ctk_segmented_button.py:60), so without an explicit
    `set()` the Activity panel is shown with no segment highlighted at all.
    """
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        assert window.tabs.get() == window_module.ACTIVITY_TAB
        window.drain()
        assert window.tabs.get() == window_module.ACTIVITY_TAB
        assert window.activity_tab.grid_info() != {}
    finally:
        controller.exit()


def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
    """The approved palette IS what the chrome paints (audit M1, measured).

    A green `ui_theme` module can coexist with a shell painted entirely by CTk's
    defaults, so every token group the shell uses is read back from the real
    widget: the root (--win), the tab rail/selected segment (.tabs + --radius),
    the header title/.sub (--text/--muted + 12 px) and the footer rule
    (--border).
    """
    tokens = require_tokens()
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller, own_root=True)     # --win is the root's fg_color
    try:
        require_shell(window)
        window.drain()
        assert window.root.cget("fg_color") == tokens.WIN
        assert window.tabs.cget("fg_color") == tokens.SURFACE
        assert window.tabs.cget("selected_color") == tokens.SURFACE_3
        assert window.tabs.cget("selected_hover_color") == tokens.SURFACE_3
        assert window.tabs.cget("unselected_color") == tokens.SURFACE
        assert window.tabs.cget("unselected_hover_color") == tokens.SURFACE_2
        assert window.tabs.cget("text_color") == tokens.MUTED
        assert window.tabs.cget("corner_radius") == tokens.RADIUS
        assert window.header_title.cget("text_color") == tokens.TEXT
        assert window.header_subtitle.cget("text_color") == tokens.MUTED
        assert window.header_subtitle.cget("font").cget("size") == tokens.FONT_SUB
        assert window.listening_switch.cget("progress_color") == tokens.ACCENT
        assert window.theme_selector.cget("fg_color") == tokens.SURFACE_2
        assert window.theme_selector.cget("selected_color") == tokens.SURFACE_3
        assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
        assert window.add_button.cget("hover_color") == tokens.ACCENT_2
        # the one-pixel footer rule carries --border
        rules = [child for child in window.root.winfo_children()
                 if child.cget("height") == 1]
        assert [rule.cget("fg_color") for rule in rules] == [tokens.BORDER]
    finally:
        controller.exit()


# ---- the theme ------------------------------------------------------------

def test_the_theme_is_dark_by_default_and_light_is_applied_and_saved(tmp_path, model,
                                                                    windows):
    """Settings -> Light: get_appearance_mode() is Light and the file says light."""
    import customtkinter

    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        assert window.theme_selector.get() == "Dark"
        assert window.current_theme == "dark"

        select_tab(window, 2)
        window.theme_selector.set("Light", from_button_callback=True)

        assert customtkinter.get_appearance_mode() == "Light"
        assert window.current_theme == "light"
        editor_helpers.wait_for_apply(window, controller)
        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"

        # A later command Save keeps the theme (Gate 1 note 2).
        editor_helpers.open_commands(window)
        editor_helpers.add_command(window, ADDED_PHRASE, "ctrl+f1")
        assert editor_helpers.save_form(window, controller) == ""
        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
    finally:
        controller.exit()


def test_a_saved_light_theme_is_applied_when_the_settings_load(tmp_path, model,
                                                             windows):
    """The saved theme reaches the window with the settings the app loads."""
    import customtkinter

    path = write_settings(tmp_path / "one.json", ONE_COMMAND, theme="light")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        assert window.current_theme == "dark"      # nothing loaded yet

        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.current_theme == "light")
        assert window.theme_selector.get() == "Light"
        assert customtkinter.get_appearance_mode() == "Light"
    finally:
        controller.exit()


def test_old_settings_load_as_dark_and_an_invalid_theme_as_dark_plus_one_error(
        tmp_path):
    """The settings.py pattern: missing key -> dark silently; invalid -> 1 error."""
    import settings

    assert settings.Settings().theme == "dark"
    assert settings.DEFAULT_THEME == "dark"

    old = write_settings(tmp_path / "old.json", ONE_COMMAND)
    config, errors = settings.load(str(old))
    assert errors == []
    assert config.theme == "dark"
    assert json.loads(old.read_text(encoding="utf-8")).get("theme") is None

    bad = write_settings(tmp_path / "bad.json", ONE_COMMAND, theme="sepia")
    config, errors = settings.load(str(bad))
    assert config.theme == "dark"
    assert len(errors) == 1
    assert "theme" in errors[0]
    # the file is never rewritten (settings.py's own rule)
    assert json.loads(bad.read_text(encoding="utf-8"))["theme"] == "sepia"

    light = write_settings(tmp_path / "light.json", ONE_COMMAND, theme="light")
    config, errors = settings.load(str(light))
    assert errors == []
    assert config.theme == "light"
    assert config.theme in settings.THEMES


def test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported(tmp_path, model,
                                                                   windows):
    """A theme pick is never left applied when the file cannot take it (m4)."""
    import customtkinter

    window_module = app_helpers.tray_module("window")
    path = tmp_path / "broken.json"
    path.write_text("{ this is not json", encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        select_tab(window, 2)
        window.theme_selector.set("Light", from_button_callback=True)

        # back to the stored theme, with the reason on screen
        assert window.current_theme == "dark"
        assert customtkinter.get_appearance_mode() == "Dark"
        assert window.theme_selector.get() == "Dark"
        assert window.theme_notice_label.cget("text") == \
            window_module.THEME_BROKEN_SETTINGS
        # and nothing was written over the broken file
        assert path.read_text(encoding="utf-8") == "{ this is not json"
        assert window.apply_running is False
    finally:
        controller.exit()


# ---- the logo -------------------------------------------------------------

def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes(
        tmp_path):
    """icons.logo: RGBA, a transparent corner, the dark pill and the badge."""
    icons = app_helpers.tray_module("icons")
    tray = app_helpers.tray_module("tray")

    image = icons.logo(64, "#35c97a")
    assert image.mode == "RGBA"
    assert image.size == (64, 64)
    assert image.getpixel((0, 0))[3] == 0                     # corner: transparent
    assert image.getpixel((32, 32)) == (21, 23, 28, 255)      # centre: the pill
    assert image.getpixel((32, 8)) == (53, 201, 122, 255)     # badge: the colour

    # A tuple colour works too (the tray passes RGBA tuples).
    big = icons.logo(256, (53, 201, 122, 255))
    assert big.size == (256, 256)
    assert big.getpixel((128, 128)) == (21, 23, 28, 255)

    # Pillow drops sizes larger than the source, so the .ico is drawn at 256.
    path = icons.write_ico(tmp_path / "voice-commands.ico")
    with Image.open(path) as handle:
        assert handle.ico.sizes() == {(16, 16), (24, 24), (32, 32), (48, 48),
                                      (64, 64), (256, 256)}

    # The tray image per state is the logo in that state's colour.
    for state in ("listening", "paused", "error"):
        drawn = tray.IMAGES[state]
        assert drawn.size == (tray.ICON_SIZE, tray.ICON_SIZE)
        assert drawn.getpixel((tray.ICON_SIZE // 2, tray.ICON_SIZE // 8)) \
            == tray.COLOURS[state]


# ---- the breathe ----------------------------------------------------------

def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model,
                                                                 windows):
    """The orb breathes <= 10 frames/s while visible+listening, then stops.

    The frame size is read from the WIDGET (`orb_core.cget("width")`), never from
    the window's own counter: a no-op `_set_core_size` must fail here (audit m2).
    """
    window_module = app_helpers.tray_module("window")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        require_shell(window)
        window.drain()
        assert window._breathe_job is None               # paused and hidden
        assert window_module.BREATHE_MS >= 100                  # <= 10 frames per second

        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.header_title.cget("text")
                       == "Listening")
        assert window._breathe_job is None               # still hidden

        # What show() sets. The test never deiconifies the real window (L27).
        window._visible = True
        window.request("refresh")
        window.drain()
        assert window._breathe_job is not None
        assert window.orb_core.cget("width") == window_module.CORE_SIZE

        sizes = []
        for _ in range(window_module.BREATHE_FRAMES // 2):
            previous = window._breathe_job
            window.breathe_tick()                        # one plain frame
            assert window._breathe_job is not None       # re-armed, not stacked
            # The replaced job is gone: `after info <id>` raises TclError.
            with pytest.raises(tkinter.TclError):
                window.root.tk.call("after", "info", previous)
            sizes.append(window.orb_core.cget("width"))
        assert min(sizes) == round(window_module.CORE_SIZE * window_module.BREATHE_MIN)
        assert max(sizes) == window_module.CORE_SIZE

        armed = window._breathe_job
        window.hide()                                    # close hides to tray
        assert window._breathe_job is None
        assert window.orb_core.cget("width") == window_module.CORE_SIZE
        jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
        assert armed not in jobs

        window.breathe_tick()                            # a tick while hidden
        assert window._breathe_job is None
    finally:
        controller.exit()


# ---- the generated window icon (Gate 1 note 4) ----------------------------

def test_the_window_icon_is_written_once_and_its_temp_folder_is_discarded():
    """The .ico lives in ONE temp folder per process and is removed on discard."""
    icons = app_helpers.tray_module("icons")

    first = icons.window_icon_path()
    assert os.path.isfile(first)
    assert icons.window_icon_path() == first          # written once, not per call
    folder = os.path.dirname(first)
    with Image.open(first) as handle:
        assert handle.ico.sizes() == {(16, 16), (24, 24), (32, 32), (48, 48),
                                      (64, 64), (256, 256)}

    icons.discard_window_icon()
    assert os.path.exists(folder) is False
    assert icons.window_icon_path() != first          # a fresh one is drawn
    icons.discard_window_icon()
    icons.discard_window_icon()                       # a second discard is a no-op


def test_the_font_family_is_not_frozen_before_a_root_exists():
    """A `family()` call with no root must not cache the fallback (audit m6)."""
    tokens = require_tokens()
    repo = Path(__file__).resolve().parent.parent
    script = ("import tkinter.font\n"
              "import ui_theme\n"
              "print(ui_theme.family())\n"
              "import customtkinter\n"
              "root = customtkinter.CTk()\n"
              "installed = ui_theme.FONT_FAMILY.lower() in "
              "{name.lower() for name in tkinter.font.families()}\n"
              "print('installed' if installed else 'missing')\n"
              "print(ui_theme.family())\n"
              "root.destroy()\n")
    result = subprocess.run([sys.executable, "-c", script], cwd=str(repo),
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, "the font-family check could not run"
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    before, installed, after = lines
    assert before == tokens.FONT_FALLBACK             # no root yet: the fallback
    assert after == (tokens.FONT_FAMILY if installed == "installed"
                     else tokens.FONT_FALLBACK)       # a root was seen: no stale cache
