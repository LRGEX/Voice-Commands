"""The switch knob sits on a ring of TRACK colour (v3-04, user I34).

Real CustomTkinter on the pytest main thread. Nothing here is mapped: the
switches live in the window's own withdrawn root, so no window is ever shown.

The geometry is read from the REAL canvas (customtkinter 6.0.0): the knob is
two anti-aliased circle items, `slider_oval_1_a`/`_b`, whose centre is
`canvas.coords(tag)[:2]` and whose radius is half the abs of the item's font
size (ctk_canvas.py:82-95: `create_aa_circle` draws a font glyph of
`-radius * 2`). The track's outer outline is the switch canvas itself
(`canvas.cget("width"/"height")`, set from `switch_width`/`switch_height` in
ctk_switch.py:108-111). The gap is therefore measured from scaled values, never
hard-coded: this PC runs at 125 % widget scaling.

`window` and `widgets` exist before this item's fix, so a missing class fails
as a plain assertion (L18), never as a load error.
"""

import tkinter

import customtkinter as ctk
import pytest
from customtkinter.windows.widgets.scaling.scaling_tracker import (
    ScalingTracker)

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


# ---- helpers (the v3-01/v3-03 patterns) ------------------------------------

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


def knob_geometry(canvas):
    """(centre x, centre y, radius) of the real aa-circle knob item."""
    coords = canvas.coords("slider_oval_1_a")
    assert len(coords) == 2, coords       # an aa circle keeps its radius in the font
    centre_x, centre_y = float(coords[0]), float(coords[1])
    font = str(canvas.itemcget("slider_oval_1_a", "font"))
    radius = abs(int(font.split()[-1])) / 2.0
    return centre_x, centre_y, radius


def track_size(canvas):
    return float(canvas.cget("width")), float(canvas.cget("height"))


def ring_gap(canvas):
    """The smallest distance from the knob's edge to the track's outer outline."""
    centre_x, centre_y, radius = knob_geometry(canvas)
    width, height = track_size(canvas)
    return min(centre_x - radius, centre_y - radius,
               width - (centre_x + radius),
               height - (centre_y + radius))


def visible_ring_gap(canvas):
    """The gap the eye sees: the knob item's own bbox to the canvas outline.

    CTkCanvas's shape glyph is a few px wider than its geometric radius
    (measured: radius 9 -> bbox left 2 at 100 %), so the real ring is smaller
    than `ring_gap`; the design's 3 px still leaves >= 2 px at 100 % and
    125 %.
    """
    left, top, right, bottom = canvas.bbox("slider_parts")
    width, height = track_size(canvas)
    return min(left, top, width - right, height - bottom)


def topmost_fill(canvas, x, y):
    """The fill of the topmost visible canvas item at one point."""
    for item in reversed(canvas.find_overlapping(x, y, x, y)):
        if canvas.itemcget(item, "state") == "hidden":
            continue
        try:
            fill = canvas.itemcget(item, "fill")
        except tkinter.TclError:
            continue
        if fill:
            return fill
    return None


def track_fill(canvas, checked):
    """The track colour the knob's ring must sit on."""
    return canvas.itemcget("progress_parts" if checked else "inner_parts",
                           "fill")


def assert_ring(switch, mode, checked):
    """The real canvas: inset knob, ring of track colour, no card-coloured edge."""
    canvas = switch._canvas
    centre_x, centre_y, radius = knob_geometry(canvas)
    width, height = track_size(canvas)
    gap = ring_gap(canvas)
    assert gap >= 2, (mode, checked, gap, centre_x, centre_y, radius,
                      width, height)
    visible_gap = visible_ring_gap(canvas)
    assert visible_gap >= 2, (mode, checked, visible_gap, canvas.bbox(
        "slider_parts"), width, height)
    # The knob is entirely inside the track's outer outline.
    assert centre_x - radius >= 0, (mode, checked, centre_x, radius)
    assert centre_y - radius >= 0, (mode, checked, centre_y, radius)
    assert centre_x + radius <= width, (mode, checked, centre_x, radius, width)
    assert centre_y + radius <= height, (mode, checked, centre_y, radius, height)
    # The OFF switch must not keep the accent circle that CTk paints under the
    # full-height knob (progress_parts); it would show as a blue halo.
    assert canvas.itemcget("progress_parts", "state") == (
        "normal" if checked else "hidden"), (mode, checked)
    # No parent-background border ring (the v3-03 rule: border_width 0).
    assert not canvas.find_withtag("border_parts"), (mode, checked)
    expected = track_fill(canvas, checked)
    # ONE pixel outside the knob item's real bbox on each side: the visible ring.
    left, top, right, bottom = canvas.bbox("slider_parts")
    for x, y in ((left - 1, centre_y), (right + 1, centre_y),
                 (centre_x, top - 1), (centre_x, bottom + 1)):
        assert topmost_fill(canvas, x, y) == expected, (
            mode, checked, x, y, topmost_fill(canvas, x, y), expected)
    knob = tk_hex(switch, resolve(switch.cget("button_color"), mode))
    card = background_behind(switch, mode)
    assert contrast(knob, expected) >= 3.0, (
        mode, checked, knob, expected, contrast(knob, expected))
    assert card and contrast(expected, card) >= 3.0, (
        mode, checked, expected, card, contrast(expected, card))


def all_switches(window):
    switches = find_widgets(window.root, ctk.CTkSwitch)
    assert len(switches) == 3, switches
    return switches


# ---- the labelled REGRESSION ----------------------------------------------

def test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour(controller,
                                                              windows):
    """REGRESSION: V3_04_SWITCH_RING_REG -- light OFF knob edge gap is 0.

    Pre-fix a CTkSwitch knob is exactly `switch_height` tall (ctk_switch.py
    :209/:217 pass `_corner_radius` as the button's corner radius;
    draw_engine.py:996-997 put its centre at y=`button_corner_radius`), so with
    `border_width=0` the white knob's outer edge IS the track's cap: the light
    OFF gap measures 0 and the white knob touches the white card. The fix
    shrinks the aa-circle radius to `corner_radius - 3`, leaving a ring of track
    colour on all four sides in every theme and state.
    """
    window = windows(controller)
    try:
        switches = all_switches(window)
        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            for checked in (False, True):
                for switch in switches:
                    switch.select() if checked else switch.deselect()
                    window.root.update_idletasks()
                    assert_ring(switch, mode, checked)
    finally:
        ctk.set_appearance_mode("dark")


# ---- the ring follows every state path ------------------------------------

def test_the_ring_follows_select_deselect_and_a_theme_switch(controller,
                                                             windows):
    window = windows(controller)
    try:
        switches = all_switches(window)
        for switch in switches:
            switch.select()
            window.root.update_idletasks()
            assert_ring(switch, "light" if ctk.get_appearance_mode() == "Light"
                        else "dark", True)
            switch.deselect()
            window.root.update_idletasks()
            assert_ring(switch, "light" if ctk.get_appearance_mode() == "Light"
                        else "dark", False)
        for mode in ("light", "dark"):
            window.apply_theme(mode)
            window.root.update_idletasks()
            for switch in switches:
                for checked in (False, True):
                    switch.select() if checked else switch.deselect()
                    window.root.update_idletasks()
                    assert_ring(switch, mode, checked)
    finally:
        ctk.set_appearance_mode("dark")


def test_the_ring_survives_a_refused_sound_toggle_that_reverts(tmp_path, model,
                                                               windows):
    """A click that cannot be saved is put back: the knob returns to OFF."""
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        assert window.sound_switch.get() == 0
        window.sound_switch.toggle()          # the real click path
        window.drain()
        window.root.update_idletasks()
        assert window.sound_switch.get() == 0
        assert_ring(window.sound_switch, "light" if ctk.get_appearance_mode()
                    == "Light" else "dark", False)
    finally:
        app_helpers.close_controller(controller)


def test_hover_keeps_the_ring_and_the_knob_colour(controller, windows):
    window = windows(controller)
    try:
        window.apply_theme("light")
        window.root.update_idletasks()
        for switch in all_switches(window):
            switch.deselect()
            window.root.update_idletasks()
            switch._on_enter()
            window.root.update_idletasks()
            assert_ring(switch, "light", False)
            canvas = switch._canvas
            assert canvas.itemcget("slider_parts", "fill") == tk_hex(
                switch, resolve(switch.cget("button_hover_color"), "light"))
            switch._on_leave()
            window.root.update_idletasks()
            assert_ring(switch, "light", False)
    finally:
        ctk.set_appearance_mode("dark")


def test_the_ring_at_widget_scaling_125(controller, windows):
    """Scaled values only: the knob radius must stay a positive int and the
    ring >= 2 px at 125 % TOTAL widget scaling.

    `ScalingTracker.widget_scaling` multiplies the window's DPI factor
    (scaling_tracker.py:18-20), so the user value is derived from the DPI
    factor instead of assuming 100 %.
    """
    window = windows(controller)
    saved = ScalingTracker.widget_scaling
    try:
        for switch in all_switches(window):
            dpi = ScalingTracker.window_dpi_scaling_dict[
                ScalingTracker.get_window_root_of_widget(switch)]
            ScalingTracker.set_widget_scaling(1.25 / dpi)
            window.root.update_idletasks()
            assert ScalingTracker.get_widget_scaling(switch) == pytest.approx(
                1.25, abs=0.01)
            for checked in (False, True):
                switch.select() if checked else switch.deselect()
                window.root.update_idletasks()
                _x, _y, radius = knob_geometry(switch._canvas)
                assert float(radius).is_integer(), (radius,)
                assert int(radius) > 0, (radius,)
                assert_ring(switch, "light" if ctk.get_appearance_mode()
                            == "Light" else "dark", checked)
            ScalingTracker.set_widget_scaling(saved)
            window.root.update_idletasks()
    finally:
        ScalingTracker.set_widget_scaling(saved)
        window.root.update_idletasks()
        ctk.set_appearance_mode("dark")
