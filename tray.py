"""
The tray icon: pystray in DETACHED mode, so the main thread stays free for Tk.

Measured in the installed pystray 0.19.5
(%APPDATA%\\Python\\Python312\\site-packages\\pystray):
  * `Icon.run()` "must be called from the main thread" (_base.py:191-194), so it
    cannot be used once v0-05 puts the window on the main thread.
  * `run_detached()` starts pystray's own NON-daemon thread (_win32.py:130-131):
    a missed `stop()` keeps the process alive forever.
  * `stop()` posts WM_STOP and is safe from another thread (_win32.py:133-134;
    measured: returns in ~0 s). But it is a silent no-op until the loop is ready
    (`if self._running`, _base.py:249; `_mark_ready` runs at _base.py:308), so
    readiness is recorded in the setup callback -- pystray calls it on its setup
    thread after `_mark_ready` (_base.py:390-403) -- and `stop()` waits for it.
  * `icon.icon` / `icon.title` setters call Shell_NotifyIcon on the CALLING
    thread (_base.py:127-138 and 146-153 -> _win32.py:64-90), so the dispatcher
    may set them (measured cross-thread: no error).
  * `NOTIFYICONDATAW.szTip` is `WCHAR * 128` (_util/win32.py:160), and pystray
    pipes `title` straight into it (_win32.py:71-85): 129 chars raises ValueError
    inside the setter on a visible icon (measured), so the title is capped.
  * The menu handle is rebuilt on the calling thread (_win32.py:99-112) while the
    loop thread uses it in TrackPopupMenuEx, so this file never calls
    `menu`/`update_menu` (v1-03 N2: no proof was found that it cannot destroy an
    HMENU the popup is using, so the rule stays). It is not needed for a click:
    every click is wrapped by `_handler`, which re-runs `update_menu()` on the
    loop thread in a `finally` (_win32.py:283, _base.py:314-332), re-evaluating
    `checked`/`enabled` for free. Consequence, by design: a state changed from
    the WINDOW ("Listening", "Start with Windows") shows in the tray menu at the
    next tray click, not immediately.
  * `MenuItem("Open window", ..., default=True)` is what a LEFT click on the icon
    runs: the left-button branch calls `self()` (_win32.py:203-204), and
    `Menu.__call__` runs the item whose `default` is true (_base.py:630-637).
  * `checked` / `enabled` are re-evaluated on every property read
    (`_base`._wrap), so the items hold callables that ask the controller.

Callbacks injected here (`on_open`, `on_exit`) run on pystray's own thread, so
v0-05 hands them window/controller REQUESTS that only put something into a queue
(`window.request`): no Tk call, no join, nothing that can wait for the main
thread is done from this thread.

Pillow images (the v3-05 "E . Solid key" mark, icons.py): the tray is always
STILL -- the green V while listening, the grey V while paused, the red V on an
error (user I41/I42: the bars belong only to the window's header animation).
No halo here.
"""

import threading

import icons as icons_module
import pystray

from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED

ICON_SIZE = 64
TITLE_MAX = 120          # szTip is 128 wide; leave room, never raise in the setter
READY_TIMEOUT = 2.0      # the stop budget when the loop has not come up yet
# The mark's state colours (ui_theme MARK_*), theme-independent.
COLOURS = {
    STATE_LISTENING: (61, 220, 132, 255),    # MARK_ON: green V
    STATE_PAUSED: (138, 144, 153, 255),      # MARK_OFF: grey V
    STATE_ERROR: (239, 93, 93, 255),         # MARK_ERROR: red V
}


def icon_image(colour):
    """The OFF "V" mark in `colour` on a transparent 64x64 canvas."""
    return icons_module.mark(ICON_SIZE, colour)


IMAGES = {state: icon_image(colour)
          for state, colour in COLOURS.items()}


class TrayIcon:
    """The tray icon for one AppController. `run()` returns immediately."""

    def __init__(self, controller, on_exit=None, on_open=None, name="voice-commands"):
        self.controller = controller
        self._on_exit = on_exit
        self._on_open = on_open
        self._ready = threading.Event()
        self._started = False
        self._stopped = False
        # Guards _stopped/_image/_title and the icon setters: a dispatcher
        # refresh may race pystray's setup callback (_setup).
        self._lock = threading.Lock()
        self._image = None
        self._title = None
        self.icon = pystray.Icon(
            name,
            icon=IMAGES[STATE_PAUSED],
            title=self._cap(controller.tooltip),
            menu=self._menu())
        controller.subscribe(self.refresh)

    def run(self):
        """Start pystray's own loop thread; the main thread is NOT taken."""
        self._started = True
        self.icon.run_detached(setup=self._setup)

    def stop(self):
        """Stop the loop; waits for readiness so an instant Exit cannot leak it."""
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
            started = self._started
        if not started:
            return
        # Never hold the lock across the wait: _setup sets _ready under it.
        self._ready.wait(timeout=READY_TIMEOUT)
        self.icon.stop()

    def refresh(self):
        """Show the controller's state. Safe from the dispatcher thread (measured)."""
        with self._lock:
            self._refresh_locked()

    def _refresh_locked(self):
        """refresh() under self._lock (also called from _setup)."""
        if self._stopped:
            return
        image = IMAGES.get(self.controller.state, IMAGES[STATE_PAUSED])
        if image is not self._image:
            self._image = image
            self.icon.icon = image
        title = self._cap(self.controller.tooltip)
        if title != self._title:
            self._title = title
            self.icon.title = title

    def _menu(self):
        """The design's menu order (design/ui-v2.html `renderTray`, :507-511).

        status (disabled), separator, Open window (default), Listening,
        Start with Windows, separator, Exit. `pystray.Menu.SEPARATOR` is one
        shared `MenuItem('- - - -', None)` (_base.py:607); `Menu.__iter__`
        keeps interior separators and drops head/tail or consecutive ones
        (_visible_items, _base.py:657-691), and Windows draws it as
        MFT_SEPARATOR (_win32.py:301-305).
        """
        return pystray.Menu(
            pystray.MenuItem(lambda item: self.controller.status_text, None,
                             enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Open window", self._open, default=True),
            pystray.MenuItem("Listening", self._toggle,
                             checked=lambda item: self.controller.listening,
                             # v3-38 (I67): 0 commands, like the header switch.
                             enabled=lambda item: not self.controller.no_commands),
            pystray.MenuItem("Start with Windows", self._autostart,
                             checked=lambda item: self.controller.autostart_enabled,
                             enabled=lambda item: self.controller.autostart_available),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", self._exit))

    def _setup(self, icon):
        """pystray calls this on its setup thread once the loop is ready."""
        try:
            with self._lock:
                # pystray drops icon/title updates while the icon is hidden
                # (_base.py:127-153), so show it FIRST, then force a repaint
                # past the local cache.
                icon.visible = True
                self._image = None
                self._title = None
                self._refresh_locked()
        finally:
            # Even a failed refresh must not hide the loop from stop().
            self._ready.set()

    def _toggle(self, icon, item):
        self.controller.toggle()

    def _autostart(self, icon, item):
        """Write the Run key here, on pystray's thread: 0.02-0.3 ms (measured)."""
        self.controller.set_autostart(not self.controller.autostart_enabled)

    def _open(self, icon, item):
        """A left click (the default item) or the menu line: ask for the window."""
        if self._on_open is not None:
            self._on_open()

    def _exit(self, icon, item):
        if self._on_exit is not None:
            # Queue only: the main thread stops the listener, Tk, this icon and
            # the lock, so nothing here waits for a thread Tk is driving.
            self._on_exit()
            return
        self.controller.exit()
        self.stop()

    @staticmethod
    def _cap(text):
        return text[:TITLE_MAX]
