"""
The "E . Solid key" mark, drawn with Pillow -- the window icon, the tray icon,
the .exe icon and the window header (design/Listening mode animation-html.zip,
`Listening.dc.html`, mark E, approved by the user I35).

The design (viewBox 0 0 120 120): a rounded square `rect x=6 y=6 w=108 h=108
rx=28` filled with the mark colour, and three strokes CUT OUT of it (mask):
stroke width 14, round caps. OFF is a "V" (two arms plus a dot), ON is three
vertical bars. No image file is committed: every icon is drawn here, and the one
file that must exist on disk (the .ico for the window and the frozen .exe) is
written into the OS temp dir at runtime (Gate 1 note 4: once per process, never
beside the .exe nor in the repo).

MEASURED facts this file relies on (installed pillow 12.3.0):
  * `ImageDraw.line` has no cap style and a zero-length line paints ONE pixel
    (bbox (32,32,33,33)), so each endpoint -- and the OFF dot -- is an
    `ellipse` of radius width/2.
  * A 4x supersampled "L" mask (white body, the strokes painted black) fed to
    `putalpha()` gives exact cut-outs: at 24/64/256 px the stroke centre-lines
    read alpha 0 and the body reads exactly the state colour after a LANCZOS
    downscale.

Pillow API used:
  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
  Image.putalpha -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.putalpha
  Image.alpha_composite -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.alpha_composite
  Image.resize -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.resize
  ImageDraw.rounded_rectangle
      -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
  ImageDraw.line -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.line
  ImageDraw.ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.ellipse
  Image.save(..., format="ICO", sizes=[...])
      -- https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#ico
      MEASURED: the writer drops any `sizes` entry LARGER than the source image,
      so the .ico is always drawn at 256 px -- a 64 px source saved with all six
      sizes reads back five.
"""

import os
import shutil
import tempfile

from PIL import Image, ImageColor, ImageDraw

UNITS = 120                       # the design's viewBox
BODY_BOX = (6, 6, 114, 114)       # rect x=6 y=6 w=108 h=108
BODY_RADIUS = 28                  # rx=28
STROKE_WIDTH = 14
SUPERSAMPLE = 4                   # 4x mask, LANCZOS downscale: clean round caps

OFF_COLOUR = "#8a9099"            # a mic off / paused: grey
ON_COLOUR = "#3ddc84"             # listening: green
OK = ON_COLOUR                    # the .exe / window icon: the OK green
ICO_SIZES = (16, 24, 32, 48, 64, 256)

# ((x1, y1), (x2, y2)) per stroke, in viewBox units.
OFF_STROKES = (((32, 30), (60, 88)),          # m1: left arm
               ((60, 88), (60, 88)),          # m2: the dot
               ((88, 30), (60, 88)))          # m3: right arm
ON_STROKES = (((36, 44), (36, 76)),           # m1: left bar
              ((60, 30), (60, 90)),           # m2: middle bar
              ((84, 44), (84, 76)))           # m3: right bar

_icon_path = None


def _rgba(colour):
    """A Pillow colour (hex string or 3/4-tuple) as an opaque RGBA 4-tuple."""
    if isinstance(colour, str):
        red, green, blue = ImageColor.getrgb(colour)
        return (red, green, blue, 255)
    if len(colour) == 3:
        return (*colour, 255)
    return tuple(colour)


def blend(colour_a, colour_b, amount):
    """`amount` (0..1) of the way from `colour_a` to `colour_b`, RGB kept opaque."""
    first = _rgba(colour_a)
    second = _rgba(colour_b)
    return tuple(round(first[index] + (second[index] - first[index]) * amount)
                 for index in range(3)) + (255,)


def scaled_strokes(strokes, scale):
    """Each stroke's y endpoints moved by `scale` about the stroke's midpoint."""
    if scale == 1:
        return strokes
    scaled = []
    for (x1, y1), (x2, y2) in strokes:
        middle = (y1 + y2) / 2
        scaled.append(((x1, middle + (y1 - middle) * scale),
                       (x2, middle + (y2 - middle) * scale)))
    return tuple(scaled)


def draw_mark(canvas, mark_size, colour, strokes, halo=None,
              supersample=SUPERSAMPLE):
    """The mark, `mark_size` px of viewBox on a `canvas` px square, RGBA.

    `strokes` is a sequence of ((x1, y1), (x2, y2)) in viewBox units. `halo`
    is `(side, radius, width, alpha)` in CANVAS px, drawn as a mark-coloured
    rounded-square outline around the body, or None.
    """
    canvas = max(1, int(canvas))
    work = canvas * supersample
    unit = (mark_size / UNITS) * supersample       # one viewBox unit in work px
    offset = (work - UNITS * unit) / 2
    mask = Image.new("L", (work, work), 0)
    draw = ImageDraw.Draw(mask)
    left, top, right, bottom = BODY_BOX
    draw.rounded_rectangle(
        (offset + left * unit, offset + top * unit,
         offset + right * unit, offset + bottom * unit),
        radius=BODY_RADIUS * unit, fill=255)
    width = max(1, round(STROKE_WIDTH * unit))
    radius = width / 2
    for (x1, y1), (x2, y2) in strokes:
        start = (offset + x1 * unit, offset + y1 * unit)
        end = (offset + x2 * unit, offset + y2 * unit)
        draw.line([start, end], fill=0, width=width)
        for x, y in (start, end):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                         fill=0)
    image = Image.new("RGBA", (work, work), _rgba(colour))
    image.putalpha(mask)
    if halo is not None:
        side, halo_radius, halo_width, alpha = halo
        overlay = Image.new("RGBA", (work, work), (0, 0, 0, 0))
        centre = work / 2
        half = side * supersample / 2
        outline = _rgba(colour)[:3] + (round(alpha * 255),)
        ImageDraw.Draw(overlay).rounded_rectangle(
            (centre - half, centre - half, centre + half, centre + half),
            radius=halo_radius * supersample,
            outline=outline,
            width=max(1, round(halo_width * supersample)))
        image = Image.alpha_composite(image, overlay)
    return image.resize((canvas, canvas), Image.LANCZOS)


def mark(size, colour):
    """The OFF "V" mark at `size` px in `colour`, RGBA.

    Every STATIC mark is the V (user I41/I42); the bars exist only in the
    header animation, which draws them via `draw_mark` + `ON_STROKES`.
    """
    return draw_mark(size, size, colour, OFF_STROKES)


def write_ico(path, colour=OK, sizes=ICO_SIZES):
    """Write the multi-size .ico (drawn at 256 px so every size is kept)."""
    image = mark(max(sizes), colour)
    image.save(os.fspath(path), format="ICO", sizes=[(size, size) for size in sizes])
    return os.fspath(path)


def window_icon_path():
    """The generated .ico for this process, written once into the OS temp dir.

    `root.iconbitmap(path)` is the only route that sticks: CTk.__init__ schedules
    `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) which replaces the
    window icon unless `_iconbitmap_method_called` is set -- MEASURED: iconphoto
    leaves that flag False, iconbitmap sets it (ctk_tk.py:62, 240-247).
    """
    global _icon_path
    if _icon_path is None or not os.path.exists(_icon_path):
        folder = tempfile.mkdtemp(prefix="vcv-icon-")
        _icon_path = write_ico(os.path.join(folder, "voice-commands.ico"))
    return _icon_path


def discard_window_icon():
    """Remove the generated temp folder on Exit; a failed delete is ignored."""
    global _icon_path
    path, _icon_path = _icon_path, None
    if path is None:
        return
    try:
        shutil.rmtree(os.path.dirname(path))
    except OSError:
        pass
