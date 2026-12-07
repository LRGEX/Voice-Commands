"""Window responsiveness (v3-01): scroll step, flash-free open, switch contrast
and a theme save that does not restart the listener.

Real CustomTkinter on the pytest main thread. A window is MAPPED here only when
it is FULLY TRANSPARENT and parked off every monitor: the test reads
`root.attributes("-alpha")` (expected 0.0) and checks the wm geometry holds
`+32000+32000` BEFORE `deiconify()`, then asserts `winfo_x() >= screenwidth`
after mapping and withdraws the window again. Nothing can appear on the user's
desktop.

Each test reaches the code under change through modules that already exist
before the fix (`window`, `widgets`, `ui_theme`, `controller`), so a defect
shows as an assertion, never as a load error. The runner's REGRESSION for this
re-run is `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap`: the
CTk class flag that makes the theme switch fast also skips CTk's ONLY
constructor withdraw (ctk_tk.py:276-290), so `iconbitmap` maps an opaque
on-screen root during `_build()`. The record code reads `('normal', 0, 1.0)` at
that call; the fix reads `('withdrawn', 0, ...)`. Other defects fail at the
pre-fix commit too: the switch contrast (light knob/off 1.22, knob/on 2.75 in
both modes), the theme save (listener factory count 1 -> 2) and the retry after
a failed restart were measured there; the small-delta step (stock CTk drops a
sub-notch delta) and `show()`'s missing transparent pre-paint (the old show()
wrote no alpha) fail by construction, and a raise in `deiconify()`/`lift()`
leaves the alpha at 0.0 instead of restoring 1.0.
Tests that PIN behaviour that was already correct (the pre-map background, the
visible-path show and the scroll step on the record code) pass before the fix
by design; `test_geometry_restore_round_trips` cannot fail before the fix at all
(its changed test file is copied onto the pre-fix tree) and its evidence is the
600x825 -> 750x1031 measurement in the report.
"""

import ctypes
import json
import math
import time
import tkinter

import customtkinter as ctk
import pytest
from customtkinter.windows import ctk_tk

import app_helpers
import editor_helpers

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]

write_settings = app_helpers.write_settings


@pytest.fixture(scope="session")
def shared_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(tmp_path / "settings.json", model)
    yield made
    app_helpers.close_controller(made)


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


# ---- construction: the root is hidden BEFORE anything can map it ------------

def test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap(
        controller, shared_root, monkeypatch):
    """REGRESSION: V3_01_CONSTRUCT_REG -- the root is withdrawn at iconbitmap.

    The class flag `_deactivate_windows_window_header_manipulation` that makes
    the theme switch cheap also skips CTk's ONLY constructor withdraw
    (ctk_tk.py:276-290), so a fresh root is `normal`/alpha 1.0. The first call
    that MAPS it is `root.iconbitmap(...)` (measured: ismapped 0 -> 1, state
    stays "normal"); `_build()`'s update_idletasks (window.py:585) then paints
    an opaque window on screen for ~0.58 s at startup. `iconbitmap` is replaced
    here and calls no Tk, so NOTHING can map: the state recorded at that call
    is the whole proof. Record code: ("normal", 0, "1.0"). Fix:
    ("withdrawn", 0, ...) for a created AND a passed-in root.

    tests/conftest.py replaces `customtkinter.CTk` with a retrying FACTORY, so
    the module-level flag in window.py would land on that function, never on
    the real class — the production condition (the class flag is already set
    when the root is constructed) must be restored here; otherwise CTk's own
    constructor withdraw hides the defect.
    """
    settings_module = app_helpers.tray_module("settings")
    window_module = app_helpers.tray_module("window")
    seen = []

    def fake_iconbitmap(root, bitmap=None, default=None):
        seen.append((root.wm_state(), root.winfo_ismapped(),
                     str(root.attributes("-alpha"))))

    monkeypatch.setattr(ctk_tk.CTk, "iconbitmap", fake_iconbitmap)
    monkeypatch.setattr(
        ctk_tk.CTk, "_deactivate_windows_window_header_manipulation", True)
    saved_geometry = shared_root.wm_geometry()
    made = []
    try:
        # One build per root path: dark with its own root, light on the shared
        # root. Both themes and both construction paths are still asserted.
        for mode, own_root in (("dark", True), ("light", False)):
            # Build under the requested mode: the constructor applies
            # settings.DEFAULT_THEME before any saved theme is loaded.
            monkeypatch.setattr(settings_module, "DEFAULT_THEME", mode)
            if not own_root:
                # A shared root that is already visible must be hidden by
                # the constructor too. MAPPED only transparent off-screen:
                # both are checked before deiconify (the mapping rule).
                shared_root.geometry("480x660+32000+32000")
                shared_root.attributes("-alpha", 0.0)
                assert float(shared_root.attributes("-alpha")) == 0.0
                assert "+32000+32000" in shared_root.wm_geometry()
                shared_root.deiconify()
                shared_root.update()
                assert shared_root.wm_state() == "normal"
                assert shared_root.winfo_x() >= shared_root.winfo_screenwidth()
            built = window_module.StatusWindow(
                controller, root=None if own_root else shared_root)
            made.append((built, own_root))
            state, ismapped, alpha = seen[-1]
            assert built.current_theme == mode
            assert (state, ismapped) == ("withdrawn", 0), (
                mode, own_root, seen[-1])
            assert built.root.wm_state() == "withdrawn", (mode, own_root)
    finally:
        for built, own_root in made:
            if own_root:
                built.close()
            else:
                app_helpers.discard_window(built, shared_root)
        shared_root.withdraw()
        shared_root.wm_geometry(saved_geometry)
        shared_root.attributes("-alpha", 0.0)
        ctk.set_appearance_mode("dark")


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
    saved_geometry = root.wm_geometry()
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
        # Finding 2/4: restore the RAW pixels (CTk.geometry() re-scales them,
        # measured 600x825 -> 750x1031) and end the mapped root withdrawn at
        # alpha 0, as the mapping rule requires.
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)


def test_every_tab_wheel_step_is_os_like(tmp_path, model, windows):
    """The same 48 px step on all three tabs, not only the Recent list.

    Each scroller gets a tall filler so it really overflows at 480x660; one
    notch must then move >= 40 px of content on Activity, Commands and Settings.
    """
    window_module = app_helpers.tray_module("window")
    commands = [{"phrase": f"phrase number {index}", "hotkey": "alt+f9",
                 "min_confidence": 0.9, "cooldown_sec": 3}
                for index in range(6)]
    path = write_settings(tmp_path / "settings.json", commands)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller, own_root=True)
    root = window.root
    try:
        for index in range(21):
            controller.history.append({"time": float(index),
                                       "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})
        window.drain()
        scrollers = (find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
                     + find_widgets(window.commands_tab, ctk.CTkScrollableFrame)
                     + find_widgets(window.settings_tab, ctk.CTkScrollableFrame))
        assert len(scrollers) == 3, scrollers
        for scroller in scrollers:
            tall = ctk.CTkFrame(scroller, width=10, height=1200,
                                fg_color="transparent")
            tall.grid(row=100, column=0, sticky="ew")
        map_hidden(window)
        measured = 0
        for tab, attribute in ((window_module.ACTIVITY_TAB, "activity_tab"),
                               (window_module.COMMANDS_TAB, "commands_tab"),
                               (window_module.SETTINGS_TAB, "settings_tab")):
            window.tabs.set(tab, from_button_callback=True)
            root.update()
            scroller = find_widgets(getattr(window, attribute),
                                    ctk.CTkScrollableFrame)[0]
            canvas = scroller._parent_canvas
            content = canvas.bbox("all")[3]
            view = canvas.winfo_height()
            assert content > view, (tab, content, view)
            before = canvas.yview()[0]
            canvas.event_generate("<MouseWheel>", delta=-120, when="now")
            root.update()
            moved = (canvas.yview()[0] - before) * content
            assert moved >= 40, f"{tab}: one notch moved {moved:.1f} px"
            measured += 1
        assert measured == 3
    finally:
        window.close()
        app_helpers.close_controller(controller)
        ctk.set_appearance_mode("dark")


def test_a_small_wheel_delta_is_not_dropped(controller, windows):
    """120 one-unit wheel reports move the same 48 px as one notch.

    CTk's own handler floors a sub-6 delta report to 0 px and the first fix
    floored anything below 3 delta units (`int(delta / 120 * 48)`), so a
    high-resolution wheel moved at a fraction of the intended step; the fix
    accumulates the remainder. Pre-fix this moves 0 px.
    """
    window = windows(controller)
    root = window.root
    saved_geometry = root.wm_geometry()
    with controller._run_lock:
        for index in range(21):
            controller.history.append({"time": float(index),
                                       "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})
    window.drain()
    try:
        map_hidden(window)
        scroller = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)[0]
        canvas = scroller._parent_canvas
        content = canvas.bbox("all")[3]
        before = canvas.yview()[0]
        for _ in range(120):
            canvas.event_generate("<MouseWheel>", delta=-1, when="now")
        root.update()
        moved = (canvas.yview()[0] - before) * content
        assert moved >= 40, f"120 one-unit reports moved {moved:.1f} px of content"
    finally:
        window.hide()
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)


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
    saved_geometry = root.wm_geometry()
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
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)

    assert ("alpha", 0.0) in events
    assert ("deiconify",) in events
    assert ("update",) in events
    assert ("alpha", 1.0) in events
    assert (events.index(("alpha", 0.0)) < events.index(("deiconify",))
            < events.index(("update",)) < events.index(("alpha", 1.0)))


def test_show_of_a_visible_window_only_lifts_it(controller, windows):
    """An already visible window must not blink: no alpha write, lift only.

    The window is first mapped transparent and off every monitor (map_hidden),
    so it stays invisible while `show()` takes the visible branch.
    """
    window = windows(controller)
    root = window.root
    saved_geometry = root.wm_geometry()
    map_hidden(window)
    events = []
    original_attributes = root.attributes
    original_lift = root.lift

    def attributes(*args):
        if len(args) > 1 and args[0] == "-alpha":
            events.append(("alpha", args[1]))
        return original_attributes(*args)

    def lift(*args, **kwargs):
        events.append(("lift",))
        return original_lift(*args, **kwargs)

    root.attributes = attributes
    root.lift = lift
    try:
        window.show()
        assert root.wm_state() == "normal"
        assert root.winfo_x() >= root.winfo_screenwidth()
    finally:
        root.attributes = original_attributes
        root.lift = original_lift
        window.hide()
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)

    assert events == [("lift",)], events


def test_show_restores_a_minimised_window(controller, windows):
    """A minimised window is deiconified again, transparent and off-screen.

    `lift()` alone leaves an iconic window iconic (measured on this PC); the
    pre-fix show() always deiconified, so a state branch that treats "iconic" as
    visible is a regression. The alpha writes are recorded but forwarded as 0.0,
    so the mapped window stays fully transparent as well as off-screen.
    """
    window = windows(controller, own_root=True)
    root = window.root
    map_hidden(window)
    events = []
    original_attributes = root.attributes

    def attributes(*args):
        if len(args) > 1 and args[0] == "-alpha":
            events.append(("alpha", float(args[1])))
            return original_attributes("-alpha", 0.0)
        return original_attributes(*args)

    try:
        root.iconify()
        root.update()
        assert root.wm_state() == "iconic"
        root.attributes = attributes
        window.show()
        root.attributes = original_attributes
        assert root.wm_state() == "normal"
        assert root.winfo_x() >= root.winfo_screenwidth()
        assert events[0] == ("alpha", 0.0), events
        assert ("alpha", 1.0) in events, events
    finally:
        root.attributes = original_attributes
        window.close()
        ctk.set_appearance_mode("dark")


def test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises(
        controller, windows):
    """REGRESSION: V3_01_SHOW_REG -- a raise in deiconify() leaves alpha 1.0.

    The record show() wrapped only `root.update()` in try/finally; the alpha 0
    write and `deiconify()`/`lift()` sat BEFORE it, so a raise there left the
    window at alpha 0. A later show() takes the visible branch and never
    restores it: the window stays invisible until restart. The whole
    map/paint sequence is in the try now and the finally writes 1.0. Record
    code: alpha stays 0.0. The window never maps (deiconify raises first), so
    nothing appears on the desktop.
    """
    window = windows(controller)
    root = window.root
    saved_geometry = root.wm_geometry()
    root.geometry("480x660+32000+32000")
    root.attributes("-alpha", 0.0)
    assert root.wm_state() == "withdrawn"
    assert float(root.attributes("-alpha")) == 0.0
    assert "+32000+32000" in root.wm_geometry()
    original_deiconify = root.deiconify

    def raising_deiconify(*args, **kwargs):
        raise RuntimeError("deiconify failed")

    root.deiconify = raising_deiconify
    try:
        with pytest.raises(RuntimeError):
            window.show()
        assert float(root.attributes("-alpha")) == 1.0
        assert root.wm_state() == "withdrawn"
    finally:
        root.deiconify = original_deiconify
        window.hide()
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)


def test_geometry_restore_round_trips(controller, windows):
    """Finding 2: restore with wm_geometry(), NOT CTk.geometry().

    `wm_geometry()` returns RAW pixels; `CTk.geometry(saved)` feeds them
    through `_apply_geometry_scaling` again (scaling_base_class.py:144-156:
    measured 600x825 -> 750x1031 at 1.25), so the 5 restore sites in this file
    and the one in test_window.py use `wm_geometry()`. This test cannot fail at
    the pre-fix commit (the changed test files are copied there): its evidence
    is that measurement, not a pre-fix red.
    """
    window = windows(controller)
    root = window.root
    original = root.wm_geometry()
    try:
        map_hidden(window)       # Tk reports a requested size only once mapped
        root.wm_geometry("600x700+32000+32000")
        root.update_idletasks()
        saved = root.wm_geometry()
        assert saved.split("+")[0] == "600x700", saved
        root.wm_geometry("100x100+32000+32000")
        root.update_idletasks()
        root.wm_geometry(saved)
        root.update_idletasks()
        assert root.wm_geometry() == saved
        root.geometry(saved)
        root.update_idletasks()
        assert root.wm_geometry() == root._apply_geometry_scaling(saved)
    finally:
        window.hide()
        root.wm_geometry(original)
        root.attributes("-alpha", 0.0)


def test_the_titlebar_keeps_the_theme_after_the_first_map(controller, windows):
    """Gate 1 note 3: the DWM write on a withdrawn root survives show().

    Measured on this PC: attribute 20 reads back 1 (dark) / 0 (light) both
    before and after the first map, with and without a re-apply, so show()
    does not rewrite it. The window is mapped off every monitor and its alpha
    writes are forwarded as 0.0 (fully transparent), per the mapping rule.
    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
    """
    window = windows(controller, own_root=True)
    root = window.root
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())

    def titlebar():
        value = ctypes.c_int(-1)
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
            ctypes.sizeof(value))
        return result, value.value

    original_attributes = root.attributes

    def attributes(*args):
        if len(args) > 1 and args[0] == "-alpha":
            return original_attributes("-alpha", 0.0)   # stay transparent
        return original_attributes(*args)

    try:
        for mode, expected in (("dark", 1), ("light", 0)):
            window.apply_theme(mode)
            assert titlebar() == (0, expected), (mode, "before the map")
            root.geometry("480x660+32000+32000")
            root.attributes("-alpha", 0.0)
            assert root.wm_state() == "withdrawn"
            assert float(root.attributes("-alpha")) == 0.0
            assert "+32000+32000" in root.wm_geometry()
            root.attributes = attributes
            window.show()
            root.attributes = original_attributes
            assert root.wm_state() == "normal"
            assert root.winfo_x() >= root.winfo_screenwidth()
            assert titlebar() == (0, expected), (mode, "after the map")
            window.hide()
    finally:
        root.attributes = original_attributes
        window.close()
        ctk.set_appearance_mode("dark")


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
    """(fold I24): knob/off, knob/on and off/backdrop are all >= 3:1 in both.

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


def test_the_switch_tokens_are_the_real_widget_colours(controller, windows):
    """L47: the switch tokens are pinned by MEASURING the real CTk widgets.

    Every one of the three switches must carry SWITCH_OFF / SWITCH_ON in both
    modes (the knob stays the design's white); the accent itself is unchanged
    and is pinned by test_ui_shell.py.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller, own_root=True)
    try:
        switches = find_widgets(window.root, ctk.CTkSwitch)
        assert len(switches) == 3, switches
        switch_off = getattr(ui_theme, "SWITCH_OFF", None)
        switch_on = getattr(ui_theme, "SWITCH_ON", None)
        assert switch_off is not None and switch_on is not None, (
            "the switch tokens are not built yet")
        for mode in ("dark", "light"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            off = resolve(switch_off, mode)
            on = resolve(switch_on, mode)
            for switch in switches:
                assert resolve(switch.cget("fg_color"), mode) == off, (mode, off)
                assert resolve(switch.cget("progress_color"), mode) == on, (mode, on)
        assert switch_on == ui_theme.ACCENT_2
        assert switch_off != ui_theme.SURFACE_3
    finally:
        window.close()
        ctk.set_appearance_mode("dark")


def test_a_theme_change_never_withdraws_or_redeiconifies_the_window(
        controller, windows):
    """Gate 1 note 5: DWM attribute 20 reads back 1 (dark) / 0 (light), and no
    Tk-level withdraw/deiconify runs on the way.

    The class flag stops CTk withdrawing the root on an appearance change
    (ctk_tk.py:276-331), so the window's own DwmSetWindowAttribute call keeps
    the titlebar correct. DwmGetWindowAttribute reads the value back on the
    real HWND. The calls are recorded at the Tk layer (`tkinter.Wm.withdraw` /
    `deiconify`), because CTk bypasses a Tk-instance patch with
    `super().withdraw()` and `self.state(...)` (ctk_tk.py:284-325). Patching an
    instance method would not see the 561 -> 187 ms withdraw this pins out.
    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
    """
    window = windows(controller, own_root=True)
    root = window.root
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    calls = []
    original_deiconify = tkinter.Wm.deiconify
    original_withdraw = tkinter.Wm.withdraw

    def deiconify(widget, *args, **kwargs):
        if widget is root:
            calls.append("deiconify")
        return original_deiconify(widget, *args, **kwargs)

    def withdraw(widget, *args, **kwargs):
        if widget is root:
            calls.append("withdraw")
        return original_withdraw(widget, *args, **kwargs)

    def titlebar():
        value = ctypes.c_int(-1)
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
            ctypes.sizeof(value))
        return result, value.value

    tkinter.Wm.deiconify = deiconify
    tkinter.Wm.withdraw = withdraw
    try:
        for mode, expected in (("light", 0), ("dark", 1), ("light", 0)):
            window.apply_theme(mode)
            assert titlebar() == (0, expected), mode
    finally:
        tkinter.Wm.deiconify = original_deiconify
        tkinter.Wm.withdraw = original_withdraw
        window.close()
        ctk.set_appearance_mode("dark")
    assert calls == [], calls


def test_a_system_theme_change_still_recolours_the_titlebar(controller,
                                                           windows):
    """The class flag must not lose the titlebar on a live OS theme change.

    In "system" mode the appearance tracker calls the root's
    `_set_appearance_mode` (ctk_tk.py:333-337); with the flag set, CTk's own
    body is skipped, so the window routes that call to its DWM write. Driving
    the root callback directly is exactly the path the tracker uses.
    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
    """
    window = windows(controller, own_root=True)
    root = window.root
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())

    def titlebar():
        value = ctypes.c_int(-1)
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
            ctypes.sizeof(value))
        return result, value.value

    try:
        window.apply_theme("system")
        for resolved, expected in (("Dark", 1), ("Light", 0), ("Dark", 1)):
            root._set_appearance_mode(resolved)    # the tracker's callback
            assert titlebar() == (0, expected), resolved
    finally:
        window.close()
        ctk.set_appearance_mode("dark")


# ---- a theme change never restarts the listener ----------------------------

def test_a_theme_change_saves_the_file_and_starts_no_listener(tmp_path, model,
                                                            windows):
    """(fold I25): the theme is UI-only, so the run keeps running.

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
        # A refused save/restart writes the file and keeps starts == 1 while the
        # window shows RESTART_MESSAGE: the apply's own result must be clean too.
        assert window.apply_message == "", window.apply_message
    finally:
        app_helpers.close_controller(controller)
        ctk.set_appearance_mode("dark")


# ---- a failed restart is retried, not reported as success -------------------

def test_a_retry_after_a_failed_restart_still_starts_the_run(tmp_path, model,
                                                             monkeypatch):
    """Gate 1 note 1: the baseline is the settings the RUNNING run started with.

    First apply: the stop misses its budget, so nothing restarts and the old
    run lives on. It ends on its own; the same settings applied again must
    start a run, not report success while nothing listens.
    """
    controller_module = app_helpers.tray_module("controller")
    real_join_timeout = controller_module.JOIN_TIMEOUT
    monkeypatch.setattr(controller_module, "JOIN_TIMEOUT", 0.25)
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
        controller_module.JOIN_TIMEOUT = real_join_timeout
        app_helpers.release_stuck(controller)
        app_helpers.close_controller(controller)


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
