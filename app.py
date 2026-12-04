"""
The tray app: a tray icon, one controller, and a main thread left free for Tk.

Run:
  py -3 app.py             start listening (the tray icon appears)
  py -3 app.py --paused    tray only, no listener, no microphone stream

One instance only: this app takes the same Windows mutex as the console wrapper
(discord_clip_voice.py), so the two can never run together -- two listeners would
press Alt+C twice. A second start prints "already running" and exits 0.

The tray does NOT own the main thread (pystray runs detached, see tray.py): this
file's main thread just waits on an event, which v0-05 replaces with the
CustomTkinter window. Exit works from the tray menu or from Ctrl+C.
"""

import argparse
import sys
import threading

import instance_lock
from controller import AppController
from tray import TrayIcon

POLL_SEC = 0.5  # the main thread wakes up regularly so Ctrl+C still works


def main(start_listening=True, lock_name=None):
    """Run the tray app until Exit; returns the process exit code."""
    lock = instance_lock.InstanceLock(lock_name)
    if not lock.acquire():
        print("Voice Commands: already running")
        return 0
    controller = None
    tray = None
    quit_event = threading.Event()

    def quit_app():
        """The tray's Exit: stop the listener, the dispatcher, the icon and the lock."""
        controller.exit()
        tray.stop()
        lock.release()
        quit_event.set()

    try:
        controller = AppController()
        tray = TrayIcon(controller, on_exit=quit_app)
        tray.run()
        if start_listening:
            controller.start_listener()
        while not quit_event.wait(POLL_SEC):
            pass
    except KeyboardInterrupt:
        print("Voice Commands: exiting")
    finally:
        # Both idempotent: Exit may have done this already on the tray thread.
        # In the finally too, so a setup error never keeps the lock or the
        # dispatcher alive.
        if controller is not None:
            controller.exit()
        if tray is not None:
            tray.stop()
        lock.release()
    return 0


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Voice commands tray app.")
    parser.add_argument("--paused", action="store_true",
                        help="start with the listener off (tray only)")
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main(start_listening=not _parse_args().paused))
