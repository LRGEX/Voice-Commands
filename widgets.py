"""The small design widgets the tabs share (v2-02 keycaps/chip, v2-03 the
hotkey recorder's pure Tk-event -> `keyboard` name mapping).

Every colour comes from ui_theme; nothing here reads app state, starts a thread
or touches Tk's event loop, so the window calls these on the main thread only.
The design source is design/ui-v2.html: `.kbd`/`.plus` (:90-91, keycaps) and
`.chip` (:124-127).

Keycap labels follow the design's own `pretty()` (:361): Ctrl/Alt/Shift/Win/
Space/Enter/Tab/Esc get their names, a single letter is uppercased and `f1`-`f12`
become `F1`-`F12`; anything else is shown as written.
"""

import sys
import tkinter

import customtkinter as ctk
from customtkinter.windows.widgets.core_rendering import CTkCanvas, DrawEngine
from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker

import ui_theme

# The design's pretty names (ui-v2.html:361, lowercase keys).
KEY_NAMES = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
             "space": "Space", "enter": "Enter", "tab": "Tab", "esc": "Esc"}

KBD_HEIGHT = 22          # design: .kbd height: 22px
KBD_RADIUS = 5           # design: .kbd border-radius: 5px
CHIP_HEIGHT = 20         # design: .chip 2px 8px padding at font-size 11
CHIP_RADIUS = 10
CHIP_FONT_SIZE = 11

# The design's .switch (design/ui-v2.html:66-70): a 3 px track-coloured gap
# between the knob and the track's edge. The knob is drawn by CTkSwitch as two
# anti-aliased font circles (`slider_oval_1_a`/`_b`, draw_engine.py:942-947);
# its radius must be reduced after every draw to make that gap.
SWITCH_KNOB_GAP = 3


class Switch(ctk.CTkSwitch):
    """A CTkSwitch whose knob is the design's inset knob (v3-04).

    MEASURED on customtkinter 6.0.0: `CTkSwitch._draw` passes
    `_corner_radius` as the knob's `button_corner_radius` (ctk_switch.py:209,
    :217), and `draw_engine.py:996-997` centres the two circle halves at
    y=`button_corner_radius`, so the knob is ALWAYS `switch_height` tall and
    `border_width` only shrinks `inner_parts` (the track), never the knob
    (ctk_switch.py:224-231). The knob is therefore shrunk here, after the
    base's draw, by setting the aa-circle radius through `CTkCanvas.coords`
    (ctk_canvas.py:82-95: the radius is the item's font size / 2).

    `_apply_widget_scaling` (scaling_base_class.py:65-72) keeps the radius an
    int, as CTkCanvas's radius->glyph table requires (ctk_canvas.py:65-72).
    Every path that changes the state or the appearance goes through `_draw`
    (ctk_switch.py:406-408 `set`, :419-422 `select`/`deselect`; theme and
    scaling: ctk_base_class.py:220-222), so the ring follows clicks,
    programmatic selects, reverts and a theme switch.

    The geometry assumes the design's track: `switch_height == 2 *
    corner_radius` (44 x 24, r12 here). With `border_width=0` the canvas IS
    the track's outer outline.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        assert self._switch_height == 2 * self._corner_radius, (
            "the inset knob assumes switch_height == 2 * corner_radius")

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        radius = self._apply_widget_scaling(
            self._corner_radius - SWITCH_KNOB_GAP)
        for tag in ("slider_oval_1_a", "slider_oval_1_b"):
            coords = self._canvas.coords(tag)
            self._canvas.coords(tag, coords[0], coords[1], radius)
        # In the OFF state CTk still paints the full accent circle under the
        # knob (`progress_parts`); the full-height knob used to hide it. With
        # the smaller knob it would show as a blue halo, so it follows the
        # checked state. Only the item's `state` changes, never its fill, so
        # CTk's colour invariant (ctk_switch.py:222) still holds.
        self._canvas.itemconfig(
            "progress_parts", state="normal" if self._check_state else "hidden")


def pretty_key(key):
    """The keycap label for one part of a hotkey ("c" -> "C", "f1" -> "F1")."""
    name = str(key).strip()
    lower = name.lower()
    if lower in KEY_NAMES:
        return KEY_NAMES[lower]
    if len(name) == 1:
        return name.upper()
    if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
        return "F" + lower[1:]
    return name


def hotkey_label(hotkey):
    """The keycap labels of a whole hotkey, without the "+" separators."""
    return [pretty_key(part) for part in str(hotkey).split("+") if part.strip()]


def keycaps(parent, hotkey):
    """A frame of keycap labels for one hotkey ("alt+c" -> Alt + C).

    One shared CTkFont for every cap (a font per label would be 2 Tk objects per
    key); the CTkLabel pads its text by min(corner_radius, height/2) -- 5 px here,
    so a cap is slightly narrower than the design's `padding: 0 7px`
    (ctk_label.py `_create_grid`: `padx=min(corner_radius, round(height / 2))`).
    """
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    font = ui_theme.font(12, "bold")          # design: 11.5px semibold
    column = 0
    for index, part in enumerate(str(hotkey).split("+")):
        if part.strip() == "":
            continue
        if column:
            ctk.CTkLabel(frame, text="+", font=ui_theme.font(11),
                         text_color=ui_theme.FAINT).grid(row=0, column=column,
                                                         padx=2)
            column += 1
        ctk.CTkLabel(frame, text=pretty_key(part), height=KBD_HEIGHT,
                     corner_radius=KBD_RADIUS,
                     fg_color=ui_theme.SURFACE_2, text_color=ui_theme.TEXT,
                     border_width=1, border_color=ui_theme.BORDER,
                     font=font).grid(row=0, column=column)
        column += 1
    return frame


def keycap_texts(frame):
    """The keycap labels a `keycaps()` frame holds, without the "+" separators."""
    return [child.cget("text") for child in frame.winfo_children()
            if child.cget("text") != "+"]


# ---- the hotkey recorder's key mapping (v2-03) ----------------------------
# MEASURED on this PC (Python 3.12, Tk 8.6, Windows 11): a real Ctrl press sets
# state bit 0x4, Shift 0x1 and Alt 0x20000 (tkWinX.c:1378 ALT_MASK;
# tkInt.h:1020 `#define ALT_MASK (AnyModifier<<2)`, AnyModifier 1<<15).
MOD_CTRL = 0x4
MOD_SHIFT = 0x1
MOD_ALT = 0x20000

# Key presses Tk reports as a named keysym with no printable character. The
# values are the `keyboard` package's own key names (installed 0.13.5,
# keyboard/__init__.py `key_to_scan_codes` :298). F1-F12 are matched by shape.
NAMED_KEYSYMS = {"space": "space", "Return": "enter", "KP_Enter": "enter",
                 "Tab": "tab", "Left": "left", "Right": "right",
                 "Up": "up", "Down": "down", "Home": "home", "End": "end",
                 "Prior": "page up", "Next": "page down",
                 "Insert": "insert", "Delete": "delete",
                 "BackSpace": "backspace", "Pause": "pause",
                 "Scroll_Lock": "scroll lock"}

# Win32 Virtual-Key codes. Tk on Windows puts the Win32 VK in `event.keycode`,
# which is layout-independent (a real Tk 8.6 `event_generate` round trip:
# A=0x41, 0=0x30, minus=0xBD, F13=0x7C, Pause=0x13, Scroll_Lock=0x91,
# Control_L=0x11, Win_L=0x5B).
# https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
VK_NAMES = {
    0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x13: "pause",
    0x20: "space", 0x21: "page up", 0x22: "page down", 0x23: "end",
    0x24: "home", 0x25: "left", 0x26: "up", 0x27: "right",
    0x28: "down", 0x2D: "insert", 0x2E: "delete", 0x91: "scroll lock",
    # The explicit US-layout OEM table (MapVirtualKeyW(0xDF, MAPVK_VK_TO_CHAR)
    # is 0, so the API alone cannot name every OEM key; measured).
    0xBA: ";", 0xBB: "=", 0xBC: "comma", 0xBD: "-", 0xBE: ".",
    0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]",
    0xDE: "'", 0xE2: "\\",
}
for _vk in range(0x41, 0x5B):
    VK_NAMES[_vk] = chr(_vk).lower()
for _vk in range(0x30, 0x3A):
    VK_NAMES[_vk] = chr(_vk)
for _vk in range(0x70, 0x88):
    VK_NAMES[_vk] = "f" + str(_vk - 0x6F)

# A press of one of these changes no value: the recorder keeps waiting.
MODIFIER_KEYSYMS = frozenset({
    "Control_L", "Control_R", "Alt_L", "Alt_R", "Shift_L", "Shift_R",
    "Super_L", "Super_R", "Win_L", "Win_R", "Meta_L", "Meta_R",
    "Caps_Lock", "Num_Lock", "ISO_Level3_Shift"})

# Win32 modifier VKs: Shift (0x10, left 0xA0, right 0xA1), Ctrl (0x11, 0xA2,
# 0xA3), Alt (0x12, 0xA4, 0xA5) and Win (left 0x5B, right 0x5C).
MODIFIER_VKS = frozenset({0x10, 0xA0, 0xA1, 0x11, 0xA2, 0xA3,
                          0x12, 0xA4, 0xA5, 0x5B, 0x5C})


def _vk_int(keycode):
    """`event.keycode` as an int, or 0 when Tk did not provide one."""
    try:
        return int(keycode)
    except (TypeError, ValueError):
        return 0


def vk_key_name(keycode):
    """The `keyboard` name for a Win32 virtual-key code, or None."""
    return VK_NAMES.get(_vk_int(keycode))


def is_modifier_key(keysym, keycode=0):
    """Is this KeyPress only a modifier (so the recorder keeps waiting)?"""
    return _vk_int(keycode) in MODIFIER_VKS or keysym in MODIFIER_KEYSYMS


def key_name(keysym, char):
    """The `keyboard` name for one Tk KeyPress, or None if it cannot be named.

    A named key wins over `ev.char`: a real Space press carries keysym 'space'
    AND char ' ' (measured), and its `keyboard` name is 'space', never ' '.
    Printable keys then come from `ev.char` when Tk set it (measured: a
    punctuation key reports keysym 'minus' with char '-'), and from a
    single-character keysym otherwise (a generated KeyPress has an empty char,
    and Shift+K reports keysym 'K').
    """
    if keysym in NAMED_KEYSYMS:
        return NAMED_KEYSYMS[keysym]
    if char and len(char) == 1 and char.isprintable():
        return char.lower() if char.isascii() and char.isalpha() else char
    if len(keysym) == 1 and keysym.isprintable():
        return keysym.lower() if keysym.isalpha() else keysym
    lower = keysym.lower()
    if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
        if 1 <= int(lower[1:]) <= 24:
            return lower
    return None


def win32_pressed_modifiers():
    """The modifiers currently down, from Win32 `GetKeyState`, never raises.

    `GetKeyState` reflects the keyboard state of the message being handled, so
    it is read on the Tk (window-owning) thread only.
    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate
    """
    try:
        import ctypes

        user32 = ctypes.windll.user32
        user32.GetKeyState.argtypes = [ctypes.c_int]
        user32.GetKeyState.restype = ctypes.c_short
        pressed = []
        for name, vks in (("ctrl", (0x11, 0xA2, 0xA3)),
                          ("alt", (0x12, 0xA4, 0xA5)),
                          ("shift", (0x10, 0xA0, 0xA1)),
                          ("win", (0x5B, 0x5C))):
            if any(user32.GetKeyState(vk) & 0x8000 for vk in vks):
                pressed.append(name)
        return tuple(pressed)
    except Exception:                      # noqa: BLE001 - never break recording
        return ()


def hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None):
    """A `keyboard` hotkey string for one Tk KeyPress, or None.

    The Win32 VK (`keycode`) names the key first, because it is independent of
    the active keyboard layout; the Tk text is the fallback for a synthetic
    event without one. The design's modifier order (ctrl, alt, shift, win) then
    the one key; `pressed_modifiers` adds what `state` cannot carry (Win, and a
    modifier Tk has already released). None means "this press names no key":
    Esc and a modifier-only press are handled by the caller, any other None is
    a key neither source can name.
    """
    key = vk_key_name(keycode) if _vk_int(keycode) > 0 else None
    if key is None:
        key = key_name(keysym, char)
    if key is None:
        return None
    try:
        bits = int(state)
    except (TypeError, ValueError):
        bits = 0
    held = set()
    if bits & MOD_CTRL:
        held.add("ctrl")
    if bits & MOD_ALT:
        held.add("alt")
    if bits & MOD_SHIFT:
        held.add("shift")
    for name in pressed_modifiers or ():
        name = str(name).lower()
        if name in ("ctrl", "alt", "shift", "win"):
            held.add(name)
    parts = [name for name in ("ctrl", "alt", "shift", "win") if name in held]
    parts.append(key)
    return "+".join(parts)


def chip(parent, text, token):
    """A chip label in `token`'s colour over its 14 % tint (design .chip).

    token: "ok" (fired), "warn" (cooldown) or "bad" (low confidence).
    """
    return ctk.CTkLabel(parent, text=text, height=CHIP_HEIGHT,
                        corner_radius=CHIP_RADIUS,
                        fg_color=ui_theme.CHIP_BG[token],
                        text_color=ui_theme.TEXT_TOKENS[token],
                        font=ui_theme.font(11, "bold"))


class Chip:
    """A Recent row's `.chip` on ONE Tk canvas (v3-03).

    A `CTkLabel` costs 5 Tk windows and 5 appearance observers; this costs ONE
    window and none, because plain Tk widgets get no AppearanceModeTracker
    callback (customtkinter/windows/widgets/appearance_mode/
    appearance_mode_base_class.py:25-27) and the window recolours it itself.
    The rounded rect is CTk's own anti-aliased painter, never a smoothed
    polygon (`DrawEngine.draw_rounded_rect_with_border`, draw_engine.py:97-131
    -> `__draw_rounded_rect_with_border_font_shapes` :187).

    The geometry is CTkLabel's: `_draw()` scales the width, height and the
    corner radius (`_apply_widget_scaling`, scaling_base_class.py:65) and
    `_create_grid` pads the text by `min(corner_radius, height / 2)` (:169).
    `ScalingTracker.get_widget_scaling` is the same factor CTk applies
    (scaling_tracker.py:20-23); the font is `CTkFont.create_scaled_tuple`
    (ctk_font.py:60-62), so text and chip match a CTkLabel pixel for pixel.
    """

    def __init__(self, parent):
        self.canvas = CTkCanvas(parent, highlightthickness=0, borderwidth=0)
        self._engine = DrawEngine(self.canvas)
        self._font = ui_theme.font(CHIP_FONT_SIZE, "bold")
        self._text = ""
        self._token = "ok"
        self._surface = "#ffffff"

    def configure(self, text=None, token=None, surface=None):
        """Set any of text / outcome token / card colour and redraw."""
        if text is not None:
            self._text = str(text)
        if token is not None:
            self._token = token
        if surface is not None:
            self._surface = surface
        self._draw()

    def recolour(self, token, surface):
        """An appearance change only: same text and geometry, new fills.

        `_draw` measures the text and repaints the rounded rect, which an
        appearance flip never changes; this is the cheap path so 20 rows cost
        a handful of itemconfigs, not 20 shape redraws.
        """
        self._token = token
        self._surface = surface
        index = 0 if ctk.get_appearance_mode() == "Light" else 1
        fill = ui_theme.CHIP_BG[token][index]
        self.canvas.configure(bg=surface)
        self.canvas.itemconfig("inner_parts", fill=fill, outline=fill)
        self.canvas.itemconfig("chip_text",
                               fill=ui_theme.TEXT_TOKENS[token][index])

    def _draw(self):
        scale = ScalingTracker.get_widget_scaling(self.canvas)
        font = self._font.create_scaled_tuple(scale)
        text_width = int(self.canvas.tk.call("font", "measure", font,
                                             self._text))
        pad = int(min(CHIP_RADIUS, CHIP_HEIGHT / 2) * scale)
        width = text_width + 2 * pad
        height = int(CHIP_HEIGHT * scale)
        self.canvas.configure(width=width, height=height, bg=self._surface)
        # CTkLabel._draw() also scales `_current_width`, which for an auto-width
        # label is already the scaled text width: its rect ends 2 px before the
        # canvas (measured on this PC: 116 of the 118 px canvas). Draw the same
        # width so the corner caps look identical at any scaling.
        self._engine.draw_rounded_rect_with_border(
            int(int(width / scale) * scale), height,
            int(CHIP_RADIUS * scale), 0)
        fill = ui_theme.CHIP_BG[self._token][
            0 if ctk.get_appearance_mode() == "Light" else 1]
        self.canvas.itemconfig("inner_parts", fill=fill, outline=fill)
        colour = ui_theme.TEXT_TOKENS[self._token][
            0 if ctk.get_appearance_mode() == "Light" else 1]
        if not self.canvas.find_withtag("chip_text"):
            self.canvas.create_text(0, 0, text=self._text, anchor="center",
                                    font=font, tags=("chip_text",))
        self.canvas.itemconfig("chip_text", text=self._text, font=font,
                               fill=colour)
        self.canvas.coords("chip_text", width / 2, height / 2)
        self.canvas.tag_raise("chip_text")


class SelectedTextSegmented(ctk.CTkSegmentedButton):
    """A segmented control whose SELECTED segment reads by text, not by fill.

    v3-32 (F19, F37): the tab rail and the Appearance selector painted every
    segment in MUTED, so selection showed only through the selected segment's
    fill -- 1.22:1 (light) / 1.27:1 (dark) against the rail, far below WCAG's
    3:1 for a non-text cue. The design (design/ui-v3-refine.html:72,200) locks
    `color: var(--text); font-weight: 600`, so the selected segment gets TEXT and
    bold (CTkFont has only normal/bold, font/ctk_font.py:30) and the others keep
    the `text_color` this widget was built with (MUTED).

    CustomTkinter 6.0.0 gives a CTkSegmentedButton ONE `text_color` for every
    segment (`ctk_segmented_button.py:57`, handed to each CTkButton in
    `_create_button` :176), so the state must be written per button. The only
    two places that change a segment's fill are
    `_unselect_button_by_value` (:153) and `_select_button_by_value` (:158);
    overriding them covers every path: the build, a click/`set()`
    (`set` -> `_select_button_by_value` :378), an appearance switch (CTk
    resolves the tuple on its own) and `configure(values=...)`, which destroys
    and re-creates every segment and then re-selects the current value
    (:298-318). A repeated `set()` of the same value early-returns (:377-379)
    without touching the already-painted state.

    The drawn colour is read through the CTkButton's own text label
    (`_text_label`, `ctk_button.py:74,225,242`); the overrides are pinned by
    tests/test_v36_contrast.py, so a customtkinter upgrade that renames them
    fails loudly instead of silently losing the cue.
    """

    def __init__(self, *args, **kwargs):
        self._bold_font = None
        # v3-34 (F5): the window's focus rings, so a rebuilt segment keeps its
        # Tab reachability and its focus ring.
        self.focus_rings = None
        super().__init__(*args, **kwargs)

    def _create_button(self, index: int, value: str):
        """One segment; `configure(values=...)` rebuilds every one of them."""
        button = super()._create_button(index, value)
        if self.focus_rings is not None:
            self.focus_rings.register(button)
        return button

    def _selected_font(self):
        """The selected segment's font: the widget's own, in bold."""
        if self._bold_font is None:
            self._bold_font = (ui_theme.font(self._font.cget("size"), "bold")
                               if isinstance(self._font, ctk.CTkFont)
                               else self._font)
        return self._bold_font

    def _paint_text(self, value, selected):
        """Point one segment's drawn text at TEXT/bold or the idle MUTED."""
        button = self._buttons_dict.get(value)
        if button is None:
            return
        button.configure(
            text_color=ui_theme.TEXT if selected else self._sb_text_color,
            font=self._selected_font() if selected else self._font)

    def _select_button_by_value(self, value: str):
        super()._select_button_by_value(value)
        self._paint_text(value, True)

    def _unselect_button_by_value(self, value: str):
        super()._unselect_button_by_value(value)
        self._paint_text(value, False)


# A Windows wheel notch reports delta 120; CustomTkinter's own handler turns it
# into `-int(delta / 6)` = 20 px because it pins `yscrollincrement=1`
# (customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278). Windows moves
# three lines per notch; 48 px keeps CTk's canvas and only widens that step.
# Measured on the 1606 px Recent list: 20 px/notch = 50 notches, 48 px = 21.
SCROLL_STEP_PX = 48


class ScrollFrame(ctk.CTkScrollableFrame):
    """A CTkScrollableFrame whose Windows wheel step is an OS-like 3 lines."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # v3-03: CTkScrollableFrame hands the scrollbar the BOUND canvas.yview
        # (ctk_scrollable_frame.py:60-62) and CTkScrollbar issues one `moveto`
        # per motion event (ctk_scrollbar.py:260-262). A Tk canvas moves its
        # drawn content at once but its embedded window items only on the next
        # idle pass, so a fast drag paints the rows at their OLD offsets
        # (measured: 482 px of lag, exactly the scroll distance). Flush the
        # window items inside every scroll command. Measured drag frame
        # 12.8 -> 5.4 ms; the positions are unchanged.
        self._scrollbar.configure(command=self._scroll_command)
        # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
        # `int(delta / 6)` throws those away entirely.
        self._wheel_remainder = 0
        # v3-33 (F13): CTk grids the scrollbar unconditionally and starts it at
        # `_start_value=0/_end_value=1` (ctk_scrollable_frame.py:128,
        # ctk_scrollbar.py:63-64), so a list that FITS still shows a full-height
        # thumb and always loses the 20 px gutter. The canvas' yscrollcommand
        # already carries `first`/`last`: hide the bar while they span the whole
        # content and show it as soon as they do not (resize, cards added or
        # removed, theme switch). CTk's initial state is the gridded one.
        self._scrollbar_shown = True
        if self._orientation == "horizontal":
            self._parent_canvas.configure(xscrollcommand=self._sync_scrollbar)
        else:
            self._parent_canvas.configure(yscrollcommand=self._sync_scrollbar)

    def _scroll_command(self, *args):
        """Move the canvas, then settle its window items in the SAME pass."""
        self._parent_canvas.yview(*args)
        self._parent_canvas.update_idletasks()

    def _sync_scrollbar(self, first, last):
        """The canvas' own scroll callback: set the thumb, show the bar if needed."""
        self._scrollbar.set(first, last)
        try:
            fits = float(first) <= 0.0 and float(last) >= 1.0
        except (TypeError, ValueError):
            return                       # not a fraction: leave the bar alone
        show = not fits
        if show == self._scrollbar_shown:
            return                       # only on a change: a scroll is free
        self._scrollbar_shown = show
        if show:
            self._scrollbar.grid()
        else:
            self._scrollbar.grid_remove()

    def _mouse_wheel_all(self, event):
        if not sys.platform.startswith("win"):
            super()._mouse_wheel_all(event)
            return
        if not self._check_if_valid_scroll(event.widget):
            return
        # Keep the part of a notch that is not yet a whole pixel step, and start
        # a new direction from zero so a leftover never reverses the first notch.
        if self._wheel_remainder and (event.delta > 0) != (self._wheel_remainder > 0):
            self._wheel_remainder = 0
        self._wheel_remainder += event.delta
        step = -int(self._wheel_remainder / 120 * SCROLL_STEP_PX)
        if not step:
            return
        self._wheel_remainder -= -step * 120 / SCROLL_STEP_PX
        canvas = self._parent_canvas
        if self._shift_pressed:
            if canvas.xview() != (0.0, 1.0):
                canvas.xview("scroll", step, "units")
                canvas.update_idletasks()
        elif canvas.yview() != (0.0, 1.0):
            self._scroll_command("scroll", step, "units")


# ---- icon-only controls: one hover tooltip (v3-35, F34) ------------------
TOOLTIP_DELAY_MS = 500        # hover this long before the hint appears
TOOLTIP_OFFSET = 6            # px between the control and the hint


def resolve_colour(colour, mode=None):
    """The real colour a `(light, dark)` token takes in `mode` (plain Tk)."""
    if not isinstance(colour, (tuple, list)):
        return colour
    mode = str(mode or ctk.get_appearance_mode()).lower()
    return colour[0] if mode == "light" else colour[1]


def pointer_inside(widget, x_root, y_root):
    """Is the pointer over `widget` or one of its descendants?

    MEASURED (customtkinter 6.0.0): `CTkButton.bind()` binds the canvas AND
    `_text_label`/`_image_label` (ctk_button.py:572-581), so ONE hover fires
    <Enter>/<Leave> once per part -- a per-event toggle would flicker. The
    tooltip and the Delete hover ask this instead; only a real exit counts.
    """
    target = widget.winfo_containing(x_root, y_root)
    while target is not None:
        if target is widget:
            return True
        target = getattr(target, "master", None)
    return False


class Tooltip:
    """A small themed hint for an icon-only control (v3-35, F34).

    It appears after `delay` ms of hovering (`after`, cancelled on any exit),
    never takes the focus (`overrideredirect` + no `focus_force`, so the
    keyboard stays where the user left it) and is a plain `tkinter.Toplevel`,
    so it costs one widget and no CTk appearance subscriber. It is destroyed
    on leave, on a click and when the control or its window goes away
    (`<Destroy>`, `<Unmap>`), so nothing is left behind on a shared root.
    """

    DELAY_MS = TOOLTIP_DELAY_MS

    def __init__(self, widget, text, delay=TOOLTIP_DELAY_MS):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._job = None
        self._window = None
        for sequence in ("<Enter>", "<Leave>", "<ButtonPress>",
                         "<Destroy>", "<Unmap>"):
            widget.bind(sequence, self._on_event, add="+")

    def _on_event(self, event):
        kind = str(event.type)
        if kind == "Enter":
            self._schedule()
        elif kind == "Leave":
            self._cancel()
            if not pointer_inside(self.widget, event.x_root, event.y_root):
                self.hide()
        else:                    # a click, the destroy, the window hiding
            self.hide()

    def _schedule(self):
        if self._window is not None:
            return
        self._cancel()
        self._job = self.widget.after(self.delay, self.show)

    def _cancel(self):
        if self._job is None:
            return
        try:
            self.widget.after_cancel(self._job)
        except tkinter.TclError:
            pass
        self._job = None

    def show(self):
        """Map the hint under its control; it never takes the focus."""
        self._job = None
        if self._window is not None:
            return
        try:
            if not self.widget.winfo_exists():
                return
            window = tkinter.Toplevel(self.widget)
            window.overrideredirect(True)
            try:
                window.attributes("-topmost", True)
            except tkinter.TclError:
                pass
            hint = tkinter.Label(
                window, text=self.text, justify="left", anchor="w",
                bg=resolve_colour(ui_theme.SURFACE_3),
                fg=resolve_colour(ui_theme.TEXT),
                font=(ui_theme.family(self.widget), 9),
                borderwidth=0, highlightthickness=1,
                highlightbackground=resolve_colour(ui_theme.BORDER),
                padx=8, pady=3)
            hint.pack()
            window.update_idletasks()
            x = (self.widget.winfo_rootx()
                 + (self.widget.winfo_width() - window.winfo_reqwidth()) // 2)
            y = (self.widget.winfo_rooty() + self.widget.winfo_height()
                 + TOOLTIP_OFFSET)
            window.geometry(f"+{max(0, x)}+{max(0, y)}")
        except tkinter.TclError:
            return
        self._window = window

    def hide(self):
        """Cancel the pending hover and destroy the hint (idempotent)."""
        self._cancel()
        window, self._window = self._window, None
        if window is None:
            return
        try:
            window.destroy()
        except tkinter.TclError:
            pass


# ---- keyboard focus (v3-34, F5): a 2 px ACCENT ring on every control ------
FOCUS_RING_WIDTH = 2          # the item's 2 px focus indicator

# The CTk controls a Tab pass must reach. A CTkSegmentedButton is a FRAME whose
# segments are CTkButtons (ctk_segmented_button.py:176), so the tree walk finds
# them; a recorder field is a CTkFrame and is registered explicitly.
FOCUSABLE_TYPES = (ctk.CTkButton, ctk.CTkEntry, ctk.CTkCheckBox, ctk.CTkSlider,
                   ctk.CTkSwitch, ctk.CTkOptionMenu)


def focus_target(widget):
    """The inner Tk widget Tab must reach to focus one CTk control, or None.

    MEASURED (customtkinter 6.0.0): `tk::FocusOK` returns 0 the moment a
    widget's `-takefocus` is 0, BEFORE any binding check
    (tcl/tk8.6/focus.tcl:129-136), and every CTk control leaves `-takefocus 0`
    on its outer frame, so Tab only ever reached a CTkEntry's inner entry (it
    has class key bindings). The one inner widget a key really lands in is
    `_entry` (ctk_entry.py:84), `_text_label` (ctk_button.py:225,
    ctk_checkbox.py, ctk_optionmenu.py:104) or `_canvas` (ctk_slider.py,
    ctk_switch.py). A CTkFrame IS a tkinter.Frame (ctk_frame.py:23), so a
    recorder field takes the focus itself.
    """
    if isinstance(widget, ctk.CTkEntry):
        return getattr(widget, "_entry", None)
    if isinstance(widget, (ctk.CTkButton, ctk.CTkCheckBox, ctk.CTkOptionMenu)):
        return getattr(widget, "_text_label", None)
    if isinstance(widget, (ctk.CTkSlider, ctk.CTkSwitch)):
        return getattr(widget, "_canvas", None)
    if isinstance(widget, ctk.CTkFrame):
        return widget
    return None


class FocusRings:
    """One root-level <FocusIn>/<FocusOut> dispatcher that draws the ring.

    MEASURED on a mapped root: a root-level <FocusIn>/<FocusOut> bound with
    `add="+"` sees every focus change in the window (inner entries, button text
    labels, recorder frames) and keeps CTk's own handler (ctk_tk.py:81); a
    binding installed through CTkFrame/CTkButton.bind lands on the internal
    `_canvas`/label and never sees the frame's own focus event.

    The ring is `border_width=2` + `border_color=ACCENT`, which
    CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/CTkSwitch all accept and
    draw as their border (`_draw` -> draw_engine border parts); the exact
    baseline is restored on focus out. CTkOptionMenu and CTkSegmentedButton
    refuse `border_color` (ValueError, measured), so an option menu's ring is
    drawn on a CARRIER: the frame that encloses it.
    """

    def __init__(self, root):
        self.root = root
        self._targets = {}       # str(inner widget): (inner, carrier, baseline)
        self._focused = None
        self._closed = False
        # add="+": CTk's own root handler must keep running (ctk_tk.py:81).
        self._in_binding = root.bind("<FocusIn>", self._on_focus_in, add="+")
        self._out_binding = root.bind("<FocusOut>", self._on_focus_out, add="+")

    # ---- registration ----------------------------------------------------
    def register(self, widget, carrier=None):
        """Make one CTk control Tab-reachable and give it a focus ring."""
        if self._closed or widget is None:
            return None
        target = focus_target(widget)
        if target is None:
            return None
        key = str(target)
        known = self._targets.get(key)
        if known is not None and known[0] is target:
            return target
        carrier = widget if carrier is None else carrier
        try:
            if isinstance(target, ctk.CTkFrame):
                # A CTkFrame passes only `cursor` on to tkinter.Frame
                # (ctk_base_class.py:28), so the recorder frames' own Tk option
                # is set through the base class.
                tkinter.Frame.configure(target, takefocus=1)
            else:
                target.configure(takefocus=1)
            baseline = (carrier.cget("border_width"),
                        carrier.cget("border_color"))
        except (tkinter.TclError, ValueError):
            return None
        self._targets[key] = (target, carrier, baseline)
        return target

    def register_tree(self, widget):
        """Register every CTk control under `widget` (a rebuild re-runs it)."""
        if self._closed:
            return
        for child in widget.winfo_children():
            if isinstance(child, FOCUSABLE_TYPES):
                self.register(child)
            self.register_tree(child)

    # ---- the dispatcher --------------------------------------------------
    def _entry_for(self, event):
        """The registration this focus event belongs to (a stale path is not).

        Tk reuses a widget path once the widget is destroyed, so the OBJECT is
        compared too: a rebuilt control never inherits the old one's baseline.
        """
        entry = self._targets.get(str(event.widget))
        if entry is None or entry[0] is not event.widget:
            return None
        try:
            if not entry[0].winfo_exists():
                return None
        except tkinter.TclError:
            return None
        return entry

    @staticmethod
    def _paint(entry, border_width, border_color):
        try:
            entry[1].configure(border_width=border_width,
                               border_color=border_color)
        except (tkinter.TclError, ValueError):
            pass                     # a destroyed carrier has no ring to clear

    def _on_focus_in(self, event):
        entry = self._entry_for(event)
        if entry is None:
            return None
        self._paint(entry, FOCUS_RING_WIDTH, ui_theme.ACCENT)
        self._focused = entry
        return None

    def _on_focus_out(self, event):
        entry = self._entry_for(event)
        if entry is None:
            return None
        self._paint(entry, *entry[2])
        if self._focused is entry:
            self._focused = None
        return None

    def unbind(self):
        """Remove this window's two root bindings (a shared root outlives it)."""
        if self._closed:
            return
        self._closed = True
        self._targets = {}
        self._focused = None
        for sequence, binding in (("<FocusIn>", self._in_binding),
                                  ("<FocusOut>", self._out_binding)):
            if not binding:
                continue
            try:
                self.root.unbind(sequence, binding)
            except tkinter.TclError:
                pass
