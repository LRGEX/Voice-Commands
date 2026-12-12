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

The Activity tab's banner and chip tints (v2-02) are the design's own
`color-mix()` values, precomputed the same way: see BANNER_* and CHIP_* below.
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
# v3-32 (F6, I66): the design's FAINT text was 3.18:1 (light) / 3.41:1 (dark) on
# SURFACE, below WCAG AA's 4.5:1 for body text; it is a text colour in 18 places.
# Darkened/lightened until it passes on every surface it sits on -- measured
# with the WCAG 2.x relative luminance: WIN 5.06 / SURFACE 5.43 / SURFACE_2 4.84
# (light), 5.79 / 5.33 / 4.76 (dark).
FAINT = ("#646a77", "#8b93a1")
ACCENT = ("#4c9eff", "#4c9eff")
ACCENT_2 = ("#3a86e8", "#3a86e8")
# v3-32 (F20, I66): a primary BUTTON's fill. White on ACCENT is only 2.75:1, so
# the primary buttons use this darker blue instead: white on PRIMARY is 4.87:1
# and white on PRIMARY_HOVER 5.53:1 (WCAG 2.x). Sliders, the progress bar and
# the level meter keep ACCENT -- they are fills, not text.
PRIMARY = ("#2f6fd1", "#2f6fd1")
PRIMARY_HOVER = ("#2a66c4", "#2a66c4")
# Switch tracks (v3-01, user I24): the design's white knob on surface-3 is only
# 1.22:1 against a light card. These tracks keep the white knob and the accent
# on-state and reach WCAG's 3:1 non-text minimum in BOTH modes (measured from
# the real widgets: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on
# 3.65; dark knob/off 4.83, off/card 3.41, off/win 3.71, knob/on 3.65).
SWITCH_OFF = ("#7c8494", "#6b7280")
SWITCH_ON = ACCENT_2
# The inset knob (v3-04): white in both themes, as measured against the ring it
# now sits on -- knob/track 3.76 light-off, 4.83 dark-off, 3.65 on; ring/card
# 3.76, 3.41, 3.65 (dark-on 4.52). The design's #c9ced8 off knob is only 2.38:1
# against SWITCH_OFF, so white stays in both states.
SWITCH_KNOB = ("#ffffff", "#ffffff")
OK = ("#35c97a", "#35c97a")
WARN = ("#f2b13e", "#f2b13e")
BAD = ("#ef5d5d", "#ef5d5d")
# v3-32 (F7, I66): OK/WARN/BAD/ACCENT above are FILLS; as TEXT on a light
# SURFACE they read 2.15 / 1.89 / 3.28 / 2.75:1, far below WCAG AA's 4.5:1 (the
# dark values already pass). These are the text variants of the same meaning;
# measured (WCAG 2.x relative luminance) on WIN / SURFACE / SURFACE_2:
#   OK_TEXT   5.02 / 5.38 / 4.80 light  (dark by design: 8.36 / 7.69 / 6.87)
#   WARN_TEXT 5.30 / 5.68 / 5.06 light  (9.51 / 8.74 / 7.82)
#   BAD_TEXT  5.07 / 5.44 / 4.85 light  (6.02 / 5.53 / 4.95)
#   ACCENT_TEXT 5.18 / 5.55 / 4.95 light (6.52 / 6.00 / 5.36)
# BAD_TEXT/ACCENT_TEXT are darker than the mockup's hexes on purpose: those two
# missed 4.5:1 on SURFACE_2 (4.49 / 4.35), where real labels really are drawn.
OK_TEXT = ("#187a43", "#35c97a")
WARN_TEXT = ("#8f5c00", "#f2b13e")
BAD_TEXT = ("#c0392b", "#f26a6a")
ACCENT_TEXT = ("#1c66c8", "#4c9eff")
# The "E . Solid key" mark (v3-05, design/Listening mode animation-html.zip):
# theme-INDEPENDENT (one hex, not a light/dark tuple), so the header has ONE
# frame cache, not one per theme. ON (listening) = the design's green bars,
# OFF (paused) = grey V, ERROR = the app's existing red meaning as a V.
MARK_ON = "#3ddc84"
MARK_OFF = "#8a9099"
MARK_ERROR = "#ef5d5d"


# The Activity tab's banner and chip tints (v2-02). A `color-mix()` cannot be
# handed to one CustomTkinter colour, so each is precomputed with the browser's
# arithmetic (0.p * mix token + 0.(1-p) * base, per channel, rounded); every
# constant names its design source below. A mix with `transparent` is composited
# over the colour that ends up underneath it: a banner's border over the banner's
# own background, a chip's background over the card's surface.
# BANNER_*_BG   = color-mix(in srgb, <token> 12%, var(--surface))
BANNER_OK_BG = ("#e7f9ef", "#1f3330")      # ok 12% over surface
BANNER_WARN_BG = ("#fdf6e8", "#363129")    # warn 12% over surface
BANNER_BAD_BG = ("#fdecec", "#35262d")     # bad 12% over surface
# BANNER_*_BORDER = color-mix(in srgb, <token> 35%, transparent) over the banner
BANNER_OK_BORDER = ("#a9e8c6", "#27684a")  # ok 35% over BANNER_OK_BG
BANNER_WARN_BORDER = ("#f9deac", "#785e30")  # warn 35% over BANNER_WARN_BG
BANNER_BAD_BORDER = ("#f8baba", "#76393e")  # bad 35% over BANNER_BAD_BG
# CHIP_*_BG = color-mix(in srgb, <token> 14%, transparent) over the card
CHIP_OK_BG = ("#e3f7ec", "#203732")        # ok 14% over surface
CHIP_WARN_BG = ("#fdf4e4", "#3a3329")      # warn 14% over surface
CHIP_BAD_BG = ("#fde8e8", "#3a282e")       # bad 14% over surface

# The Commands tab's outlines (v2-03), `color-mix(in srgb, <token> 45%,
# transparent)` over the card's surface, precomputed the same way: .cmd.warn
# and .editor (design/ui-v2.html:155, 140).
CMD_WARN_OUTLINE = ("#f9dca8", "#7c6131")     # warn 45% over surface
EDITOR_BORDER = ("#aed3ff", "#325888")        # accent 45% over surface

BANNER_BG = {"ok": BANNER_OK_BG, "warn": BANNER_WARN_BG, "bad": BANNER_BAD_BG}
BANNER_BORDER = {"ok": BANNER_OK_BORDER, "warn": BANNER_WARN_BORDER,
                 "bad": BANNER_BAD_BORDER}
CHIP_BG = {"ok": CHIP_OK_BG, "warn": CHIP_WARN_BG, "bad": CHIP_BAD_BG}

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
# The SAME state tokens as TEXT (v3-32, F7). TOKENS above keeps the bright
# values: it is the tint source of BANNER_*_BG and CHIP_*_BG, whose arithmetic
# tests/test_activity.py pins -- a text colour must never move a fill.
TEXT_TOKENS = {"ok": OK_TEXT, "warn": WARN_TEXT, "bad": BAD_TEXT}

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
