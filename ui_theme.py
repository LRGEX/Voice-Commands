"""
The v2 design tokens in ONE place: every widget reads its colours, radii and
fonts from here.

Source: design/ui-v2.html (approved by the user, ledger I13). Its `:root` block is
the dark theme and its `:root.light` block the light one; a CustomTkinter colour
accepts the `(light, dark)` tuple below and repaints itself when the appearance
mode changes (customtkinter/windows/widgets/ctk_base_class.py resolves a tuple
through AppearanceModeTracker on every draw). `:root.light` only redefines the
surface colours, so the accents keep the dark values in both modes.

Radii: `.window`/`.card`/`.tabs` use 10 px, `.input`/`.btn`/`.seg` 7 px.
Type: `--font` is "Segoe UI Variable Text" with a "Segoe UI" fallback; body 13,
`h1` 17, `.sub` 12, `.label` 11 bold uppercase.

The orb tints are `color-mix(in srgb, <state> 16%, transparent)` over the window
colour, precomputed with the same arithmetic the browser does
(0.16 * state + 0.84 * win, per channel): measured #d7f0e5/#1a332b (ok),
#f5ecdb/#383021 (warn), #f5dee0/#382226 (bad) as (light, dark).
"""

import tkinter
import tkinter.font

import customtkinter as ctk

# (light, dark): the order CustomTkinter's colour tuples use.
WIN = ("#f6f7f9", "#15171c")
SURFACE = ("#ffffff", "#1c1f26")
SURFACE_2 = ("#f0f2f5", "#242832")
SURFACE_3 = ("#e6e9ee", "#2c313c")
BORDER = ("#dde1e7", "#2f3440")
TEXT = ("#1b1e24", "#e9ebf0")
MUTED = ("#5d6573", "#9ba2ae")
FAINT = ("#8a919c", "#6b7280")
ACCENT = ("#4c9eff", "#4c9eff")
ACCENT_2 = ("#3a86e8", "#3a86e8")
OK = ("#35c97a", "#35c97a")
WARN = ("#f2b13e", "#f2b13e")
BAD = ("#ef5d5d", "#ef5d5d")

# color-mix(state 16%, transparent) over win, per appearance mode.
ORB_OK = ("#d7f0e5", "#1a332b")
ORB_WARN = ("#f5ecdb", "#383021")
ORB_BAD = ("#f5dee0", "#382226")

# The design's card/tab radius and the smaller input/button one.
RADIUS = 10
RADIUS_S = 7

FONT_FAMILY = "Segoe UI Variable Text"
FONT_FALLBACK = "Segoe UI"
FONT_BASE = 13
FONT_H1 = 17
FONT_SUB = 12
FONT_LABEL = 11

TOKENS = {"win": WIN, "surface": SURFACE, "surface-2": SURFACE_2,
          "surface-3": SURFACE_3, "border": BORDER, "text": TEXT,
          "muted": MUTED, "faint": FAINT, "accent": ACCENT,
          "accent-2": ACCENT_2, "ok": OK, "warn": WARN, "bad": BAD}

_family = None


def family(root=None):
    """The design family when Tk can see it installed, else its fallback.

    `tkinter.font.families(root)` asks Tk for the list, so it needs a live root
    (tkinter.font.families calls tkinter._get_default_root and raises
    RuntimeError when there is none --
    https://docs.python.org/3/library/tkinter.font.html#tkinter.font.families).
    window.py imports this before it creates a root, so a call that finds no root
    answers with the fallback and caches NOTHING: a cached guess would pin the
    fallback for the whole process even after a root exists.
    """
    global _family
    if _family is not None:
        return _family
    try:
        installed = {name.lower() for name in tkinter.font.families(root)}
    except (RuntimeError, tkinter.TclError):
        return FONT_FALLBACK          # no root yet (or no font list): don't cache
    _family = (FONT_FAMILY if FONT_FAMILY.lower() in installed
               else FONT_FALLBACK)
    return _family


def font(size=FONT_BASE, weight="normal"):
    """A CTkFont in the design family (CTkFont, installed customtkinter 6.0.0)."""
    return ctk.CTkFont(family=family(), size=size, weight=weight)
