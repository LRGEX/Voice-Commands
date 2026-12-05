"""
The tray app: a tray icon, one controller, and the window on the main thread.

Run:
  py -3 app.py             start listening (the tray icon appears)
  py -3 app.py --paused    tray only, no listener, no microphone stream
  py -3 app.py --show      open the status window at startup
  py -3 app.py --self-test --report FILE
                           load every part once, write a report, exit (no window,
                           no mic, no settings written; see self_test.py). The
                           frozen VoiceCommands.exe uses the same flags; the
                           self-test runs BEFORE the lock below, so it also works
                           while this app is already running.

One instance only: this app takes the same Windows mutex as the console wrapper
(discord_clip_voice.py), so the two can never run together -- two listeners would
press Alt+C twice. A second start prints "already running" and exits 0.

Tk is created HERE, on the main thread, and `mainloop()` owns that thread: the
tray runs detached (tray.py) and the listener and dispatcher live in the
controller, so neither of them may touch a widget. Their clicks only put a
request into the window's queue (window.request); `StatusWindow.drain()` runs on
the main thread, reads `controller.snapshot()` and repaints. Exit is the same:
the tray asks, and this thread stops the listener, destroys the root, stops the
icon and releases the lock (a Ctrl+C handler asks too -- measured: an
interrupted `mainloop()` prints the KeyboardInterrupt and keeps running).

The first run loads the Vosk model (~0.5 s, 121 MB), so it is started on a
worker thread, never on the Tk thread (the window's Listening switch does the
same).
"""

import argparse
import signal
import sys
import threading

import instance_lock
from controller import AppController
from tray import TrayIcon
from window import StatusWindow

START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s


def main(start_listening=True, lock_name=None, show=False, self_test=False,
         settings_path=None, report_path=None):
    """Run the tray app until Exit; returns the process exit code."""
    if self_test:
        # ABOVE the lock on purpose: the frozen app's own check must run while the
        # tray app (which holds the lock) is listening. Imported lazily so app.py
        # and self_test.py never import each other at module level.
        import self_test as self_test_module
        return self_test_module.run_self_test(settings_path=settings_path,
                                              report_path=report_path)
    lock = instance_lock.InstanceLock(lock_name)
    if not lock.acquire():
        print("Voice Commands: already running")
        return 0
    controller = None
    tray = None
    window = None

    def request_exit():
        """Any thread (tray, a signal): queue the exit, never do it here."""
        window.request("exit")

    def shutdown():
        """The main thread's exit path, run from StatusWindow.drain()."""
        controller.exit()          # stops and joins the listener + dispatcher
        window.close()             # Tk quit + destroy, CTk's after jobs cancelled
        tray.stop()
        lock.release()

    previous_sigint = None
    try:
        controller = AppController()
        # Start with Windows (v1-03): frozen only, so this is a no-op from source.
        # The old Startup-folder .vbs becomes the Run key entry before the tray
        # and the window show the state, and it also reads the real Run key once.
        controller.migrate_autostart()
        window = StatusWindow(controller, on_exit=shutdown)
        tray = TrayIcon(controller, on_exit=request_exit,
                        on_open=lambda: window.request("open"))
        tray.run()
        if start_listening:
            # The first run loads the Vosk model, so it must not hold the Tk
            # thread: a worker starts the listener and the tray follows through
            # the dispatcher (the same shape as a click on the window's switch).
            threading.Thread(target=controller.start_listener,
                             name=START_THREAD, daemon=True).start()
        previous_sigint = signal.signal(
            signal.SIGINT, lambda number, frame: request_exit())
        window.start(show=show)
        window.root.mainloop()
    except KeyboardInterrupt:
        print("Voice Commands: exiting")
    finally:
        # Both idempotent: Exit may have done this already on the main thread.
        # In the finally too, so a setup error never keeps the lock or the
        # dispatcher alive.
        if previous_sigint is not None:
            signal.signal(signal.SIGINT, previous_sigint)
        if controller is not None:
            controller.exit()
        if tray is not None:
            tray.stop()
        if window is not None:
            window.close()
        lock.release()
    return 0


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Voice commands tray app.")
    parser.add_argument("--paused", action="store_true",
                        help="start with the listener off (tray only)")
    parser.add_argument("--show", action="store_true",
                        help="open the status window at startup")
    parser.add_argument("--self-test", action="store_true",
                        help="load every part once, write a report, exit")
    parser.add_argument("--settings",
                        help="settings file for --self-test (the real one is only read)")
    parser.add_argument("--report",
                        help="write the --self-test report to this file")
    return parser.parse_args(argv)


if __name__ == "__main__":
    options = _parse_args()
    sys.exit(main(start_listening=not options.paused, show=options.show,
                  self_test=options.self_test, settings_path=options.settings,
                  report_path=options.report))
