"""
The v2 logo, drawn with Pillow -- the window icon, the tray icon and the .exe icon.

The design (design/ui-v2.html, `.titlebar .logo`): a rounded square in the status
colour with a dark vertical pill in the centre -- 14x14 px, radius 4, pill 4x7.
Scaled: radius = size*4/14, pill = size*4/14 wide and size*7/14 high, pill radius
size*2/14. No image file is committed: every icon is drawn here, and the one file
that must exist on disk (the .ico for the window and the frozen .exe) is written
into the OS temp dir at runtime (Gate 1 note 4: once per process, never beside the
.exe nor in the repo).

Pillow API used (installed pillow 12.3.0):
  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
  ImageDraw.rounded_rectangle
      -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
  Image.save(..., format="ICO", sizes=[...])
      -- https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#ico
      MEASURED (pillow 12.3.0): the writer drops any `sizes` entry LARGER than
      the source image, so the .ico is always drawn at 256 px -- a 64 px source
      saved with all six sizes reads back five.
"""

import os
import shutil
import tempfile

from PIL import Image, ImageColor, ImageDraw

PILL = "#15171c"                  # the design's dark window colour, as drawn
OK = "#35c97a"                    # the .exe / window icon uses the ok token
ICO_SIZES = (16, 24, 32, 48, 64, 256)

_icon_path = None


def _rgba(colour):
    """A Pillow colour (hex string or 3/4-tuple) as an opaque RGBA 4-tuple."""
    if isinstance(colour, str):
        red, green, blue = ImageColor.getrgb(colour)
        return (red, green, blue, 255)
    if len(colour) == 3:
        return (*colour, 255)
    return tuple(colour)


def logo(size, colour):
    """The logo at `size` px in `colour`: RGBA, rounded square + dark pill."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    badge = _rgba(colour)
    radius = size * 4 / 14
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=badge)
    width = size * 4 / 14
    height = size * 7 / 14
    left = (size - width) / 2
    top = (size - height) / 2
    draw.rounded_rectangle((left, top, left + width - 1, top + height - 1),
                           radius=size * 2 / 14, fill=_rgba(PILL))
    return image


def write_ico(path, colour=OK, sizes=ICO_SIZES):
    """Write the multi-size .ico (drawn at 256 px so every size is kept)."""
    image = logo(max(sizes), colour)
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
