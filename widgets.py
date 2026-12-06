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

import customtkinter as ctk

import ui_theme

# The design's pretty names (ui-v2.html:361, lowercase keys).
KEY_NAMES = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
             "space": "Space", "enter": "Enter", "tab": "Tab", "esc": "Esc"}

KBD_HEIGHT = 22          # design: .kbd height: 22px
KBD_RADIUS = 5           # design: .kbd border-radius: 5px
CHIP_HEIGHT = 20         # design: .chip 2px 8px padding at font-size 11
CHIP_RADIUS = 10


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
                 "BackSpace": "backspace"}

# A press of one of these changes no value: the recorder keeps waiting.
MODIFIER_KEYSYMS = frozenset({
    "Control_L", "Control_R", "Alt_L", "Alt_R", "Shift_L", "Shift_R",
    "Super_L", "Super_R", "Win_L", "Win_R", "Meta_L", "Meta_R",
    "Caps_Lock", "Num_Lock", "ISO_Level3_Shift"})


def is_modifier_key(keysym):
    """Is this KeyPress only a modifier (so the recorder keeps waiting)?"""
    return keysym in MODIFIER_KEYSYMS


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
        if 1 <= int(lower[1:]) <= 12:
            return lower
    return None


def hotkey_from_event(keysym, char, state):
    """A `keyboard` hotkey string for one Tk KeyPress, or None.

    The design's modifier order (ctrl, alt, shift) then the one key. None means
    "this press names no key": Esc and a modifier-only press are handled by the
    caller, any other None is a key Tk cannot name.
    """
    key = key_name(keysym, char)
    if key is None:
        return None
    parts = []
    if state & MOD_CTRL:
        parts.append("ctrl")
    if state & MOD_ALT:
        parts.append("alt")
    if state & MOD_SHIFT:
        parts.append("shift")
    parts.append(key)
    return "+".join(parts)


def chip(parent, text, token):
    """A chip label in `token`'s colour over its 14 % tint (design .chip).

    token: "ok" (fired), "warn" (cooldown) or "bad" (low confidence).
    """
    return ctk.CTkLabel(parent, text=text, height=CHIP_HEIGHT,
                        corner_radius=CHIP_RADIUS,
                        fg_color=ui_theme.CHIP_BG[token],
                        text_color=ui_theme.TOKENS[token],
                        font=ui_theme.font(11, "bold"))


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
        # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
        # `int(delta / 6)` throws those away entirely.
        self._wheel_remainder = 0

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
        elif canvas.yview() != (0.0, 1.0):
            canvas.yview("scroll", step, "units")
