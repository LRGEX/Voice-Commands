r"""v2.4.1 fixes (v3-28, I62): three bugs from the live self-update test.

1. The installer only overwrites the files the new build ships ([Files]
   `ignoreversion`), so a stale `_internal` payload survived an upgrade and
   crashed the new build on import. `[InstallDelete]` now wipes ONLY
   `{app}\_internal` before [Files]; the user's settings live under
   `{userappdata}` and must never be named there.
2. The tray pushed the controller state BEFORE `icon.visible = True`; pystray
   0.19.5 drops icon/title updates while the icon is hidden, so a refresh that
   lands in that window left the icon grey for good. `_setup` shows the icon
   first, invalidates the local cache and repaints.
3. The Activity tab always gridded `banners_frame` (CTkFrame, default height
   200 px), so an empty banner stack left a gap above LAST TRIGGER. The frame
   is now `grid_remove()`d while empty and `grid()`ed when a banner appears.

The installer test parses the real .iss, the tray test drives the real TrayIcon
with a recording icon (no shell call, run_detached is never called), and the
Activity test uses ONE module-scoped StatusWindow on the session `shared_root`
(L68). Nothing here opens a microphone, a dialog or a network connection.
"""

import json

import pytest

import app_helpers

SETUP_NAME = "vcv-v328-test"


# ---- installer/VoiceCommands.iss ------------------------------------------

def iss_text():
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "installer" / "VoiceCommands.iss"
    return path.read_text(encoding="utf-8")


def section_body(text, name):
    """(lines, index of the header) of one [section]; (None, -1) when absent."""
    lines = text.splitlines()
    header = "[{}]".format(name)
    for index, line in enumerate(lines):
        if line.strip() == header:
            body = []
            for following in lines[index + 1:]:
                stripped = following.strip()
                if stripped.startswith("[") and stripped.endswith("]"):
                    break
                body.append(following)
            return "\n".join(body), index
    return None, -1


def section_index(text, name):
    return section_body(text, name)[1]


def test_V328_REG_install_delete_wipes_internal_only():
    """REGRESSION: V328_REG_install_delete -- upgrade deletes only _internal."""
    text = iss_text()
    body, index = section_body(text, "InstallDelete")

    assert body is not None, "installer/VoiceCommands.iss has no [InstallDelete]"
    entries = "\n".join(line for line in body.splitlines()
                        if line.strip() and not line.strip().startswith(";"))
    assert 'Type: filesandordirs; Name: "{app}\\_internal"' in entries
    # The user's settings and the app folder itself are never named.
    assert "{userappdata}" not in entries
    assert "SettingsFolder" not in entries
    assert 'Name: "{app}"' not in entries
    # Inno processes [InstallDelete] before [Files] extracts the new build.
    assert index < section_index(text, "Files")


# ---- tray.py --------------------------------------------------------------

class FakeController:
    """Only the reads TrayIcon makes; no listener, no dispatcher, no lock."""

    def __init__(self):
        self.state = "paused"
        self.tooltip = "paused"

    def subscribe(self, callback):
        self.callback = callback

    def status_text(self):
        return "paused"


class FakeIcon:
    """Records icon/title/visible writes in order; never reaches the shell."""

    def __init__(self):
        self.events = []
        self._icon = None
        self._title = None
        self._visible = False

    @property
    def icon(self):
        return self._icon

    @icon.setter
    def icon(self, value):
        self._icon = value
        self.events.append(("icon", value))

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = value
        self.events.append(("title", value))

    @property
    def visible(self):
        return self._visible

    @visible.setter
    def visible(self, value):
        self._visible = value
        self.events.append(("visible", value))


def test_V328_REG_tray_setup_shows_then_repaints():
    """REGRESSION: V328_REG_tray_setup -- visible FIRST, then the state image."""
    tray_module = app_helpers.tray_module("tray")
    controller = FakeController()
    tray = tray_module.TrayIcon(controller, name=SETUP_NAME)
    fake = FakeIcon()
    tray.icon = fake

    # The race's prelude: a refresh lands before pystray's setup callback.
    controller.state = tray_module.STATE_LISTENING
    controller.tooltip = "listening"
    tray.refresh()
    tray._setup(fake)

    events = fake.events
    visible_at = [index for index, event in enumerate(events)
                  if event == ("visible", True)]
    green_at = [index for index, event in enumerate(events)
                if event[0] == "icon"
                and event[1] is tray_module.IMAGES[tray_module.STATE_LISTENING]]

    assert visible_at, events
    assert green_at, events
    # The final green push happens AFTER the icon is shown (pre-fix the only
    # green push is the pre-setup one and `visible` comes last).
    assert green_at[-1] > visible_at[0], events
    assert fake.icon is tray_module.IMAGES[tray_module.STATE_LISTENING]
    assert fake.title == controller.tooltip[:tray_module.TITLE_MAX]
    assert tray._ready.is_set()


# ---- window.py (Activity banners) -----------------------------------------

@pytest.fixture(scope="module")
def activity_window(shared_root, model, tmp_path_factory):
    """ONE real StatusWindow on the shared root (L68)."""
    folder = tmp_path_factory.mktemp("v328")
    path = folder / "settings.json"
    path.write_text(json.dumps({"commands": []}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = app_helpers.make_window(controller, root=shared_root)
    try:
        yield window, controller
    finally:
        app_helpers.close_controller(controller)
        app_helpers.discard_window(window, shared_root)


def test_V328_REG_activity_banners_collapse_when_empty(activity_window):
    """REGRESSION: V328_REG_activity_banners -- no gap when no banner shows."""
    window, controller = activity_window

    window._render_banners(controller.snapshot())
    assert window.banners_frame.winfo_manager() == ""

    controller._set_update(status="available", latest_version="v9.9.9",
                           current_version="v2.4.0")
    window._repaint_update()
    assert window.banners_frame.winfo_manager() == "grid"

    window.dismiss_update_clicked()
    assert window.banners_frame.winfo_manager() == ""
