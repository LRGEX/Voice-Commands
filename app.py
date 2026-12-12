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
  py -3 app.py --quit [--quit-event NAME]
                           ask a RUNNING instance to exit through its own Exit
                           path (quit_request.py) and return 0 once it is gone;
                           exit 0 at once when nothing is running. The installer
                           runs it before it replaces or removes files. Also
                           ABOVE the lock: asking must not take the lock.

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

import error_log
import instance_lock
import quit_request
import show_request
import updater
from controller import AppController
from tray import TrayIcon
from window import StatusWindow

START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s
WATCHER_THREAD = "vcv-quit-watch"  # --quit's watcher: it only queues the exit
SHOW_WATCHER_THREAD = "vcv-show-watch"  # a 2nd start: it only queues "open"
WATCH_JOIN_SEC = 1.0             # its wait is 100 ms, so it stops at once


def main(start_listening=True, lock_name=None, show=False, self_test=False,
         settings_path=None, report_path=None, quit_event_name=None,
         error_log_path=None):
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
        # v3-30: a start while another instance holds the lock asks THAT
        # instance to show its window, then leaves. Without it the user sees
        # nothing at all ("already running" goes to a windowed exe's lost
        # stdout) while the running instance's window stays hidden.
        show_request.request_show(show_request.name_for(quit_event_name))
        print("Voice Commands: already running")
        return 0
    # The event a `--quit` signals (quit_request.py). Created as soon as this
    # process owns the app, so a quit request during startup still finds it (a
    # manual-reset event stays signalled); it is closed LAST in the finally, so
    # "the event is gone" also means "the lock is free" (L39).
    quit_event = quit_request.create(
        quit_request.EVENT_NAME if quit_event_name is None else quit_event_name)
    stop_watching = threading.Event()
    controller = None
    tray = None
    window = None
    watcher = None
    show_event = None
    show_watcher = None

    def request_exit():
        """Any thread (tray, a signal): queue the exit, never do it here."""
        window.request("exit")

    def watch_quit():
        """--quit's watcher: queue the exit, nothing else.

        Never Tk, the controller or the tray (window.py's thread rule): the main
        thread's drain() runs the same shutdown the tray's Exit item does. A
        daemon with a 100 ms wait, so it cannot hold the interpreter open.
        """
        while not stop_watching.is_set():
            if quit_request.wait(quit_event):
                request_exit()
                return

    def watch_show():
        """A second start's watcher: queue "open", nothing else.

        Same rule as watch_quit: never Tk off the main thread, so the main
        thread's drain() runs the very `show()` the tray's Open item does. A
        daemon with a 100 ms auto-reset wait, so it cannot hold the interpreter
        open.

        Unlike watch_quit it NEVER returns after one signal: the user hides the
        window again with the X and starts the exe again, again and again, so
        every second start must reach a waiter -- a one-shot watcher would make
        every start after the first a silent no-op (v3-30 audit).
        """
        while not stop_watching.is_set():
            if show_request.wait(show_event):
                window.request("open")

    def shutdown():
        """The main thread's exit path, run from StatusWindow.drain()."""
        controller.exit()          # stops and joins the listener + dispatcher
        window.close()             # Tk quit + destroy, CTk's after jobs cancelled
        tray.stop()
        lock.release()

    previous_sigint = None
    try:
        show_event = show_request.create(show_request.name_for(quit_event_name))
        controller = AppController()
        # Start with Windows (v1-03): frozen only, so this is a no-op from source.
        # The old Startup-folder .vbs becomes the Run key entry before the tray
        # and the window show the state, and it also reads the real Run key once.
        controller.migrate_autostart()
        window = StatusWindow(controller, on_exit=shutdown)
        # v3-30: from here on an uncaught exception is in %APPDATA%'s error.log
        # instead of a windowed build's lost stderr (error_log.py).
        error_log.install(path=error_log_path, root=window.root)
        watcher = threading.Thread(target=watch_quit, name=WATCHER_THREAD,
                                   daemon=True)
        watcher.start()
        show_watcher = threading.Thread(target=watch_show,
                                        name=SHOW_WATCHER_THREAD, daemon=True)
        show_watcher.start()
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
        # v3-25: clear any setup left by an interrupted update, then ask GitHub
        # once in the background. The window polls snapshot() (100 ms), so the
        # vcv-update thread never touches Tk; a silent failure stays invisible.
        updater.sweep_leftovers()
        controller.check_for_update(silent=True)
        # v3-27: a long-running tray instance keeps checking (6 h), so a release
        # published after this start still surfaces the Activity banner. Not
        # reached by --self-test or --quit (both return before this).
        controller.start_update_polling()
        window.root.mainloop()
    except KeyboardInterrupt:
        print("Voice Commands: exiting")
    finally:
        # Both idempotent: Exit may have done this already on the main thread.
        # In the finally too, so a setup error never keeps the lock or the
        # dispatcher alive.
        if previous_sigint is not None:
            signal.signal(signal.SIGINT, previous_sigint)
        stop_watching.set()
        if watcher is not None:
            watcher.join(WATCH_JOIN_SEC)   # its wait is 100 ms: no delay here
        if show_watcher is not None:
            show_watcher.join(WATCH_JOIN_SEC)
        if controller is not None:
            controller.exit()
        if tray is not None:
            tray.stop()
        # The reporters go back BEFORE the root is destroyed (its reporter was
        # error_log's own, and a windowed build never had a stderr to fall
        # back to anyway).
        error_log.reset(window.root if window is not None else None)
        if window is not None:
            window.close()
        show_request.close(show_event)
        lock.release()
        # LAST (L39): a requester reads the event's disappearance as "the lock
        # is released", so the handle may not go before the line above.
        quit_request.close(quit_event)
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
    parser.add_argument("--quit", action="store_true",
                        help="ask a running instance to exit, then return")
    parser.add_argument("--quit-event",
                        help="the quit event name (the tests use their own)")
    return parser.parse_args(argv)


if __name__ == "__main__":
    options = _parse_args()
    if options.quit:
        # ABOVE main() and its mutex on purpose, like --self-test: asking the
        # running instance to leave must never take (or wait for) the lock.
        name = (quit_request.EVENT_NAME if options.quit_event is None
                else options.quit_event)
        sys.exit(quit_request.request_quit(name))
    sys.exit(main(start_listening=not options.paused, show=options.show,
                  self_test=options.self_test, settings_path=options.settings,
                  report_path=options.report, quit_event_name=options.quit_event))
