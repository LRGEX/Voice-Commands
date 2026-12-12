"""Render the Voice Commands window (source, test settings) to PNGs for an Impeccable review.

Never touches the user's running app: a COPY of settings.json in a temp folder, no listener
start (no mic), no key sending, no settings write to %APPDATA%. Run with cwd = the project root:
    py -3 <this file> <out_dir>
"""
import json
import os
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.getcwd())

from PIL import ImageGrab  # noqa: E402

import controller as controller_module  # noqa: E402
import window as window_module  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
tmp = tempfile.mkdtemp(prefix="vcv-shots-")
settings_path = os.path.join(tmp, "settings.json")
real = os.path.join(os.environ["APPDATA"], "VoiceCommands", "settings.json")
shutil.copyfile(real, settings_path)

controller = controller_module.AppController(
    settings_path=settings_path,
    autostart_key_path=r"Software\VoiceCommandsShotsTest\Run",
    autostart_value_name="VoiceCommandsShotsTest")
window = window_module.StatusWindow(controller)
root = window.root


def pump(sec=0.6):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def grab(name):
    """PrintWindow(PW_RENDERFULLCONTENT): the window's OWN pixels, even when covered."""
    import ctypes
    from ctypes import wintypes
    from PIL import Image
    pump(0.8)
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    hwnd = int(root.wm_frame(), 16)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    ok = user32.PrintWindow(hwnd, mdc, 2)

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                    ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                    ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]
    bih = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).save(
        os.path.join(OUT, name + ".png"))
    print("saved", name, w, h, "printwindow", ok)


try:
    window.start(show=True)
    pump(1.5)
    for theme in ("dark", "light"):
        window.apply_theme(theme)
        pump(1.0)
        for tab in (window_module.ACTIVITY_TAB, window_module.COMMANDS_TAB,
                    window_module.SETTINGS_TAB):
            label = window._tab_label(tab)
            window.tabs.set(label)          # the segmented button shows the tab too
            window._on_tab_changed(label)
            grab(f"{theme}-{tab.lower()}")
            if tab == window_module.SETTINGS_TAB:
                # The rest of the long Settings tab: scroll in steps to the bottom.
                stack, canvas = [window.settings_tab], None
                while stack and canvas is None:
                    widget = stack.pop()
                    canvas = getattr(widget, "_parent_canvas", None)
                    stack.extend(widget.winfo_children())
                if canvas is not None:
                    for i, pos in enumerate((0.33, 0.66, 1.0), start=2):
                        canvas.yview_moveto(pos)
                        grab(f"{theme}-settings-{i}")
                    canvas.yview_moveto(0.0)
                else:
                    print("no scroll canvas found")
finally:
    try:
        window.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        controller.exit()
    except Exception:  # noqa: BLE001
        pass
    shutil.rmtree(tmp, ignore_errors=True)
print(json.dumps(sorted(os.listdir(OUT))))
