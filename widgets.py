"""The small design widgets the tabs share (v2-02): keycaps and a chip.

Every colour comes from ui_theme; nothing here reads app state, starts a thread
or touches Tk's event loop, so the window calls these on the main thread only.
The design source is design/ui-v2.html: `.kbd`/`.plus` (:90-91, keycaps) and
`.chip` (:124-127).

Keycap labels follow the design's own `pretty()` (:361): Ctrl/Alt/Shift/Win/
Space/Enter/Tab/Esc get their names, a single letter is uppercased and `f1`-`f12`
become `F1`-`F12`; anything else is shown as written.
"""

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


def chip(parent, text, token):
    """A chip label in `token`'s colour over its 14 % tint (design .chip).

    token: "ok" (fired), "warn" (cooldown) or "bad" (low confidence).
    """
    return ctk.CTkLabel(parent, text=text, height=CHIP_HEIGHT,
                        corner_radius=CHIP_RADIUS,
                        fg_color=ui_theme.CHIP_BG[token],
                        text_color=ui_theme.TOKENS[token],
                        font=ui_theme.font(11, "bold"))
