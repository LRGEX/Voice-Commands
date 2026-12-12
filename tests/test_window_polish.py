"""Window polish (v3-03): a knob inside the track, no trailing Recent rows on a
fast scrollbar drag, and fewer appearance observers on a theme switch.

Real CustomTkinter on the pytest main thread. A window is MAPPED here only when
it is FULLY TRANSPARENT and parked off every monitor (the v3-01 rule): both
`-alpha 0.0` and `+32000+32000` are checked before `deiconify()`, the mapped x is
checked afterwards, and the test ends withdrawn at alpha 0.

The one labelled REGRESSION is the appearance-observer count (100 -> 0), the
deterministic fail-before for the theme switch; the knob geometry (light knob
bbox `[-2,0,32,30]` vs track `[1,2,53,28]`) and the scroll lag (482 px = the
whole scroll distance) are extra tests, all reached through modules that exist
before the fix (`window`, `widgets`, `ui_theme`, `customtkinter`).
"""

import statistics
import time
import tkinter

import customtkinter as ctk
import pytest
from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import (
    AppearanceModeTracker)

import app_helpers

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


# ---- small helpers (the v3-01 patterns) ------------------------------------

def find_widgets(widget, kind):
    found = [widget] if isinstance(widget, kind) else []
    for child in widget.winfo_children():
        found.extend(find_widgets(child, kind))
    return found


def resolve(colour, mode):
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
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def tk_hex(widget, colour):
    try:
        red, green, blue = widget.winfo_rgb(colour)
    except tkinter.TclError:
        return colour
    return "#%02x%02x%02x" % (red // 257, green // 257, blue // 257)


def background_behind(widget, mode):
    node = getattr(widget, "master", None)
    while node is not None:
        try:
            colour = node.cget("fg_color")
        except Exception:                  # noqa: BLE001 - not every widget has one
            colour = None
        if colour not in (None, "", "transparent"):
            return tk_hex(node, resolve(colour, mode))
        node = getattr(node, "master", None)
    return None


def map_hidden(window):
    root = window.root
    root.geometry("480x660+32000+32000")
    root.attributes("-alpha", 0.0)
    assert root.wm_state() == "withdrawn"
    assert float(root.attributes("-alpha")) == 0.0
    assert "+32000+32000" in root.wm_geometry()
    root.deiconify()
    root.update()
    assert root.winfo_x() >= root.winfo_screenwidth()


def add_rows(controller, count=21):
    with controller._run_lock:
        for index in range(count):
            controller.history.append({"time": float(index),
                                       "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})


def font_size(widget):
    return abs(int(widget.tk.call("font", "actual", widget.cget("font"),
                                  "-size")))


# ---- 1. the knob is INSIDE the track ---------------------------------------

def test_V3_03_SWITCH_REG_the_knob_stays_inside_the_track(controller, windows):
    """Every switch, dark + light, on + off: knob bbox inside track bbox.

    Pre-fix the light knob bbox is `[-2,0,32,30]` and the track `[1,2,53,28]`:
    the knob overhangs by 3 px at each end over a border ring painted in the
    CARD colour (white on white = 1.0:1 in the light theme). The fix sets
    `border_width=0`, so the knob becomes the track's own cap. The contrast
    under every knob pixel is asserted too (WANTED 1).
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller)
    try:
        switches = find_widgets(window.root, ctk.CTkSwitch)
        assert len(switches) == 3, switches
        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            for state in (False, True):
                for switch in switches:
                    switch.select() if state else switch.deselect()
                    window.root.update_idletasks()
                    canvas = switch._canvas
                    knob = canvas.bbox("slider_parts")
                    track = canvas.bbox("inner_parts")
                    assert knob and track, (mode, state, knob, track)
                    # Condition 6: NO knob pixel column outside the track.
                    assert knob[0] >= track[0], (mode, state, knob, track)
                    assert knob[2] <= track[2], (mode, state, knob, track)
                    # WANTED 1: fully inside, both axes.
                    assert (knob[0] >= track[0] and knob[1] >= track[1]
                            and knob[2] <= track[2] and knob[3] <= track[3]), (
                        mode, state, knob, track)
                    knob_colour = tk_hex(switch, resolve(
                        switch.cget("button_color"), mode))
                    track_colour = canvas.itemcget("inner_parts", "fill")
                    assert contrast(knob_colour, track_colour) >= 3.0, (
                        mode, state, knob_colour, track_colour,
                        contrast(knob_colour, track_colour))
                    behind = background_behind(switch, mode)
                    if behind:
                        assert contrast(knob_colour, behind) >= 3.0 or (
                            knob[0] >= track[0] and knob[2] <= track[2]), (
                            mode, state, knob_colour, behind)
    finally:
        ctk.set_appearance_mode("dark")


# ---- 2. a fast scrollbar drag leaves no row at its old offset --------------

def test_V3_03_SCROLL_REG_recent_rows_do_not_trail_the_scroll(controller,
                                                              windows):
    """A scrollbar `moveto` must move the row WINDOW ITEMS in the same pass.

    CTkScrollbar issues one `moveto` per motion event (ctk_scrollbar.py:260-262)
    and a canvas moves its drawn content at once but its window items only on
    the next idle pass. Pre-fix every row's screen y stays 482 px behind after
    `moveto 0.3` returns (exactly the scroll distance); the fix flushes inside
    the scroll command.
    """
    window = windows(controller)
    root = window.root
    saved_geometry = root.wm_geometry()
    add_rows(controller)
    window.drain()
    try:
        map_hidden(window)
        scroller = find_widgets(window.activity_tab,
                                ctk.CTkScrollableFrame)[0]
        canvas = scroller._parent_canvas
        content = canvas.bbox("all")[3]
        assert content > canvas.winfo_height(), (content, canvas.winfo_height())
        root.update()
        yview_before = canvas.yview()[0]
        before = [row["frame"].winfo_rooty() for row in window.recent_rows]
        scroller._scrollbar._command("moveto", 0.3)
        yview_after = canvas.yview()[0]
        after = [row["frame"].winfo_rooty() for row in window.recent_rows]
        expected = (yview_after - yview_before) * content
        assert expected > 100, expected          # the burst really scrolled
        for index, (old, new) in enumerate(zip(before, after)):
            assert abs((old - new) - expected) <= 1, (
                index, old - new, expected)
        # The same position a plain yview("moveto", 0.3) lands on.
        assert yview_after == pytest.approx(0.3, abs=1e-3), yview_after
    finally:
        window.hide()
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)


# ---- 3. the rows add no appearance observers (hard REG) --------------------

def _row_observers(window):
    prefixes = [str(row["frame"]) for row in window.recent_rows]
    found = []
    for callback in AppearanceModeTracker.callback_list:
        widget = getattr(callback, "__self__", None)
        if widget is None:
            continue
        name = str(widget)
        for prefix in prefixes:
            if name == prefix or name.startswith(prefix + "."):
                found.append(widget)
                break
    return found


def _theme_ms(window):
    root = window.root
    started = time.perf_counter()
    target = "light" if ctk.get_appearance_mode() == "Dark" else "dark"
    window.apply_theme(target)
    root.update_idletasks()
    return (time.perf_counter() - started) * 1000.0


def _tk_windows(widget):
    return sum(1 + _tk_windows(child) for child in widget.winfo_children())


def test_V3_03_THEME_REG_recent_rows_add_no_appearance_work(controller,
                                                            windows):
    """REGRESSION: V3_03_THEME_REG -- 20 Recent rows cost 0 observers.

    Pre-fix each row is a CTkFrame + 4 CTkLabels, and EVERY CTk widget registers
    its own AppearanceModeTracker callback plus a full `update idletasks`
    (appearance_mode_base_class.py:25-27, ctk_base_class.py:220-223): measured
    100 observers for the 20 rows and 247 ms per switch. The fix draws each row
    from plain Tk widgets and ONE list callback, so this is 0 and the 20 rows
    add fewer than 120 Tk windows (13 per row / 264 before, 5 per row after).
    The theme-switch ratio is kept as a reported number only (L55: the pre-fix
    1.895 sits inside the measured load spread).
    """
    window = windows(controller)
    empty_windows = _tk_windows(window.recent_frame)
    add_rows(controller)
    window.drain()
    try:
        assert len(window.recent_rows) == 20
        observers = _row_observers(window)
        assert observers == [], (len(observers),
                                 [str(w) for w in observers[:5]])
        row_windows = _tk_windows(window.recent_frame) - empty_windows
        assert row_windows < 120, row_windows
        with_rows = statistics.median(_theme_ms(window) for _ in range(3))
        for row in window.recent_rows:
            row["frame"].destroy()
        window.recent_rows = []
        without_rows = statistics.median(_theme_ms(window) for _ in range(3))
        assert without_rows > 0
        ratio = with_rows / without_rows
        print("theme switch median: with rows %.1f ms, without %.1f ms, "
              "ratio %.2f, rows add %d Tk windows"
              % (with_rows, without_rows, ratio, row_windows))
        # ONE callback for the whole list (not one per row), kept alive.
        assert window._recent_appearance_callback is not None
    finally:
        ctk.set_appearance_mode("dark")


# ---- the look that must stay: same geometry and fonts as a CTk row ---------

def test_recent_rows_match_a_ctk_reference_row_at_the_current_scaling(
        controller, windows):
    """Condition 2: row height (+-1 px) and the three font pixel sizes.

    A plain Tk widget gets no CTk widget scaling; the row copies CTkLabel's
    geometry (`_apply_widget_scaling`, scaling_base_class.py:65) and its font
    tuple (`CTkFont.create_scaled_tuple`, ctk_font.py:60-62). The reference is
    a real CTk row built from the same spec.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller)
    add_rows(controller, count=1)
    window.drain()
    try:
        row = window.recent_rows[0]
        reference = ctk.CTkFrame(window.recent_frame, fg_color="transparent")
        reference.grid(row=1, column=0, sticky="ew")
        reference.grid_columnconfigure(1, weight=1)
        normal = ctk.CTkFont(family=ui_theme.family(), size=13)
        small = ctk.CTkFont(family=ui_theme.family(), size=11)
        ref_time = ctk.CTkLabel(reference, text="", width=58, anchor="w",
                                font=small)
        ref_phrase = ctk.CTkLabel(reference, text="", anchor="w", font=normal)
        ref_confidence = ctk.CTkLabel(reference, text="", width=34,
                                      anchor="e", font=small)
        ref_time.grid(row=0, column=0, sticky="w", padx=(8, 0), pady=7)
        ref_phrase.grid(row=0, column=1, sticky="w", padx=(10, 6), pady=7)
        ref_confidence.grid(row=0, column=2, sticky="e", padx=(0, 10), pady=7)
        window.root.update_idletasks()
        assert abs(row["frame"].winfo_reqheight()
                   - reference.winfo_reqheight()) <= 1
        for mine, theirs in ((row["time"], ref_time),
                             (row["phrase"], ref_phrase),
                             (row["confidence"], ref_confidence)):
            assert font_size(mine) == font_size(theirs._label)
    finally:
        ctk.set_appearance_mode("dark")


# ---- the chip and the row recolour on every appearance change --------------

def test_every_recent_row_recolours_with_the_appearance_mode(controller,
                                                             windows):
    """Condition 3: after a switch, every frame/label/chip fill is the token.

    A plain Tk widget gets no callback of its own, so the window's ONE list
    callback recolours the frames, labels and each chip's canvas items.
    """
    ui_theme = app_helpers.tray_module("ui_theme")
    window = windows(controller)
    with controller._run_lock:
        for index, outcome in enumerate(("fired", "ignored: cooldown",
                                         "ignored: low-confidence")):
            controller.history.append({"time": float(index), "phrase": PHRASE,
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": outcome})
    window.drain()
    try:
        # Newest first: bad, warn, ok (history is oldest first).
        tokens = ("bad", "warn", "ok")
        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            index = 0 if mode == "light" else 1
            surface = ui_theme.SURFACE[index]
            for row, token in zip(window.recent_rows, tokens):
                assert row["frame"].cget("bg") == surface
                assert row["time"].cget("bg") == surface
                assert row["time"].cget("fg") == ui_theme.FAINT[index]
                assert row["confidence"].cget("bg") == surface
                assert row["confidence"].cget("fg") == ui_theme.MUTED[index]
                expected = (ui_theme.TEXT[index] if token == "ok"
                            else ui_theme.MUTED[index])
                assert row["phrase"].cget("fg") == expected
                canvas = row["chip"].canvas
                assert canvas.cget("bg") == surface
                assert (canvas.itemcget("inner_parts", "fill")
                        == ui_theme.CHIP_BG[token][index])
                assert (canvas.itemcget("chip_text", "fill")
                        == ui_theme.TEXT_TOKENS[token][index])
    finally:
        ctk.set_appearance_mode("dark")
