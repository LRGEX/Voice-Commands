"""
The status window: CustomTkinter, and ONLY on the main thread.

Tk's rule (local docs, C:\\Program Files\\Python312\\Doc\\html\\library\\tkinter.html,
section "Threading model"): an interpreter "can be used only by the one thread
that created it", and a call from another thread fails while the interpreter is
not running its event loop. So no thread but the main thread touches Tk here:

  tray thread / dispatcher  --request(kind), on_state_changed()-->  requests
  main thread               --drain() via root.after(100)-->  controller.snapshot()
                                                                 -> repaint

Every Tk-touching method starts with `_assert_main_thread()`, which records an
off-main call in `tk_violations` and raises: a regression fails loudly instead of
blocking a controller thread for a second (measured cross-thread `after`: 1.08 s
block, then RuntimeError "main thread is not in main loop").

Measured in the installed CustomTkinter 6.0.0
(%APPDATA%\\Python\\Python312\\site-packages\\customtkinter\\windows\\ctk_tk.py):
  * `CTk.__init__` withdraws + `update()`s the Tk window and leaves pending
    `after` jobs (line 74: the titlebar icon; the dpi-scaling checks), so a root
    destroyed without cancelling them prints Tcl "invalid command name ..." --
    `close()` cancels every id from `after info` first.
  * `CTk.mainloop()` deiconifies a root that was never withdrawn (155-166), so
    `__init__` withdraws before the loop runs and a hidden start stays hidden.
  * `CTkSwitch.toggle()` runs the switch's `command`; `select()`/`deselect()` do
    not (ctk_switch.py:407-427): a click is simulated with toggle(), the state is
    rendered with select()/deselect().
  * `root.protocol("WM_DELETE_WINDOW", handler)` makes the window manager run
    `handler` when the close button is pressed; the return value is the Tcl
    command name (`root.tk.call(name)` runs the same handler).
"""

import queue
import threading
import time

import customtkinter as ctk

from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED

TITLE = "Voice Commands"
GEOMETRY = "440x560"
MIN_SIZE = (380, 420)
DRAIN_MS = 100           # the drain timer: idle drain does no work at all
HISTORY_ROWS = 20        # newest first, out of the controller's 50
TOGGLE_THREAD = "vcv-toggle"

ACCENT = "#3b8ed0"       # the one accent colour: a fired trigger, the status dot
MUTED = "#8c8c8c"
DOT_COLOURS = {STATE_LISTENING: "#2ea043", STATE_PAUSED: MUTED, STATE_ERROR: "#c82828"}
NO_COMMANDS = "No commands loaded yet \u2014 turn Listening on"
NOTHING_YET = "nothing yet"

REQUEST_REFRESH = "refresh"
REQUEST_OPEN = "open"
REQUEST_EXIT = "exit"


class StatusWindow:
    """The one window of the app, for one AppController."""

    def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS):
        self.controller = controller
        self.on_exit = on_exit
        self.drain_ms = drain_ms
        self.requests = queue.Queue()   # written from any thread, read by drain()
        self.tk_violations = []         # (thread name, method) for an off-main Tk call
        self.command_labels = []
        self.recent_labels = []
        self._rendered = {}
        self._running = False
        self._closed = False
        self._dirty = True
        self._exit_requested = False
        ctk.set_appearance_mode("dark")
        self.root = ctk.CTk() if root is None else root
        self.root.title(TITLE)
        self.root.geometry(GEOMETRY)
        self.root.minsize(*MIN_SIZE)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()
        self.root.withdraw()
        controller.subscribe(self.on_state_changed)

    # ---- read-only view (used by the tests too) ---------------------------
    @property
    def status_text(self):
        """Exactly the text the header shows."""
        self._assert_main_thread()
        return self.status_label.cget("text")

    @property
    def dot_colour(self):
        return self._rendered.get("dot", MUTED)

    # ---- what other threads may call: queue only --------------------------
    def request(self, kind):
        """Ask the window to do something. Tk-free, so the tray thread may call."""
        self.requests.put(kind)

    def on_state_changed(self):
        """The controller's subscriber: Tk-free, so the dispatcher may call it."""
        self.requests.put(REQUEST_REFRESH)

    # ---- the main thread's side -------------------------------------------
    def start(self, show=False):
        """Arm the drain timer; called right before root.mainloop()."""
        self._assert_main_thread()
        self._running = True
        if show:
            # After the loop is up: CTk.mainloop() re-withdraws on its first pass.
            self.root.after(0, self.show)
        self.root.after(0, self.drain)

    def drain(self):
        """Read the queue and repaint what changed; the ONLY place Tk is written."""
        self._assert_main_thread()
        work = False
        while True:
            try:
                kind = self.requests.get_nowait()
            except queue.Empty:
                break
            work = True
            if kind == REQUEST_OPEN:
                self.show()
            elif kind == REQUEST_EXIT:
                self._exit_requested = True
        if work or self._dirty:
            self._dirty = False
            self._render()
        if self._exit_requested:
            self._shutdown()
        elif self._running:
            self.root.after(self.drain_ms, self.drain)

    def show(self):
        """The tray's "Open window" (on the main thread)."""
        self._assert_main_thread()
        self.root.deiconify()
        self.root.lift()

    def hide(self):
        """The close button: hide to the tray, keep listening."""
        self._assert_main_thread()
        self.root.withdraw()

    def close(self):
        """Stop the Tk loop and destroy the root; safe to call twice."""
        if self._closed:
            return
        self._assert_main_thread()
        self._closed = True
        self._running = False
        for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            try:
                self.root.after_cancel(job)
            except Exception:                  # noqa: BLE001 - a job that already ran
                pass
        self.root.quit()
        self.root.destroy()

    # ---- the widgets -------------------------------------------------------
    def _build(self):
        self._assert_main_thread()
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(5, weight=1)

        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))
        header.grid_columnconfigure(1, weight=1)
        self.dot_label = ctk.CTkLabel(header, text="\u25cf", width=18,
                                      font=ctk.CTkFont(size=18), text_color=MUTED)
        self.dot_label.grid(row=0, column=0, padx=(0, 8))
        ctk.CTkLabel(header, text=TITLE,
                     font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=1, sticky="w")
        self.status_label = ctk.CTkLabel(header, text="paused", anchor="e")
        self.status_label.grid(row=0, column=2, sticky="e")

        switch_row = ctk.CTkFrame(self.root, fg_color="transparent")
        switch_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        switch_row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(switch_row, text="Listening").grid(row=0, column=0, sticky="w")
        self.listening_switch = ctk.CTkSwitch(switch_row, text="",
                                              command=self._on_switch)
        self.listening_switch.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(self.root, text="Commands", anchor="w",
                     font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=2, column=0, sticky="ew", padx=16)
        self.commands_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        self.commands_frame.grid(row=3, column=0, sticky="new", padx=16, pady=(2, 10))
        self.commands_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.root, text="Recent", anchor="w",
                     font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=4, column=0, sticky="ew", padx=16)
        self.recent_frame = ctk.CTkScrollableFrame(self.root, fg_color="transparent",
                                                   height=200)
        self.recent_frame.grid(row=5, column=0, sticky="nsew", padx=16, pady=(2, 6))
        self.recent_frame.grid_columnconfigure(0, weight=1)

        self.notice_label = ctk.CTkLabel(self.root, text="", anchor="w",
                                         justify="left", wraplength=400,
                                         text_color=MUTED)
        self.notice_label.grid(row=6, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.notice_label.grid_remove()

    # ---- painting (only what changed) -------------------------------------
    def _render(self):
        self._assert_main_thread()
        snapshot = self.controller.snapshot()
        self._render_status(snapshot)
        self._render_commands(snapshot["commands"])
        self._render_history(snapshot["history"])
        self._render_notice(snapshot)

    def _render_status(self, snapshot):
        if self._rendered.get("status") != snapshot["status_text"]:
            self._rendered["status"] = snapshot["status_text"]
            self.status_label.configure(text=snapshot["status_text"])
        colour = DOT_COLOURS.get(snapshot["state"], DOT_COLOURS[STATE_PAUSED])
        if self._rendered.get("dot") != colour:
            self._rendered["dot"] = colour
            self.dot_label.configure(text_color=colour)
        # Compare with the WIDGET, never with the last snapshot: a click already
        # flips the switch before the controller answers, so a REFUSED start
        # (a run that missed its join budget, controller.py:134-139) leaves the
        # snapshot at False -- a snapshot-only cache would leave the switch ON
        # while the app is paused, until the user clicks again.
        wanted = 1 if snapshot["listening"] else 0
        if self.listening_switch.get() != wanted:
            if wanted:
                self.listening_switch.select()
            else:
                self.listening_switch.deselect()

    def _render_commands(self, commands):
        if self._rendered.get("commands") == commands:
            return
        self._rendered["commands"] = commands
        self._clear(self.commands_frame)
        self.command_labels = []
        if not commands:
            self.command_labels.append(self._label(self.commands_frame, NO_COMMANDS,
                                                   MUTED))
        else:
            for command in commands:
                text = (f'{command["phrase"]}  \u2192  {command["hotkey"]}   '
                        f'confidence {command["min_confidence"]:.2f}   '
                        f'cooldown {command["cooldown_sec"]:g}s')
                self.command_labels.append(self._label(self.commands_frame, text))
        self._place(self.command_labels)

    def _render_history(self, history):
        if self._rendered.get("history") == history:
            return
        self._rendered["history"] = history
        self._clear(self.recent_frame)
        self.recent_labels = []
        for entry in list(history)[-HISTORY_ROWS:][::-1]:   # newest first
            confidence = entry["confidence"]
            shown = "\u2014" if confidence is None else f"{confidence:.2f}"
            text = (f'{self._clock(entry["time"])}  {entry["phrase"]}  '
                    f'{shown}  {entry["outcome"]}')
            fired = entry["outcome"] == "fired"
            self.recent_labels.append(
                self._label(self.recent_frame, text, ACCENT if fired else MUTED))
        if not self.recent_labels:
            self.recent_labels.append(self._label(self.recent_frame, NOTHING_YET,
                                                  MUTED))
        self._place(self.recent_labels)

    def _render_notice(self, snapshot):
        lines = list(snapshot["errors"]) + list(snapshot["warnings"])
        if snapshot["state"] == STATE_ERROR and snapshot["message"]:
            lines.append(snapshot["message"])
        text = "\n".join(lines)
        if self._rendered.get("notice") == text:
            return
        self._rendered["notice"] = text
        if text:
            self.notice_label.configure(text=text)
            self.notice_label.grid()
        else:
            self.notice_label.grid_remove()

    @staticmethod
    def _label(master, text, colour=None):
        return ctk.CTkLabel(master, text=text, anchor="w",
                            text_color=colour if colour is not None else None)

    @staticmethod
    def _clear(frame):
        for child in frame.winfo_children():
            child.destroy()

    @staticmethod
    def _place(labels):
        for row, label in enumerate(labels):
            label.grid(row=row, column=0, sticky="w", pady=1)

    @staticmethod
    def _clock(seconds):
        return time.strftime("%H:%M:%S", time.localtime(seconds))

    # ---- the switch and the close button ----------------------------------
    def _on_switch(self):
        """A click: `toggle()` can stop a listener for up to 2 s, so never on Tk."""
        self._assert_main_thread()
        threading.Thread(target=self._toggle, name=TOGGLE_THREAD,
                         daemon=True).start()

    def _toggle(self):
        try:
            self.controller.toggle()
        finally:
            self.request(REQUEST_REFRESH)     # paint the outcome, even after an error

    def _on_close(self):
        self.hide()

    def _shutdown(self):
        """The exit request, on the main thread: the app's own end-to-end stop."""
        self._running = False
        if self.on_exit is not None:
            self.on_exit()
        else:
            self.controller.exit()
            self.close()

    # ---- the thread rule ---------------------------------------------------
    def _assert_main_thread(self):
        """Refuse a Tk call from any other thread (measured: it blocks or raises)."""
        current = threading.current_thread()
        if current is threading.main_thread():
            return
        self.tk_violations.append(current.name)
        raise RuntimeError("Tk was called from thread " + current.name)
