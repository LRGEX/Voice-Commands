"""The window's drawn line icons (v3-35, Impeccable F18/F34).

Segoe UI carries NONE of the glyphs the window used as icons: MEASURED with
fontTools 4.63.0 `getBestCmap` on the installed segoeui.ttf and segoeuib.ttf,
U+270E (pencil), U+1F5D1 (wastebasket), U+21BB (refresh), U+25B8/U+25BE
(chevrons), U+2713 (check) and U+2715 (close) are all absent, while the COLOUR
emoji font seguiemj.ttf carries all seven. Tk therefore silently switched font
per glyph (a colour emoji at another weight), which is the defect F18/F34 name.
These icons are DRAWN instead, exactly like `icons.py` draws the mark: one
stroke weight, round caps, supersampled then LANCZOS-downscaled.

The design source is the mockup's inline SVGs (design/ui-v3-refine.html:334,
:299-318 and the scene-7 action buttons): a 24-unit viewBox, stroke-width 1.8,
stroke-linecap/linejoin round, `fill: none`. Every path below is that SVG's
`d` attribute as a polyline (an SVG arc is sampled here).

`icons.py` is NOT touched: the mark/tray drawing and the V -> bars animation
belong to user I66. This module only answers PIL images; the window wraps them
in a per-theme `CTkImage`.

Pillow API used:
  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
  Image.putalpha -- https://pillow.readthedocs.io/en/stable/reference/PIL/Image.html#PIL.Image.Image.putalpha
  Image.resize -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.resize
  ImageDraw.line -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.line
  ImageDraw.ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.ellipse
"""

import math

from PIL import Image, ImageColor, ImageDraw

UNITS = 24                       # the design's viewBox side
STROKE = 1.8                     # the design's stroke-width
SUPERSAMPLE = 4                  # 4x mask, LANCZOS downscale: clean round caps

NAMES = ("pencil", "trash", "copy", "refresh", "chevron_right",
         "chevron_down", "check", "close", "mic", "play")


def _arc(cx, cy, radius, start_deg, end_deg, steps=32):
    """Points along a circular arc; y grows DOWNWARDS, as SVG's does."""
    points = []
    for step in range(steps + 1):
        angle = math.radians(start_deg + (end_deg - start_deg) * step / steps)
        points.append((cx + radius * math.cos(angle),
                       cy + radius * math.sin(angle)))
    return points


# Each icon is a tuple of polylines, in viewBox units. A closed shape repeats
# its first point, so the round caps of the two ends meet seamlessly.
SHAPES = {
    # "M4 20h4L19 9l-4-4L4 16z" -- the mockup's Edit icon.
    "pencil": ([(4, 20), (8, 20), (19, 9), (15, 5), (4, 16), (4, 20)],),
    # "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" -- the mockup's Delete icon.
    "trash": ([(4, 7), (20, 7)],
              [(9, 7), (9, 4), (15, 4), (15, 7)],
              [(6, 7), (7, 20), (17, 20), (18, 7)]),
    # The mockup's Duplicate icon (design/ui-v3-refine.html:306): the back
    # sheet "M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" and a
    # rounded front square "rect x8 y8 w12 h12 rx2" (its corners sampled).
    "copy": ([(16, 8), (16, 5)] + _arc(15, 5, 1, 0, -90, steps=8)
             + [(5, 4)] + _arc(5, 5, 1, -90, -180, steps=8)
             + [(4, 15)] + _arc(5, 15, 1, 180, 90, steps=8)
             + [(8, 16)],
             _arc(10, 10, 2, 180, 270, steps=8)
             + _arc(18, 10, 2, 270, 360, steps=8)
             + _arc(18, 18, 2, 0, 90, steps=8)
             + _arc(10, 18, 2, 90, 180, steps=8)
             + [(8, 10)]),
    # "M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5" -- the mockup's refresh icon.
    "refresh": (_arc(12, 12, 8, 0, 315.5), [(20, 4), (20, 9), (15, 9)]),
    # "M9 6l6 6-6 6" -- a closed disclosure's chevron.
    "chevron_right": ([(9, 6), (15, 12), (9, 18)],),
    # "M6 9l6 6 6-6" -- an open disclosure's chevron.
    "chevron_down": ([(6, 9), (12, 15), (18, 9)],),
    # "M5 13l4 4L19 7" -- a banner's ok badge.
    "check": ([(5, 13), (9, 17), (19, 7)],),
    # "M6 6l12 12M18 6L6 18" -- a banner's dismiss.
    "close": ([(6, 6), (18, 18)], [(18, 6), (6, 18)]),
    # v3-37 (F8): a card's Test voice -- the mockup's microphone
    # (design/ui-v3-refine.html:302): the capsule "rect x9 y3 w6 h11 rx3", its
    # yoke "M5 11a7 7 0 0 0 14 0" and the stem "M12 18v3".
    "mic": (_arc(12, 6, 3, 180, 360) + [(15, 11)]
            + _arc(12, 11, 3, 0, 180) + [(9, 6)],
            _arc(12, 11, 7, 180, 0), [(12, 18), (12, 21)]),
    # "M7 5l12 7-12 7z" -- the mockup's play triangle, closed.
    "play": ([(7, 5), (19, 12), (7, 19), (7, 5)],),
}

_cache = {}


def _rgba(colour):
    """A Pillow colour (hex string or 3/4-tuple) as an opaque RGBA 4-tuple."""
    if isinstance(colour, str):
        red, green, blue = ImageColor.getrgb(colour)
        return (red, green, blue, 255)
    if len(colour) == 3:
        return (*colour, 255)
    return tuple(colour)


def _stroke(draw, points, width):
    """One polyline with ROUND caps: PIL's line has no cap style."""
    draw.line(points, fill=255, width=width, joint="curve")
    radius = width / 2
    for x, y in (points[0], points[-1]):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                     fill=255)


def line_icon(name, size, colour):
    """One icon as an RGBA PIL image `size` x `size` px, in `colour`.

    `size` is the PIXEL side the image is drawn at (the window passes its own
    widget-scaled side, so the CTkImage's resize is a no-op). The result is
    cached per (name, size, colour) and must not be mutated by a caller.
    """
    if name not in SHAPES:
        raise ValueError(f"unknown icon {name!r}")
    size = max(1, int(round(size)))
    key = (name, size, _rgba(colour))
    cached = _cache.get(key)
    if cached is not None:
        return cached
    big = max(1, size * SUPERSAMPLE)
    mask = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask)
    scale = big / UNITS
    width = max(1, int(round(STROKE * scale)))
    for shape in SHAPES[name]:
        _stroke(draw, [(x * scale, y * scale) for x, y in shape], width)
    mask = mask.resize((size, size), Image.LANCZOS)
    icon = Image.new("RGBA", (size, size), _rgba(colour))
    icon.putalpha(mask)
    _cache[key] = icon
    return icon
