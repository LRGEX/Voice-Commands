"""Window responsiveness (v3-01): scroll step, flash-free open, switch contrast
and a theme save that does not restart the listener.

Real CustomTkinter on the pytest main thread. A window is MAPPED here only when
it is FULLY TRANSPARENT and parked off every monitor: the test reads
`root.attributes("-alpha")` (expected 0.0) and checks the wm geometry holds
`+32000+32000` BEFORE `deiconify()`, then asserts `winfo_x() >= screenwidth`
after mapping and withdraws the window again. Nothing can appear on the user's
desktop.

The modules this file exercises (`window`, `widgets`, `ui_theme`, `controller`)
already exist before the fix, so every test reaches the defect through code the
pre-fix tree has: a regression fails as an assertion, never as a load error.
"""

import ctypes
import json
import math
import time
import tkinter

import customtkinter as ctk
import pytest

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]

write_settings = app_helpers.write_settings


@pytest.fixture(scope="session")
def shared_root():
    return app_helpers.tk_root()


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(tmp_path / "settings.json", model)
    yield made
    made.exit()


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


# ---- small helpers ---------------------------------------------------------

def find_widgets(widget, kind):
    """Every widget of `kind` below `widget` (CTk widgets are Tk children)."""
    found = [widget] if isinstance(widget, kind) else []
    for child in widget.winfo_children():
        found.extend(find_widgets(child, kind))
    return found


def resolve(colour, mode):
    """The real colour a CTk `(light, dark)` tuple takes in `mode`."""
    if isinstance(colour, (tuple, list)):
        return colour[0] if mode == "light" else colour[1]
    return colour


def _channel(value):
    value = value / 255.0
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(hex_colour):
    value = hex_colour.lstrip("#")
    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
    return (0.2126 * _channel(red) + 0.7152 * _channel(green)
            + 0.0722 * _channel(blue))


def contrast(first, second):
    """WCAG 2.x contrast ratio (https://www.w3.org/TR/WCAG21/#dfn-contrast-ratio)."""
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def tk_hex(widget, colour):
    """A Tk colour name ("gray14") or hex, as #rrggbb, through Tk itself."""
    try:
        red, green, blue = widget.winfo_rgb(colour)
    except tkinter.TclError:
        return colour
    return "#%02x%02x%02x" % (red // 257, green // 257, blue // 257)


def background_behind(widget, mode):
    """The first non-transparent `fg_color` above `widget` (its real backdrop)."""
    node = getattr(widget, "master", None)
    while node is not None:
        try:
            colour = node.cget("fg_color")
        except Exception:                  # noqa: BLE001 - not every Tk widget has one
            colour = None
        if colour not in (None, "", "transparent"):
            return tk_hex(node, resolve(colour, mode))
        node = getattr(node, "master", None)
    return None


def map_hidden(window):
    """Map a window fully transparent and off every monitor; check BOTH first."""
    root = window.root
    root.geometry("480x660+32000+32000")
    root.attributes("-alpha", 0.0)
    assert root.wm_state() == "withdrawn"
    assert float(root.attributes("-alpha")) == 0.0
    assert "+32000+32000" in root.wm_geometry()
    root.deiconify()
    root.update()
    assert root.winfo_x() >= root.winfo_screenwidth()


# ---- the regression: one wheel notch must move the list like Windows ---------

def test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines(controller, windows):
    """REGRESSION: V3_01_SCROLL_REG -- a Windows notch moves >= 40 px.

    CustomTkinter 6.0.0 pins `yscrollincrement=1` (px) and its
    `_mouse_wheel_all` scrolls `-int(delta / 6)` = 20 units for a 120-delta
    notch (customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278). The
    20-row Recent list is 1606 px tall: 50 notches to the bottom. The measure
    here is the distance per notch and the notches to the bottom, both machine
    independent (they scale with the list's own pixel height).
    """
    window = windows(controller)
    root = window.root
    with controller._run_lock:
        for index in range(21):
            controller.history.append({"time": float(index),
                                       "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})
    window.drain()
    try:
        map_hidden(window)
        scrollers = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
        assert len(scrollers) == 1, scrollers
        canvas = scrollers[0]._parent_canvas
        box = canvas.bbox("all")
        assert box is not None
        content = box[3]
        view = canvas.winfo_height()
        assert content > view, (content, view)

        before = canvas.yview()[0]
        canvas.event_generate("<MouseWheel>", delta=-120, when="now")
        root.update()
        after = canvas.yview()[0]
        moved = (after - before) * content
        assert moved >= 40, f"one notch moved {moved:.1f} px of content"

        remaining = content - view
        notches = math.ceil(remaining / moved)
        assert notches <= 25, f"the Recent list needs {notches} notches"
    finally:
        window.hide()
        root.attributes("-alpha", 1.0)


# ---- opening from the tray: transparent until the first paint ----------------

def test_show_is_transparent_until_the_first_paint(controller, windows):
    """show(): alpha 0 -> deiconify -> paint -> alpha 1, and only when withdrawn.

    Tk's `wm attributes -alpha` is the per-toplevel opacity attribute
    (tkinter source `wm_attributes`, C:\\Program Files\\Python312\\Lib\\tkinter\\
    __init__.py:2033-2054; Tk 8.6 `wm` manual, "-alpha"). The wrapper records
    every requested value but forwards 0.0, so the mapped window stays fully
    transparent as well as off-screen (the mapping rule above).
    """
    window = windows(controller)
    root = window.root
    root.geometry("480x660+32000+32000")
    root.attributes("-alpha", 0.0)
    assert root.wm_state() == "withdrawn"
    assert float(root.attributes("-alpha")) == 0.0
    assert "+32000+32000" in root.wm_geometry()

    events = []
    original_attributes = root.attributes
    original_deiconify = root.deiconify
    original_update = root.update

    def attributes(*args):
        if len(args) > 1 and args[0] == "-alpha":
            events.append(("alpha", float(args[1])))
            return original_attributes("-alpha", 0.0)   # keep it transparent
        return original_attributes(*args)

    def deiconify(*args, **kwargs):
        events.append(("deiconify",))
        return original_deiconify(*args, **kwargs)

    def update(*args, **kwargs):
        events.append(("update",))
        return original_update(*args, **kwargs)

    root.attributes = attributes
    root.deiconify = deiconify
    root.update = update
    try:
        window.show()
        assert root.winfo_x() >= root.winfo_screenwidth()
    finally:
        root.attributes = original_attributes
        root.deiconify = original_deiconify
        root.update = original_update
        window.hide()

    assert ("alpha", 0.0) in events
    assert ("deiconify",) in events
    assert ("update",) in events
    assert ("alpha", 1.0) in events
    assert (events.index(("alpha", 0.0)) < events.index(("deiconify",))
            < events.index(("update",)) < events.index(("alpha", 1.0)))


def test_root_and_every_scroll_canvas_are_theme_coloured_before_first_map(
        controller, windows):
    """The real Tk `bg` of the root and all three scroll canvases, dark + light.

    Read from the widgets while the root is still WITHDRAWN (never mapped), so
    no unpainted default background can show through. This pins behaviour that
    already passes; it fails only if a later change regresses the theme bg.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller, own_root=True)
    root = window.root
    try:
        assert root.wm_state() == "withdrawn"
        scrollers = (find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
                     + find_widgets(window.commands_tab, ctk.CTkScrollableFrame)
                     + find_widgets(window.settings_tab, ctk.CTkScrollableFrame))
        assert len(scrollers) == 3, scrollers
        for mode, index in (("dark", 1), ("light", 0)):
            window.apply_theme(mode)
            root.update_idletasks()
            expected = ui_theme.WIN[index]
            assert str(root.cget("bg")).lower() == expected, mode
            for scroller in scrollers:
                canvas_bg = scroller._parent_canvas.cget("bg")
                assert str(canvas_bg).lower() == expected, (mode, canvas_bg)
            assert root.wm_state() == "withdrawn"
    finally:
        window.close()
        ctk.set_appearance_mode("dark")


# ---- switches readable in both themes ---------------------------------------

def test_switches_keep_3_to_1_contrast_in_both_themes(controller, windows):
    """REGRESSION (fold I24): knob/off, knob/on and off/backdrop are all >= 3:1.

    The colours are the real ones CTk returns from `button_color`, `fg_color`
    and `progress_color`; they are resolved for the mode actually applied, and
    the backdrop is the first opaque `fg_color` above each switch (the card, or
    the window colour behind the header switch). Pre-fix the light knob is
    #ffffff on a #e6e9ee off track -> 1.22:1.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller, own_root=True)
    try:
        switches = find_widgets(window.root, ctk.CTkSwitch)
        assert len(switches) == 3, switches
        for mode in ("dark", "light"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            for switch in switches:
                knob = resolve(switch.cget("button_color"), mode)
                off = resolve(switch.cget("fg_color"), mode)
                on = resolve(switch.cget("progress_color"), mode)
                behind = background_behind(switch, mode)
                assert knob and off and on and behind, (mode, switch)
                assert contrast(knob, off) >= 3.0, (
                    mode, switch, knob, off, contrast(knob, off))
                assert contrast(knob, on) >= 3.0, (
                    mode, switch, knob, on, contrast(knob, on))
                assert contrast(off, behind) >= 3.0, (
                    mode, switch, off, behind, contrast(off, behind))
    finally:
        window.close()
        ctk.set_appearance_mode("dark")


def test_the_switch_tokens_keep_the_accent_and_add_readable_tracks():
    """The design's accent is unchanged; only the switch tracks get new tokens."""
    ui_theme = app_helpers.tray_module("ui_theme")
    assert ui_theme.ACCENT == ("#4c9eff", "#4c9eff")
    assert ui_theme.SWITCH_ON == ui_theme.ACCENT_2
    assert ui_theme.SWITCH_OFF != ui_theme.SURFACE_3


def test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw(controller,
                                                                   windows):
    """Gate 1 note 5: DWM attribute 20 reads back 1 (dark) / 0 (light).

    The class flag stops CTk withdrawing the root on an appearance change
    (ctk_tk.py:276-331), so the window's own DwmSetWindowAttribute call keeps
    the titlebar correct. DwmGetWindowAttribute reads the value back on the
    real HWND. The visual repaint itself cannot be observed in a hidden test;
    what is pinned is the attribute and the absence of a withdraw/deiconify.
    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
    """
    window = windows(controller, own_root=True)
    root = window.root
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    calls = []
    original_deiconify = root.deiconify
    original_withdraw = root.withdraw

    def deiconify(*args, **kwargs):
        calls.append("deiconify")
        return original_deiconify(*args, **kwargs)

    def withdraw(*args, **kwargs):
        calls.append("withdraw")
        return original_withdraw(*args, **kwargs)

    def titlebar():
        value = ctypes.c_int(-1)
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
            ctypes.sizeof(value))
        return result, value.value

    root.deiconify = deiconify
    root.withdraw = withdraw
    try:
        for mode, expected in (("dark", 1), ("light", 0)):
            window.apply_theme(mode)
            assert titlebar() == (0, expected), mode
        assert calls == [], calls
    finally:
        root.deiconify = original_deiconify
        root.withdraw = original_withdraw
        window.close()
        ctk.set_appearance_mode("dark")


# ---- a theme change never restarts the listener ----------------------------

def test_a_theme_change_saves_the_file_and_starts_no_listener(tmp_path, model,
                                                            windows):
    """REGRESSION (fold I25): the theme is UI-only, so the run keeps running.

    Pre-fix `controller.apply_settings` stops and starts the listener for every
    save, including this one: the factory count goes 1 -> 2.
    """
    import listener

    controller_module = app_helpers.tray_module("controller")
    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    starts = []

    def factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(events=events, stop_event=stop_event,
                                 send_key=app_helpers.Sender(),
                                 audio_source=app_helpers.never_ending_audio(),
                                 model=model, commands=config.commands,
                                 mic_device=config.mic_device)

    controller = controller_module.AppController(settings_path=path,
                                                 listener_factory=factory)
    controller.use_model(model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(starts) == 1

        window.tabs.set("Settings", from_button_callback=True)
        window.theme_selector.set("Light", from_button_callback=True)
        editor_helpers.wait_for_apply(window, controller)

        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
        assert len(starts) == 1, "a theme change restarted the listener"
        assert controller.listening is True
    finally:
        controller.exit()
        ctk.set_appearance_mode("dark")


# ---- a failed restart is retried, not reported as success -------------------

def test_a_retry_after_a_failed_restart_still_starts_the_run(tmp_path, model):
    """Gate 1 note 1: the baseline is the settings the RUNNING run started with.

    First apply: the stop misses its budget, so nothing restarts and the old
    run lives on. It ends on its own; the same settings applied again must
    start a run, not report success while nothing listens.
    """
    controller_module = app_helpers.tray_module("controller")
    import settings

    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_stuck_controller(path)
    controller.use_model(model)
    wanted = settings.Settings(
        commands=[settings.Command(phrase=PHRASE, hotkey="ctrl+f2",
                                   min_confidence=0.9, cooldown_sec=3)])
    try:
        assert controller.start_listener() is True
        ok, message = controller.apply_settings(wanted)
        assert ok is False
        assert message == controller_module.RESTART_MESSAGE
        assert controller.listening is False

        thread = controller._listener_thread
        for stuck in controller.stuck_listeners:
            stuck.release.set()
        assert app_helpers.wait_until(lambda: not thread.is_alive())

        ok, message = controller.apply_settings(wanted)
        assert (ok, message) == (True, None)
        assert controller.listening is True
        assert len(app_helpers.listener_threads()) == 1
    finally:
        app_helpers.release_stuck(controller)
        controller.exit()


# ---- the 100 ms drain neither re-enters nor re-arms twice -------------------

def test_a_drain_inside_a_drain_keeps_exactly_one_100ms_rearm(controller, windows):
    """show() calls root.update() from inside drain(); the chain stays single.

    A re-entrant drain would consume the same queue and arm a SECOND 100 ms
    job (two chains forever). This pins one re-arm per drain and the unchanged
    drain_ms.
    """
    window = windows(controller)
    window._running = True
    window._dirty = True
    delays = []
    original_after = window.root.after

    def recording_after(milliseconds, function=None, *args):
        if function is not None or args:
            delays.append(milliseconds)
        return original_after(milliseconds, function, *args)

    calls = []
    original_render = window._render

    def render():
        calls.append(1)
        if len(calls) == 1:
            window.drain()             # the nested call a paint could make
        original_render()

    window.root.after = recording_after
    window._render = render
    try:
        window.drain()
    finally:
        window.root.after = original_after
        window._render = original_render
        window._running = False

    assert delays == [window.drain_ms], delays
