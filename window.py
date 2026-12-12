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

Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
  * The editor lived in a `CTkTabview` until v2-01 replaced it with the design's
    `CTkSegmentedButton` + three plain frames; the widget fact is the same and
    is measured on the segmented button itself: `set(value)` WITHOUT
    `from_button_callback` does not run the command (ctk_segmented_button.py:
    378-400), so `show_commands_tab()` sets the segment silently and then runs
    the window's own handler, exactly what a click runs.
  * `CTkEntry(textvariable=...)` binds the variable and traces it
    (ctk_entry.py:38, 75-76, 90); `StringVar.trace_add("write", cb)` (tkinter,
    https://docs.python.org/3/library/tkinter.html#tkinter.Variable) then fires
    on typed text AND on `insert`/`set`, which is what "live" validation means.
  * `CTkSlider(variable=...)`: a drag writes the variable and then calls the
    command (ctk_slider.py:328-347), while `set()` writes the variable but does
    NOT call the command (:382-402). The form therefore validates on the
    variable's trace, never on the command alone.
  * `CTkSlider` quantizes to `number_of_steps` (:375-381); 50-100 in 50 steps
    gives the design's 1 % step. The % value label is driven by the form's own
    trace on the slider's variable, never by `command=` (L23: `set()` writes the
    variable but does not run the command).
  * The hotkey recorder (v2-03) reads Tk key events ONLY: while armed it binds
    `<KeyPress>` on this window's root and unbinds on every exit path; no
    `keyboard` hook is ever installed. MEASURED on this PC: Tk delivers a
    KeyPress to the FOCUS window, and the win32 state bits are Ctrl 0x4, Shift
    0x1 and Alt 0x20000 (tkWinX.c:1378 ALT_MASK; tkInt.h:1020). The mapping
    itself is pure and lives in widgets.py (`hotkey_from_event`).

Microphone picker (v1-01b), same installed CustomTkinter 6.0.0:
  * `CTkOptionMenu.cget("values")` returns a copy of the list (:331-332) and
    `configure(values=...)` replaces it WITHOUT touching the selection
    (:271-273); `set(value)` writes the shown value but does not validate it
    against `values` and does not run the command (:385-395), while a real
    dropdown pick runs it (:365-375). So a label that is not a device ("Windows
    default", "<name> (not connected)", "device <n> (legacy index)") is
    display-only and the window maps it back to the saved value itself.
  * The list is read on the Tk thread: `import sounddevice` costs 262 ms and
    happens when this module is imported (listener.py imports it at line 48),
    while the first `query_devices()` is measured 0.2 ms. Refresh re-initializes
    PortAudio (57-262 ms), so it runs on DEVICES_THREAD through the controller.

The v2 shell (v2-01), MEASURED in the same CustomTkinter 6.0.0:
  * `CTkSegmentedButton.set(value)` does NOT run the command (:378-400, only a
    real click passes `from_button_callback`); `configure(values=[...])` keeps
    `_current_value` stale, so a changed "Commands (n)" label needs a second
    `set()` of the selected value.
  * `ctk.set_appearance_mode("system")` is accepted, but `get_appearance_mode()`
    only ever reports "Light"/"Dark" (customtkinter/__init__.py:60-65); a tuple
    colour repaints live when the mode changes.
  * `root.iconbitmap(path)` sets `_iconbitmap_method_called`, so CTk's
    `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) leaves it alone;
    `iconphoto` does not, and is silently replaced (ctk_tk.py:62, 240-247).
    Tk documents iconbitmap for Windows .ico icons:
    https://docs.python.org/3/library/tkinter.html#tkinter.Wm.wm_iconbitmap
  * A CTk root ALWAYS has a pending `after` job (the AppearanceModeTracker's
    30 ms loop, appearance_mode_tracker.py:11/35/92), so an animation is pinned
    by ITS job id, never by "after info is empty".
"""

import ctypes
import dataclasses
import gc
import math
import os
import queue
import sys
import threading
import time
import tkinter
import tkinter.filedialog

import customtkinter as ctk
import keyboard
from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import \
    AppearanceModeTracker
from PIL import Image, ImageTk
from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker

import actions
import autostart
import error_log
import icons
import settings
import ui_icons
import ui_theme
import version
import widgets
from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
from listener import (app_dir, input_device_names, resolve_model_path,
                      unknown_words)

# v3-01: CTk's appearance switch withdraws and re-deiconifies the ROOT
# (ctk_tk.py:276-331). The flag is a CLASS attribute read by that method, so it
# is set before the first CTk root exists: app.py imports this module before
# StatusWindow creates the root. The titlebar is then coloured by
# _set_titlebar_colour() below, with CTk's own DwmSetWindowAttribute call.
ctk.CTk._deactivate_windows_window_header_manipulation = True

TITLE = "Voice Commands"
GEOMETRY = "480x660"       # the v2 window (design/ui-v2.html .window)
MIN_SIZE = (440, 560)
DRAIN_MS = 100           # the drain timer: idle drain does no work at all
HISTORY_ROWS = 20        # newest first, out of the controller's 50
TOGGLE_THREAD = "vcv-toggle"
AUTOSTART_THREAD = "vcv-autostart"   # the Run-key write, never on Tk (L31)
APPLY_THREAD = "vcv-apply"
DEVICES_THREAD = "vcv-devices"
SETTINGS_THREAD = "vcv-settings"   # export/import file I/O, never on Tk
MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load

ACTIVITY_TAB = "Activity"
COMMANDS_TAB = "Commands"
COMMANDS_HEADER = "Your commands"   # v3-33 (F31): no second count
# v3-35 (F27): the lead line under the header (design/ui-v3-refine.html:290).
COMMANDS_LEAD = ("Only these phrases are recognised. Any other speech, in any "
                 "language, is ignored.")
SETTINGS_TAB = "Settings"
CHECKING_MODEL = "Checking the model\u2026"
MODEL_FAILED = "The model could not be loaded: "
VOCABULARY_WARNING = "The model does not know: "
SETTINGS_BROKEN = ("settings.json could not be loaded (see the messages above): "
                   "fix settings.json by hand, then restart")
# v3-38 (I67): 0 commands is a normal state with its own copy and one way out
# (the same Add path as the header button).
NO_COMMANDS_TITLE = "No commands yet"
NO_COMMANDS_SUBTITLE = "Add a command to start"
NO_COMMANDS_SWITCH_HINT = "Add a command first"
EMPTY_STATE_LINE = "Say a short phrase, and the app presses the key you choose."
ACTIVITY_NO_COMMANDS = "No commands yet."
ACTIVITY_ADD_FIRST = "Add your first command"
FORM_ADD_TITLE = "New command"
FORM_EDIT_TITLE = "Edit command"
FORM_SAVE_TITLE = "Save"
ADD_BUTTON = "Add command"
# v3-34 (F4): phrase and action first, everything else behind a disclosure
# (design/ui-v3-refine.html scene 4, user I66 "Everything").
# v3-35 (F18): the state is a DRAWN chevron (ui_icons.py), never a glyph.
MORE_OPTIONS_LABEL = "More options"
MORE_OPTIONS_CLOSED_ICON = "chevron_right"
MORE_OPTIONS_OPEN_ICON = "chevron_down"
MORE_SUMMARY = "\u00b7 fires at {percent}%+ \u00b7 {cooldown} s cooldown \u00b7 {apps}"
MORE_ANY_APP = "any app"
# The hidden fields' defaults: any other value opens the section at once.
MORE_DEFAULT_CONFIDENCE = 0.9
MORE_DEFAULT_COOLDOWN = "3"
MORE_DEFAULT_SILENCE_DELAY = "2"

# ---- the Commands tab (v2-03, design #p-commands) -------------------------
PHRASE_HELP = ("Two or more English words. Longer, unusual phrases trigger by "
               "mistake less often.")
PHRASE_KNOWN = "All words known to the speech model"
SKIPPED_PREFIX = "Skipped: the model does not know \u201c"
CONFIDENCE_HELP = "Higher = fewer false triggers, may miss you"
COOLDOWN_HELP = "seconds"
COOLDOWN_EXTRA = "Must be 60 seconds or less"
COOLDOWN_MAX = 60.0
COOLDOWN_STEP = 0.5
# v3-11: the per-command foreground app filter (I46): a comma-separated list
# of executable names, empty = any app.
APPS_FIELD_LABEL = "Only in apps"
PICK_APP_LABEL = "Pick running app"
APPS_HELP = "Empty = any app (e.g. Wow.exe)"
NO_RUNNING_APPS = "No running apps found"
APPS_BADGE_PREFIX = "Only in "
# v3-21: the per-command ON/OFF switch, alias summary and silence re-fire badge.
CARD_OFF_STATUS = "Off"
ALIASES_BADGE_PREFIX = "Also: "
REFIRE_BADGE = "Repeats after {delay:g} s silence"
CARD_ALIAS_MAX = 38
ALIASES_FIELD_LABEL = "Aliases (optional)"
ALIASES_HELP = "Comma-separated extra phrases (e.g. clip that, save clip)"
REFIRE_FIELD_LABEL = "Fire again after silence"
SILENCE_DELAY_LABEL = "Silence delay (s)"
# Tk has no CSS text-overflow: in the 480 px window a card line fits ~44
# characters at FONT 14 bold, so the card ellipsizes past that (design .cmd
# .phrase :146 ellipsizes ON OVERFLOW). The Recent tab keeps its own limit.
CARD_PHRASE_MAX = 44
RECORDER_IDLE = "Click, then press the keys"
RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
PAUSE_RECORDER_IDLE = "Click to record"
PAUSE_RECORDER_ARMED = "Press keys\u2026"
# v3-33 (F15): the pause field's text is 20 design px (25 physical) tall, so it
# and its 2 px inset stay INSIDE the field's 35 physical px and never cover the
# 1 px border (a CTkLabel's default 28 is 35 physical = the whole field).
PAUSE_FIELD_TEXT_H = 20
# The live held-modifier preview of an armed recorder ("●  Ctrl + …").
MODIFIER_ORDER = ("ctrl", "alt", "shift", "win")


def _ordered_modifiers(modifiers):
    """The known modifier names in the design's order, deduplicated."""
    held = {str(name).lower() for name in modifiers or ()}
    return [name for name in MODIFIER_ORDER if name in held]


def _modifier_preview_text(modifiers, hint=""):
    """The armed field's label while modifiers are held down."""
    names = [widgets.pretty_key(name) for name in _ordered_modifiers(modifiers)]
    return "\u25cf  " + " + ".join(names) + " + \u2026" + hint
TYPE_INSTEAD = "Type it instead"
RECORD_INSTEAD = "Record it instead"
CLEAR_HOTKEY = "Clear"
# v3-16: the editor's Action type selector, one human label per action type.
ACTION_TYPE_LABELS = {
    actions.ACTION_HOTKEY: "Hotkey",
    actions.ACTION_MEDIA: "Media key",
    actions.ACTION_TYPE: "Type text",
    actions.ACTION_LAUNCH: "Launch app",
    actions.ACTION_URL: "Open URL",
}
ACTION_TYPE_VALUES = {label: value
                      for value, label in ACTION_TYPE_LABELS.items()}
ACTION_TYPE_CHOICES = tuple(ACTION_TYPE_LABELS.values())
MEDIA_VALUES = {label: value for value, label in actions.MEDIA_LABELS.items()}
MEDIA_CHOICES = tuple(actions.MEDIA_LABELS.values())
ACTION_TYPE_FIELD_LABEL = "Action type"
BROWSE_EXECUTABLE = "Browse\u2026"
ACTION_ARGS_FIELD_LABEL = "Arguments (optional)"
ACTION_HELP = "What this command runs"
MEDIA_FIELD_LABEL = "Media key"
TEXT_FIELD_LABEL = "Text to type"
PATH_FIELD_LABEL = "Executable"
URL_FIELD_LABEL = "URL"
# v3-37 (F8): the card's TWO actions. "Test voice" REPORTS the confidence of
# this command's own phrase against its threshold and presses nothing; the old
# Test is "Run action" with a visible countdown, so the user can switch to the
# game first (a game-scoped hotkey goes to the foreground window).
VOICE_TEST_BUTTON = "Test voice"
RUN_ACTION_BUTTON = "Run action"
VOICE_TEST_SAY = "Say \u201c{phrase}\u201d now"
VOICE_TEST_FINISHED = "Test finished"
VOICE_TEST_LISTENING = "Listening for 5 s. Nothing is pressed during a test."
VOICE_TEST_HEARD_FIRE = "Heard \u201c{spoken}\u201d at {percent}%. It would fire."
VOICE_TEST_HEARD_BELOW = ("Heard \u201c{spoken}\u201d at {percent}%, below "
                          "{threshold}%. It would NOT fire.")
VOICE_TEST_NOTHING = "Nothing heard. Check the microphone or speak closer."
VOICE_TEST_TURN_ON = "Turn on Listening to test your voice."
VOICE_TEST_DISABLED = "Turn this command on to test it."
VOICE_TEST_LOWER = "Lower the threshold"
VOICE_TEST_SCALE_LOW = "0%"
VOICE_TEST_SCALE_NEEDS = "needs {percent}%"
VOICE_TEST_SCALE_HIGH = "100%"
VOICE_TEST_PULSE_MS = 500          # the record dot's pulse: ONE `after` job
RUN_ACTION_STEPS = 3              # "Pressing in 3\u2026" then 2, 1, send
RUN_ACTION_STEP_MS = 1000         # one countdown second
RUN_ACTION_SENT_MS = 2000         # how long "Sent Alt+C" stays on the button
RUN_ACTION_PRESSING = "Pressing in {step}\u2026"
RUN_ACTION_SENT = "Sent {summary}"
EDIT_BUTTON = "Edit"
DELETE_BUTTON = "Delete"
# v3-36 (F30/F39): the delete toast and the card's Duplicate action.
UNDO_MS = 8000                    # how long a saved delete keeps its Undo
UNDO_DELETED = "Deleted \u201c{phrase}\u201d"
UNDO_BUTTON = "Undo"
DUPLICATE_BUTTON = "Duplicate"
# v3-35 (F18/F24): the design's plain card meta (design/ui-v3-refine.html:298).
CARD_CONFIDENCE = "fires at {percent}%+"
CARD_COOLDOWN = "{cooldown:g} s cooldown"
STORED_CONFIDENCE = "Stored {stored}% raised to 50% on save"

# ---- the header (v2-01) ---------------------------------------------------
TITLE_LISTENING = "Listening"
TITLE_PAUSED = "Paused"
TITLE_ERROR = "Microphone problem"
HEADER_TITLES = {STATE_LISTENING: TITLE_LISTENING, STATE_PAUSED: TITLE_PAUSED,
                 STATE_ERROR: TITLE_ERROR}
HEADER_PAUSED_HINT = "Turn on to listen for your commands"
# v3-35 (F28): the master switch names itself in BOTH states (design .master).
LISTENING_LABEL = "Listening"
# The mark E (v3-05, design/Listening mode animation-html.zip): a 42 px header
# cell holding a ~34 px mark, so the 1.25x halo only clips where its alpha is
# near 0 (Gate 1 decision).
ORB_SIZE = 42
MARK_SIZE = 34
ANIM_MS = 50               # 20 fps: offsets 0.45/0.15/-0.15 s = 9/3/-3 frames
ANIM_LOOP_FRAMES = 36      # bounce 0.9 s + halo 1.8 s = 36 frames, both periodic
ANIM_MORPH_FRAMES = 9      # 0.45 s V -> bars (and bars -> V on pause)
MORPH_BEZIER = (0.4, 0.0, 0.2, 1.0)   # cubic-bezier(.4,0,.2,1)
# v3-35: the drawn line icons' own side (CTk px, scaled by CTk itself).
ICON_SIZE = 14
BAR_MIN = 0.35             # scaleY .35 to 1 around the bar's centre
BAR_OFFSETS = (9, 3, -3)   # m1 +0.45 s, m2 +0.15 s, m3 -0.15 s
HALO_MIN = 0.85            # scales .85 -> 1.25 while fading .5 -> 0
HALO_MAX = 1.25
HALO_ALPHA = 0.5
HALO_REFERENCE = 160       # the design states the halo's radius/width at 160 px
ABOUT_DEVELOPER_TITLE = "Developed by"
ABOUT_LOGO_HEIGHT = 16     # <= the FONT_SUB value line (~16 px)

# The design's state colours (ui_theme), as (light, dark) tuples.
MUTED = ui_theme.MUTED
# v3-32 (F7): the form/notice WARN line is TEXT, so it uses the
# "warning" text token (WARN itself stays the fill a meter or a chip paints).
WARNING = ui_theme.WARN_TEXT
MARK_COLOURS = {STATE_LISTENING: ui_theme.MARK_ON,
                STATE_PAUSED: ui_theme.MARK_OFF,
                STATE_ERROR: ui_theme.MARK_ERROR}

# Windows' "Show animations" switch (SPI_GETCLIENTAREAANIMATION, 0x1042):
# https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-systemparametersinfow
SPI_GETCLIENTAREAANIMATION = 0x1042


class _WindowImage(ctk.CTkImage):
    """A CTkImage whose PhotoImages bind to THIS window's Tk root.

    CTkImage.create_scaled_photo_image builds `ImageTk.PhotoImage(source)` with
    no master (customtkinter/windows/widgets/image/ctk_image.py:88-104), so the
    image binds to `tkinter._default_root`. The app has exactly one root, but a
    second root (the test harness) then gets `image "pyimageN" doesn't exist`;
    passing the window's own root fixes it for both.
    """

    def __init__(self, master, **kwargs):
        self._master = master
        super().__init__(**kwargs)

    def _scaled(self, image, scaled_size, cache):
        if scaled_size not in cache:
            cache[scaled_size] = ImageTk.PhotoImage(
                image.resize(scaled_size), master=self._master)
        return cache[scaled_size]

    def _get_scaled_light_photo_image(self, scaled_size):
        return self._scaled(self._light_image, scaled_size,
                            self._scaled_light_photo_images)

    def _get_scaled_dark_photo_image(self, scaled_size):
        return self._scaled(self._dark_image, scaled_size,
                            self._scaled_dark_photo_images)


def _bezier_axis(first, second, t):
    """One axis of a cubic Bezier from 0 to 1 with controls `first`/`second`."""
    inverse = 1 - t
    return (3 * inverse * inverse * t * first
            + 3 * inverse * t * t * second
            + t * t * t)


def cubic_bezier(x1, y1, x2, y2, x):
    """The CSS cubic-bezier(x1,y1,x2,y2) output at time fraction `x`.

    https://www.w3.org/TR/css-easing-1/#cubic-bezier-easing-functions
    The x axis is solved by bisection (the control points are not a function
    of x otherwise); 30 halvings are well below one pixel at 20 fps.
    """
    low, high = 0.0, 1.0
    for _ in range(30):
        middle = (low + high) / 2
        if _bezier_axis(x1, x2, middle) < x:
            low = middle
        else:
            high = middle
    return _bezier_axis(y1, y2, (low + high) / 2)


def morph_ease(progress):
    """The design's morph timing: cubic-bezier(.4,0,.2,1), both directions."""
    return cubic_bezier(*MORPH_BEZIER, progress)


def reduced_motion():
    """True when Windows animations are OFF (SPI_GETCLIENTAREAANIMATION)."""
    if not hasattr(ctypes, "windll"):
        return False
    enabled = ctypes.c_int(1)
    try:
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0)
    except Exception:                  # noqa: BLE001 - no API: keep animating
        return False
    return bool(ok) and not bool(enabled.value)
# The Settings tab's theme control: label -> the stored value.
THEME_VALUES = {"Dark": "dark", "Light": "light", "System": "system"}
THEME_LABELS = {value: label for label, value in THEME_VALUES.items()}
# A theme pick is applied live and saved through the serialised apply (L32); when
# it cannot be saved the live mode is put back and the reason is shown, so the
# window never claims a theme the file does not hold (audit m4).
THEME_NOT_SAVED = "The theme was not saved"
THEME_BROKEN_SETTINGS = ("The theme was not saved: settings.json could not be "
                         "loaded, so nothing may be written over it")
THEME_SAVE_RUNNING = ("The theme was not saved: a save is already running, so "
                      "pick it again in a moment")
THEME_NOT_LOADED = ("The theme was not saved: the settings are still loading, "
                    "so pick it again in a moment")

# ---- the Settings tab (v2-04, design #p-settings) --------------------------
SETTINGS_HELP = ("Speak to test. The bar should move; the app listens only for "
                 "your phrases.")
# v3-31 (F10): while not listening the meter cannot move, so the help says how.
MIC_HELP_PAUSED = "Turn on Listening to test the microphone."
AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
SOUND_TITLE = "Sound on trigger"
SOUND_SUBTITLE = "A short chime when a command fires"
SOUND_TEST = "Play sample"          # v2-07: hear the cue once (v3-33: a link)
APPEARANCE_TITLE = "Appearance"
ABOUT_VERSION_TITLE = "Version"
ABOUT_MODEL_TITLE = "Speech model"
ABOUT_SETTINGS_TITLE = "Settings file"
ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
# v3-35 (F27): the About card's Help row and its link (the repo's README).
ABOUT_HELP_TITLE = "Help"
ABOUT_HELP_VALUE = "How it works and FAQ"
HELP_LINK = "Open on GitHub"
HELP_URL = "https://github.com/LRGEX/Voice-Commands#readme"
OPEN_SETTINGS = "Show in folder"
# v3-33 (F17): ONE right-aligned control column of the mockup's `.set` row
# (design/ui-v3-refine.html:194 `grid-template-columns: 1fr 150px`). The column
# must fit the widest control PLUS that control's own leading pad: the
# Appearance selector measures 167 px and its `padx=(12, 0)` scales to 15 px,
# so a 170 px column let it push itself to 182 and the column went unequal.
SETTING_CONTROL_WIDTH = 182
EXPORT_SETTINGS = "Export\u2026"
IMPORT_SETTINGS = "Import\u2026"
SETTINGS_BACKUP_HELP = "Save or restore your commands and settings as JSON"
SETTINGS_EXPORTED = "Settings exported to "
SETTINGS_IMPORTED = "Settings imported"
SETTINGS_EXPORT_FAILED = "Could not export the settings: "
SETTINGS_IMPORT_FAILED = "Could not import the settings: "
# The .kv grid's value column, in DESIGN pixels (CTkFont sizes are unscaled
# pixels, ctk_font.py:38-43; the widget scales both the column and the text).
ABOUT_PATH_WIDTH = 240
# The UPDATES card (v3-26): the controller's own update state, painted here.
UPDATE_CHECK = "Check for updates"
UPDATE_CHECKING = "Checking for updates\u2026"
# v3-33 (F14): the version is drawn ONCE, in About; the Updates card names the
# state instead, and adds the check time once a check finished in this run.
UPDATE_LATEST = "You're on the latest version"
UPDATE_LATEST_CHECKED = "You're on the latest version \u00b7 checked {when}"
UPDATE_AVAILABLE = "Update available: {version}"
UPDATE_DOWNLOADING = "Downloading {version}\u2026"
UPDATE_DOWNLOADING_PCT = "Downloading {version}\u2026 {percent}%"
UPDATE_INSTALLING = "Installing update\u2026"
UPDATE_INSTALL = "Update to {version}"
UPDATE_ACTION = "Update"
UPDATE_DISMISS = "Dismiss"
UPDATE_FAILED = "Update check failed"
UPDATE_SOURCE_NOTE = ("This copy was started from source, so it cannot "
                      "update itself.")
# A sound pick that cannot be saved is put back and explained, like the theme.
SOUND_NOT_SAVED = "The sound setting was not saved"
SOUND_BROKEN_SETTINGS = ("The sound setting was not saved: settings.json could "
                         "not be loaded, so nothing may be written over it")
SOUND_SAVE_RUNNING = ("The sound setting was not saved: a save is already "
                      "running, so flip it again in a moment")
SOUND_NOT_LOADED = ("The sound setting was not saved: the settings are still "
                    "loading, so flip it again in a moment")
# The global pause/resume hotkey row (v3-13): the same apply-path guards, and a
# refused registration is explained on the row (nothing else reads it).
PAUSE_TITLE = "Pause hotkey"
PAUSE_SUBTITLE = "Toggle listening globally"
PAUSE_SAVE = "Save"
PAUSE_CLEAR = "Clear"
PAUSE_NOT_SAVED = "The pause hotkey was not saved"
PAUSE_BROKEN_SETTINGS = ("The pause hotkey was not saved: settings.json could "
                         "not be loaded, so nothing may be written over it")
PAUSE_SAVE_RUNNING = ("The pause hotkey was not saved: a save is already "
                       "running, so try it again in a moment")
PAUSE_NOT_LOADED = ("The pause hotkey was not saved: the settings are still "
                    "loading, so try it again in a moment")
PAUSE_NOT_ACTIVE = "The pause hotkey could not be registered"

# ---- the Activity tab (v2-02, design #p-activity) --------------------------
LISTENING_STOPPED = "Listening stopped."
TRY_AGAIN = "Try again"
# v3-23: the controller is polling for a disconnected microphone itself.
RECONNECT_WAITING = "Waiting for microphone\u2026"
LAST_EMPTY = "Say one of your commands. It shows here."
# v3-31 (F3/F21): the empty Last-trigger card follows the listening state.
LAST_PAUSED = "Paused. Your commands do nothing until you turn on Listening."
LAST_PHRASES = "Say {phrases}{stop} The result shows here."   # F21, up to 3
LAST_PHRASES_MAX = 3
START_LISTENING = "Start listening"      # F3: the same toggle as the header
LAST_FLASH_MS = 1500                     # F35: the saved card's ACCENT border
RECENT_EMPTY = "No activity yet"
LEVEL_OFF = "off"            # the meter's dB cell while not listening
LEVEL_HOT = 0.85             # above this share the meter turns warn
METER_TAU = 0.08             # s: how fast the bar falls toward a LOWER level
METER_SNAP = 0.005           # a gap this small is drawn as settled
_meter_clock = time.monotonic  # the smoothing's clock (a test seam)
RECENT_PHRASE_MAX = 24       # characters before a Recent phrase is ellipsized
# The Recent row's CTkLabel geometry (v3-03): a 28 px label with 7 px pady.
RECENT_LABEL_HEIGHT = 28
RECENT_ROW_PAD = 7
RECENT_TIME_WIDTH = 58
RECENT_CONF_WIDTH = 34
# v3-35 (F22): a low-confidence row names the command's own threshold.
LOW_CONFIDENCE_CHIP = "{percent}% \u00b7 needs {threshold}%"

REQUEST_REFRESH = "refresh"
REQUEST_OPEN = "open"
REQUEST_EXIT = "exit"
REQUEST_APPLIED = "applied"      # (REQUEST_APPLIED, ok, message) from APPLY_THREAD
REQUEST_DEVICES = "devices"      # (REQUEST_DEVICES, names, message) from DEVICES_THREAD
REQUEST_EXPORTED = "exported"    # (REQUEST_EXPORTED, ok, message) from SETTINGS_THREAD
REQUEST_IMPORTED = "imported"    # (REQUEST_IMPORTED, ok, message) from SETTINGS_THREAD
_KEEP_MIC = object()             # "use the loaded mic_device" for _start_apply

# The Microphone section's labels; only "Windows default" and a real device name
# can be saved -- the other two map back to the setting they show.
MIC_DEFAULT = "Windows default"
MIC_DEFAULT_MIC = "Windows default mic"   # the header subtitle's wording (design:374)


def mic_display_name(name):
    r"""A device name as the design shows it: "Microphone (X)" -> "X".

    design:374/497 strip the wrapper with replace(/^Microphone \(|\)$/g, ""):
    the prefix and the closing bracket are removed independently.
    """
    if name.startswith("Microphone ("):
        name = name[len("Microphone ("):]
    if name.endswith(")"):
        name = name[:-1]
    return name


MIC_NOT_CONNECTED = "{name} (not connected)"
MIC_LEGACY = "device {index} (legacy index)"
# v3-35 (F34): the refresh control is icon-only, so it carries a tooltip.
REFRESH_MIC_TOOLTIP = "Refresh the microphone list"
DISMISS_TOOLTIP = "Dismiss"
MIC_REFRESHED = "Microphones refreshed"
MIC_UNREADABLE = "Could not read the microphones: {}"

# The App section (v1-03): the real HKCU Run key, so it needs a frozen build.
AUTOSTART_TITLE = "Start with Windows"
AUTOSTART_UNAVAILABLE = autostart.AVAILABLE_IN_EXE   # ONE copy of the user string


class StatusWindow:
    """The one window of the app, for one AppController."""

    def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
                 open_settings=None, list_running_apps=None,
                 browse_executable=None, read_modifiers=None,
                 browse_export_path=None, browse_import_path=None,
                 open_url=None):
        self.tk_violations = []         # (thread name, method) for an off-main Tk call
        self._assert_main_thread()
        self.controller = controller
        self.on_exit = on_exit
        self.drain_ms = drain_ms
        # v3-35 (F27): About's Help link opens the repo README. Stored raw and
        # resolved in the click handler (L67), so a test injects its own opener
        # and `tests/conftest.py`'s no_real_action guard covers the default.
        self._open_url = open_url
        # v3-35 (F18/F34): every drawn icon's CTkImage, per (name, colour,
        # size, scaling); one image carries the light AND dark drawing.
        self._icon_images = {}
        # About's Open shows the settings FOLDER: `os.startfile` hands it to the
        # shell (https://docs.python.org/3/library/os.html#os.startfile), and an
        # injected opener keeps Explorer out of the tests (L27).
        self._open_settings = (os.startfile if open_settings is None
                               else open_settings)
        # v3-11: the running-app list the inline picker shows; a test injects
        # its own list, so no test walks the live desktop.
        import foreground_app
        self._list_running_apps = (foreground_app.running_app_names
                                   if list_running_apps is None
                                   else list_running_apps)
        # v3-16: the launch Browse button's file dialog. Resolved to the real
        # `tkinter.filedialog.askopenfilename` in the click handler (L67), so a
        # test injects its own and no test can open an OS dialog.
        self._browse_executable = browse_executable
        # v3-22: the About card's Export/Import file dialogs. Stored raw and
        # resolved in the click handlers (L67), so a test injects its own and no
        # test can open a real OS dialog.
        self._browse_export_path = browse_export_path
        self._browse_import_path = browse_import_path
        # v3-17: the Win32 modifier state the recorders read. Resolved in the
        # body (L67) so a test injects a deterministic set and no test touches
        # the real OS key state.
        self._read_modifiers = (widgets.win32_pressed_modifiers
                                if read_modifiers is None else read_modifiers)
        self.requests = queue.Queue()   # written from any thread, read by drain()
        # The Activity tab (v2-02): the banners on show, the Recent rows (built
        # once, then UPDATED in place), and the last trigger the card shows.
        self.banners = []
        self.banner_key = None
        # The ONE appearance callback the plain-Tk Recent rows need (v3-03).
        self._recent_appearance_callback = None
        self.recent_rows = []
        self.keys_frame = None
        self._keys_hotkey = None        # (action_type, hotkey, action_label)
        self._last_trigger = None
        self.last_start_button = None   # v3-31 (F3), built with the card
        # The Commands tab (v1-01a): one dict per row, the inline form's state.
        self.tabs = None
        self.editor_rows = []
        self.form_open = False
        self.editing_index = None       # None while adding, else the edited row
        self.pending_delete = None
        self.apply_running = False
        self.apply_message = ""
        self.editor_notice = ""
        # The v2-03 Commands tab: the inline editor card, the hotkey recorder
        # (Tk KeyPress bindings on this window only) and the live field state.
        self.form_frame = None
        self.recorder_placeholder = None
        self.recorder_hint_label = None
        self.recording = False
        # v3-11: the app-filter field and its inline running-app picker. The
        # widgets live in the editor card (built per open, reset on rebuild);
        # the frame starts hidden and the buttons list starts empty.
        self.apps_entry = None
        self.pick_app_button = None
        self.app_picker_frame = None
        self.app_picker_buttons = []
        self.apps_problem_label = None
        self.app_picker_notice_label = None
        # v3-16: the Action type selector and its per-type panels (built per
        # open, reset on rebuild) plus the controller's Test failure notice.
        self.action_type_menu = None
        self.action_type_var = None
        self.hotkey_panel = None
        self.action_panels = {}
        self.media_key_menu = None
        self.media_key_var = None
        self.action_text_entry = None
        self.action_path_entry = None
        self.action_browse_button = None
        self.action_args_entry = None
        self.action_url_entry = None
        self.action_value_var = None
        self.action_args_var = None
        self.action_problem_label = None
        self.action_test_message = ""
        self.action_test_phrase = None  # the card the message belongs to (F26)
        # v3-37 (F8): the Run action countdown / "Sent ..." line and the voice
        # test's pulse dot. Widget state only, driven by `after` jobs that are
        # cancelled when the card, the tab or the window goes away.
        self._run_countdown = None      # {"index": int, "step": int} or None
        self._run_countdown_job = None
        self._run_sent = None           # {"index": int, "text": str} or None
        self._run_sent_job = None
        self.run_action_step_ms = RUN_ACTION_STEP_MS
        self._pulse_job = None
        self._pulse_phase_on = False
        self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
        self.touched = {}               # field -> the user changed it
        self._stored_confidence = None  # the edited command's stored value
        self._stored_silence_delay = None  # the edited command's stored delay
        self._editing_enabled = True    # the edited command's enabled state
        self._loading_form = False      # populating the form, not the user
        self._syncing_confidence = False
        self._recorder_binding = None
        self._recorder_release_binding = None
        self._recorder_held_modifiers = ()
        self._recorder_hint = ""
        # The Microphone section (v1-01b): the names last read, the label ->
        # saved value map, and whether a refresh is in flight.
        self.mic_names = None
        self.mic_message = ""
        self.refreshing = False
        self._apply_closes_form = True   # the form's own Save/Delete closes it
        self._apply_mic = False          # this apply carried a picker choice
        self._apply_enabled_only = False  # a card switch: only `enabled` moved
        # v3-31 (F35): the flash after a saved EDIT (the card's own border).
        self._apply_flash_index = None
        self._flash_job = None
        self._flash_restore = None
        # v3-36 (F30): a confirmed delete's Undo. `_apply_undo` is the delete
        # THIS apply carried; `_undo` is the live (index, command) after the
        # save succeeded, and `_undo_job` its `UNDO_MS` timer.
        self._apply_undo = None
        self._undo = None
        self._undo_job = None
        self.undo_toast = None
        self.undo_label = None
        self.undo_button = None
        self._mic_values = {}
        self._mic_key = None
        self._mic_notice = None
        self._poll_job = None
        self._editor_key = None
        # v3-38 (I67): the Commands tab's 0-command card and its Add button.
        self.empty_state_frame = None
        self.empty_state_button = None
        self._rendered = {}
        self._meter_state = {}          # per meter cache key: {level, time}
        self._running = False
        self._closed = False
        self._dirty = True
        self._draining = False
        self._exit_requested = False
        # The updater's teardown callback runs on `vcv-update-teardown`, never
        # on Tk's thread: it queues the exit request and waits here for the
        # main thread's own shutdown to finish (updater.py joins it <= 8 s).
        self._teardown_done = threading.Event()
        # The v2 shell (v2-01): the visible tab and the appearance.
        self.current_tab = ACTIVITY_TAB
        # The saved theme arrives WITH the settings the controller loads (the
        # window must never resolve the real %APPDATA% path itself); until then
        # the design's default is shown.
        self.current_theme = settings.DEFAULT_THEME
        self.theme_selector = None      # built with the Settings panel
        # The v2-04 Settings tab: the sound switch, its notice, the About card
        # (the real settings path, ellipsized by pixel width) and the tab's own
        # meter pair (its cache key is "level:settings", the Activity one keeps
        # "level").
        self.sound_switch = None
        self.sound_message = ""
        self.settings_titles = []       # the three card labels (MICROPHONE...)
        self.setting_rows = {}          # "autostart"/"sound"/"appearance" rows
        # v3-33 (F17): each row's subtitle line is its own frame, so the Sound
        # "Play sample" link can sit on that line.
        self.subtitle_rows = {}
        self._sound_requested = None    # the value the last switch click asked for
        # The v3-13 pause hotkey row: the typed value, its message and the
        # saved value last shown (a save/clear goes through the ONE apply path).
        self.pause_hotkey_var = None
        self.pause_hotkey_entry = None
        self.pause_hotkey_save_button = None
        self.pause_hotkey_clear_button = None
        self.pause_hotkey_message_label = None
        # v3-14: the click-to-record field (the Commands recorder's look) and
        # its own arming state, kept apart from the Commands recorder.
        self.pause_recorder_field = None
        self.pause_recorder_body = None
        self.pause_recorder_placeholder = None
        self.pause_type_instead_button = None
        self.pause_recording = False
        self.pause_hotkey_mode = "record"
        self._pause_recorder_binding = None
        self._pause_recorder_release_binding = None
        self._pause_recorder_held_modifiers = ()
        self._pause_focus_job = None      # the FocusOut after_idle re-check
        self._pause_recorder_key = None   # (hotkey, mode, armed, held) last drawn
        self.pause_hotkey_message = ""
        self.pause_hotkey_message_color = None
        self._pause_hotkey_shown = None     # the saved value last displayed
        self._pause_hotkey_requested = None # the value the last save asked for
        self._pause_hotkey_input_error = False   # an invalid typed value is shown
        self._pause_hotkey_shown_error = None    # the registration line shown
        self.settings_level_bar = None
        self.settings_level_db_label = None
        self.settings_help_label = None     # v3-31 (F10): follows the state
        self.about_version_label = None
        self.about_model_label = None
        self.about_path_label = None
        self.about_developer_label = None
        self.about_logo_label = None    # the LRGEX logo image in the About card
        self.about_developer_image = None   # the CTkImage (an Image per theme)
        self._about_logo_sources = None      # (light, dark) PIL images, until shown
        self.open_settings_button = None
        # v3-22: the About card's Export/Import buttons and their one notice.
        self.export_settings_button = None
        self.import_settings_button = None
        self.settings_notice_label = None
        self.settings_transfer_running = False
        self.settings_notice = ""
        self._settings_transfer_path = None
        self.settings_file = None       # the full path the About card names
        # v3-26: the UPDATES card and the Activity banner's dismissal.
        self.update_status_label = None
        self.update_note_label = None
        self.update_progress_bar = None
        self.check_updates_button = None
        self.install_update_button = None
        self._update_dismissed = None   # the latest_version the user dismissed
        self._update_checked_at = None  # v3-33 (F14): when a check finished here
        self._visible = False
        # v3-34 (F4): the "More options" disclosure's state lives on the
        # window, not on the card, so a structural rebuild keeps it (the gate 1
        # note: only the destroyed widget references are nulled there).
        self.more_open = False
        self.more_frame = None
        self.more_options_button = None
        self.more_summary_label = None
        # v3-34 (F23): the root accelerators installed while the window lives.
        self._accelerator_bindings = []
        self._listening = False
        self._state = STATE_PAUSED
        self._minimised = False         # <Unmap> with wm_state() == "iconic"
        # The header mark (v3-05): the still/animation frames are drawn lazily
        # at the first use and cached at the current DPI scaling.
        self.mark_label = None
        self._mark_scale = None
        self._mark_stills = {}
        self._mark_loop = None
        self._mark_morph = None
        self._mark_unmorph = None
        self._mark_image = None
        self._mark_kind = "off"
        self._anim_job = None
        self._anim_frames = None
        self._anim_index = 0
        self._anim_mode = None       # "forward", "loop" or "reverse"
        self._theme_loaded = False      # the loaded theme was adopted once
        self.theme_message = ""         # a theme pick that could not be saved
        # The appearance mode must be set before a CTk root exists (CTk reads it
        # when it builds); the saved one follows on the first render that sees
        # the loaded settings.
        ctk.set_appearance_mode(self.current_theme)
        # The design's --win is the CTk root's fg_color (ui-v2.html:12).
        self.root = ctk.CTk(fg_color=ui_theme.WIN) if root is None else root
        # v3-01 audit finding 1: the class flag below also skips CTk's ONLY
        # constructor withdraw (ctk_tk.py:276-290), so a fresh root is `normal`
        # and alpha 1.0. `iconbitmap` is the FIRST call that maps it (measured:
        # winfo_ismapped 0 -> 1, state stays "normal"), and _build()'s
        # update_idletasks would then paint an opaque window on screen. Hide it
        # here, at once, on BOTH paths (created and passed-in), before title /
        # geometry / iconbitmap / _build.
        self.root.withdraw()
        # Pin the flag on the class of the ROOT actually built, not only on
        # `ctk.CTk`: a test harness (or any wrapper) may replace that name with
        # a factory function, and the flag is read on every appearance switch
        # (ctk_tk.py:276). In the app the module-level line above already covers
        # the pre-root window; this keeps the switch withdraw-free anyway.
        type(self.root)._deactivate_windows_window_header_manipulation = True
        # The flag also silences CTk's own titlebar call on a live OS dark/light
        # change in "system" mode (the tracker calls the root's
        # _set_appearance_mode, ctk_tk.py:333-337). Keep that call path, routed
        # to our withdraw-free DWM write.
        self.root._windows_set_titlebar_color = self._set_titlebar_colour
        self.root.title(TITLE)
        self.root.geometry(GEOMETRY)
        self.root.minsize(*MIN_SIZE)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        try:
            # iconbitmap is the route CTk's after(200) job respects (see above).
            self.root.iconbitmap(icons.window_icon_path())
        except tkinter.TclError:
            pass                        # an icon is cosmetic, never fatal
        self._set_titlebar_colour(self.current_theme)
        # v3-34 (F5): ONE focus-ring dispatcher for the whole window.
        self.focus_rings = widgets.FocusRings(self.root)
        self._build()
        # v3-05: a minimise must stop the header animation at once. Tk's
        # <Map>/<Unmap> fire for CHILD widgets too (the root is in every child's
        # bindtags), so the handler only acts on the root itself.
        self.root.bind("<Map>", self._on_root_map, add="+")
        self.root.bind("<Unmap>", self._on_root_unmap, add="+")
        self.root.withdraw()
        # v3-34 (F23): the window's keyboard accelerators; each handler acts only
        # while `_visible`. The body's <Destroy> takes them off a shared root
        # when a discarded window (tests) never calls close().
        self._bind_window_keys()
        # MEASURED: CTkFrame.bind forwards to the internal `_canvas`
        # (ctk_frame.py:185-190), so the body's own <Destroy> is bound through
        # the tkinter base -- otherwise the discarded test window's root
        # bindings would survive on a shared root.
        tkinter.Frame.bind(self.body, "<Destroy>", self._on_body_destroy)
        controller.subscribe(self.on_state_changed)

    # ---- read-only view (used by the tests too) ---------------------------
    @property
    def status_text(self):
        """Exactly the status the controller last painted (the header shows it)."""
        self._assert_main_thread()
        return self._rendered.get("status", "")

    @property
    def banner_texts(self):
        """The Activity tab's banners, top to bottom."""
        self._assert_main_thread()
        return [banner["label"].cget("text") for banner in self.banners]

    @property
    def mark_state(self):
        """The header mark's current kind: "on", "off" or "error"."""
        return self._mark_kind

    @property
    def mark_colour(self):
        """The header mark's current colour as an opaque RGBA tuple."""
        return icons._rgba(MARK_COLOURS.get(self._state, ui_theme.MARK_OFF))

    # ---- what other threads may call: queue only --------------------------
    def request(self, kind):
        """Ask the window to do something. Tk-free, so the tray thread may call."""
        self.requests.put(kind)

    def on_state_changed(self):
        """The controller's subscriber: Tk-free, so the dispatcher may call it."""
        self.requests.put(REQUEST_REFRESH)

    # ---- the main thread's side -------------------------------------------
    def start(self, show=False):
        """Arm the drain timer; called right before root.mainloop().

        v3-31 (F1/F2/F36): the saved settings are loaded HERE, before the first
        drain, so the first paint already shows the true command count, the
        saved microphone and the paused subtitle. An existing file only (a
        first run must not create one: settings.load writes the defaults out),
        and `ensure_settings_ready` reads settings.json alone (measured 1 ms,
        never the 121 MB model), so the Tk thread never waits on a load.
        """
        self._assert_main_thread()
        self._running = True
        if os.path.exists(self.controller.settings_file):
            self.controller.ensure_settings_ready()
            self._dirty = True      # a pre-start() drain must not skip the repaint
        if show:
            # After the loop is up: CTk.mainloop() re-withdraws on its first pass.
            self.root.after(0, self.show)
        self.root.after(0, self.drain)

    def drain(self):
        """Read the queue and repaint what changed; the ONLY place Tk is written."""
        self._assert_main_thread()
        if self._draining:
            # show() calls root.update() from inside drain: an event pass must
            # never start a second 100 ms chain (one re-arm per drain).
            return
        self._draining = True
        try:
            # v3-30: one raising pass must NEVER end this chain. drain() is the
            # only consumer of `requests` (tray "open", "exit", --quit, worker
            # results), and the timer below is re-armed outside this block, so a
            # failure is logged (error_log.py) and the next pass still runs. The
            # item that raised was popped before it was handled (:778), so it is
            # not retried.
            try:
                work = False
                while True:
                    try:
                        kind = self.requests.get_nowait()
                    except queue.Empty:
                        break
                    work = True
                    if isinstance(kind, tuple):
                        # APPLY_THREAD's result, or any other worker's tuple payload.
                        if kind[0] == REQUEST_APPLIED:
                            self._finish_apply(kind[1], kind[2])
                        elif kind[0] == REQUEST_DEVICES:
                            self._finish_refresh(kind[1], kind[2])
                        elif kind[0] in (REQUEST_EXPORTED, REQUEST_IMPORTED):
                            self._finish_settings_transfer(kind[0], kind[1],
                                                           kind[2])
                    elif kind == REQUEST_OPEN:
                        self.show()
                    elif kind == REQUEST_EXIT:
                        self._exit_requested = True
                if work or self._dirty:
                    self._dirty = False
                    self._render()
                elif self._rendered.get("update", {}).get("status") in (
                        "checking", "downloading", "installing"):
                    # The controller writes update state WITHOUT notifying (a
                    # download tick up to 10/s). A full render would repaint the
                    # whole window, so only the update card and the banners read
                    # the snapshot -- and only while an update is in flight.
                    snapshot = self.controller.snapshot()
                    if snapshot["update"] != self._rendered.get("update"):
                        self._render_update(snapshot["update"])
                        self._render_banners(snapshot)
                if self._visible and self.current_tab == ACTIVITY_TAB:
                    # The meter and the age hint change WITHOUT an event (a level arrives
                    # up to 10 times a second), so they are polled here -- and only while
                    # the Activity tab is really on screen. Both are plain attribute
                    # reads plus a cached configure, never a whole repaint.
                    self._render_level()
                    self._render_age()
                elif self._visible and self.current_tab == SETTINGS_TAB:
                    # The Settings tab's copy of the meter, polled on its OWN cache key
                    # and only while THAT tab is on screen (0 polls while hidden).
                    self._render_settings_level()
            except Exception:              # noqa: BLE001 - a pass that raises is
                error_log.log_exception("drain")   # logged, never fatal (v3-30)
            if self._exit_requested:
                # A raising on_exit must not strand a timerless mainloop either:
                # the log takes the cause and root.quit() lets app.py's idempotent
                # finally finish the teardown.
                try:
                    self._shutdown()
                except Exception:          # noqa: BLE001 - still end the loop
                    error_log.log_exception("drain shutdown")
                    try:
                        self.root.quit()
                    except Exception:      # noqa: BLE001 - closing anyway
                        pass
            # The ONE re-arm, outside the guarded pass: while the window runs and
            # no exit was requested, the queue is always read again (v3-30).
            elif self._running:
                self.root.after(self.drain_ms, self.drain)
        finally:
            self._draining = False

    def show(self):
        """The tray's "Open window" (on the main thread).

        A withdrawn (or minimised) root is mapped FULLY TRANSPARENT, painted
        (root.update(), the same prelude CTk runs at ctk_tk.py:96), and only
        then made opaque, so an unpainted flash is impossible. A window that is
        already visible is only lifted (no blink); `lift()` does NOT restore a
        minimised window (measured: state stays "iconic"), which is why
        "iconic" takes the deiconify branch too. Tk's `wm attributes -alpha` is
        the per-toplevel opacity attribute (tkinter source `wm_attributes`,
        C:\\Program Files\\Python312\\Lib\\tkinter\\__init__.py:2033-2054; Tk 8.6
        `wm` manual, "-alpha").
        """
        self._assert_main_thread()
        # v3-38 (I67): with 0 commands the window opens on Commands, BEFORE the
        # deiconify/paint pass, so the first mapped paint is already right.
        if (self.controller.snapshot().get("no_commands")
                and self.current_tab != COMMANDS_TAB):
            self.show_commands_tab()
        if self.root.wm_state() in ("withdrawn", "iconic"):
            try:
                self.root.attributes("-alpha", 0.0)
                self.root.deiconify()
                self.root.lift()
                self.root.update()
            finally:
                # A raise anywhere in the map/paint pass must never leave the
                # window mapped and transparent: a later show() takes the
                # visible branch and would leave it invisible until restart.
                self.root.attributes("-alpha", 1.0)
        else:
            self.root.lift()
        self._visible = True
        self._sync_animation()

    def hide(self):
        """The close button: hide to the tray, keep listening."""
        self._assert_main_thread()
        self._stop_recording()
        self._stop_pause_recording()
        self.root.withdraw()
        self._visible = False
        self._sync_animation()

    def close(self):
        """Stop the Tk loop and destroy the root; safe to call twice."""
        if self._closed:
            return
        self._assert_main_thread()
        self._closed = True
        self._running = False
        self.refreshing = False          # a refresh in flight will never report back
        self._unbind_recorder()          # a stale root KeyPress binding is fatal
        self._unbind_window_keys()       # v3-34: so are stale accelerators
        # v3-37 (F8): a countdown may never send after the window is gone, and
        # the controller's voice-test session ends with its panel.
        self._cancel_run_countdown(repaint=False)
        self.controller.end_voice_test()
        self._pulse_job = None
        self.focus_rings.unbind()
        self.pause_recording = False
        self._unbind_pause_recorder()
        self._forget_recent_appearance()
        for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            try:
                self.root.after_cancel(job)
            except Exception:                  # noqa: BLE001 - a job that already ran
                pass
        self._poll_job = None
        self._anim_job = None
        icons.discard_window_icon()      # the temp .ico; a failed delete is ignored
        self.root.quit()
        self.root.destroy()
        # The destroyed widgets' Tk objects (a font cycle each) die here, on
        # the thread that owns Tk, never on a worker's next collection (L22).
        gc.collect()

    # ---- the widgets -------------------------------------------------------
    def _build(self):
        """The v2 frame: header, segmented tabs and the body with three panels."""
        self._assert_main_thread()
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(2, weight=1)      # the body grows
        self._build_header(self.root)
        self._build_tabs(self.root)
        self.body = ctk.CTkFrame(self.root, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        self.activity_tab = ctk.CTkFrame(self.body, fg_color="transparent")
        self.commands_tab = ctk.CTkFrame(self.body, fg_color="transparent")
        self.settings_tab = ctk.CTkFrame(self.body, fg_color="transparent")
        for frame in (self.activity_tab, self.commands_tab, self.settings_tab):
            frame.grid(row=0, column=0, sticky="nsew")
        self._build_status(self.activity_tab)
        self._build_editor(self.commands_tab)
        self._build_settings(self.settings_tab)
        self._show_frame(ACTIVITY_TAB)
        # v3-34 (F5): every CTk control the build created becomes Tab-reachable
        # and gets its focus ring (a rebuilt subtree re-runs this).
        self.focus_rings.register_tree(self.root)
        # Settle the layout ONCE, here: the v2 tree is bigger, and a later widget
        # configure (e.g. the picker's state during Refresh) would otherwise pay
        # the whole pending geometry pass inside a Tk callback (measured: 88 ms).
        self.root.update_idletasks()

    def _build_header(self, parent):
        """The mark E, the title/subtitle and the MASTER Listening switch."""
        self._assert_main_thread()
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 8))
        header.grid_columnconfigure(1, weight=1)
        # The same 42 px header cell as the old orb; the mark is drawn inside it
        # and its image is set lazily (the still V first, at the first render).
        self.mark_label = ctk.CTkLabel(header, text="", width=ORB_SIZE,
                                       height=ORB_SIZE)
        self.mark_label.grid(row=0, column=0, rowspan=2, padx=(0, 14))
        self.mark_label.grid_propagate(False)
        self.header_title = ctk.CTkLabel(header, text=TITLE_PAUSED, anchor="w",
                                         font=ui_theme.font(ui_theme.FONT_H1, "bold"),
                                         text_color=ui_theme.TEXT)
        self.header_title.grid(row=0, column=1, sticky="w")
        self.header_subtitle = ctk.CTkLabel(header, text="", anchor="w",
                                            justify="left", wraplength=270,
                                            font=ui_theme.font(ui_theme.FONT_SUB),
                                            text_color=ui_theme.MUTED)
        self.header_subtitle.grid(row=1, column=1, sticky="w")
        # v3-35 (F28): the master switch names itself in both states, left of
        # the track (design .master: muted 12.5 px).
        self.listening_label = ctk.CTkLabel(
            header, text=LISTENING_LABEL, anchor="e",
            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.MUTED)
        self.listening_label.grid(row=0, column=2, rowspan=2, sticky="e",
                                  padx=(8, 10))
        # The design's .switch: 44 x 24, the switch tracks when off/on (v3-01:
        # readable in both themes), white knob. v3-04: widgets.Switch insets the
        # knob by 3 px and keeps a ring of TRACK colour around it in every state.
        self.listening_switch = widgets.Switch(
            header, text="", width=44, switch_width=44,
            switch_height=24, corner_radius=12, border_width=0,
            fg_color=ui_theme.SWITCH_OFF,
            progress_color=ui_theme.SWITCH_ON,
            button_color=ui_theme.SWITCH_KNOB,
            button_hover_color=ui_theme.SWITCH_KNOB,
            command=self._on_switch)
        self.listening_switch.grid(row=0, column=3, rowspan=2, sticky="e")

    def _icon_image(self, name, colour, size=ICON_SIZE):
        """The drawn line icon `name` as ONE theme-aware CTkImage (v3-35).

        Both sides are drawn at the widget-scaled pixel side, so CTk's own
        resize is a no-op and the 1.8-unit strokes stay crisp (the mark uses
        the same trick, `_mark_pixel_size`). Cached per (name, colours, size,
        scaling): the card list rebuilds on every structural change.
        """
        self._assert_main_thread()
        if not isinstance(colour, (tuple, list)):
            colour = (colour, colour)
        try:
            scaling = ScalingTracker.get_window_scaling(self.root)
        except Exception:                  # noqa: BLE001 - no tracker entry
            scaling = 1.0
        pixel = max(1, round(size * scaling))
        key = (name, tuple(colour), size, pixel)
        image = self._icon_images.get(key)
        if image is None:
            image = _WindowImage(
                self.root,
                light_image=ui_icons.line_icon(name, pixel, colour[0]),
                dark_image=ui_icons.line_icon(name, pixel, colour[1]),
                size=(size, size))
            self._icon_images[key] = image
        return image

    def _build_tabs(self, parent):
        """The segmented control that swaps the three body frames (design .tabs).

        MEASURED (customtkinter 6.0.0): a new CTkSegmentedButton has
        `_current_value == ""` (ctk_segmented_button.py:60) and nothing is drawn
        selected until a `set()`, so the start tab is selected here explicitly.
        v3-32 (F19): `widgets.SelectedTextSegmented` gives the SELECTED segment
        TEXT + bold, so the current tab reads by its text, not only by the
        1.22:1 (light) / 1.27:1 (dark) fill.
        """
        self._assert_main_thread()
        self.tabs = widgets.SelectedTextSegmented(
            parent,
            values=[ACTIVITY_TAB, self._commands_label(0), SETTINGS_TAB],
            command=self._on_tab_changed,
            font=ui_theme.font(),
            corner_radius=ui_theme.RADIUS,
            fg_color=ui_theme.SURFACE,               # the rail behind the segments
            selected_color=ui_theme.SURFACE_3,
            selected_hover_color=ui_theme.SURFACE_3,
            unselected_color=ui_theme.SURFACE,
            unselected_hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.MUTED)
        self.tabs.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
        # v3-34 (F5): `configure(values=...)` rebuilds every segment, so the
        # segmented button re-applies the ring itself (widgets.py).
        self.tabs.focus_rings = self.focus_rings
        self.tabs.set(ACTIVITY_TAB)

    def _build_status(self, tab):
        """The Activity tab (design #p-activity): banners, Last trigger,
        Microphone (live level) and Recent, in that order."""
        self._assert_main_thread()
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        # The design's .body scrolls: twenty Recent rows can outgrow the window.
        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        scroller.grid_columnconfigure(0, weight=1)

        # Only when needed: an error, the mic fallback, a skipped phrase.
        # height=0 and grid_remove(): an empty stack must occupy no row (row 0
        # is LAST TRIGGER's row too), and grid() brings it back without
        # renumbering (L64).
        self.banners_frame = ctk.CTkFrame(scroller, height=0,
                                          fg_color="transparent")
        self.banners_frame.grid(row=0, column=0, sticky="ew", padx=12)
        self.banners_frame.grid_remove()
        self.banners_frame.grid_columnconfigure(0, weight=1)

        # ---- Last trigger ------------------------------------------------
        last_card = self._card(scroller, 1)
        self._card_label(last_card, "LAST TRIGGER").grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 8))
        self.last_age_label = ctk.CTkLabel(
            last_card, text="", anchor="e",
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
        self.last_age_label.grid(row=0, column=1, sticky="e", padx=14,
                                 pady=(12, 8))
        self.last_empty_label = ctk.CTkLabel(
            last_card, text=LAST_EMPTY, anchor="center",
            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.FAINT)
        self.last_empty_label.grid(row=1, column=0, columnspan=2, sticky="ew",
                                   padx=14, pady=(0, 14))
        self.last_detail = ctk.CTkFrame(last_card, fg_color="transparent")
        self.last_detail.grid(row=1, column=0, columnspan=2, sticky="ew",
                              padx=14, pady=(0, 14))
        self.last_detail.grid_columnconfigure(0, weight=1)
        self.last_detail.grid_remove()
        # v3-31 (F3): the paused empty state offers the fix. The SAME toggle as
        # the header switch (`_on_switch` queues it on TOGGLE_THREAD), and the
        # same guards (disabled on an error, synced in _render_status).
        self.last_start_button = ctk.CTkButton(
            last_card, text=START_LISTENING, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.PRIMARY,
            hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
            command=self._on_switch)
        self.last_start_button.grid(row=2, column=0, columnspan=2,
                                    pady=(0, 14))
        self.last_start_button.grid_remove()
        # v3-38 (I67): with 0 commands the empty card offers the way to the
        # Commands tab instead of a switch that has nothing to start.
        self.last_add_link = ctk.CTkButton(
            last_card, text=ACTIVITY_ADD_FIRST, height=28, width=150,
            corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
            hover_color=ui_theme.SURFACE_2, border_width=0,
            text_color=ui_theme.ACCENT_TEXT,
            font=ui_theme.font(ui_theme.FONT_SUB),
            command=self.show_commands_tab)
        self.last_add_link.grid(row=2, column=0, columnspan=2, pady=(0, 14))
        self.last_add_link.grid_remove()
        self.last_phrase_label = ctk.CTkLabel(
            self.last_detail, text="", anchor="w",
            font=ui_theme.font(16, "bold"), text_color=ui_theme.TEXT)
        self.last_phrase_label.grid(row=0, column=0, sticky="w")
        self.last_pct_label = ctk.CTkLabel(
            self.last_detail, text="", anchor="e",
            font=ui_theme.font(22, "bold"), text_color=ui_theme.OK_TEXT)
        self.last_pct_label.grid(row=0, column=1, rowspan=2, sticky="ne",
                                 padx=(8, 0))
        self.last_conf_caption = ctk.CTkLabel(
            self.last_detail, text="confidence", anchor="e",
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
        self.last_conf_caption.grid(row=1, column=1, sticky="ne", padx=(8, 0))
        self.last_meta = ctk.CTkFrame(self.last_detail, fg_color="transparent")
        self.last_meta.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.keys_holder = ctk.CTkFrame(self.last_meta, fg_color="transparent")
        self.keys_holder.grid(row=0, column=0)
        self.last_time_label = ctk.CTkLabel(
            self.last_meta, text="", anchor="w",
            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.MUTED)
        self.last_time_label.grid(row=0, column=1, padx=(10, 0))

        # ---- Microphone (the live level of the chunk just read) ----------
        mic_card = self._card(scroller, 2)
        self._card_label(mic_card, "MICROPHONE").grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 8))
        self.mic_name_label = ctk.CTkLabel(
            mic_card, text="", anchor="e",
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
        self.mic_name_label.grid(row=0, column=1, sticky="e", padx=14,
                                 pady=(12, 8))
        meter_row = ctk.CTkFrame(mic_card, fg_color="transparent")
        meter_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14,
                       pady=(0, 14))
        meter_row.grid_columnconfigure(0, weight=1)
        self.level_bar, self.level_db_label = self._build_meter(meter_row)

        # ---- Recent ------------------------------------------------------
        recent_card = self._card(scroller, 3)
        self._card_label(recent_card, "RECENT").grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 4))
        self.clear_button = ctk.CTkButton(
            recent_card, text="Clear", width=44, height=18, corner_radius=5,
            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.MUTED, border_width=0,
            font=ui_theme.font(ui_theme.FONT_LABEL),
            command=self.clear_recent_clicked)
        self.clear_button.grid(row=0, column=1, sticky="e", padx=10,
                               pady=(12, 4))
        self.recent_frame = ctk.CTkFrame(recent_card, fg_color="transparent")
        self.recent_frame.grid(row=1, column=0, columnspan=2, sticky="ew",
                               padx=8, pady=(0, 10))
        self.recent_frame.grid_columnconfigure(0, weight=1)
        self.recent_empty = ctk.CTkLabel(
            self.recent_frame, text=RECENT_EMPTY, anchor="center",
            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.FAINT)
        self.recent_empty.grid(row=0, column=0, sticky="ew", pady=14)
        # Condition 3: ONE callback for the whole list, unregistered when the
        # frame is destroyed (any path: close(), or a test discarding the root's
        # children) and removed explicitly in close().
        self._recent_appearance_callback = self._recent_appearance
        AppearanceModeTracker.add(self._recent_appearance_callback,
                                  self.recent_frame)
        self.recent_frame.bind("<Destroy>", self._forget_recent_appearance,
                               add="+")

    def _card(self, parent, row):
        """One design card (surface, 10 px radius) in the scrolling body."""
        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
                            corner_radius=ui_theme.RADIUS)
        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 12))
        card.grid_columnconfigure(0, weight=1)
        return card

    def _build_meter(self, row_frame):
        """The design's .meter-row (bar + dB cell) inside `row_frame`.

        ONE builder for both copies of the meter (Activity and Settings): the
        bar height, radius and colours stay the design's, and the two views
        differ only in which (bar, label) pair they poll and under which cache
        key, so the Activity meter's behaviour is unchanged. The START colour is
        the track's (v3-31, F9): an off meter shows no coloured fill, and the
        first render decides the colour from the state.
        """
        self._assert_main_thread()
        bar = ctk.CTkProgressBar(
            row_frame, height=8, corner_radius=4, border_width=0,
            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.SURFACE_2)
        bar.grid(row=0, column=0, sticky="ew")
        bar.set(0)
        label = ctk.CTkLabel(
            row_frame, text=LEVEL_OFF, width=44, anchor="e",
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
        label.grid(row=0, column=1, padx=(10, 0))
        return bar, label

    @staticmethod
    def _card_label(parent, text):
        """The design's .label: 11 px bold uppercase, muted."""
        return ctk.CTkLabel(parent, text=text, anchor="w",
                            font=ui_theme.font(ui_theme.FONT_LABEL, "bold"),
                            text_color=ui_theme.MUTED)

    def _build_editor(self, tab):
        """The Commands tab (design #p-commands): header, cards, inline editor.

        The editor card is a child of `editor_list`, inserted at row 0 for Add
        and in place of the edited card for Edit, exactly like the design's
        `editorSlot` / `insertBefore` (ui-v2.html:448-479).
        """
        self._assert_main_thread()
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        scroller.grid_columnconfigure(0, weight=1)

        # The design's .list-head: title + faint count left, Add right.
        header = ctk.CTkFrame(scroller, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(2, 10))
        header.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(header, text=COMMANDS_HEADER, anchor="w",
                     font=ui_theme.font(14, "bold"),
                     text_color=ui_theme.TEXT).grid(row=0, column=0, sticky="w")
        self.add_button = ctk.CTkButton(
            header, text="+  Add command", width=116, height=28,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.PRIMARY,
            hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
            font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
            command=self.add_command_clicked)
        self.add_button.grid(row=0, column=2, sticky="e")
        # v3-35 (F27): the lead line under the head (design .lead, :290).
        self.commands_lead_label = ctk.CTkLabel(
            header, text=COMMANDS_LEAD, anchor="w", justify="left",
            wraplength=400, font=ui_theme.font(ui_theme.FONT_SUB),
            text_color=ui_theme.MUTED)
        self.commands_lead_label.grid(row=1, column=0, columnspan=3,
                                      sticky="w", pady=(4, 0))

        self.editor_list = ctk.CTkFrame(scroller, fg_color="transparent")
        self.editor_list.grid(row=1, column=0, sticky="ew")
        self.editor_list.grid_columnconfigure(0, weight=1)

        self.delete_reason_label = ctk.CTkLabel(
            scroller, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.delete_reason_label.grid(row=2, column=0, sticky="ew", padx=12)
        self.delete_reason_label.grid_remove()         # v3-33: empty = no row
        self.editor_notice_label = ctk.CTkLabel(
            scroller, text="", anchor="w", justify="left", wraplength=380,
            text_color=MUTED)
        self.editor_notice_label.grid(row=3, column=0, sticky="ew", padx=12,
                                     pady=(4, 0))
        self.editor_notice_label.grid_remove()         # v3-33: empty = no row

        # v3-36 (F30): the delete toast (design .toast, ui-v3-refine.html:161).
        # It is a child of the TAB, never of `editor_list`: a structural key
        # change destroys every scroller child (`_render_editor`), and the
        # toast must outlive the delete that causes one. Hidden while empty, so
        # it reserves no row (v3-33 F11); `register_tree(self.root)` in _build
        # in `_build` makes its Undo button Tab-reachable with the v3-34 ring.
        self.undo_toast = ctk.CTkFrame(
            tab, fg_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S)
        self.undo_toast.grid(row=1, column=0, sticky="s", pady=(0, 18))
        self.undo_label = ctk.CTkLabel(
            self.undo_toast, text="", anchor="w",
            font=ui_theme.font(ui_theme.FONT_SUB),
            text_color=ui_theme.WIN)     # the toast is the inverted TEXT fill
        self.undo_label.grid(row=0, column=0, padx=(14, 14), pady=9)
        self.undo_button = ctk.CTkButton(
            self.undo_toast, text=UNDO_BUTTON, width=54, height=24,
            corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
            hover_color=(ui_theme.WIN[1], ui_theme.WIN[0]),
            # On the inverted TEXT fill the accent must be inverted too: the
            # plain ACCENT is 2.3:1 here, the reversed ACCENT_TEXT 5.18 (light)
            # / 6.52 (dark).
            text_color=(ui_theme.ACCENT_TEXT[1], ui_theme.ACCENT_TEXT[0]),
            font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
            command=self.undo_clicked)
        self.undo_button.grid(row=0, column=1, padx=(0, 10), pady=6)
        self.undo_toast.grid_remove()          # v3-33 F11: no dead row

        # The form's variables outlive the editor card: every rebuild restores
        # the fields from them, so a repaint never loses what was typed.
        self.phrase_var = tkinter.StringVar(master=self.root)
        self.hotkey_var = tkinter.StringVar(master=self.root)
        self.cooldown_var = tkinter.StringVar(master=self.root)
        self.apps_var = tkinter.StringVar(master=self.root)
        self.confidence_var = tkinter.DoubleVar(master=self.root)
        # v3-16: the Action type selector and the per-type input values. The
        # media menu's label IS the selection; `_form_command` maps it back.
        self.action_type_var = tkinter.StringVar(
            master=self.root, value=ACTION_TYPE_LABELS[actions.ACTION_HOTKEY])
        self.media_key_var = tkinter.StringVar(
            master=self.root, value=actions.MEDIA_LABELS["play_pause"])
        self.action_value_var = tkinter.StringVar(master=self.root)
        self.action_args_var = tkinter.StringVar(master=self.root)
        self.aliases_var = tkinter.StringVar(master=self.root)
        self.refire_on_silence_var = tkinter.BooleanVar(master=self.root,
                                                        value=False)
        self.silence_delay_var = tkinter.StringVar(master=self.root,
                                                   value="2")
        # The slider works in whole percent (design 50-100 %) and this variable
        # is its ONLY input: CTkSlider.set() writes the variable but never calls
        # command= (ctk_slider.py:372-402, L23), so the % label reads the trace.
        self.confidence_pct_var = tkinter.DoubleVar(master=self.root,
                                                    value=90)
        self.phrase_var.trace_add(
            "write", lambda *args: self._field_changed("phrase"))
        self.hotkey_var.trace_add(
            "write", lambda *args: self._field_changed("hotkey"))
        self.cooldown_var.trace_add(
            "write", lambda *args: self._field_changed("cooldown_sec"))
        self.apps_var.trace_add(
            "write", lambda *args: self._field_changed("apps"))
        self.aliases_var.trace_add(
            "write", lambda *args: self._field_changed("aliases"))
        self.refire_on_silence_var.trace_add("write", self._refire_changed)
        self.silence_delay_var.trace_add(
            "write", lambda *args: self._field_changed("silence_delay_sec"))
        self.action_type_var.trace_add("write", self._action_type_changed)
        self.media_key_var.trace_add(
            "write", lambda *args: self._field_changed("action_value"))
        self.action_value_var.trace_add(
            "write", lambda *args: self._field_changed("action_value"))
        self.action_args_var.trace_add(
            "write", lambda *args: self._field_changed("action_args"))
        self.confidence_var.trace_add("write", self._confidence_changed)
        self.confidence_pct_var.trace_add("write", self._confidence_pct_changed)

    def _form_message_label(self, parent, row):
        """One field's live message line under that field (hidden while empty)."""
        label = ctk.CTkLabel(parent, text="", anchor="w", justify="left",
                             wraplength=380, font=ui_theme.font(11),
                             text_color=ui_theme.FAINT)
        label.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
                   pady=(4, 0))
        label.grid_remove()
        return label

    def _notice(self, label, text, color=None):
        """A notice or message line: gridded only while it says something.

        v3-33 (F11/F12): an empty CTkLabel still reserves its grid row --
        measured 35 px each, 315 px of dead space on the Settings tab and 450 px
        in the editor. `grid_remove()` gives the row back and `grid()` restores
        the line IN PLACE (never a rebuild, so typed text survives, L64). This
        is the same pattern the app picker's notice already used. `color` is
        written only when given, so a caller keeps its own colour cache.
        """
        self._assert_main_thread()
        if label is None or not label.winfo_exists():
            return
        if label.cget("text") != text:
            label.configure(text=text)
        if color is not None:
            label.configure(text_color=color)
        self._update_visible(label, bool(text))

    def _link_button(self, parent, text, command, image=None, width=1):
        """A text-only ACCENT link (v3-33, F16/F17): no fill, no centring.

        CTkButton centres its text in a fixed `width`, which pushed the old
        "Type it instead" off its field's axis; `anchor="w"` + a 1 px width
        makes the text start exactly at the button's left edge. CTkButton sets
        `cursor="hand2"` itself (ctk_button.py:495-507). v3-35 (F18): a caller
        may hand it a DRAWN icon and the width that icon plus its label needs.
        """
        return ctk.CTkButton(
            parent, text=text, image=image, width=width, height=18,
            fg_color="transparent",
            hover_color=ui_theme.SURFACE_2, text_color=ui_theme.ACCENT_TEXT,
            border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
            anchor="w", command=command)

    def _build_settings(self, tab):
        """The Settings tab (design #p-settings): MICROPHONE, GENERAL, BACKUP, ABOUT.

        The Microphone card is the v1-01b picker (a saved device NAME, the
        Windows default, the "(not connected)" label) plus the design's refresh
        icon and its own copy of the Activity meter; a dropdown pick applies at
        once through the SAME serialised apply path (`mic_apply_clicked`). The
        General card keeps the Start-with-Windows switch (v1-03) and the
        Dark/Light/System control (v2-01) and adds Sound on trigger (v2-04).
        """
        self._assert_main_thread()
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        scroller = widgets.ScrollFrame(tab, fg_color="transparent")
        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        scroller.grid_columnconfigure(0, weight=1)

        # ---- Microphone --------------------------------------------------
        microphone = self._settings_card(scroller, 0, "MICROPHONE")
        mic_menu_carrier = self._focus_carrier(microphone)
        mic_menu_carrier.grid(row=1, column=0, sticky="ew", padx=(14, 6))
        self.mic_menu = ctk.CTkOptionMenu(
            mic_menu_carrier, values=[MIC_DEFAULT], dynamic_resizing=False,
            command=self._on_mic_selected,
            font=ui_theme.font(ui_theme.FONT_SUB),
            corner_radius=ui_theme.RADIUS_S,
            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_2,
            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            dropdown_fg_color=ui_theme.SURFACE_2,
            dropdown_hover_color=ui_theme.SURFACE_3,
            dropdown_text_color=ui_theme.TEXT)
        self.mic_menu.grid(row=0, column=0, sticky="ew")
        self.focus_rings.register(self.mic_menu, carrier=mic_menu_carrier)
        # The design's .icon-btn: the refresh arrow, icon-only (v3-35: DRAWN,
        # never a glyph, and it carries a tooltip -- F34).
        self.mic_refresh_button = ctk.CTkButton(
            microphone, text="", width=34, height=34,
            image=self._icon_image("refresh", ui_theme.MUTED),
            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
            corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_BASE),
            command=self.refresh_microphones_clicked)
        self.mic_refresh_button.grid(row=1, column=1, sticky="e", padx=(0, 14))
        self.mic_refresh_tooltip = widgets.Tooltip(
            self.mic_refresh_button, REFRESH_MIC_TOOLTIP)
        meter_row = ctk.CTkFrame(microphone, fg_color="transparent")
        meter_row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14,
                       pady=(10, 0))
        meter_row.grid_columnconfigure(0, weight=1)
        self.settings_level_bar, self.settings_level_db_label = \
            self._build_meter(meter_row)
        # v3-31 (F10): kept, so _render_mic_help can follow the state (the label
        # was a local before, reachable only by walking the widget tree).
        self.settings_help_label = ctk.CTkLabel(
            microphone, text=SETTINGS_HELP, anchor="w", justify="left",
            wraplength=380, font=ui_theme.font(ui_theme.FONT_LABEL),
            text_color=ui_theme.MUTED)
        self.settings_help_label.grid(row=3, column=0, columnspan=2,
                                      sticky="ew", padx=14, pady=(6, 0))
        self.mic_notice_label = ctk.CTkLabel(
            microphone, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.mic_notice_label.grid(row=4, column=0, columnspan=2, sticky="ew",
                                   padx=14, pady=(4, 12))
        self.mic_notice_label.grid_remove()            # v3-33: empty = no row

        # ---- General -----------------------------------------------------
        general = self._settings_card(scroller, 1, "GENERAL", pady=(12, 4))

        # Start with Windows (v1-03): the HKCU Run key, not a Startup-folder
        # script. From source the switch is DISABLED (a Run key must never point
        # at python.exe + app.py); the reason label says why.
        autostart_row = self._setting_row(general, 1, AUTOSTART_TITLE,
                                          AUTOSTART_SUBTITLE, key="autostart")
        self.autostart_switch = widgets.Switch(
            autostart_row, text="", width=44, switch_width=44,
            switch_height=24, corner_radius=12, border_width=0,
            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
            button_color=ui_theme.SWITCH_KNOB,
            button_hover_color=ui_theme.SWITCH_KNOB,
            command=self._on_autostart_switch)
        self.autostart_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                                   padx=(12, 0))
        self.autostart_reason_label = ctk.CTkLabel(
            general, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.autostart_reason_label.grid(row=2, column=0, columnspan=2,
                                         sticky="ew", padx=14, pady=(0, 4))
        self.autostart_reason_label.grid_remove()      # v3-33: empty = no row
        self._setting_rule(general, 3)

        # Sound on trigger (v2-04): a saved boolean; the click itself is played
        # by the controller on `vcv-sound`, never by the window.
        sound_row = self._setting_row(general, 4, SOUND_TITLE, SOUND_SUBTITLE,
                                      key="sound")
        self.sound_switch = widgets.Switch(
            sound_row, text="", width=44, switch_width=44,
            switch_height=24, corner_radius=12, border_width=0,
            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
            button_color=ui_theme.SWITCH_KNOB,
            button_hover_color=ui_theme.SWITCH_KNOB,
            command=self._on_sound_switch)
        self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                               padx=(12, 0))
        # v2-07: hear the cue once, through the SAME player on `vcv-sound`.
        # v3-33 (F17): a LINK on the subtitle line, so the switch keeps the one
        # control column instead of being pushed 73 px left by a button.
        self.sound_test_button = self._link_button(
            self.subtitle_rows["sound"], SOUND_TEST, self._on_sound_test)
        self.sound_test_button.grid(row=0, column=1, sticky="w", padx=(6, 0))
        self.sound_notice_label = ctk.CTkLabel(
            general, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.sound_notice_label.grid(row=5, column=0, columnspan=2,
                                     sticky="ew", padx=14, pady=(0, 4))
        self.sound_notice_label.grid_remove()          # v3-33: empty = no row
        self._setting_rule(general, 6)

        # Appearance (v2-01): applied live, then saved through the SAME
        # serialised apply path (L32) so the file can never interleave.
        appearance_row = self._setting_row(general, 7, APPEARANCE_TITLE,
                                           key="appearance")
        # v3-32 (F37): same selected-segment cue as the tab rail above.
        self.theme_selector = widgets.SelectedTextSegmented(
            appearance_row, values=list(THEME_VALUES),
            command=self._on_theme_selected,
            font=ui_theme.font(ui_theme.FONT_SUB),
            corner_radius=ui_theme.RADIUS_S,
            fg_color=ui_theme.SURFACE_2,             # the design's .seg rail
            selected_color=ui_theme.SURFACE_3,
            selected_hover_color=ui_theme.SURFACE_3,
            unselected_color=ui_theme.SURFACE_2,
            unselected_hover_color=ui_theme.SURFACE_3,
            text_color=ui_theme.MUTED)
        self.theme_selector.grid(row=0, column=1, sticky="e", padx=(12, 0))
        self.theme_selector.set(THEME_LABELS.get(self.current_theme,
                                                 THEME_LABELS[settings.DEFAULT_THEME]))
        self.theme_selector.focus_rings = self.focus_rings
        self.theme_notice_label = ctk.CTkLabel(
            general, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.theme_notice_label.grid(row=8, column=0, columnspan=2, sticky="ew",
                                     padx=14, pady=(0, 4))
        self.theme_notice_label.grid_remove()          # v3-33: empty = no row

        # Pause / resume hotkey (v3-13): typing + Save/Clear, validated by the
        # REAL settings rule, saved through the SAME serialised apply path.
        self._setting_rule(general, 9)
        pause_row = self._setting_row(general, 10, PAUSE_TITLE, PAUSE_SUBTITLE,
                                      key="pause_hotkey")
        self.pause_hotkey_var = tkinter.StringVar(master=self.root)
        self.pause_recorder_field = ctk.CTkFrame(
            pause_row, width=110, height=32, fg_color=ui_theme.SURFACE_2,
            corner_radius=ui_theme.RADIUS_S, border_width=1,
            border_color=ui_theme.BORDER)
        self.pause_recorder_field.grid(row=0, column=1, sticky="ew",
                                       padx=(12, 0))
        self.pause_recorder_field.grid_propagate(False)
        self.pause_recorder_field.grid_columnconfigure(0, weight=1)
        # v3-33 (F15): NO inner body frame. A transparent CTkFrame still paints
        # its own canvas (the parent's bg) over the field's 1 px border -- the
        # measured notch was exactly the body's right edge -- so the recorder's
        # labels go straight into the field, inset on every side.
        self.pause_recorder_body = self.pause_recorder_field
        self._bind_pause_recorder_clicks(self.pause_recorder_field)
        # v3-34 (F5): the recorder is a control: Tab reaches it and Space/Enter
        # arms it, exactly like a click.
        self.focus_rings.register(self.pause_recorder_field)
        self._bind_recorder_arm_keys(self.pause_recorder_field, pause=True)
        self.pause_recorder_field.bind(
            "<FocusOut>", self._on_pause_recorder_focus_out)
        self.pause_hotkey_entry = ctk.CTkEntry(
            pause_row, textvariable=self.pause_hotkey_var, width=110, height=32,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.pause_hotkey_entry.grid(row=0, column=1, sticky="ew",
                                     padx=(12, 0))
        # v3-33 (F17, audit r2): Save/Clear sit UNDER the field, inside the one
        # control column and right-aligned. Gridded beside it they were columns
        # 2 and 3 of this row alone, which put the field 48 design px left of
        # every other row's control (two right edges on one card).
        pause_actions = ctk.CTkFrame(pause_row, fg_color="transparent")
        pause_actions.grid(row=1, column=1, sticky="e")
        self.pause_hotkey_save_button = ctk.CTkButton(
            pause_actions, text=PAUSE_SAVE, width=52, height=28,
            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
            command=self._on_pause_hotkey_save)
        self.pause_hotkey_save_button.grid(row=0, column=0, sticky="e",
                                           padx=(0, 4))
        self.pause_hotkey_clear_button = ctk.CTkButton(
            pause_actions, text=PAUSE_CLEAR, width=44, height=28,
            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
            command=self._on_pause_hotkey_clear)
        self.pause_hotkey_clear_button.grid(row=0, column=1, sticky="e")
        self.pause_type_instead_button = self._link_button(
            pause_row, TYPE_INSTEAD, self.pause_type_instead_clicked)
        self.pause_type_instead_button.grid(row=2, column=1,
                                            sticky="w", padx=(12, 0))
        self.pause_hotkey_message_label = ctk.CTkLabel(
            general, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.pause_hotkey_message_label.grid(row=11, column=0, columnspan=2,
                                             sticky="ew", padx=14,
                                             pady=(0, 12))
        self.pause_hotkey_message_label.grid_remove()  # v3-33: empty = no row
        self._paint_pause_hotkey_mode()

        # ---- Backup (v3-24, I57) ------------------------------------------
        backup = self._settings_card(scroller, 2, "BACKUP")
        ctk.CTkLabel(backup, text=SETTINGS_BACKUP_HELP, anchor="w",
                     justify="left", wraplength=380,
                     font=ui_theme.font(ui_theme.FONT_LABEL),
                     text_color=MUTED).grid(row=1, column=0, columnspan=2,
                                            sticky="ew", padx=14,
                                            pady=(0, 6))
        backup_row = ctk.CTkFrame(backup, fg_color="transparent")
        backup_row.grid(row=2, column=0, columnspan=2, sticky="w", padx=14,
                        pady=(0, 4))
        # v3-22: back up / restore the whole settings file (a worker thread each).
        self.export_settings_button = ctk.CTkButton(
            backup_row, text=EXPORT_SETTINGS, width=84, height=28,
            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
            command=self.export_settings_clicked)
        self.export_settings_button.grid(row=0, column=0, sticky="w",
                                         padx=(0, 8))
        self.import_settings_button = ctk.CTkButton(
            backup_row, text=IMPORT_SETTINGS, width=84, height=28,
            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
            command=self.import_settings_clicked)
        self.import_settings_button.grid(row=0, column=1, sticky="w")
        self.settings_notice_label = ctk.CTkLabel(
            backup, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
        self.settings_notice_label.grid(row=3, column=0, columnspan=2,
                                        sticky="ew", padx=14, pady=(0, 12))
        self.settings_notice_label.grid_remove()       # v3-33: empty = no row

        # ---- Updates (v3-26, I59) ------------------------------------------
        # Built ONCE: every later state change toggles widgets with grid() /
        # grid_remove(), so typing in another card is never lost (L64).
        updates = self._settings_card(scroller, 3, "UPDATES")
        self.update_status_label = ctk.CTkLabel(
            updates, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.TEXT)
        self.update_status_label.grid(row=2, column=0, columnspan=2,
                                      sticky="ew", padx=14, pady=(0, 4))
        self.update_note_label = ctk.CTkLabel(
            updates, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
        self.update_note_label.grid(row=3, column=0, columnspan=2,
                                    sticky="ew", padx=14, pady=(0, 4))
        self.update_note_label.grid_remove()
        self.update_progress_bar = ctk.CTkProgressBar(
            updates, height=6, corner_radius=3,
            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.ACCENT)
        self.update_progress_bar.grid(row=4, column=0, columnspan=2,
                                      sticky="ew", padx=14, pady=(2, 8))
        self.update_progress_bar.set(0.0)
        self.update_progress_bar.grid_remove()
        self.check_updates_button = ctk.CTkButton(
            updates, text=UPDATE_CHECK, width=120, height=28,
            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
            command=self.check_updates_clicked)
        self.check_updates_button.grid(row=5, column=0, sticky="w", padx=14,
                                       pady=(0, 12))
        self.install_update_button = ctk.CTkButton(
            updates, text=UPDATE_INSTALL.format(version=""), width=120,
            height=28, fg_color=ui_theme.PRIMARY,
            hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
            corner_radius=ui_theme.RADIUS_S, border_width=0,
            font=ui_theme.font(ui_theme.FONT_SUB),
            command=self.install_update_clicked)
        self.install_update_button.grid(row=5, column=1, sticky="e", padx=14,
                                        pady=(0, 12))
        self.install_update_button.grid_remove()

        # ---- About -------------------------------------------------------
        about = self._settings_card(scroller, 4, "ABOUT", columns=3)
        about.grid_columnconfigure(0, weight=0, minsize=110)  # the .kv key column
        about.grid_columnconfigure(1, weight=1)         # the .kv value column
        self.about_version_label = self._about_row(
            about, 1, ABOUT_VERSION_TITLE, version.VERSION)
        self.about_model_label = self._about_row(about, 2, ABOUT_MODEL_TITLE, "")
        self.about_path_label = self._about_row(
            about, 3, ABOUT_SETTINGS_TITLE, "")
        self.open_settings_button = ctk.CTkButton(
            about, text=OPEN_SETTINGS, width=1, height=22,
            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.ACCENT_TEXT, border_width=0,
            font=ui_theme.font(ui_theme.FONT_SUB), anchor="w",
            command=self.open_settings_folder_clicked)
        self.open_settings_button.grid(row=3, column=2, sticky="e", padx=(6, 14),
                                       pady=(2, 14))
        # v3-35 (F27): the Help row and its link to the repo README.
        self.about_help_label = self._about_row(
            about, 4, ABOUT_HELP_TITLE, ABOUT_HELP_VALUE)
        self.help_button = ctk.CTkButton(
            about, text=HELP_LINK, width=1, height=22,
            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.ACCENT_TEXT, border_width=0,
            font=ui_theme.font(ui_theme.FONT_SUB), anchor="w",
            command=self.open_help_clicked)
        self.help_button.grid(row=4, column=2, sticky="e", padx=(6, 14),
                              pady=(0, 6))
        # v3-05 fold I37: "Developed by" + the LRGEX logo (one image per theme).
        self._build_about_developer(about, 5)

    def _build_about_developer(self, parent, row):
        """The About card's last row: the text and the shipped LRGEX logo.

        The image is used AS IS (never recoloured/cropped): only a proportional
        LANCZOS downscale to the value line's ~16 px height, 77 px wide. A file
        that vanished after install skips the image and never raises (the build
        and the self-test are the real guards).
        """
        self._assert_main_thread()
        self.about_developer_label = ctk.CTkLabel(
            parent, text=ABOUT_DEVELOPER_TITLE, anchor="w",
            font=ui_theme.font(ui_theme.FONT_SUB),
            text_color=ui_theme.MUTED)
        self.about_developer_label.grid(row=row, column=0, sticky="w",
                                        padx=(14, 10), pady=(0, 14))
        light = self._load_about_logo("light")
        dark = self._load_about_logo("dark")
        if light is None or dark is None:
            return
        width = max(1, round(light.width * ABOUT_LOGO_HEIGHT / light.height))
        # CTkImage builds its PhotoImage through ImageTk, which binds to the
        # DEFAULT Tk root (ctk_image.py:99-104); create it when the Settings tab
        # is first shown (the window's own root is the default in the app) so a
        # second test root can never receive an image from another interpreter.
        self._about_logo_sources = (light, dark)
        self.about_logo_label = ctk.CTkLabel(parent, text="")
        self.about_logo_label.grid(row=row, column=1, sticky="w",
                                   padx=(0, 6), pady=(0, 14))

    def _ensure_about_logo(self):
        """Create the LRGEX CTkImage once, on the Settings tab's first paint."""
        self._assert_main_thread()
        if self.about_developer_image is not None or \
                self._about_logo_sources is None or self.about_logo_label is None:
            return
        light, dark = self._about_logo_sources
        image = _WindowImage(self.root, light_image=light, dark_image=dark,
                             size=(light.width, light.height))
        self.about_developer_image = image
        self.about_logo_label.configure(image=image)

    @staticmethod
    def _load_about_logo(theme):
        """The theme's LRGEX PNG at ABOUT_LOGO_HEIGHT, or None if it is gone."""
        path = os.path.join(app_dir(), "assets",
                            f"lrgex-logo-{theme}-theme.png")
        if not os.path.isfile(path):
            return None
        try:
            with Image.open(path) as handle:
                source = handle.convert("RGBA")
        except OSError:
            return None
        height = ABOUT_LOGO_HEIGHT
        width = max(1, round(source.width * height / source.height))
        return source.resize((width, height), Image.LANCZOS)

    def _settings_card(self, scroller, row, title, columns=2, pady=(12, 8)):
        """One design card whose .label names it; the label is kept for tests."""
        self._assert_main_thread()
        card = self._card(scroller, row)
        label = self._card_label(card, title)
        label.grid(row=0, column=0, columnspan=columns, sticky="w", padx=14,
                   pady=pady)
        self.settings_titles.append(label)
        return card

    def _setting_row(self, parent, row, title, subtitle="", key=None):
        """One design .set row: title + subtitle left, the control right."""
        self._assert_main_thread()
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
                   pady=(8, 4))
        frame.grid_columnconfigure(0, weight=1)
        # v3-33 (F17): ONE control column of equal width on every row, its
        # control right-aligned. Nothing is gridded right of it: a trailing
        # column (the pause row's old Clear) moved that row's control off the
        # common edge, so a row's extra buttons go UNDER its control instead.
        frame.grid_columnconfigure(1, minsize=SETTING_CONTROL_WIDTH)
        title_label = ctk.CTkLabel(frame, text=title, anchor="w",
                                   font=ui_theme.font(),
                                   text_color=ui_theme.TEXT)
        title_label.grid(row=0, column=0, sticky="w")
        subtitle_label = None
        subtitle_row = None
        if subtitle:
            # The subtitle has its own line frame, so a link can sit ON it
            # (the Sound row's "Play sample", v3-33/F17).
            subtitle_row = ctk.CTkFrame(frame, fg_color="transparent")
            subtitle_row.grid(row=1, column=0, sticky="w", pady=(2, 0))
            subtitle_label = ctk.CTkLabel(
                subtitle_row, text=subtitle, anchor="w",
                font=ui_theme.font(ui_theme.FONT_SUB),
                text_color=ui_theme.MUTED)
            subtitle_label.grid(row=0, column=0, sticky="w")
        if key is not None:
            self.setting_rows[key] = (title_label, subtitle_label)
            self.subtitle_rows[key] = subtitle_row
        return frame

    def _setting_rule(self, parent, row):
        """The design's `.set + .set { border-top: 1px solid var(--border) }`."""
        self._assert_main_thread()
        ctk.CTkFrame(parent, height=1, corner_radius=0,
                     fg_color=ui_theme.BORDER).grid(
            row=row, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 0))

    def _about_row(self, parent, row, key, value):
        """One `.kv` line: a muted key and its value; returns the value label."""
        self._assert_main_thread()
        ctk.CTkLabel(parent, text=key, anchor="w",
                     font=ui_theme.font(ui_theme.FONT_SUB),
                     text_color=ui_theme.MUTED).grid(
            row=row, column=0, sticky="w", padx=(14, 10), pady=(0, 6))
        label = ctk.CTkLabel(parent, text=value, anchor="w",
                             font=ui_theme.font(ui_theme.FONT_SUB),
                             text_color=ui_theme.TEXT)
        label.grid(row=row, column=1, sticky="ew", padx=(0, 6), pady=(0, 6))
        return label

    # ---- the tabs (main thread only) --------------------------------------
    def show_commands_tab(self):
        """Select the Commands tab the way a click does; loads them on first use."""
        self._assert_main_thread()
        self.tabs.set(self._tab_label(COMMANDS_TAB))
        self._on_tab_changed(COMMANDS_TAB)

    def _on_tab_changed(self, value=None):
        """The segmented button's command: swap the panel, load on first use."""
        self._assert_main_thread()
        name = self._tab_name(value)
        self._stop_recording()           # leaving or re-entering disarms it too
        self._stop_pause_recording()
        self._disarm_undo()             # v3-36: a tab change ends the Undo
        # v3-37 (F8): and a running voice test or a Run action countdown.
        self._cancel_run_countdown()
        if self._voice_test_open():
            self._close_voice_test()
        self.current_tab = name
        self._show_frame(name)
        if name == SETTINGS_TAB:
            # The Settings tab shows saved values only: settings.json, never the
            # 121 MB model (ensure_settings_ready), and the device list.
            self.controller.ensure_settings_ready()
            self._read_microphones()
            self._paint_settings()
            self._after_lazy_load()
            return
        if name != COMMANDS_TAB:
            return
        self.controller.ensure_editor_ready()   # settings now, model on vcv-model
        self._read_microphones()
        self._paint_editor()
        self._after_lazy_load()
        self.check_model()

    def _after_lazy_load(self):
        """v3-31 (F1/F2): a lazy settings load leaves the window consistent.

        Only `_render()` re-labels the Commands segment and paints the Activity
        microphone card, and `drain()` renders only on work or `_dirty`, so the
        load marks the window dirty and syncs the count NOW: the next drain
        repaints both, and the Tk thread never waits on anything.
        """
        self._assert_main_thread()
        self._sync_commands_tab(self._count_commands(self.controller.snapshot()))
        self._dirty = True

    def _read_microphones(self):
        """Read the device list ONCE (the Tk thread never waits on a query)."""
        self._assert_main_thread()
        if self.mic_names is not None:
            return
        # Measured: sounddevice's 262 ms import is paid when this module is
        # imported, the first query_devices() is 0.2 ms -- so the list is read
        # here and the Tk thread never waits on a device query (L31).
        try:
            self.mic_names = input_device_names()
        except Exception as exc:              # noqa: BLE001 - shown in the tab
            self.mic_names = []
            self.mic_message = MIC_UNREADABLE.format(exc)

    def _show_frame(self, name):
        """Show one body panel and hide the other two."""
        self._assert_main_thread()
        for tab_name, frame in ((ACTIVITY_TAB, self.activity_tab),
                                (COMMANDS_TAB, self.commands_tab),
                                (SETTINGS_TAB, self.settings_tab)):
            if tab_name == name:
                frame.grid()
            else:
                frame.grid_remove()

    @staticmethod
    def _tab_name(value):
        """The tab a segmented value names ("Commands (2)" -> "Commands")."""
        if value is None:
            return ACTIVITY_TAB
        return (COMMANDS_TAB if str(value).startswith(COMMANDS_TAB)
                else str(value))

    def _tab_label(self, name):
        """The segmented value that names `name` (the Commands one has a count)."""
        if name == COMMANDS_TAB:
            return self.tabs.cget("values")[1]
        return name

    def _commands_label(self, count):
        return f"{COMMANDS_TAB} ({count})"

    def _count_commands(self, snapshot):
        """The commands the app has: the run's, else the loaded settings'."""
        count = len(snapshot["commands"])
        if count == 0:
            count = len(self.controller.editor_state()["commands"])
        return count

    def _sync_commands_tab(self, count):
        """Re-label the Commands segment ("(n)") and keep its selection.

        MEASURED (customtkinter 6.0.0): `configure(values=[...])` does not update
        `_current_value`, so the selected value is re-`set()` silently.
        """
        self._assert_main_thread()
        label = self._commands_label(count)
        values = list(self.tabs.cget("values"))
        if values[1] == label:
            return
        values[1] = label
        self.tabs.configure(values=values)
        self.tabs.set(self._tab_label(self.current_tab))
        # v3-34 (F5): `configure(values=...)` re-created every segment, so their
        # focus rings and Tab reachability are applied again.
        self.focus_rings.register_tree(self.tabs)

    def _paint_editor(self):
        """Repaint the rows, the picker and the form from the loaded settings."""
        self._assert_main_thread()
        state = self.controller.editor_state()
        self._render_editor(state)
        self._render_microphone(state)
        self._update_form()
        self._paint_undo_toast()

    def _paint_settings(self):
        """Paint the Settings tab from the loaded settings (main thread only)."""
        self._assert_main_thread()
        self._render_microphone(self.controller.editor_state())
        self._render_settings()

    def _render_settings(self):
        """The Settings tab's own values: the sound switch and the About card.

        Cheap and cached: it runs on every drain, but a value that did not change
        is never reconfigured.
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        self._render_sound(state)
        self._render_pause_hotkey(state)
        self._render_about(state)
        snapshot = self.controller.snapshot()
        self._render_update(snapshot["update"])
        self._render_mic_help(snapshot["listening"])

    def _render_mic_help(self, listening):
        """v3-31 (F10): the Microphone help follows the listening state.

        The meter cannot move while paused, so the help says how to turn it on;
        while listening the original test-help copy stays (design:336).
        """
        self._assert_main_thread()
        text = SETTINGS_HELP if listening else MIC_HELP_PAUSED
        if text == self._rendered.get("mic_help"):
            return
        self._rendered["mic_help"] = text
        self.settings_help_label.configure(text=text)

    @staticmethod
    def _version_tag(tag):
        """`v2.4.0` for either `2.4.0` or the release tag `v2.4.0`."""
        text = str(tag or "")
        return text if text.startswith("v") else "v" + text

    @staticmethod
    def _update_visible(widget, visible):
        """Show/hide an inline widget without rebuilding its card (L64)."""
        managed = widget.winfo_manager() == "grid"
        if visible and not managed:
            widget.grid()
        elif not visible and managed:
            widget.grid_remove()

    @staticmethod
    def _update_state(widget, disabled):
        state = "disabled" if disabled else "normal"
        if widget.cget("state") != state:
            widget.configure(state=state)

    def _update_latest_text(self):
        """The idle / up-to-date line; the check time once one finished here (F14)."""
        if self._update_checked_at is None:
            return UPDATE_LATEST
        return UPDATE_LATEST_CHECKED.format(when=self._update_checked_at)

    def _render_update(self, update):
        """The UPDATES card follows the controller's `update` dict.

        One cache key (the whole dict) makes an unchanged snapshot free; each
        widget is configured only when its own value changed, so a 10/s
        download tick repaints only the label text and the bar.
        """
        self._assert_main_thread()
        if self.update_status_label is None:
            return
        if update == self._rendered.get("update"):
            return
        self._rendered["update"] = dict(update)
        status = update["status"]
        latest = self._version_tag(update["latest_version"])
        progress = update["progress"]
        busy = status in ("checking", "downloading", "installing")

        if status == "checking":
            text, color = UPDATE_CHECKING, ui_theme.MUTED
        elif status == "up_to_date":
            # v3-33 (F14): a finished check stamps its time; the version itself
            # is drawn ONCE, in About.
            self._update_checked_at = time.strftime("%H:%M")
            text, color = self._update_latest_text(), ui_theme.TEXT
        elif status == "available":
            text, color = UPDATE_AVAILABLE.format(version=latest), ui_theme.TEXT
        elif status == "downloading":
            if progress is None:
                text = UPDATE_DOWNLOADING.format(version=latest)
            else:
                percent = int(round(max(0.0, min(1.0, progress)) * 100))
                text = UPDATE_DOWNLOADING_PCT.format(version=latest,
                                                     percent=percent)
            color = ui_theme.TEXT
        elif status == "installing":
            text, color = UPDATE_INSTALLING, ui_theme.TEXT
        elif status == "error":
            text = update["message"] or UPDATE_FAILED
            color = ui_theme.BAD_TEXT
        else:
            text = self._update_latest_text()
            color = ui_theme.MUTED
        if self.update_status_label.cget("text") != text:
            self.update_status_label.configure(text=text)
        if self.update_status_label.cget("text_color") != color:
            self.update_status_label.configure(text_color=color)

        note = (UPDATE_SOURCE_NOTE if status == "available"
                and not update["can_install"] else "")
        if self.update_note_label.cget("text") != note:
            self.update_note_label.configure(text=note)
        self._update_visible(self.update_note_label, bool(note))

        install_text = UPDATE_INSTALL.format(version=latest)
        if self.install_update_button.cget("text") != install_text:
            self.install_update_button.configure(text=install_text)
        self._update_visible(
            self.install_update_button,
            status == "available" and bool(update["can_install"]))
        self._update_state(self.check_updates_button, busy)
        self._update_state(self.install_update_button,
                           status in ("downloading", "installing"))

        show_bar = status in ("downloading", "installing")
        self._update_visible(self.update_progress_bar, show_bar)
        if show_bar:
            if status == "installing":
                value = 1.0
            elif progress is None:
                value = 0.0
            else:
                value = max(0.0, min(1.0, progress))
            if abs(self.update_progress_bar.get() - value) > 1e-6:
                self.update_progress_bar.set(value)

    def _repaint_update(self):
        """Repaint the update card and banners NOW (a click sets no notify)."""
        self._assert_main_thread()
        snapshot = self.controller.snapshot()
        self._render_update(snapshot["update"])
        self._render_banners(snapshot)

    def check_updates_clicked(self):
        """The manual check: it also clears a dismissed Activity banner."""
        self._assert_main_thread()
        self._update_dismissed = None
        self.controller.check_for_update(silent=False)
        self._repaint_update()

    def install_update_clicked(self):
        """Start the download/install; the window tears itself down from it."""
        self._assert_main_thread()
        self.controller.install_update(on_teardown=self.teardown_for_update)
        self._repaint_update()

    def dismiss_update_clicked(self):
        """Hide the Activity update banner for THIS latest version only."""
        self._assert_main_thread()
        latest = self.controller.snapshot()["update"]["latest_version"]
        if latest:
            self._update_dismissed = latest
        self._repaint_update()

    def teardown_for_update(self):
        """`install_update`'s teardown: NEVER touches Tk off the main thread.

        It runs on `vcv-update-teardown` while the setup is still suspended.
        It only queues the window's existing exit request and waits for
        `_shutdown` to finish, so the app is really closing before the launcher
        resumes the installer (updater.py joins this callback <= 8 s).
        """
        self.request(REQUEST_EXIT)
        self._teardown_done.wait(5.0)

    def _render_editor(self, state):
        """Rebuild the Commands list: the editor card, then one card per command.

        Add puts the editor card at row 0 (the design's #editorSlot); Edit puts
        it where that command's card was, so the list order never moves. The
        whole list is rebuilt only when the key changes -- typing in the form
        updates its labels in place (_update_form), so a keystroke never
        recreates the entry it is in.
        """
        self._assert_main_thread()
        self._adopt_action_test_error()
        self._adopt_action_test_sent()
        if state["errors"] and self.form_open:
            self._close_form()                 # never edit over a broken file
        model = self.controller.model
        # v3-27: `enabled` is painted in place (_sync_command_card_enabled), so
        # it is projected OUT of the structural key: a toggle never rebuilds.
        key = (tuple(dataclasses.replace(command, enabled=True)
                     for command in state["commands"]),
               state["errors"], self.apply_message,
               self.pending_delete, self.form_open, self.editing_index,
               self.hotkey_mode, model is None, self.controller.model_error)
        if key == self._editor_key:
            self._render_command_switches(state)
            self._paint_voice_tests()
            self._sync_empty_state_button()
            return
        self._editor_key = key
        # v3-37 (F8): the widgets the test's panel and the countdown wrote go
        # with the rebuild, so both end FIRST (nothing is sent by a rebuild).
        self._cancel_run_countdown(repaint=False)
        self._close_voice_test()
        self.recording = False                 # the widgets that showed it go
        self._unbind_recorder()
        self.editor_rows = []                  # drop the old widgets FIRST
        self._clear(self.editor_list)          # so their fonts die in _clear
        self.empty_state_frame = None
        self.empty_state_button = None
        self.form_frame = None
        # v3-34 (F4): only the destroyed widgets are dropped here; `more_open`
        # is the user's choice and survives a structural rebuild (gate 1 note 2).
        self.more_frame = None
        self.more_options_button = None
        self.more_summary_label = None
        self.recorder_body = None
        self.recorder_placeholder = None
        self.recorder_hint_label = None
        self.apps_entry = None
        self.pick_app_button = None
        self.app_picker_frame = None
        self.app_picker_buttons = []
        self.apps_problem_label = None
        self.app_picker_notice_label = None
        self.aliases_entry = None
        self.aliases_problem_label = None
        self.refire_checkbox = None
        self.refire_problem_label = None
        self.silence_delay_row = None
        self.silence_delay_entry = None
        self.silence_delay_problem_label = None
        # v3-16: the action selector's widgets die with the card.
        self.action_type_menu = None
        self.hotkey_panel = None
        self.action_panels = {}
        self.media_key_menu = None
        self.action_text_entry = None
        self.action_path_entry = None
        self.action_browse_button = None
        self.action_args_entry = None
        self.action_url_entry = None
        self.action_problem_label = None
        commands = state["commands"]
        broken = bool(state["errors"])
        row = 0
        if self.form_open and self.editing_index is None:
            self._build_editor_card(self.editor_list, row, None)
            row += 1
        if not commands and not broken and not self.form_open:
            # v3-38 (I67): 0 commands is a normal state: one empty-state card
            # with the same Add path as the header button.
            self._build_empty_state_card(self.editor_list, row)
            row += 1
        for index, command in enumerate(commands):
            if self.form_open and self.editing_index == index:
                self._build_editor_card(self.editor_list, row, index)
            else:
                self._build_command_card(self.editor_list, row, index, command,
                                         broken)
            row += 1
        self.add_button.configure(
            state="disabled" if broken or self.form_open or self.apply_running
            else "normal")
        self._sync_empty_state_button()
        self._render_command_switches(state)
        self._notice(self.delete_reason_label, "")
        self._paint_editor_notice()
        self._paint_voice_tests()
        if self.form_open:
            self._update_form()
        # v3-34 (F5): the rebuilt cards' buttons and switches take focus too.
        self.focus_rings.register_tree(self.editor_list)

    def _build_empty_state_card(self, parent, row):
        """v3-38 (I67): the Commands tab's 0-command card (one way out)."""
        self._assert_main_thread()
        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
                            corner_radius=ui_theme.RADIUS, border_width=1,
                            border_color=ui_theme.BORDER)
        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=NO_COMMANDS_TITLE, anchor="w",
                     font=ui_theme.font(16, "bold"),
                     text_color=ui_theme.TEXT).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card, text=EMPTY_STATE_LINE, anchor="w", justify="left",
                     wraplength=380, font=ui_theme.font(ui_theme.FONT_SUB),
                     text_color=ui_theme.MUTED).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 10))
        self.empty_state_button = ctk.CTkButton(
            card, text=ADD_BUTTON, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.PRIMARY,
            hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
            command=self.add_command_clicked)
        self.empty_state_button.grid(row=2, column=0, sticky="w", padx=14,
                                     pady=(0, 12))
        self.empty_state_frame = card

    def _sync_empty_state_button(self):
        """Disable the 0-command card's Add while an apply runs (idempotent)."""
        self._assert_main_thread()
        button = self.empty_state_button
        if button is not None and button.winfo_exists():
            state = "disabled" if self.apply_running else "normal"
            if button.cget("state") != state:
                button.configure(state=state)

    def _build_command_card(self, parent, row, index, command, broken):
        """One design .cmd card: quoted phrase, keycap meta, Edit/Delete."""
        self._assert_main_thread()
        skipped = self._skipped_text(command.phrase)
        card = ctk.CTkFrame(
            parent, fg_color=ui_theme.SURFACE, corner_radius=ui_theme.RADIUS,
            border_width=1 if skipped else 0,
            border_color=ui_theme.CMD_WARN_OUTLINE if skipped
            else ui_theme.BORDER)
        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        phrase = ctk.CTkLabel(
            card, text="\u201c" + self._ellipsis(command.phrase,
                                                CARD_PHRASE_MAX) + "\u201d",
            anchor="w", font=ui_theme.font(14, "bold"),
            text_color=ui_theme.TEXT if command.enabled else ui_theme.MUTED)
        phrase.grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
        meta = ctk.CTkFrame(card, fg_color="transparent")
        meta.grid(row=1, column=0, sticky="w", padx=(14, 6),
                  pady=(5, 10) if not skipped and not command.apps
                  else (5, 2))
        keys = widgets.keycaps(meta, command.hotkey)
        action_badge = None
        if command.action_type == actions.ACTION_HOTKEY:
            keys.grid(row=0, column=0)
        else:
            # v3-16: a non-hotkey action has no keycaps; a styled badge says
            # what it does (the empty keycap frame stays for CARD_KEYS).
            action_badge = ctk.CTkLabel(
                meta, text=actions.action_summary(command), anchor="w",
                font=ui_theme.font(11, "bold"), text_color=ui_theme.ACCENT_TEXT)
            action_badge.grid(row=0, column=0)
        column = 1
        confidence_label = None
        cooldown_label = None
        for text in (CARD_CONFIDENCE.format(
                         percent=round(command.min_confidence * 100)),
                     CARD_COOLDOWN.format(cooldown=command.cooldown_sec)):
            ctk.CTkLabel(meta, text="\u00b7", font=ui_theme.font(11),
                         text_color=ui_theme.FAINT).grid(row=0, column=column,
                                                         padx=(6, 6))
            column += 1
            label = ctk.CTkLabel(meta, text=text, anchor="w",
                                 font=ui_theme.font(11),
                                 text_color=ui_theme.MUTED)
            label.grid(row=0, column=column, sticky="w")
            column += 1
            if confidence_label is None:
                confidence_label = label
            else:
                cooldown_label = label
        warn = None
        apps_label = None
        if command.apps:
            # a subtle muted badge; no widget at all for apps=() (v3-11)
            apps_label = ctk.CTkLabel(
                card, text=APPS_BADGE_PREFIX + ", ".join(command.apps),
                anchor="w", justify="left", wraplength=300,
                font=ui_theme.font(11), text_color=ui_theme.MUTED)
            apps_label.grid(row=2, column=0, sticky="w", padx=(14, 6),
                            pady=(0, 2) if skipped else (0, 10))
        if skipped:
            warn = ctk.CTkLabel(card, text=skipped, anchor="w",
                                justify="left", wraplength=300,
                                font=ui_theme.font(11),
                                text_color=ui_theme.WARN_TEXT)
            warn.grid(row=3 if command.apps else 2, column=0, sticky="w",
                      padx=(14, 6), pady=(0, 10))
        aliases_badge = None
        refire_badge = None
        if command.aliases or command.refire_on_silence:
            # v3-21: the badges live at card row 4: apps is row 2 and warn row 3
            # (pinned by tests/test_app_filter_ui.py); row 5 is the actions row.
            badges = ctk.CTkFrame(card, fg_color="transparent")
            badges.grid(row=4, column=0, sticky="w", padx=(14, 6),
                        pady=(0, 10))
            badge_row = 0
            if command.aliases:
                text = ALIASES_BADGE_PREFIX + ", ".join(
                    f'"{alias}"' for alias in command.aliases)
                aliases_badge = ctk.CTkLabel(
                    badges, text=self._ellipsis(text, CARD_ALIAS_MAX),
                    anchor="w", justify="left", wraplength=300,
                    font=ui_theme.font(11), text_color=ui_theme.MUTED)
                aliases_badge.grid(row=badge_row, column=0, sticky="w")
                badge_row += 1
            if command.refire_on_silence:
                refire_badge = ctk.CTkLabel(
                    badges, text=REFIRE_BADGE.format(
                        delay=command.silence_delay_sec),
                    anchor="w", justify="left", wraplength=300,
                    font=ui_theme.font(11), text_color=ui_theme.MUTED)
                refire_badge.grid(row=badge_row, column=0, sticky="w")
        entry = {"index": index, "command": command, "card": card,
                 "phrase": phrase, "keys": keys, "warn": warn,
                 "apps": apps_label, "aliases": aliases_badge,
                 "refire": refire_badge,
                 "confidence": confidence_label,
                 "cooldown": cooldown_label,
                 "action": action_badge, "test_button": None,
                 "voice_test_button": None, "voice_test": None,
                 "vt_dot": None, "vt_head": None, "vt_body": None,
                 "vt_gauge": None, "vt_bar": None, "vt_marker": None,
                 "vt_needs": None, "vt_scale": None, "vt_verdict": None,
                 "vt_link": None,
                 "test_error": None,
                 "switch": None, "status": None,
                 "duplicate": None,
                 "confirm": None, "confirm_delete": None, "confirm_keep": None}
        # v3-35 (F18): the mockup's `.acts` row (design/ui-v3-refine.html:141)
        # -- the labelled action buttons sit UNDER the card's content, full
        # width, so the phrase keeps the whole card: three labelled buttons in
        # the old right-hand column cut a 44-character phrase by ten characters
        # (measured live: 222 px left for the phrase, 26 characters).
        actions_row = ctk.CTkFrame(card, fg_color="transparent")
        actions_row.grid(row=5, column=0, columnspan=2, sticky="ew",
                         padx=(14, 8), pady=(0, 10))
        # v3-37 (F8): the mockup's .acts row starts with the two voice actions
        # (design/ui-v3-refine.html:302-303); the stretched column holds "Run
        # action" at its left edge, so the left cluster stays left and Edit /
        # Duplicate / Delete keep the card's right edge.
        actions_row.grid_columnconfigure(1, weight=1)
        # v3-21: the per-command ON/OFF switch, same styling as the master
        # Listening switch; the status label makes a disabled card unmistakable.
        toggle_row = ctk.CTkFrame(card, fg_color="transparent")
        toggle_row.grid(row=0, column=1, sticky="ne", padx=(0, 8),
                        pady=(8, 0))
        status = ctk.CTkLabel(toggle_row, text=CARD_OFF_STATUS, anchor="e",
                              font=ui_theme.font(11, "bold"),
                              text_color=ui_theme.MUTED)
        status.grid(row=0, column=0, padx=(0, 6))
        if command.enabled:
            status.grid_remove()
        switch = widgets.Switch(
            toggle_row, text="", width=36, switch_width=36,
            switch_height=20, corner_radius=10, border_width=0,
            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
            button_color=ui_theme.SWITCH_KNOB,
            button_hover_color=ui_theme.SWITCH_KNOB,
            command=lambda i=index: self.command_switch_clicked(i))
        switch.grid(row=0, column=1, sticky="e")
        entry["switch"] = switch
        entry["status"] = status
        if self.pending_delete == index and not broken:
            confirm_row = ctk.CTkFrame(actions_row, fg_color="transparent")
            confirm_row.grid(row=0, column=0, columnspan=5, sticky="w")
            entry["confirm"] = ctk.CTkLabel(confirm_row, text="Delete?",
                                            font=ui_theme.font(11),
                                            text_color=ui_theme.MUTED)
            entry["confirm"].grid(row=0, column=0, padx=(0, 4))
            entry["confirm_delete"] = ctk.CTkButton(
                confirm_row, text="Delete", width=58, height=24,
                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.BAD,
                hover_color=ui_theme.BAD, text_color="#ffffff",
                font=ui_theme.font(11, "bold"),
                command=self.confirm_delete_clicked)
            entry["confirm_delete"].grid(row=0, column=1, padx=2)
            entry["confirm_keep"] = ctk.CTkButton(
                confirm_row, text="Keep", width=52, height=24,
                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
                font=ui_theme.font(11), command=self.cancel_delete_clicked)
            entry["confirm_keep"].grid(row=0, column=2, padx=2)
        else:
            entry["voice_test_button"] = ctk.CTkButton(
                actions_row, text=VOICE_TEST_BUTTON, width=100, height=30,
                image=self._icon_image("mic", ui_theme.ACCENT_TEXT),
                compound="left", corner_radius=ui_theme.RADIUS_S,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                text_color=ui_theme.ACCENT_TEXT, font=ui_theme.font(11),
                command=lambda i=index: self.voice_test_clicked(i))
            entry["voice_test_button"].grid(row=0, column=0, sticky="w", padx=2)
            entry["test_button"] = ctk.CTkButton(
                actions_row, text=RUN_ACTION_BUTTON, width=112, height=30,
                image=self._icon_image("play", ui_theme.MUTED),
                compound="left", corner_radius=ui_theme.RADIUS_S,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                text_color=ui_theme.MUTED, font=ui_theme.font(11),
                command=lambda i=index: self.test_command_clicked(i))
            entry["test_button"].grid(row=0, column=1, sticky="w", padx=2)
            entry["edit"] = ctk.CTkButton(
                actions_row, text=EDIT_BUTTON, width=58, height=30,
                image=self._icon_image("pencil", ui_theme.MUTED),
                compound="left", corner_radius=ui_theme.RADIUS_S,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                text_color=ui_theme.MUTED, font=ui_theme.font(11),
                command=lambda i=index: self.edit_command_clicked(i))
            entry["edit"].grid(row=0, column=2, sticky="e", padx=2)
            # v3-36 (F39): a variant of this command without retyping it.
            entry["duplicate"] = ctk.CTkButton(
                actions_row, text=DUPLICATE_BUTTON, width=86, height=30,
                image=self._icon_image("copy", ui_theme.MUTED),
                compound="left", corner_radius=ui_theme.RADIUS_S,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                text_color=ui_theme.MUTED, font=ui_theme.font(11),
                command=lambda i=index: self.duplicate_command_clicked(i))
            entry["duplicate"].grid(row=0, column=3, sticky="e", padx=2)
            entry["delete"] = ctk.CTkButton(
                actions_row, text=DELETE_BUTTON, width=70, height=30,
                image=self._icon_image("trash", ui_theme.MUTED),
                compound="left", corner_radius=ui_theme.RADIUS_S,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                # design .act.del:hover: the BAD TEXT token on the label and
                # the icon (F18), never a glyph and never a fill-only cue.
                text_color=ui_theme.MUTED,
                font=ui_theme.font(11),
                command=lambda i=index: self.delete_command_clicked(i))
            entry["delete"].grid(row=0, column=4, sticky="e", padx=2)
            for sequence, active in (("<Enter>", True), ("<Leave>", False)):
                entry["delete"].bind(
                    sequence,
                    lambda event, button=entry["delete"], on=active:
                    self._delete_hover(button, on, event),
                    add="+")
            entry["test_button"].configure(
                state="disabled" if broken else "normal")
            # v3-37 (F8): Test voice stays usable while Listening is off and on
            # a switched-OFF card (the panel explains both; the button never
            # opens the microphone itself) -- only a broken file disables it.
            entry["voice_test_button"].configure(
                state="disabled" if broken else "normal")
            entry["edit"].configure(state="disabled" if broken else "normal")
            entry["duplicate"].configure(
                state="disabled" if broken else "normal")
            # v3-38 (I67): the LAST command may be deleted too.
            entry["delete"].configure(
                state="disabled" if broken else "normal")
        # v3-37 (F8): the inline voice-test panel (design scene 5 `#vtSlot1`):
        # "Say ... now", the 5 s line, a 0-100 % gauge with the command's own
        # threshold as a marker, and the verdict. Hidden until THIS card's test
        # runs; painted in place from snapshot()["voice_test"], never rebuilt.
        panel = ctk.CTkFrame(card, fg_color=ui_theme.SURFACE_2,
                             corner_radius=ui_theme.RADIUS_S)
        panel.grid(row=6, column=0, columnspan=2, sticky="ew",
                   padx=(14, 8), pady=(0, 10))
        vt_head_row = ctk.CTkFrame(panel, fg_color="transparent")
        vt_head_row.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 0))
        vt_dot = ctk.CTkFrame(vt_head_row, width=8, height=8, corner_radius=4,
                              fg_color=ui_theme.BAD)
        vt_dot.grid(row=0, column=0, padx=(0, 8))
        vt_dot.grid_propagate(False)
        vt_head = ctk.CTkLabel(vt_head_row, text="", anchor="w",
                               justify="left", wraplength=340,
                               font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
                               text_color=ui_theme.TEXT)
        vt_head.grid(row=0, column=1, sticky="w")
        vt_body = ctk.CTkLabel(panel, text="", anchor="w", justify="left",
                               wraplength=340,
                               font=ui_theme.font(ui_theme.FONT_LABEL),
                               text_color=ui_theme.MUTED)
        vt_body.grid(row=1, column=0, sticky="w", padx=12, pady=(6, 0))
        # The gauge: a track, the filled bar and the threshold marker. `place`
        # keeps the fractions (no pixel math, no rebuild on a new value).
        vt_gauge = ctk.CTkFrame(panel, fg_color=ui_theme.SURFACE_3, height=10,
                                corner_radius=5)
        vt_gauge.grid(row=2, column=0, sticky="ew", padx=12, pady=(12, 6))
        vt_bar = ctk.CTkFrame(vt_gauge, fg_color=ui_theme.OK, height=10,
                              corner_radius=5)
        vt_bar.place(x=0, y=0, relwidth=0.0, relheight=1)
        vt_marker = ctk.CTkFrame(vt_gauge, fg_color=ui_theme.TEXT, width=2,
                                 height=10)
        vt_marker.place(relx=0.9, x=-1, y=0)
        vt_scale = ctk.CTkFrame(panel, fg_color="transparent")
        vt_scale.grid(row=3, column=0, sticky="ew", padx=12)
        vt_scale.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(vt_scale, text=VOICE_TEST_SCALE_LOW, anchor="w",
                     font=ui_theme.font(11), text_color=ui_theme.MUTED).grid(
            row=0, column=0, sticky="w")
        vt_needs = ctk.CTkLabel(vt_scale, text="", anchor="center",
                                font=ui_theme.font(11),
                                text_color=ui_theme.MUTED)
        vt_needs.grid(row=0, column=1)
        ctk.CTkLabel(vt_scale, text=VOICE_TEST_SCALE_HIGH, anchor="e",
                     font=ui_theme.font(11), text_color=ui_theme.MUTED).grid(
            row=0, column=2, sticky="e")
        vt_verdict = ctk.CTkLabel(panel, text="", anchor="w", justify="left",
                                  wraplength=340,
                                  font=ui_theme.font(ui_theme.FONT_LABEL),
                                  text_color=ui_theme.MUTED)
        vt_verdict.grid(row=4, column=0, sticky="w", padx=12, pady=(8, 0))
        vt_link = self._link_button(
            panel, VOICE_TEST_LOWER,
            lambda i=index: self._voice_test_link_clicked(i))
        vt_link.grid(row=5, column=0, sticky="w", padx=12, pady=(4, 10))
        entry.update({"voice_test": panel, "vt_dot": vt_dot,
                      "vt_head": vt_head, "vt_body": vt_body,
                      "vt_gauge": vt_gauge, "vt_bar": vt_bar,
                      "vt_marker": vt_marker, "vt_needs": vt_needs,
                      "vt_scale": vt_scale, "vt_verdict": vt_verdict,
                      "vt_link": vt_link})
        panel.grid_remove()
        # v3-35 (F26): an action Test's failure is explained under ITS card,
        # never on the tab notice below every card (design scene 7 `#vtSlot1`).
        entry["test_error"] = ctk.CTkLabel(
            card, text="", anchor="w", justify="left", wraplength=300,
            font=ui_theme.font(ui_theme.FONT_LABEL),
            text_color=ui_theme.BAD_TEXT)
        entry["test_error"].grid(row=7, column=0, columnspan=2, sticky="w",
                                 padx=(14, 6), pady=(0, 10))
        entry["test_error"].grid_remove()
        self.editor_rows.append(entry)
        self._paint_card_test_error(entry)
        return entry

    def _delete_hover(self, button, active, event=None):
        """Paint a Delete button's BAD_TEXT hover on the label AND the icon.

        CTk recolours only the background on hover and it fires <Enter>/<Leave>
        once per part of the button, so the colour follows the real exit only:
        a per-part event would flicker (v3-35, F18).
        """
        self._assert_main_thread()
        if button is None or not button.winfo_exists():
            return
        if not active and event is not None and widgets.pointer_inside(
                button, event.x_root, event.y_root):
            return
        colour = ui_theme.BAD_TEXT if active else ui_theme.MUTED
        button.configure(text_color=colour,
                         image=self._icon_image("trash", colour))

    def _paint_card_test_error(self, entry=None):
        """Show the Test failure under the card it belongs to (v3-35, F26).

        The label is gridded only while it says something (v3-33 F11: an empty
        label reserves its row), so a passed Test gives the space back.
        """
        self._assert_main_thread()
        rows = [entry] if entry is not None else self.editor_rows
        for row in rows:
            label = row.get("test_error")
            if label is None or not label.winfo_exists():
                continue
            mine = (self.action_test_message
                    and row["command"].phrase == self.action_test_phrase)
            self._notice(label, self.action_test_message if mine else "")

    def _render_command_switches(self, state):
        """Sync every card switch with the loaded commands (never runs apply).

        Called on BOTH _render_editor paths: the rebuild and the early return, so
        a refused click and an applied change both show the real saved state.
        """
        self._assert_main_thread()
        commands = state["commands"]
        blocked = bool(state["errors"]) or self.apply_running
        for entry in self.editor_rows:
            switch = entry.get("switch")
            if switch is None or not switch.winfo_exists():
                continue
            index = entry["index"]
            if not 0 <= index < len(commands):
                continue
            self._sync_command_card_enabled(entry, commands[index])
            switch.configure(state="disabled" if blocked else "normal")

    def _sync_command_card_enabled(self, entry, command):
        """Paint one card's `enabled` look in place (never a rebuild).

        The switch click changed only a Command field, so its card must keep its
        widget identity: phrase color, the "Off" label and the switch itself are
        updated only when they differ (no redundant redraw).
        """
        self._assert_main_thread()
        entry["command"] = command
        phrase = entry.get("phrase")
        if phrase is not None and phrase.winfo_exists():
            color = ui_theme.TEXT if command.enabled else ui_theme.MUTED
            if phrase.cget("text_color") != color:
                phrase.configure(text_color=color)
        status = entry.get("status")
        if status is not None and status.winfo_exists():
            if command.enabled:
                if status.grid_info():
                    status.grid_remove()
            elif not status.grid_info():
                status.grid()
        switch = entry.get("switch")
        if switch is not None and switch.winfo_exists():
            if command.enabled:
                if not switch.get():
                    switch.select()
            elif switch.get():
                switch.deselect()

    def command_switch_clicked(self, index):
        """A card's ON/OFF switch: save `enabled` on APPLY_THREAD (non-blocking).

        The same single apply path as the form's Save, but it leaves an unrelated
        open editor card alone. A click while the file is broken, while an apply
        runs, out of range, or that changes nothing only reverts the widget.
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        commands = state["commands"]
        entry = next((row for row in self.editor_rows
                      if row["index"] == index), None)
        widget = entry.get("switch") if entry is not None else None
        if (state["errors"] or self.apply_running
                or not 0 <= index < len(commands) or widget is None):
            self._render_command_switches(state)
            return
        wanted = bool(widget.get())
        command = commands[index]
        if wanted == command.enabled:
            return
        updated = list(commands)
        updated[index] = dataclasses.replace(command, enabled=wanted)
        self._start_apply(updated, state, closes_form=False, enabled_only=True)

    def _build_editor_card(self, parent, row, index):
        """The inline editor (design .editor): phrase, recorder, slider, stepper."""
        self._assert_main_thread()
        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
                            corner_radius=ui_theme.RADIUS, border_width=1,
                            border_color=ui_theme.EDITOR_BORDER)
        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        self.form_frame = card
        self.form_title = ctk.CTkLabel(
            card, text=FORM_ADD_TITLE if index is None else FORM_EDIT_TITLE,
            anchor="w", font=ui_theme.font(14, "bold"),
            text_color=ui_theme.TEXT)
        self.form_title.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))

        ctk.CTkLabel(card, text="Phrase", anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(
            row=1, column=0, sticky="w", padx=14)
        self.phrase_entry = ctk.CTkEntry(
            card, textvariable=self.phrase_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.phrase_entry.grid(row=2, column=0, sticky="ew", padx=14,
                               pady=(4, 0))
        self.phrase_problem_label = self._form_message_label(card, 3)

        # v3-16: the Action type selector. Its variable swaps the input panel
        # with grid_remove()/grid() (L64): one panel per type, never a rebuild.
        action_head = ctk.CTkFrame(card, fg_color="transparent")
        action_head.grid(row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
        action_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(action_head, text=ACTION_TYPE_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w")
        action_type_carrier = self._focus_carrier(action_head)
        action_type_carrier.grid(row=0, column=1, sticky="e")
        self.action_type_menu = ctk.CTkOptionMenu(
            action_type_carrier, values=list(ACTION_TYPE_CHOICES), width=130,
            height=28, variable=self.action_type_var,
            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            dropdown_fg_color=ui_theme.SURFACE_2,
            dropdown_hover_color=ui_theme.SURFACE_3,
            dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
        self.action_type_menu.grid(row=0, column=0, sticky="e")
        self.focus_rings.register(self.action_type_menu,
                                  carrier=action_type_carrier)

        self.hotkey_panel = ctk.CTkFrame(card, fg_color="transparent")
        self.hotkey_panel.grid(row=5, column=0, sticky="ew")
        self.hotkey_panel.grid_columnconfigure(0, weight=1)
        hotkey_head = ctk.CTkFrame(self.hotkey_panel, fg_color="transparent")
        hotkey_head.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 0))
        hotkey_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(hotkey_head, text="Hotkey", anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w")
        self.recorder_clear_button = ctk.CTkButton(
            hotkey_head, text=CLEAR_HOTKEY, width=40, height=16,
            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
            text_color=ui_theme.MUTED, font=ui_theme.font(11),
            command=self.clear_hotkey_clicked)
        self.recorder_clear_button.grid(row=0, column=1, sticky="e")
        self.recorder_clear_button.grid_remove()

        # The recorder field is a frame with a click binding, not a text widget:
        # keys pressed while it is armed must never reach an entry.
        self.recorder_field = ctk.CTkFrame(
            self.hotkey_panel, height=34, fg_color=ui_theme.SURFACE_2,
            corner_radius=ui_theme.RADIUS_S, border_width=1,
            border_color=ui_theme.BORDER)
        self.recorder_field.grid(row=1, column=0, sticky="ew", padx=14,
                                 pady=(4, 0))
        self.recorder_field.grid_propagate(False)
        self.recorder_field.grid_columnconfigure(0, weight=1)
        self.recorder_body = ctk.CTkFrame(self.recorder_field,
                                          fg_color="transparent")
        self.recorder_body.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self._bind_recorder_clicks(self.recorder_field)

        self.hotkey_entry = ctk.CTkEntry(
            self.hotkey_panel, textvariable=self.hotkey_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.hotkey_entry.grid(row=2, column=0, sticky="ew", padx=14,
                               pady=(4, 0))
        self.recorder_hint_label = ctk.CTkLabel(
            self.hotkey_panel, text="", anchor="w", justify="left",
            wraplength=380, font=ui_theme.font(11),
            text_color=ui_theme.WARN_TEXT)
        self.recorder_hint_label.grid(row=3, column=0, sticky="ew", padx=14,
                                      pady=(4, 0))
        self.recorder_hint_label.grid_remove()         # v3-33: empty = no row
        self.hotkey_problem_label = self._form_message_label(self.hotkey_panel,
                                                            4)
        self.type_instead_button = self._link_button(
            self.hotkey_panel, TYPE_INSTEAD, self.type_instead_clicked)
        self.type_instead_button.grid(row=5, column=0, sticky="w", padx=14,
                                      pady=(2, 0))

        # One panel per non-hotkey type; _paint_action_panel shows exactly one.
        self.action_panels = {}
        media_panel = ctk.CTkFrame(card, fg_color="transparent")
        media_panel.grid(row=6, column=0, sticky="ew")
        media_panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(media_panel, text=MEDIA_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
                                                     padx=14, pady=(10, 0))
        media_carrier = self._focus_carrier(media_panel)
        media_carrier.grid(row=1, column=0, sticky="w", padx=14, pady=(4, 0))
        self.media_key_menu = ctk.CTkOptionMenu(
            media_carrier, values=list(MEDIA_CHOICES), width=160, height=30,
            variable=self.media_key_var,
            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            dropdown_fg_color=ui_theme.SURFACE_2,
            dropdown_hover_color=ui_theme.SURFACE_3,
            dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
        self.media_key_menu.grid(row=0, column=0, sticky="w")
        self.focus_rings.register(self.media_key_menu, carrier=media_carrier)
        self.action_panels[actions.ACTION_MEDIA] = media_panel

        type_panel = ctk.CTkFrame(card, fg_color="transparent")
        type_panel.grid(row=7, column=0, sticky="ew")
        type_panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(type_panel, text=TEXT_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
                                                     padx=14, pady=(10, 0))
        self.action_text_entry = ctk.CTkEntry(
            type_panel, textvariable=self.action_value_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.action_text_entry.grid(row=1, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
        self.action_panels[actions.ACTION_TYPE] = type_panel

        launch_panel = ctk.CTkFrame(card, fg_color="transparent")
        launch_panel.grid(row=8, column=0, sticky="ew")
        launch_panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(launch_panel, text=PATH_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
                                                     padx=14, pady=(10, 0))
        path_row = ctk.CTkFrame(launch_panel, fg_color="transparent")
        path_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(4, 0))
        path_row.grid_columnconfigure(0, weight=1)
        self.action_path_entry = ctk.CTkEntry(
            path_row, textvariable=self.action_value_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.action_path_entry.grid(row=0, column=0, sticky="ew")
        self.action_browse_button = ctk.CTkButton(
            path_row, text=BROWSE_EXECUTABLE, width=84, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            font=ui_theme.font(11), command=self.action_browse_clicked)
        self.action_browse_button.grid(row=0, column=1, padx=(6, 0))
        ctk.CTkLabel(launch_panel, text=ACTION_ARGS_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=2, column=0, sticky="w",
                                                     padx=14, pady=(8, 0))
        self.action_args_entry = ctk.CTkEntry(
            launch_panel, textvariable=self.action_args_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.action_args_entry.grid(row=3, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
        self.action_panels[actions.ACTION_LAUNCH] = launch_panel

        url_panel = ctk.CTkFrame(card, fg_color="transparent")
        url_panel.grid(row=9, column=0, sticky="ew")
        url_panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(url_panel, text=URL_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
                                                     padx=14, pady=(10, 0))
        self.action_url_entry = ctk.CTkEntry(
            url_panel, textvariable=self.action_value_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.action_url_entry.grid(row=1, column=0, sticky="ew", padx=14,
                                   pady=(4, 0))
        self.action_panels[actions.ACTION_URL] = url_panel

        self.action_problem_label = self._form_message_label(card, 10)

        # v3-34 (F4): the "More options" disclosure. A first command needs only
        # a phrase and an action, so the 19 advanced fields live in ONE container
        # that starts grid_remove()d (L64): a fresh editor is short, and Tab skips
        # the hidden fields for free (tk8.6/focus.tcl:143 walks viewable widgets
        # only). Its state is the window's `more_open`, so a structural rebuild
        # ("Type it instead") keeps whatever the user chose.
        self.more_options_button = self._link_button(
            card, MORE_OPTIONS_LABEL, self._toggle_more_options,
            image=self._icon_image(MORE_OPTIONS_CLOSED_ICON,
                                   ui_theme.ACCENT_TEXT),
            width=118)
        self.more_options_button.grid(row=11, column=0, sticky="w", padx=14,
                                      pady=(8, 0))
        self.more_summary_label = ctk.CTkLabel(
            card, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(11), text_color=ui_theme.MUTED)
        self.more_summary_label.grid(row=12, column=0, sticky="ew", padx=14,
                                     pady=(2, 0))
        self.more_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.more_frame.grid(row=13, column=0, sticky="ew")
        self.more_frame.grid_columnconfigure(0, weight=1)
        more = self.more_frame

        confidence_head = ctk.CTkFrame(more, fg_color="transparent")
        confidence_head.grid(row=0, column=0, sticky="ew", padx=14,
                             pady=(10, 0))
        confidence_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(confidence_head, text="Minimum confidence", anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0,
                                                     sticky="w")
        self.confidence_value_label = ctk.CTkLabel(
            confidence_head, text="90%", anchor="e",
            font=ui_theme.font(12, "bold"), text_color=ui_theme.TEXT)
        self.confidence_value_label.grid(row=0, column=1, sticky="e")
        self.confidence_slider = ctk.CTkSlider(
            more, from_=50, to=100, number_of_steps=50, height=16,
            variable=self.confidence_pct_var,
            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
            button_color=ui_theme.ACCENT,
            button_hover_color=ui_theme.ACCENT_2)
        self.confidence_slider.grid(row=1, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
        self.confidence_problem_label = self._form_message_label(more, 2)
        self.confidence_notice_label = ctk.CTkLabel(
            more, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(11), text_color=ui_theme.WARN_TEXT)
        self.confidence_notice_label.grid(row=3, column=0, sticky="ew",
                                          padx=14, pady=(4, 0))
        self.confidence_notice_label.grid_remove()

        ctk.CTkLabel(more, text="Cooldown", anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(
            row=4, column=0, sticky="w", padx=14, pady=(10, 0))
        stepper = ctk.CTkFrame(more, fg_color="transparent")
        stepper.grid(row=5, column=0, sticky="w", padx=14, pady=(4, 0))
        self.cooldown_minus_button = ctk.CTkButton(
            stepper, text="\u2212", width=30, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            font=ui_theme.font(14),
            command=lambda: self.step_cooldown(-COOLDOWN_STEP))
        self.cooldown_minus_button.grid(row=0, column=0)
        self.cooldown_entry = ctk.CTkEntry(
            stepper, textvariable=self.cooldown_var, width=64, height=30,
            justify="center", fg_color=ui_theme.SURFACE_2,
            border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.cooldown_entry.grid(row=0, column=1, padx=4)
        self.cooldown_plus_button = ctk.CTkButton(
            stepper, text="+", width=30, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            font=ui_theme.font(14),
            command=lambda: self.step_cooldown(COOLDOWN_STEP))
        self.cooldown_plus_button.grid(row=0, column=2)
        self.cooldown_problem_label = self._form_message_label(more, 6)

        # v3-11: the optional foreground app filter, between Cooldown and the
        # buttons: a comma-separated entry plus an inline running-app picker
        # (never a native popup menu: that posts a visible OS menu).
        apps_head = ctk.CTkFrame(more, fg_color="transparent")
        apps_head.grid(row=7, column=0, sticky="ew", padx=14, pady=(10, 0))
        apps_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(apps_head, text=APPS_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0,
                                                     sticky="w")
        self.pick_app_button = ctk.CTkButton(
            apps_head, text=PICK_APP_LABEL, width=112, height=22,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            font=ui_theme.font(11), command=self.pick_app_clicked)
        self.pick_app_button.grid(row=0, column=1, sticky="e")
        self.apps_entry = ctk.CTkEntry(
            more, textvariable=self.apps_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.apps_entry.grid(row=8, column=0, sticky="ew", padx=14,
                             pady=(4, 0))
        # The picker panel: one button per running app, hidden until asked for.
        self.app_picker_frame = ctk.CTkFrame(
            more, fg_color=ui_theme.SURFACE_2, corner_radius=ui_theme.RADIUS_S,
            border_width=1, border_color=ui_theme.BORDER)
        self.app_picker_frame.grid(row=9, column=0, sticky="ew", padx=14,
                                   pady=(4, 0))
        self.app_picker_frame.grid_columnconfigure(0, weight=1)
        self.app_picker_frame.grid_remove()
        self.app_picker_buttons = []
        self.app_picker_notice_label = ctk.CTkLabel(
            more, text="", anchor="w", justify="left", wraplength=380,
            font=ui_theme.font(11), text_color=ui_theme.MUTED)
        self.app_picker_notice_label.grid(row=10, column=0, sticky="ew",
                                          padx=14, pady=(4, 0))
        self.app_picker_notice_label.grid_remove()
        self.apps_problem_label = self._form_message_label(more, 11)

        # v3-21: the optional extra trigger phrases, comma-separated.
        ctk.CTkLabel(more, text=ALIASES_FIELD_LABEL, anchor="w",
                     font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(
            row=12, column=0, sticky="w", padx=14, pady=(10, 0))
        self.aliases_entry = ctk.CTkEntry(
            more, textvariable=self.aliases_var, height=34,
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.aliases_entry.grid(row=13, column=0, sticky="ew", padx=14,
                                pady=(4, 0))
        self.aliases_problem_label = self._form_message_label(more, 14)

        # v3-20's per-command automatic re-fire; the delay row is shown/hidden
        # with grid_remove()/grid() (L64), never by rebuilding this card.
        self.refire_checkbox = ctk.CTkCheckBox(
            more, text=REFIRE_FIELD_LABEL, variable=self.refire_on_silence_var,
            onvalue=True, offvalue=False, font=ui_theme.font(12),
            text_color=ui_theme.TEXT, fg_color=ui_theme.ACCENT,
            hover_color=ui_theme.ACCENT_2, border_color=ui_theme.BORDER,
            corner_radius=4, checkbox_width=18, checkbox_height=18)
        self.refire_checkbox.grid(row=15, column=0, sticky="w", padx=14,
                                  pady=(10, 0))
        self.silence_delay_row = ctk.CTkFrame(more, fg_color="transparent")
        self.silence_delay_row.grid(row=16, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
        ctk.CTkLabel(self.silence_delay_row, text=SILENCE_DELAY_LABEL,
                     anchor="w", font=ui_theme.font(12),
                     text_color=ui_theme.MUTED).grid(row=0, column=0,
                                                      sticky="w")
        self.silence_delay_entry = ctk.CTkEntry(
            self.silence_delay_row, textvariable=self.silence_delay_var,
            width=72, height=30, justify="center",
            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
            corner_radius=ui_theme.RADIUS_S)
        self.silence_delay_entry.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.refire_problem_label = self._form_message_label(more, 17)
        self.silence_delay_problem_label = self._form_message_label(more, 18)

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=14, column=0, sticky="e", padx=14, pady=(10, 12))
        self.form_cancel_button = ctk.CTkButton(
            buttons, text="Cancel", width=80, height=30,
            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
            font=ui_theme.font(12), command=self.form_cancel_clicked)
        self.form_cancel_button.grid(row=0, column=0, padx=(0, 6))
        self.form_save_button = ctk.CTkButton(
            buttons, text=ADD_BUTTON if index is None else FORM_SAVE_TITLE,
            width=100, height=30, corner_radius=ui_theme.RADIUS_S,
            fg_color=ui_theme.PRIMARY, hover_color=ui_theme.PRIMARY_HOVER,
            text_color="#ffffff", font=ui_theme.font(12, "bold"),
            command=self.form_save_clicked)
        self.form_save_button.grid(row=0, column=1)
        self.form_message_label = ctk.CTkLabel(
            card, text="", anchor="w", justify="left", wraplength=380,
            text_color=WARNING)
        self.form_message_label.grid(row=15, column=0, sticky="ew", padx=14,
                                     pady=(0, 10))
        self.form_message_label.grid_remove()          # v3-33: empty = no row
        if self.hotkey_mode == "type":
            self.recorder_field.grid_remove()
            self.type_instead_button.configure(text=RECORD_INSTEAD,
                                               command=self.record_instead_clicked)
        else:
            self.hotkey_entry.grid_remove()
            self.type_instead_button.configure(text=TYPE_INSTEAD,
                                               command=self.type_instead_clicked)
        self._paint_action_panel()
        self._paint_silence_delay()
        self._refresh_recorder_ui()
        # v3-34 (F5/F23): Tab reaches the recorder, Space/Enter arms it like a
        # click, and Enter in a text entry saves.
        self.focus_rings.register(self.recorder_field)
        self._bind_recorder_arm_keys(self.recorder_field)
        for entry in (self.phrase_entry, self.hotkey_entry,
                      self.action_text_entry, self.action_path_entry,
                      self.action_args_entry, self.action_url_entry,
                      self.cooldown_entry, self.apps_entry, self.aliases_entry,
                      self.silence_delay_entry):
            for sequence in ("<Return>", "<KP_Enter>"):
                entry.bind(sequence, self._on_form_enter)
        self.focus_rings.register_tree(card)
        self._paint_more_options()

    def _paint_silence_delay(self):
        """Show the delay row only while re-fire is on; never rebuild (L64)."""
        self._assert_main_thread()
        row = self.silence_delay_row
        if row is None or not row.winfo_exists():
            return
        if self.refire_on_silence_var.get():
            row.grid()
        else:
            row.grid_remove()
            if (self.silence_delay_problem_label is not None
                    and self.silence_delay_problem_label.winfo_exists()):
                self._notice(self.silence_delay_problem_label, "",
                             ui_theme.FAINT)

    # ---- the "More options" disclosure (v3-34, F4) ------------------------
    def _hidden_fields_changed(self):
        """Is a hidden field away from its default? Then the section opens.

        Defaults: confidence 0.9, cooldown 3, apps and aliases empty, re-fire
        off, silence delay 2. Read from the FORM's variables (not from a label:
        every hidden message line carries help text even when the value is
        valid), so a typed or stored value opens the section at once.
        """
        self._assert_main_thread()
        try:
            confidence = float(self.confidence_var.get())
        except (tkinter.TclError, ValueError):
            confidence = MORE_DEFAULT_CONFIDENCE
        return (abs(confidence - MORE_DEFAULT_CONFIDENCE) > 1e-9
                or self.cooldown_var.get().strip() != MORE_DEFAULT_COOLDOWN
                or self.silence_delay_var.get().strip()
                != MORE_DEFAULT_SILENCE_DELAY
                or bool(self.apps_var.get().strip())
                or bool(self.aliases_var.get().strip())
                or bool(self.refire_on_silence_var.get()))

    def _more_summary_text(self):
        """The closed section's one line: "· fires at 90%+ · 3 s cooldown · any app"."""
        self._assert_main_thread()
        try:
            percent = round(float(self.confidence_var.get()) * 100)
        except (tkinter.TclError, ValueError):
            percent = round(MORE_DEFAULT_CONFIDENCE * 100)
        cooldown = self.cooldown_var.get().strip() or MORE_DEFAULT_COOLDOWN
        apps = self._parsed_apps()
        return MORE_SUMMARY.format(
            percent=percent, cooldown=cooldown,
            apps=", ".join(apps) if apps else MORE_ANY_APP)

    def _paint_more_options(self):
        """Show the advanced fields or the summary line; never rebuild (L64)."""
        self._assert_main_thread()
        frame = self.more_frame
        if frame is None or not frame.winfo_exists():
            return
        button = self.more_options_button
        if button is not None and button.winfo_exists():
            icon = (MORE_OPTIONS_OPEN_ICON if self.more_open
                    else MORE_OPTIONS_CLOSED_ICON)
            image = self._icon_image(icon, ui_theme.ACCENT_TEXT)
            if button.cget("image") is not image:
                button.configure(image=image)
        if self.more_open:
            frame.grid()
        else:
            frame.grid_remove()
        summary = self.more_summary_label
        if summary is not None and summary.winfo_exists():
            # The summary stands in for the values only while they ARE hidden.
            self._notice(summary,
                         "" if self.more_open else self._more_summary_text())

    def _focus_is_inside_more(self):
        """Does the keyboard focus sit in the section that is about to hide?"""
        self._assert_main_thread()
        frame = self.more_frame
        if frame is None or not frame.winfo_exists():
            return False
        try:
            focused = self.root.focus_get()
        except (KeyError, tkinter.TclError):
            return False
        if focused is None:
            return False
        path = str(focused)
        return path == str(frame) or path.startswith(str(frame) + ".")

    def _focus_more_options_button(self):
        """Move the focus (and its ring) onto the visible disclosure button."""
        self._assert_main_thread()
        button = self.more_options_button
        target = widgets.focus_target(button) if button is not None else None
        try:
            if target is not None and target.winfo_exists():
                target.focus_set()
        except tkinter.TclError:
            pass

    def _toggle_more_options(self):
        """The disclosure's click: flip the section; no typed value is lost."""
        self._assert_main_thread()
        if not self.form_open:
            return
        self.more_open = not self.more_open
        if not self.more_open and self._focus_is_inside_more():
            # MEASURED: Tk keeps the focus on a widget whose parent is
            # `grid_remove`d, so after the collapse every keystroke would land in
            # a field the user cannot see. Move the keyboard (and its ring) onto
            # the control that hid it. (v3-34 audit r2, F4/F5)
            self._focus_more_options_button()
        self._paint_more_options()

    def _refire_changed(self, *args):
        """The re-fire checkbox changed: show/hide the delay and re-validate."""
        self._assert_main_thread()
        if not self.form_open:
            return
        if not self._loading_form:
            self.touched["refire_on_silence"] = True
        self._paint_silence_delay()
        self._update_form()

    def _skipped_text(self, phrase):
        """The design's warn line for a phrase the model cannot hear."""
        model = self.controller.model
        if model is None:
            return ""
        unknown = unknown_words(model, phrase)
        if not unknown:
            return ""
        return SKIPPED_PREFIX + "\u201d, \u201c".join(unknown) + "\u201d"

    def _form_command(self):
        """The command the form describes; any field may still be invalid."""
        self._assert_main_thread()
        text = self.cooldown_var.get().strip()
        try:
            cooldown = float(text)
        except ValueError:
            cooldown = text           # settings' own rule rejects a non-number
        else:
            if not math.isfinite(cooldown):
                cooldown = text       # "nan"/"inf" is not a cooldown either
        action_type = self._current_action_type()
        if action_type == actions.ACTION_HOTKEY:
            hotkey = self.hotkey_var.get()
            action_value = ""
            action_args = ""
        elif action_type == actions.ACTION_MEDIA:
            hotkey = ""
            action_value = MEDIA_VALUES.get(self.media_key_var.get(), "")
            action_args = ""
        else:
            hotkey = ""
            action_value = self.action_value_var.get()
            action_args = self.action_args_var.get()
        return settings.Command(phrase=self.phrase_var.get(),
                                hotkey=hotkey,
                                min_confidence=self.confidence_var.get(),
                                cooldown_sec=cooldown,
                                apps=self._parsed_apps(),
                                action_type=action_type,
                                action_value=action_value,
                                action_args=action_args,
                                enabled=self._editing_enabled,
                                aliases=self._parsed_aliases(),
                                refire_on_silence=bool(
                                    self.refire_on_silence_var.get()),
                                silence_delay_sec=self._form_silence_delay())

    def _parsed_aliases(self):
        """The aliases field as a tuple: split on commas, strip, drop empties.

        Invalid and duplicate tokens are KEPT so settings.validate_command names
        each one (the same rule as _parsed_apps).
        """
        self._assert_main_thread()
        text = self.aliases_var.get()
        return tuple(part.strip() for part in text.split(",") if part.strip())

    def _form_silence_delay(self):
        """The delay value Save hands settings; a raw string when checked.

        settings.validate_silence_refire checks the delay even when re-fire is
        off, so an unchecked box whose text is unusable must not block Save:
        keep a valid parsed value (so a stored 3.0 round-trips), else the stored
        valid delay, else the default.
        """
        self._assert_main_thread()
        text = self.silence_delay_var.get().strip()
        try:
            delay = float(text)
        except ValueError:
            delay = text
        else:
            if not math.isfinite(delay):
                delay = text
        if self.refire_on_silence_var.get():
            return delay
        if isinstance(delay, float):
            if (settings.MIN_SILENCE_DELAY_SEC <= delay
                    <= settings.MAX_SILENCE_DELAY_SEC):
                return delay
        stored = self._stored_silence_delay
        if isinstance(stored, (int, float)) and not isinstance(stored, bool):
            if (math.isfinite(stored)
                    and settings.MIN_SILENCE_DELAY_SEC <= stored
                    <= settings.MAX_SILENCE_DELAY_SEC):
                return stored
        return settings.DEFAULT_SILENCE_DELAY_SEC

    def _parsed_apps(self):
        """The apps field as a tuple: split on commas, strip, drop empties.

        Invalid and duplicate tokens are KEPT: settings.validate_command /
        settings.validate_apps must see each one and name it (gate 1 note 4).
        """
        self._assert_main_thread()
        text = self.apps_var.get()
        return tuple(part.strip() for part in text.split(",") if part.strip())

    # ---- the action type selector (v3-16) --------------------------------
    def _current_action_type(self):
        """The action type the selector shows (a missing value is a hotkey)."""
        self._assert_main_thread()
        return ACTION_TYPE_VALUES.get(self.action_type_var.get(),
                                      actions.ACTION_HOTKEY)

    def _action_type_changed(self, *args):
        """The selector changed: swap the input panel and re-validate live."""
        self._assert_main_thread()
        if not self.form_open:
            return
        if not self._loading_form:
            self.touched["action_type"] = True
            self.touched["action_value"] = True
            self.touched["action_args"] = True
        if self._current_action_type() != actions.ACTION_HOTKEY:
            # Leaving the recorder disarms it: a hidden field must never eat
            # the next key press in this window.
            self._stop_recording()
        self._paint_action_panel()
        self._update_form()

    def _paint_action_panel(self):
        """Show exactly one input panel for the selected action type (L64)."""
        self._assert_main_thread()
        panels = [self.hotkey_panel, *self.action_panels.values()]
        for panel in panels:
            if panel is not None and panel.winfo_exists():
                panel.grid_remove()
        wanted = self._current_action_type()
        if wanted == actions.ACTION_HOTKEY:
            panel = self.hotkey_panel
        else:
            panel = self.action_panels.get(wanted)
        if panel is not None and panel.winfo_exists():
            panel.grid()

    def action_browse_clicked(self):
        """The launch Browse button: the injected seam, else the OS file dialog.

        The seam is resolved HERE (not in __init__), so a monkeypatch of
        `tkinter.filedialog.askopenfilename` is intercepted too (L67). A
        cancelled dialog ("" / None) leaves an existing path untouched.
        """
        self._assert_main_thread()
        choose = self._browse_executable or tkinter.filedialog.askopenfilename
        path = choose()
        if path:
            self.action_value_var.set(os.fspath(path))

    def test_command_clicked(self, index):
        """A card's Run action: a visible 3 s countdown, then the action once.

        The countdown gives the user time to switch to the game (a game-scoped
        hotkey goes to whatever window is in front). Esc, a tab change, an
        editor, a rebuild or close() cancels it and NOTHING is sent. Only one
        countdown runs at a time; the action itself is the old Test path
        (`controller.test_command`: its own thread, never Tk).
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        if not 0 <= index < len(state["commands"]):
            return
        self._close_voice_test()
        self._cancel_run_countdown()
        self.action_test_message = ""
        self.action_test_phrase = None
        self._paint_card_test_error()
        self._run_countdown = {"index": index, "step": RUN_ACTION_STEPS}
        self._paint_run_buttons()
        self._run_countdown_job = self.root.after(self.run_action_step_ms,
                                                  self._run_countdown_tick)

    def _run_countdown_tick(self):
        """On `after`: one countdown second, then SEND (v3-37, F8).

        The re-arm sits OUTSIDE the guarded pass (L70): a raise is logged and
        the countdown still ends, never leaves the button frozen at "3…".
        """
        self._assert_main_thread()
        self._run_countdown_job = None
        try:
            pending = self._run_countdown
            if pending is None:
                return
            pending["step"] -= 1
            if pending["step"] > 0:
                self._paint_run_buttons()
            else:
                self._run_countdown = None
                self._send_run_action(pending["index"])
        except Exception:                  # noqa: BLE001 - never a dead button
            error_log.log_exception("run action countdown")
        if self._run_countdown is not None and not self._closed:
            self._run_countdown_job = self.root.after(
                self.run_action_step_ms, self._run_countdown_tick)

    def _send_run_action(self, index):
        """The countdown finished: the old Test path, once."""
        self._assert_main_thread()
        self._paint_run_buttons()
        state = self.controller.editor_state()
        if not 0 <= index < len(state["commands"]):
            return
        self.controller.test_command(state["commands"][index])

    def _cancel_run_countdown(self, repaint=True):
        """Drop a running countdown or a "Sent ..." line; nothing is sent."""
        self._assert_main_thread()
        had = self._run_countdown is not None or self._run_sent is not None
        self._run_countdown = None
        self._run_sent = None
        for name in ("_run_countdown_job", "_run_sent_job"):
            job = getattr(self, name)
            if job is None:
                continue
            try:
                self.root.after_cancel(job)
            except Exception:              # noqa: BLE001 - the job already ran
                pass
            setattr(self, name, None)
        if had and repaint:
            self._paint_run_buttons()
        return had

    def _paint_run_buttons(self):
        """Every card's Run action: its label, the countdown or "Sent ..."."""
        self._assert_main_thread()
        pending = self._run_countdown
        sent = self._run_sent
        for entry in self.editor_rows:
            button = entry.get("test_button")
            if button is None or not button.winfo_exists():
                continue
            index = entry["index"]
            if pending is not None and pending["index"] == index:
                text = RUN_ACTION_PRESSING.format(step=pending["step"])
                colour = ui_theme.ACCENT_TEXT
            elif sent is not None and sent["index"] == index:
                text, colour = sent["text"], ui_theme.OK_TEXT
            else:
                text, colour = RUN_ACTION_BUTTON, ui_theme.MUTED
            if button.cget("text") != text:
                button.configure(text=text)
            if button.cget("text_color") != colour:
                button.configure(text_color=colour)

    def _adopt_action_test_sent(self):
        """A successful Test shows "Sent Alt+C" on its card for ~2 s (F8).

        Read and cleared like `action_test_error`: never part of the rebuild
        key, so a Sent line does not destroy every card.
        """
        self._assert_main_thread()
        phrase = getattr(self.controller, "action_test_sent", None)
        if phrase is None:
            return
        self.controller.action_test_sent = None
        for index, command in enumerate(self.controller.editor_state()["commands"]):
            if command.phrase != phrase:
                continue
            if command.action_type == actions.ACTION_HOTKEY:
                summary = "+".join(widgets.hotkey_label(command.hotkey))
            else:
                summary = actions.action_summary(command)
            self._show_run_sent(index, summary)
            return

    def _show_run_sent(self, index, summary):
        """Paint "Sent ..." on one card, then restore the button (v3-37)."""
        self._assert_main_thread()
        self._cancel_run_countdown(repaint=False)
        self._run_sent = {"index": index,
                          "text": RUN_ACTION_SENT.format(summary=summary)}
        self._paint_run_buttons()
        self._run_sent_job = self.root.after(RUN_ACTION_SENT_MS,
                                             self._end_run_sent)

    def _end_run_sent(self):
        """The "Sent ..." line goes back to "Run action" (v3-37)."""
        self._assert_main_thread()
        self._run_sent_job = None
        self._run_sent = None
        self._paint_run_buttons()

    # ---- a card's voice test (v3-37, F8) ----------------------------------
    def voice_test_clicked(self, index):
        """A card's Test voice: hold this command's phrase for 5 s (F8).

        The RUNNING listener reports that command's own confidence -- never a
        second listener, never a second mic stream -- and presses nothing. Only
        one test runs at a time: a new one ends the old one first.
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        if not 0 <= index < len(state["commands"]):
            return
        self._cancel_run_countdown()
        self.action_test_message = ""
        self.action_test_phrase = None
        self._paint_card_test_error()
        self._cancel_voice_pulse()
        self.controller.begin_voice_test(state["commands"][index])
        self._paint_voice_tests()

    def _voice_test_link_clicked(self, index):
        """The panel's link: "Lower the threshold" opens THAT editor, or start."""
        self._assert_main_thread()
        session = self.controller.snapshot().get("voice_test")
        if session is None:
            return
        if session.get("phase") == "no-listening":
            # The pending session stays: the USER's own click starts the run and
            # `_start_locked` arms the hold on it (the app never opens the mic).
            self._on_switch()          # the header switch's own path (F9)
            return
        self._close_voice_test()
        self.edit_command_clicked(index)
        if self.form_open:
            self.more_open = True
            self._paint_more_options()

    def _close_voice_test(self):
        """Close the inline panel and end the controller's session (idempotent).

        A rebuild calls this on every structural change, so it notifies the
        controller ONLY when a session really is open: an idle repaint must queue
        nothing (a stray notify makes the next drain run a full _render, which
        is exactly the level-event cost v3-02 removed).
        """
        self._assert_main_thread()
        self._cancel_voice_pulse()
        if self.controller.snapshot().get("voice_test") is not None:
            self.controller.end_voice_test()
        self._paint_voice_tests()

    def _voice_test_open(self):
        """Is the controller holding a voice-test session right now?"""
        return self.controller.snapshot().get("voice_test") is not None

    def _paint_voice_tests(self):
        """Paint every card's inline voice-test panel from the ONE session.

        Called on BOTH _render_editor paths (the rebuild and the early return,
        like _render_command_switches): a click changes no structural key, so a
        rebuild-only paint would show the panel only after an unrelated edit.
        """
        self._assert_main_thread()
        session = self.controller.snapshot().get("voice_test")
        phrase = session["phrase"] if session else None
        for entry in self.editor_rows:
            panel = entry.get("voice_test")
            if panel is None or not panel.winfo_exists():
                continue
            if phrase is None or entry["command"].phrase != phrase:
                if panel.winfo_manager() == "grid":
                    panel.grid_remove()
                continue
            self._paint_voice_test_panel(entry, session)
        if session is not None and session.get("phase") == "listening":
            self._arm_voice_pulse()
        else:
            self._cancel_voice_pulse()

    def _paint_voice_test_panel(self, entry, session):
        """One card's panel: the say line, the gauge, its marker and the verdict."""
        self._assert_main_thread()
        panel = entry["voice_test"]
        if panel.winfo_manager() != "grid":
            panel.grid()
        phase = session.get("phase")
        phrase = session.get("phrase") or ""
        threshold = float(session.get("threshold") or 0.0)
        confidence = session.get("confidence")
        spoken = session.get("spoken") or phrase
        percent = round((confidence or 0.0) * 100)
        needs = round(threshold * 100)
        head = VOICE_TEST_SAY.format(phrase=phrase)
        head_colour = ui_theme.TEXT
        body = VOICE_TEST_LISTENING
        verdict = ""
        verdict_colour = ui_theme.MUTED
        link = ""
        value = 0.0
        fill = ui_theme.OK
        dot = phase == "listening"
        gauge = phase in ("listening", "heard", "timeout")
        if phase == "heard":
            head, body = VOICE_TEST_FINISHED, ""
            if confidence is not None and confidence >= threshold:
                verdict = VOICE_TEST_HEARD_FIRE.format(spoken=spoken,
                                                       percent=percent)
                verdict_colour = ui_theme.OK_TEXT
            else:
                verdict = VOICE_TEST_HEARD_BELOW.format(
                    spoken=spoken, percent=percent, threshold=needs)
                verdict_colour = ui_theme.BAD_TEXT
                fill = ui_theme.BAD
                link = VOICE_TEST_LOWER
            value = float(confidence or 0.0)
        elif phase == "timeout":
            head, body = VOICE_TEST_FINISHED, ""
            verdict = VOICE_TEST_NOTHING
        elif phase == "no-listening":
            head, head_colour, body = VOICE_TEST_TURN_ON, ui_theme.MUTED, ""
            gauge = False
            link = START_LISTENING
        elif phase == "disabled":
            head, head_colour, body = VOICE_TEST_DISABLED, ui_theme.MUTED, ""
            gauge = False
        self._set_label(entry["vt_head"], head, head_colour)
        self._set_label(entry["vt_body"], body, ui_theme.MUTED)
        self._set_label(entry["vt_verdict"], verdict, verdict_colour)
        self._set_label(entry["vt_needs"],
                        VOICE_TEST_SCALE_NEEDS.format(percent=needs))
        self._set_label(entry["vt_link"], link, ui_theme.ACCENT_TEXT)
        self._update_visible(entry["vt_dot"], dot)
        for name in ("vt_gauge", "vt_scale"):
            self._update_visible(entry[name], gauge)
        marker = max(0.0, min(1.0, threshold))
        bar = max(0.0, min(1.0, value))
        entry["vt_marker"].place_configure(relx=marker)
        entry["vt_bar"].place_configure(relwidth=bar)
        if entry["vt_bar"].cget("fg_color") != fill:
            entry["vt_bar"].configure(fg_color=fill)
        if not dot:
            entry["vt_dot"].configure(fg_color=ui_theme.BAD)

    def _set_label(self, label, text, colour=None):
        """One panel label: its text, its colour (when given) and its row."""
        self._assert_main_thread()
        if label is None or not label.winfo_exists():
            return
        if label.cget("text") != text:
            label.configure(text=text)
        if colour is not None and label.cget("text_color") != colour:
            label.configure(text_color=colour)
        self._update_visible(label, bool(text))

    def _arm_voice_pulse(self):
        """Keep ONE pulse `after` job while a test is listening (L70)."""
        self._assert_main_thread()
        if self._pulse_job is not None or self._closed:
            return
        self._pulse_job = self.root.after(VOICE_TEST_PULSE_MS, self._pulse_tick)

    def _cancel_voice_pulse(self):
        """Drop the pulse job and leave every record dot at its resting colour."""
        self._assert_main_thread()
        if self._pulse_job is not None:
            try:
                self.root.after_cancel(self._pulse_job)
            except Exception:                  # noqa: BLE001 - the job already ran
                pass
            self._pulse_job = None
        self._pulse_phase_on = False
        for entry in self.editor_rows:
            dot = entry.get("vt_dot")
            if dot is not None and dot.winfo_exists():
                dot.configure(fg_color=ui_theme.BAD)

    def _pulse_tick(self):
        """On `after`: flip the record dot; the re-arm sits OUTSIDE (L70)."""
        self._assert_main_thread()
        self._pulse_job = None
        listening = False
        try:
            self._pulse_phase_on = not self._pulse_phase_on
            session = self.controller.snapshot().get("voice_test")
            listening = (session is not None
                         and session.get("phase") == "listening")
            if listening:
                colour = (ui_theme.BAD if self._pulse_phase_on
                          else ui_theme.BAD_TEXT)
                for entry in self.editor_rows:
                    dot = entry.get("vt_dot")
                    if dot is not None and dot.winfo_exists():
                        dot.configure(fg_color=colour)
        except Exception:                  # noqa: BLE001 - never a dead chain
            listening = False
            error_log.log_exception("voice test pulse")
        if listening and not self._closed:
            self._pulse_job = self.root.after(VOICE_TEST_PULSE_MS, self._pulse_tick)

    def _adopt_action_test_error(self):
        """Move the controller's Test failure under its card (v3-35, F26).

        Read and cleared like `sound_test_error`: never part of the rebuild
        key, so a failed Test does not destroy every card. The sentence and the
        phrase it belongs to are painted on that card's own line.
        """
        self._assert_main_thread()
        failure = self.controller.action_test_error
        if failure is None:
            return
        self.controller.action_test_error = None
        self.action_test_message = failure
        self.action_test_phrase = getattr(self.controller,
                                         "action_test_phrase", None)
        self.controller.action_test_phrase = None
        self._paint_card_test_error()

    def _paint_editor_notice(self):
        """The tab's notice line, updated in place (no card rebuild)."""
        self._assert_main_thread()
        label = self.editor_notice_label
        if label is None or not label.winfo_exists():
            return
        state = self.controller.editor_state()
        lines = list(state["errors"])
        if state["errors"]:
            lines.append(SETTINGS_BROKEN)
        elif self.apply_message:
            lines.append(self.apply_message)
        notice = "\n".join(lines)
        if notice != self.editor_notice:
            self.editor_notice = notice
            self._notice(label, notice)

    def _vocabulary_problem(self, phrase):
        """The editor's model check: the SAME rule Listener._known_commands uses."""
        self._assert_main_thread()
        model_error = self.controller.model_error
        if model_error is not None:
            return MODEL_FAILED + model_error
        model = self.controller.model
        if model is None:
            return CHECKING_MODEL
        unknown = unknown_words(model, phrase)
        return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""

    def _alias_vocabulary_problem(self, aliases):
        """The editor's model check for every alias word (one helper, two callers)."""
        self._assert_main_thread()
        model = self.controller.model
        if model is None or not aliases:
            return ""
        unknown = []
        for alias in aliases:
            for word in unknown_words(model, alias):
                if word not in unknown:
                    unknown.append(word)
        return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""

    @staticmethod
    def _cooldown_extra(command):
        """The window's own 0-60 s cap (settings.py keeps its 0-or-more rule)."""
        value = command.cooldown_sec
        if isinstance(value, (int, float)) and not isinstance(value, bool) \
                and value > COOLDOWN_MAX:
            return COOLDOWN_EXTRA
        return ""

    def _set_field_message(self, label, problem, field, ok_text="", help_text=""):
        """One field's line: error in bad once touched, ok in ok, else help."""
        if problem:
            if self.touched.get(field):
                self._notice(label, problem, ui_theme.BAD_TEXT)
            else:
                self._notice(label, help_text, ui_theme.FAINT)
        elif ok_text:
            self._notice(label, ok_text, ui_theme.OK_TEXT)
        else:
            self._notice(label, help_text, ui_theme.FAINT)

    def _stored_confidence_note(self, command):
        """Say so when the slider's 50 % floor is about to raise a stored value."""
        stored = self._stored_confidence
        if stored is None or stored >= 0.5:
            return ""
        if abs(command.min_confidence - 0.5) > 1e-9:
            return ""
        return STORED_CONFIDENCE.format(stored=round(stored * 100))

    def _update_form(self):
        """Live validation: every problem under its field, Save disabled if any."""
        self._assert_main_thread()
        if not self.form_open or self.form_frame is None:
            return
        state = self.controller.editor_state()
        others = [command for index, command in enumerate(state["commands"])
                  if index != self.editing_index]
        command = self._form_command()
        problems = settings.validate_command(command, others)
        by_field = {"phrase": [], "hotkey": [], "min_confidence": [],
                    "cooldown_sec": [], "apps": [], "aliases": [],
                    "refire_on_silence": [], "silence_delay_sec": [],
                    "action_type": [], "action_value": [], "action_args": []}
        for problem in problems:
            for name in by_field:
                prefix = name + ": "
                if problem.startswith(prefix):
                    by_field[name].append(problem[len(prefix):])
                    break
        extra = self._cooldown_extra(command)
        if extra:
            by_field["cooldown_sec"].append(extra)
        vocabulary = "" if by_field["phrase"] else self._vocabulary_problem(
            command.phrase)
        phrase_problem = " ".join(by_field["phrase"]
                                  + ([vocabulary] if vocabulary else []))
        self._set_field_message(
            self.phrase_problem_label, phrase_problem, "phrase",
            ok_text=PHRASE_KNOWN if command.phrase else "", help_text=PHRASE_HELP)
        self._set_field_message(
            self.hotkey_problem_label, " ".join(by_field["hotkey"]), "hotkey")
        action_problem = " ".join(by_field["action_type"]
                                  + by_field["action_value"]
                                  + by_field["action_args"])
        action_touched = (self.touched.get("action_type")
                          or self.touched.get("action_value")
                          or self.touched.get("action_args"))
        if self._current_action_type() == actions.ACTION_HOTKEY:
            self._notice(self.action_problem_label, "", ui_theme.FAINT)
        elif action_problem and (action_touched
                                 or self.editing_index is not None):
            # A stored value the window cannot use is an error at once (a moved
            # launch exe), never only after the field is touched (gate 1 note 3).
            self._notice(self.action_problem_label, action_problem,
                         ui_theme.BAD_TEXT)
        else:
            self._set_field_message(self.action_problem_label, action_problem,
                                    "action_value", help_text=ACTION_HELP)
        cooldown_problem = " ".join(by_field["cooldown_sec"])
        if extra and not self.touched.get("cooldown_sec"):
            # Gate 1 note 2: a STORED value above the window's cap is an error
            # at once, not only once the field is touched; the file is never
            # rewritten for it (settings.py keeps its own 0-or-more rule).
            self._notice(self.cooldown_problem_label, cooldown_problem,
                         ui_theme.BAD_TEXT)
        else:
            self._set_field_message(self.cooldown_problem_label,
                                    cooldown_problem, "cooldown_sec",
                                    help_text=COOLDOWN_HELP)
        confidence_problem = " ".join(by_field["min_confidence"])
        self._set_field_message(
            self.confidence_problem_label, confidence_problem, "min_confidence",
            help_text=CONFIDENCE_HELP)
        apps_problem = " ".join(by_field["apps"])
        self._set_field_message(
            self.apps_problem_label, apps_problem, "apps",
            help_text=APPS_HELP)
        # v3-21: aliases (validation then vocabulary) and the silence re-fire
        # settings. A stored problem shows at once when editing (gate 1 note 3).
        alias_problem = " ".join(by_field["aliases"])
        alias_vocabulary = ("" if alias_problem
                            else self._alias_vocabulary_problem(command.aliases))
        alias_full = " ".join(part for part in (alias_problem,
                                                alias_vocabulary) if part)
        if alias_full and (self.touched.get("aliases")
                           or (self.editing_index is not None
                               and alias_problem)):
            self._notice(self.aliases_problem_label, alias_full,
                         ui_theme.BAD_TEXT)
        else:
            self._notice(self.aliases_problem_label, ALIASES_HELP,
                         ui_theme.FAINT)
        refire_problem = " ".join(by_field["refire_on_silence"])
        self._set_field_message(self.refire_problem_label, refire_problem,
                                "refire_on_silence")
        if not self.refire_on_silence_var.get():
            delay_problem = ""
            self._notice(self.silence_delay_problem_label, "", ui_theme.FAINT)
        else:
            delay_problem = " ".join(by_field["silence_delay_sec"])
            if delay_problem and (self.touched.get("silence_delay_sec")
                                  or self.editing_index is not None):
                self._notice(self.silence_delay_problem_label, delay_problem,
                             ui_theme.BAD_TEXT)
            else:
                self._notice(self.silence_delay_problem_label, "",
                             ui_theme.FAINT)
        value = self.confidence_var.get()
        self.confidence_value_label.configure(text=f"{round(value * 100)}%")
        note = self._stored_confidence_note(command)
        if note:
            self.confidence_notice_label.configure(text=note)
            self.confidence_notice_label.grid()
        else:
            self.confidence_notice_label.grid_remove()
        blocked = (bool(problems) or bool(extra) or bool(vocabulary)
                   or bool(alias_vocabulary) or bool(delay_problem)
                   or self.apply_running or bool(state["errors"]))
        self.form_save_button.configure(
            state="disabled" if blocked else "normal")
        self.form_save_button.configure(
            text=ADD_BUTTON if self.editing_index is None else FORM_SAVE_TITLE)
        self.form_message_label.configure(text=self.apply_message)
        self._update_visible(self.form_message_label,
                             bool(self.apply_message))
        # v3-34 (F4): a problem inside the hidden section opens it at once, and
        # the closed summary follows every typed value. A section the user
        # opened is never closed here.
        hidden_problem = bool(confidence_problem or cooldown_problem
                              or apps_problem or alias_full or refire_problem
                              or delay_problem or note)
        if hidden_problem:
            self.more_open = True
        self._paint_more_options()

    def _field_changed(self, field):
        """A field changed (trace): mark it touched and re-validate now."""
        self._assert_main_thread()
        if not self.form_open:
            return
        if not self._loading_form:
            self.touched[field] = True
        self._update_form()

    def _confidence_changed(self, *args):
        """The 0-1 value changed: mirror it into the slider's whole percent."""
        self._assert_main_thread()
        if self._syncing_confidence:
            return
        value = self.confidence_var.get()
        self._syncing_confidence = True
        try:
            if value < 0.5:
                self.confidence_var.set(0.5)   # the design slider starts at 50
                value = 0.5
            elif value > 1.0:
                self.confidence_var.set(1.0)
                value = 1.0
            self.confidence_pct_var.set(round(value * 100))
        finally:
            self._syncing_confidence = False
        self._field_changed("min_confidence")

    def _confidence_pct_changed(self, *args):
        """The slider's percent changed: write the settings value back."""
        self._assert_main_thread()
        if self._syncing_confidence:
            return
        try:
            percent = round(float(self.confidence_pct_var.get()))
        except (tkinter.TclError, ValueError):
            return
        self._syncing_confidence = True
        try:
            self.confidence_var.set(percent / 100.0)
        finally:
            self._syncing_confidence = False
        self._field_changed("min_confidence")

    def _open_form(self):
        """Show the inline editor card; the caller filled the variables first."""
        self._assert_main_thread()
        self.form_open = True
        self.apply_message = ""
        self.action_test_message = ""
        # v3-37 (F8): the editor takes the card's place, so the test's panel and
        # a running countdown close with it (nothing is sent).
        self._cancel_run_countdown()
        if self._voice_test_open():
            self._close_voice_test()
        self.recording = False
        self._unbind_recorder()
        # v3-34 (F4): a first command shows phrase + action only; a stored
        # command whose advanced values differ from the defaults opens them.
        self.more_open = self._hidden_fields_changed()
        # v3-36 (F30): Undo never runs while an editor is open, so the toast
        # goes with it: a visible control that does nothing is worse.
        self._disarm_undo()
        self._paint_editor()
        self.check_model()

    def _close_form(self):
        self._assert_main_thread()
        self.recording = False
        self._unbind_recorder()
        self.form_open = False
        self.more_open = False
        self.editing_index = None
        self._stored_confidence = None
        self._stored_silence_delay = None
        self._editing_enabled = True
        self.hotkey_mode = "record"
        self._recorder_hint = ""
        # v3-11: the picker goes back to its closed, quiet state
        self.app_picker_buttons = []
        if (self.app_picker_frame is not None
                and self.app_picker_frame.winfo_exists()):
            self.app_picker_frame.grid_remove()
        self._set_picker_notice("")

    def add_command_clicked(self):
        """The Add command button: an empty editor card at the top of the list."""
        self._assert_main_thread()
        if (self.controller.editor_state()["errors"] or self.apply_running
                or self.form_open):
            return
        self.editing_index = None
        self._loading_form = True
        try:
            self.phrase_var.set("")
            self.hotkey_var.set("")
            self.confidence_var.set(0.9)
            self.cooldown_var.set("3")
            self.apps_var.set("")
            self.aliases_var.set("")
            self.refire_on_silence_var.set(False)
            self.silence_delay_var.set("2")
            self.action_type_var.set(ACTION_TYPE_LABELS[actions.ACTION_HOTKEY])
            self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
            self.action_value_var.set("")
            self.action_args_var.set("")
        finally:
            self._loading_form = False
        self.touched = {}
        self._stored_confidence = None
        self._stored_silence_delay = None
        self._editing_enabled = True
        self.hotkey_mode = "record"
        self._open_form()

    def edit_command_clicked(self, index):
        """A card's Edit: the editor card takes that command's place."""
        self._assert_main_thread()
        state = self.controller.editor_state()
        if state["errors"] or self.apply_running or self.form_open:
            return
        if not 0 <= index < len(state["commands"]):
            return
        command = state["commands"][index]
        self.editing_index = index
        # The slider cannot go below 50 %: a stored 42 % is raised by the form,
        # and _update_form says so instead of changing it silently (gate 1).
        self._stored_confidence = command.min_confidence
        self._stored_silence_delay = command.silence_delay_sec
        self._editing_enabled = command.enabled
        self._loading_form = True
        try:
            self.phrase_var.set(command.phrase)
            self.hotkey_var.set(command.hotkey)
            self.confidence_var.set(min(1.0, max(0.5,
                                                command.min_confidence)))
            self.cooldown_var.set(f"{command.cooldown_sec:g}")
            self.apps_var.set(", ".join(command.apps))
            self.aliases_var.set(", ".join(command.aliases))
            self.refire_on_silence_var.set(command.refire_on_silence)
            self.silence_delay_var.set(f"{command.silence_delay_sec:g}")
            action_type = command.action_type
            self.action_type_var.set(ACTION_TYPE_LABELS.get(
                action_type, ACTION_TYPE_LABELS[actions.ACTION_HOTKEY]))
            if action_type == actions.ACTION_MEDIA:
                self.media_key_var.set(actions.MEDIA_LABELS.get(
                    command.action_value,
                    actions.MEDIA_LABELS["play_pause"]))
                self.action_value_var.set("")
                self.action_args_var.set("")
            else:
                self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
                self.action_value_var.set(command.action_value)
                self.action_args_var.set(command.action_args)
        finally:
            self._loading_form = False
        self.touched = {}
        self.hotkey_mode = "record"
        self._open_form()

    def duplicate_command_clicked(self, index):
        """A card's Duplicate: a NEW editor prefilled with every other field.

        The phrase and the aliases stay empty (v3-36, F39), so the form's own
        validation forces a unique phrase and Save ADDS a second command
        instead of replacing the source one. Nothing is written until Save.
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        if (state["errors"] or self.apply_running or self.form_open
                or self.recording):
            return
        if not 0 <= index < len(state["commands"]):
            return
        command = state["commands"][index]
        self.editing_index = None
        # The same honest notes Edit opens with: a stored 42 % is shown raised.
        self._stored_confidence = command.min_confidence
        self._stored_silence_delay = command.silence_delay_sec
        self._editing_enabled = command.enabled
        self._loading_form = True
        try:
            self.phrase_var.set("")
            self.hotkey_var.set(command.hotkey)
            self.confidence_var.set(min(1.0, max(0.5,
                                                command.min_confidence)))
            self.cooldown_var.set(f"{command.cooldown_sec:g}")
            self.apps_var.set(", ".join(command.apps))
            self.aliases_var.set("")
            self.refire_on_silence_var.set(command.refire_on_silence)
            self.silence_delay_var.set(f"{command.silence_delay_sec:g}")
            action_type = command.action_type
            self.action_type_var.set(ACTION_TYPE_LABELS.get(
                action_type, ACTION_TYPE_LABELS[actions.ACTION_HOTKEY]))
            if action_type == actions.ACTION_MEDIA:
                self.media_key_var.set(actions.MEDIA_LABELS.get(
                    command.action_value,
                    actions.MEDIA_LABELS["play_pause"]))
                self.action_value_var.set("")
                self.action_args_var.set("")
            else:
                self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
                self.action_value_var.set(command.action_value)
                self.action_args_var.set(command.action_args)
        finally:
            self._loading_form = False
        self.touched = {}
        self.hotkey_mode = "record"
        self._open_form()
        try:
            self.phrase_entry.focus_set()
        except tkinter.TclError:
            pass                    # a withdrawn root (tests) takes no focus

    def delete_command_clicked(self, index):
        """A card's Delete: ask inline in that card (never an OS dialog)."""
        self._assert_main_thread()
        state = self.controller.editor_state()
        if state["errors"] or self.apply_running:
            return
        if not 0 <= index < len(state["commands"]):
            return
        self._disarm_undo()          # v3-36: a new delete ends the old Undo
        self.pending_delete = index
        self.apply_message = ""
        self.action_test_message = ""
        self._paint_editor()

    def cancel_delete_clicked(self):
        """The inline confirm's Keep: nothing changes."""
        self._assert_main_thread()
        self.pending_delete = None
        self._paint_editor()

    def confirm_delete_clicked(self):
        """The inline confirm's Delete: drop that card and apply the rest."""
        self._assert_main_thread()
        index = self.pending_delete
        state = self.controller.editor_state()
        if index is None or state["errors"] or self.apply_running:
            return
        if not 0 <= index < len(state["commands"]):
            return
        # v3-36 (F30): the Command leaves the list WHOLE, and rides along with
        # THIS apply, so the toast can only appear once the save succeeded.
        command = state["commands"][index]
        commands = [other for position, other in enumerate(state["commands"])
                    if position != index]
        self.pending_delete = None
        self._start_apply(commands, state, undo_deleted=(index, command))

    # ---- the delete toast's Undo (v3-36, F30) ----------------------------
    def _paint_undo_toast(self):
        """Show or hide the delete toast from the pending undo (idempotent)."""
        self._assert_main_thread()
        toast = self.undo_toast
        if toast is None or not toast.winfo_exists():
            return
        pending = self._undo
        if pending is None:
            if self.undo_label.cget("text") != "":
                self.undo_label.configure(text="")
            if toast.winfo_manager() == "grid":
                toast.grid_remove()
            return
        text = UNDO_DELETED.format(
            phrase=self._ellipsis(pending[1].phrase, CARD_PHRASE_MAX))
        if self.undo_label.cget("text") != text:
            self.undo_label.configure(text=text)
        if toast.winfo_manager() != "grid":
            toast.grid()

    def _disarm_undo(self):
        """Drop the pending undo: its window closed, or another action came."""
        self._assert_main_thread()
        self._undo = None
        if self._undo_job is not None:
            try:
                self.root.after_cancel(self._undo_job)
            except Exception:              # noqa: BLE001 - the job already ran
                pass
            self._undo_job = None
        self._paint_undo_toast()

    def _arm_undo(self, index, command):
        """A SAVED delete keeps its Command and position for `UNDO_MS`."""
        self._assert_main_thread()
        self._disarm_undo()
        self._undo = (index, command)
        self._undo_job = self.root.after(UNDO_MS, self._end_undo)
        self._paint_undo_toast()

    def _end_undo(self):
        """The 8 s window closed: the toast goes and Undo does nothing."""
        self._assert_main_thread()
        self._undo_job = None
        self._undo = None
        self._paint_undo_toast()

    def undo_clicked(self):
        """The toast's Undo: put the SAME Command back at the SAME position."""
        self._assert_main_thread()
        if self._undo is None:
            return
        # An armed recorder owns every key and an open editor owns its draft:
        # neither may be overwritten by a resurrected list.
        if self.recording or self.form_open or self.apply_running:
            return
        state = self.controller.editor_state()
        if state["errors"]:
            return
        index, command = self._undo
        if command.phrase in {other.phrase for other in state["commands"]}:
            self._disarm_undo()            # it is back already: nothing to add
            return
        commands = list(state["commands"])
        commands.insert(min(index, len(commands)), command)
        self._disarm_undo()            # ONE more write, then the toast goes
        self._start_apply(commands, state)

    def form_save_clicked(self):
        """The form's Save: build the settings, then apply on APPLY_THREAD."""
        self._assert_main_thread()
        if not self.form_open or self.apply_running:
            return
        self.action_test_message = ""
        state = self.controller.editor_state()
        if state["errors"]:
            return                         # never save over a broken file
        command = self._form_command()
        others = [other for index, other in enumerate(state["commands"])
                  if index != self.editing_index]
        if (settings.validate_command(command, others)
                or self._cooldown_extra(command)
                or self._vocabulary_problem(command.phrase)
                or self._alias_vocabulary_problem(command.aliases)):
            return
        commands = list(state["commands"])
        if self.editing_index is None:
            commands.append(command)
        else:
            commands[self.editing_index] = command
        # v3-31 (F35): only an EDIT flashes its card (Add has no card yet).
        self._start_apply(commands, state, flash_index=self.editing_index)

    def form_cancel_clicked(self):
        """The form's Cancel: close it and change nothing."""
        self._assert_main_thread()
        self.apply_message = ""
        self._close_form()
        self._paint_editor()

    # ---- the hotkey recorder (Tk events only, never a global hook) --------
    def _bind_recorder_clicks(self, widget):
        """Make a field and everything drawn in it start the recorder."""
        widget.bind("<Button-1>", self.recorder_clicked)
        for child in widget.winfo_children():
            self._bind_recorder_clicks(child)

    def recorder_clicked(self, event=None):
        """A click on the recorder field (the design's .recorder button)."""
        self._assert_main_thread()
        self.start_recording()
        return "break"

    def start_recording(self):
        """Arm the recorder: the NEXT key press in this window is the hotkey.

        Only this window's <KeyPress> binding is installed (root.bind, never
        keyboard.hook/add_hotkey), so nothing reaches the desktop outside the
        app. Focus moves to the recorder field, a frame rather than a text
        widget, so the key never lands in an entry.
        """
        self._assert_main_thread()
        if not self.form_open or self.recording:
            return
        self._stop_pause_recording()      # only one recorder may be armed
        self.recording = True
        self._recorder_hint = ""
        if self.recorder_hint_label is not None:
            self._notice(self.recorder_hint_label, "")
        self._bind_recorder()
        # A disabled entry cannot take a key even if it still holds the focus,
        # so the captured press can never leak into the phrase being typed.
        self._set_form_fields_enabled(False)
        self._refresh_recorder_ui()
        try:
            self.recorder_field.focus_set()
        except tkinter.TclError:
            pass

    def _set_form_fields_enabled(self, enabled):
        """Stop/allow typing in the form's text fields while the recorder is armed."""
        state = "normal" if enabled else "disabled"
        for widget in (self.phrase_entry, self.hotkey_entry,
                       self.cooldown_entry, self.apps_entry,
                       self.pick_app_button, self.action_type_menu,
                       self.media_key_menu, self.action_text_entry,
                       self.action_path_entry, self.action_browse_button,
                       self.action_args_entry, self.action_url_entry,
                       self.aliases_entry, self.silence_delay_entry):
            if widget is not None and widget.winfo_exists():
                widget.configure(state=state)

    def _bind_recorder(self):
        self._assert_main_thread()
        self._unbind_recorder()
        self._recorder_binding = self.root.bind(
            "<KeyPress>", self._on_recorder_key, add="+")
        # v3-17: consume the release too. Windows' F10/Alt system-menu
        # activation is a KeyRelease default action; swallowing both while armed
        # keeps focus on the recorder until the real key arrives.
        self._recorder_release_binding = self.root.bind(
            "<KeyRelease>", self._on_recorder_release, add="+")
        # v3-34 (F23): a root accelerator would shadow the recorder's own root
        # <KeyPress> capture for that key, so Ctrl+N/Esc/Ctrl+1-3 leave while a
        # recorder is armed (it must be able to record Ctrl+N as a hotkey).
        self._unbind_window_keys()

    def _unbind_recorder(self):
        """Remove the window's key bindings; safe on every exit path."""
        self._assert_main_thread()
        for sequence, attr in (("<KeyPress>", "_recorder_binding"),
                               ("<KeyRelease>", "_recorder_release_binding")):
            binding = getattr(self, attr)
            if binding is None:
                continue
            try:
                self.root.unbind(sequence, binding)
            except tkinter.TclError:
                pass
            setattr(self, attr, None)
        if not self.recording and not self.pause_recording:
            self._bind_window_keys()

    def _stop_recording(self):
        if (not self.recording and self._recorder_binding is None
                and self._recorder_release_binding is None):
            return
        self.recording = False
        self._recorder_held_modifiers = ()
        self._unbind_recorder()
        self._set_form_fields_enabled(True)
        self._refresh_recorder_ui()

    def _on_recorder_key(self, event):
        """The armed recorder's one key: Esc cancels, else modifiers + a key."""
        self._assert_main_thread()
        if not self.recording:
            return None
        if event.keysym == "Escape":
            self._stop_recording()
            return "break"
        keycode = getattr(event, "keycode", 0)
        if widgets.is_modifier_key(event.keysym, keycode):
            # Live feedback: show the modifiers we can see are held, so the
            # user knows Ctrl/Alt/Shift/Win was detected before the main key.
            self._recorder_held_modifiers = tuple(self._read_modifiers())
            self._refresh_recorder_ui()
            return "break"               # still waiting for the real key
        try:
            state = int(event.state)
        except (TypeError, ValueError):
            state = 0
        hotkey = widgets.hotkey_from_event(
            event.keysym, getattr(event, "char", ""), state,
            keycode=keycode, pressed_modifiers=self._read_modifiers())
        if hotkey is None or not self._valid_hotkey(hotkey):
            self._recorder_hint = RECORDER_HINT
            if self.recorder_hint_label is not None:
                self._notice(self.recorder_hint_label, RECORDER_HINT)
            return "break"
        self.hotkey_var.set(hotkey)
        self._stop_recording()
        return "break"

    def _on_recorder_release(self, event):
        """Swallow the release while armed and refresh the held-modifier text."""
        self._assert_main_thread()
        if not self.recording:
            return None
        if widgets.is_modifier_key(event.keysym,
                                   getattr(event, "keycode", 0)):
            self._recorder_held_modifiers = tuple(self._read_modifiers())
            self._refresh_recorder_ui()
        return "break"

    @staticmethod
    def _valid_hotkey(hotkey):
        """The REAL parser settings.py uses (keyboard/__init__.py:328)."""
        try:
            keyboard.parse_hotkey(hotkey)
        except ValueError:
            return False
        return True

    def _refresh_recorder_ui(self):
        """Draw the recorder field: armed, the keycaps, or the placeholder."""
        self._assert_main_thread()
        if self.recorder_body is None or not self.form_open:
            return
        self._clear(self.recorder_body)
        hotkey = self.hotkey_var.get().strip()
        self.recorder_body.grid_columnconfigure(0, weight=1)
        if self.recording:
            if self._recorder_held_modifiers:
                text = _modifier_preview_text(
                    self._recorder_held_modifiers, "  (Esc to cancel)")
            else:
                text = "\u25cf  " + RECORDER_ARMED
            created = ctk.CTkLabel(
                self.recorder_body, text=text,
                anchor="w", font=ui_theme.font(12), text_color=ui_theme.BAD_TEXT)
            created.grid(row=0, column=0, sticky="w")
            self.recorder_placeholder = None
        elif hotkey and self.hotkey_mode == "record":
            created = widgets.keycaps(self.recorder_body, hotkey)
            created.grid(row=0, column=0, sticky="w")
            self.recorder_placeholder = None
        else:
            created = ctk.CTkLabel(
                self.recorder_body, text=RECORDER_IDLE, anchor="w",
                font=ui_theme.font(12), text_color=ui_theme.FAINT)
            created.grid(row=0, column=0, sticky="w")
            self.recorder_placeholder = created
        # Bind only the new contents: the body itself was bound at build, so a
        # record/cancel cycle does not stack a second copy of the same binding.
        self._bind_recorder_clicks(created)
        if hotkey:
            self.recorder_clear_button.grid()
        else:
            self.recorder_clear_button.grid_remove()

    def clear_hotkey_clicked(self):
        """The Clear link: empty the hotkey; Save disables until one is set."""
        self._assert_main_thread()
        self._stop_recording()
        self.touched["hotkey"] = True
        self.hotkey_var.set("")
        self._refresh_recorder_ui()

    def type_instead_clicked(self):
        """The 'Type it instead' link: a text entry for keys Tk cannot name."""
        self._assert_main_thread()
        self._stop_recording()
        self.hotkey_mode = "type"
        self._paint_editor()

    def record_instead_clicked(self):
        """Back from the text entry to the recorder field."""
        self._assert_main_thread()
        self._stop_recording()
        self.hotkey_mode = "record"
        self._paint_editor()

    # ---- the focus rings' carriers (v3-34, F5) --------------------------
    def _focus_carrier(self, parent):
        """A carrier frame that draws the focus ring of a control CTk cannot ring.

        MEASURED (customtkinter 6.0.0): CTkOptionMenu and CTkSegmentedButton
        reject `border_color` with a ValueError, so their 2 px ACCENT ring is
        drawn on the frame that encloses them. The carrier is ALWAYS 2 px wide,
        in the card's own SURFACE colour, so focusing never shifts the layout;
        widgets.FocusRings turns it ACCENT on keyboard focus.
        """
        self._assert_main_thread()
        return ctk.CTkFrame(parent, fg_color="transparent",
                            border_width=widgets.FOCUS_RING_WIDTH,
                            border_color=ui_theme.SURFACE)

    def _bind_recorder_arm_keys(self, widget, pause=False):
        """Space/Enter on a focused recorder arms it, exactly like a click (F5).

        The binding is on the recorder frame's OWN tag (a CTkFrame is a
        tkinter.Frame, ctk_frame.py:23), so it only arms the recorder that holds
        the focus. While a recorder is ALREADY armed the handler returns None:
        the key continues to the root <KeyPress> capture, so Space/Enter stay
        recordable as hotkeys. It is the same `start_recording` code path as a
        click, so the Alt/F10 focus guard is unchanged.
        """
        self._assert_main_thread()
        start = self.start_pause_recording if pause else self.start_recording
        for sequence in ("<space>", "<Return>", "<KP_Enter>"):
            # MEASURED: CTkFrame.bind forwards to its `_canvas`
            # (ctk_frame.py:185-190), so the key must be bound on the frame's OWN
            # tag -- the widget that holds the focus -- via the tkinter base.
            tkinter.Frame.bind(
                widget, sequence,
                lambda event, start=start: self._on_recorder_arm_key(event,
                                                                    start))

    def _on_recorder_arm_key(self, event=None, start=None):
        """Space/Enter on an idle recorder: arm it, and swallow that key."""
        self._assert_main_thread()
        if self.recording or self.pause_recording:
            return None                  # the armed recorder owns this key
        try:
            state = int(getattr(event, "state", 0) or 0)
        except (TypeError, ValueError):
            state = 0
        if state & (widgets.MOD_CTRL | widgets.MOD_ALT):
            return None                  # a Ctrl/Alt chord belongs to the window
        start()
        return "break"                   # the arming key is never the hotkey

    # ---- the window's keyboard accelerators (v3-34, F23) ----------------
    def _window_key_allowed(self):
        """The accelerators act on a visible window with no recorder armed."""
        return (self._visible and not self._closed and not self.recording
                and not self.pause_recording)

    def _bind_window_keys(self):
        """Esc / Ctrl+N / Ctrl+1-3 on the root, live only while visible (F23).

        MEASURED on a mapped root: Tk resolves keyboard bindings per bindtag and
        runs only the most specific sequence, so a root <Control-Key-n> binding
        makes the recorder's root <KeyPress> capture never fire for that key.
        A recorder therefore unbinds these accelerators while it is armed
        (`_bind_recorder`) and they come back when it is disarmed.
        """
        self._assert_main_thread()
        if self._closed or self._accelerator_bindings:
            return
        pairs = (("<Escape>", self._on_window_escape),
                 ("<Control-n>", self._on_window_new_command),
                 ("<Control-N>", self._on_window_new_command))
        for sequence, handler in pairs:
            self._add_window_key(sequence, handler)
        for index, name in enumerate((ACTIVITY_TAB, COMMANDS_TAB,
                                      SETTINGS_TAB), start=1):
            self._add_window_key(
                f"<Control-Key-{index}>",
                lambda event, name=name: self._on_window_tab(name, event))

    def _add_window_key(self, sequence, handler):
        """Bind one accelerator on the root; remember it for the unbind."""
        self._assert_main_thread()
        try:
            binding = self.root.bind(sequence, handler, add="+")
        except tkinter.TclError:
            return
        self._accelerator_bindings.append((sequence, binding))

    def _unbind_window_keys(self):
        """Remove this window's accelerators (a recorder or a destroyed body)."""
        self._assert_main_thread()
        bindings = self._accelerator_bindings
        self._accelerator_bindings = []
        for sequence, binding in bindings:
            if not binding:
                continue
            try:
                self.root.unbind(sequence, binding)
            except tkinter.TclError:
                pass

    def _on_body_destroy(self, event=None):
        """The body went away (close() or a discarded test window): unbind.

        tests/app_helpers.discard_window destroys the root's children WITHOUT
        close(), so a left-over <Control-Key-n>/<Escape> on a SHARED root would
        shadow the next window's recorder <KeyPress> capture.
        """
        if event is not None and event.widget is not self.body:
            return None
        self._unbind_window_keys()
        self.focus_rings.unbind()
        return None

    def _on_window_escape(self, event=None):
        """Esc cancels a countdown or a voice test, then the open editor."""
        self._assert_main_thread()
        if not self._window_key_allowed():
            return None
        # v3-37 (F8): both act without an open form (a countdown sends nothing
        # now; a voice test holds no key at all).
        cancelled = self._cancel_run_countdown()
        if self._voice_test_open():
            self._close_voice_test()
            cancelled = True
        if cancelled:
            return "break"
        if not self.form_open:
            return None
        self.form_cancel_clicked()
        return "break"

    def _on_window_new_command(self, event=None):
        """Ctrl+N: the Commands tab and a new editor (Add's own guards)."""
        self._assert_main_thread()
        if not self._window_key_allowed():
            return None
        self.show_commands_tab()
        # add_command_clicked's `form_open` guard stands: an editor that is
        # already open is SHOWN, never silently discarded with unsaved edits.
        self.add_command_clicked()
        return "break"

    def _on_window_tab(self, name, event=None):
        """Ctrl+1/2/3: Activity / Commands / Settings, as the rail's click does."""
        self._assert_main_thread()
        if not self._window_key_allowed():
            return None
        self.tabs.set(self._tab_label(name))
        self._on_tab_changed(name)
        return "break"

    def _on_form_enter(self, event=None):
        """Enter in an editor text entry saves, when Save is enabled (F23)."""
        self._assert_main_thread()
        if not self._window_key_allowed() or not self.form_open:
            return None
        button = self.form_save_button
        if button is None or not button.winfo_exists():
            return None
        if button.cget("state") != "normal":
            return "break"               # never a stray newline or a bell
        self.form_save_clicked()
        return "break"

    # ---- the pause hotkey recorder (v3-14, Settings -> General) -----------
    def _bind_pause_recorder_clicks(self, widget):
        """Make the pause recorder field and everything in it start recording."""
        widget.bind("<Button-1>", self.pause_recorder_clicked)
        for child in widget.winfo_children():
            self._bind_pause_recorder_clicks(child)

    def pause_recorder_clicked(self, event=None):
        """A click on the pause recorder field."""
        self._assert_main_thread()
        self.start_pause_recording()
        return "break"

    def start_pause_recording(self):
        """Arm the pause recorder: the next key press in this window is the hotkey.

        Only this window's <KeyPress> binding is installed (never a global
        hook), and the Commands recorder is disarmed first so two recorders are
        never armed at once.
        """
        self._assert_main_thread()
        if self.pause_recording:
            return
        self._stop_recording()
        self.pause_recording = True
        self._bind_pause_recorder()
        self._refresh_pause_recorder()
        try:
            self.pause_recorder_field.focus_set()
        except tkinter.TclError:
            pass

    def _bind_pause_recorder(self):
        self._assert_main_thread()
        self._unbind_pause_recorder()
        self._pause_recorder_binding = self.root.bind(
            "<KeyPress>", self._on_pause_recorder_key, add="+")
        # v3-17: swallow the release too (see _bind_recorder).
        self._pause_recorder_release_binding = self.root.bind(
            "<KeyRelease>", self._on_pause_recorder_release, add="+")
        # v3-34 (F23): see _bind_recorder -- an armed recorder owns every key.
        self._unbind_window_keys()

    def _unbind_pause_recorder(self):
        """Remove the window's key bindings; safe on every exit path."""
        self._assert_main_thread()
        for sequence, attr in (("<KeyPress>", "_pause_recorder_binding"),
                               ("<KeyRelease>",
                                "_pause_recorder_release_binding")):
            binding = getattr(self, attr)
            if binding is None:
                continue
            try:
                self.root.unbind(sequence, binding)
            except tkinter.TclError:
                pass
            setattr(self, attr, None)
        if not self.recording and not self.pause_recording:
            self._bind_window_keys()

    def _cancel_pause_focus_job(self):
        """Cancel a pending FocusOut re-check (it runs on a disarmed recorder)."""
        self._assert_main_thread()
        if self._pause_focus_job is None:
            return
        try:
            self.root.after_cancel(self._pause_focus_job)
        except tkinter.TclError:
            pass
        self._pause_focus_job = None

    def _stop_pause_recording(self):
        if (not self.pause_recording and self._pause_recorder_binding is None
                and self._pause_recorder_release_binding is None):
            return
        self.pause_recording = False
        self._pause_recorder_held_modifiers = ()
        self._cancel_pause_focus_job()
        self._unbind_pause_recorder()
        self._refresh_pause_recorder()

    def _on_pause_recorder_focus_out(self, event=None):
        """Clicking away cancels recording without touching the saved hotkey.

        Tk sends <FocusOut> to the frame when the focus moves to one of its
        CHILDREN (measured), and Alt/F10 takes it for Windows' menu while a
        modifier is still down. Both would disarm the recorder before the main
        key arrives, so the decision waits for the idle pass and re-checks the
        real focus and the modifier state.
        """
        self._assert_main_thread()
        if not self.pause_recording:
            return
        self._cancel_pause_focus_job()
        try:
            self._pause_focus_job = self.root.after_idle(
                self._recheck_pause_recorder_focus)
        except tkinter.TclError:
            pass

    def _recheck_pause_recorder_focus(self):
        """The idle FocusOut decision; safe if the widgets went away."""
        self._pause_focus_job = None
        self._assert_main_thread()
        if not self.pause_recording:
            return
        field = self.pause_recorder_field
        try:
            if (field is None or not field.winfo_exists()
                    or not self.root.winfo_exists()):
                return
            focused = self.root.focus_get()
        except (KeyError, tkinter.TclError):
            return
        if focused is not None:
            path = str(focused)
            if path == str(field) or path.startswith(str(field) + "."):
                return
        if self._read_modifiers():
            return                    # Alt/F10 combo entry is still in progress
        self._stop_pause_recording()

    def _on_pause_recorder_key(self, event):
        """The armed pause recorder's one key: Esc/Tab cancels, else a combo."""
        self._assert_main_thread()
        if not self.pause_recording:
            return None
        if event.keysym in ("Escape", "Tab", "ISO_Left_Tab"):
            self._stop_pause_recording()
            return "break"
        keycode = getattr(event, "keycode", 0)
        if widgets.is_modifier_key(event.keysym, keycode):
            self._pause_recorder_held_modifiers = tuple(self._read_modifiers())
            self._refresh_pause_recorder()
            return "break"               # still waiting for the real key
        try:
            state = int(event.state)
        except (TypeError, ValueError):
            state = 0
        hotkey = widgets.hotkey_from_event(
            event.keysym, getattr(event, "char", ""), state,
            keycode=keycode, pressed_modifiers=self._read_modifiers())
        if hotkey is None:
            return self._refuse_pause_recording(RECORDER_HINT)
        problem = settings.validate_pause_hotkey(hotkey)
        if problem is not None:
            return self._refuse_pause_recording(problem)
        self._stop_pause_recording()
        self._save_pause_hotkey(hotkey)
        return "break"

    def _on_pause_recorder_release(self, event):
        """Swallow the release while armed and refresh the held-modifier text."""
        self._assert_main_thread()
        if not self.pause_recording:
            return None
        if widgets.is_modifier_key(event.keysym,
                                   getattr(event, "keycode", 0)):
            self._pause_recorder_held_modifiers = tuple(self._read_modifiers())
            self._refresh_pause_recorder()
        return "break"

    def _refuse_pause_recording(self, message):
        """Show the rule's own sentence, disarm, and save nothing."""
        self._stop_pause_recording()
        self._pause_hotkey_input_error = True
        self._render_pause_hotkey_message(message, ui_theme.BAD_TEXT)
        return "break"

    def _refresh_pause_recorder(self):
        """Draw the pause field: armed, the saved keycaps, or the placeholder."""
        self._assert_main_thread()
        if (self.pause_recorder_body is None
                or not self.pause_recorder_body.winfo_exists()):
            return
        hotkey = self.pause_hotkey_var.get().strip()
        held = tuple(self._pause_recorder_held_modifiers)
        key = (hotkey, self.pause_hotkey_mode, self.pause_recording, held)
        if key == self._pause_recorder_key:
            return
        self._pause_recorder_key = key
        self._clear(self.pause_recorder_body)
        self.pause_recorder_body.grid_columnconfigure(0, weight=1)
        self.pause_recorder_body.grid_rowconfigure(0, weight=1)
        if self.pause_recording:
            text = (_modifier_preview_text(held) if held
                    else "\u25cf  " + PAUSE_RECORDER_ARMED)
            created = ctk.CTkLabel(
                self.pause_recorder_body, text=text, height=PAUSE_FIELD_TEXT_H,
                anchor="w", font=ui_theme.font(11), text_color=ui_theme.BAD_TEXT)
            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
            self.pause_recorder_placeholder = None
        elif hotkey and self.pause_hotkey_mode == "record":
            created = widgets.keycaps(self.pause_recorder_body, hotkey)
            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
            self.pause_recorder_placeholder = None
        else:
            created = ctk.CTkLabel(
                self.pause_recorder_body, text=PAUSE_RECORDER_IDLE, anchor="w",
                height=PAUSE_FIELD_TEXT_H, font=ui_theme.font(11),
                text_color=ui_theme.FAINT)
            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
            self.pause_recorder_placeholder = created
        self._bind_pause_recorder_clicks(created)

    def pause_type_instead_clicked(self):
        """The 'Type it instead' link: show the text entry and Save."""
        self._assert_main_thread()
        self._stop_pause_recording()
        self.pause_hotkey_mode = "type"
        self._paint_pause_hotkey_mode()

    def pause_record_instead_clicked(self):
        """Back from the text entry to the click-to-record field."""
        self._assert_main_thread()
        self._stop_pause_recording()
        self.pause_hotkey_mode = "record"
        self._paint_pause_hotkey_mode()

    def _paint_pause_hotkey_mode(self):
        """Swap the recorder field and the entry/Save without row renumbering."""
        self._assert_main_thread()
        if self.pause_recorder_field is None:
            return
        if self.pause_hotkey_mode == "type":
            self.pause_recorder_field.grid_remove()
            self.pause_hotkey_entry.grid()
            self.pause_hotkey_save_button.grid()
            self.pause_type_instead_button.configure(
                text=RECORD_INSTEAD, command=self.pause_record_instead_clicked)
        else:
            self.pause_hotkey_entry.grid_remove()
            self.pause_hotkey_save_button.grid_remove()
            self.pause_recorder_field.grid()
            self.pause_type_instead_button.configure(
                text=TYPE_INSTEAD, command=self.pause_type_instead_clicked)
            self._refresh_pause_recorder()

    def step_cooldown(self, delta):
        """The stepper's +/-: 0.5 s per click, clamped to the design's 0-60 s."""
        self._assert_main_thread()
        try:
            value = float(self.cooldown_var.get().strip())
        except ValueError:
            return                       # a typed non-number: leave it for the
        if not math.isfinite(value):     # field's own error line
            return
        value = round(min(COOLDOWN_MAX, max(0.0, value + delta)), 1)
        self.cooldown_var.set(f"{value:g}")

    def _set_picker_notice(self, text):
        """The picker's muted line: gridded only while it says something."""
        label = self.app_picker_notice_label
        if label is None or not label.winfo_exists():
            return
        label.configure(text=text)
        if text:
            label.grid()
        else:
            label.grid_remove()

    def pick_app_clicked(self):
        """The Pick running app button: an inline list of the running apps.

        Never a native popup menu (tkinter.Menu.tk_popup posts a visible OS
        menu and grabs the pointer); the choices are CTkButtons inside the
        editor card. The names come from `self._list_running_apps`, the
        injectable seam, so a test never walks the live desktop.
        """
        self._assert_main_thread()
        if (not self.form_open or self.app_picker_frame is None
                or not self.app_picker_frame.winfo_exists()):
            return
        self._clear(self.app_picker_frame)
        self.app_picker_buttons = []
        self._set_picker_notice("")
        try:
            names = list(self._list_running_apps() or [])
        except Exception:               # noqa: BLE001 - a broken probe: none
            names = []
        names = [name for name in names if isinstance(name, str) and name]
        if not names:
            self.app_picker_frame.grid_remove()
            self._set_picker_notice(NO_RUNNING_APPS)
            return
        for row, name in enumerate(names):
            button = ctk.CTkButton(
                self.app_picker_frame, text=name, height=26,
                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
                font=ui_theme.font(11),
                command=lambda chosen=name: self.pick_app(chosen))
            button.grid(row=row, column=0, sticky="ew", padx=6, pady=2)
            self.app_picker_buttons.append(button)
        self.app_picker_frame.grid()
        # v3-34 (F5): the freshly built choices take focus too.
        self.focus_rings.register_tree(self.app_picker_frame)

    def pick_app(self, name):
        """Append one running app to the field; duplicates skip (case-insensitive)."""
        self._assert_main_thread()
        if not self.form_open or self.apps_var is None:
            return
        current = list(self._parsed_apps())
        if name.lower() not in {token.lower() for token in current}:
            self.apps_var.set(", ".join(current + [name]))
        self._set_picker_notice("")
        if (self.app_picker_frame is not None
                and self.app_picker_frame.winfo_exists()):
            self.app_picker_frame.grid_remove()

    def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True,
                     enabled_only=False, flash_index=None, undo_deleted=None):
        """Save + restart on a worker thread: stopping a run may take 2 s.

        mic_device: the picker's choice; omitted, the loaded setting is kept.
        closes_form: the form's Save means "I'm done"; a microphone Apply must
        not discard an unrelated draft that is open at the same time.
        enabled_only: a card's ON/OFF switch (v3-27): only that Command field
        changed, so `_finish_apply` keeps the structural editor key and the
        cards are repainted in place instead of rebuilt.
        flash_index: the EDITED command (v3-31, F35): its card flashes ACCENT
        for `LAST_FLASH_MS` once the save succeeded; Add/Delete/card switches
        never pass one.
        undo_deleted: the CONFIRMED delete's `(index, command)` (v3-36, F30):
        `_finish_apply` arms the toast only when THIS save succeeded. It rides
        with the apply like flash_index, so a failed delete leaves no stale
        Undo behind for a later, unrelated save to pop up.
        """
        self._assert_main_thread()
        self._stop_recording()
        new_settings = settings.Settings(commands=commands,
                                         version=state["version"],
                                         mic_device=(state["mic_device"]
                                                     if mic_device is _KEEP_MIC
                                                     else mic_device),
                                         model_path=state["model_path"],
                                         theme=state["theme"],
                                         sound_on_trigger=state["sound_on_trigger"],
                                         pause_hotkey=state["pause_hotkey"])
        self.apply_running = True
        self._apply_closes_form = closes_form
        # Only `mic_apply_clicked` passes a choice (`_KEEP_MIC` is module private),
        # and the theme/sound switch also apply with closes_form=False, so this
        # is what tells a picker save's failure apart from theirs (v2-05).
        self._apply_mic = mic_device is not _KEEP_MIC
        self._apply_enabled_only = enabled_only
        self._apply_flash_index = flash_index
        self._apply_undo = undo_deleted
        self.apply_message = ""
        self._paint_editor()
        threading.Thread(target=self._apply_worker, args=(new_settings,),
                         name=APPLY_THREAD, daemon=True).start()

    def _apply_worker(self, new_settings):
        """On APPLY_THREAD: no Tk at all; the result goes through the queue."""
        try:
            ok, message = self.controller.apply_settings(new_settings)
        except Exception as exc:               # noqa: BLE001 - shown in the tab
            ok, message = False, f"could not save the settings: {exc}"
        self.requests.put((REQUEST_APPLIED, ok, message))

    def _finish_apply(self, ok, message):
        """On the main thread: show the outcome and repaint the rows."""
        self._assert_main_thread()
        self.apply_running = False
        from_mic = self._apply_mic
        self._apply_mic = False
        enabled_only = self._apply_enabled_only
        self._apply_enabled_only = False
        flash_index = self._apply_flash_index
        self._apply_flash_index = None
        undo_deleted = self._apply_undo
        self._apply_undo = None
        self.apply_message = "" if ok else (message or "")
        if not ok and from_mic:
            # A refused pick reports in the Microphone card, never on the
            # Commands tab (nothing was saved there); and the pick is NOT in
            # the file, so clearing the key rebuilds the menu from the SAVED
            # device (v2-05).
            self.apply_message = ""
            self.mic_message = message or ""
            self._mic_key = None
        if ok:
            self.mic_message = ""          # the previous mic notice is stale now
            if self._apply_closes_form:
                self._close_form()
        if not enabled_only:
            self._editor_key = None            # the commands may have changed
        self._paint_editor()
        if ok and flash_index is not None:
            self._flash_card(flash_index)
        if ok and undo_deleted is not None:
            self._arm_undo(*undo_deleted)
        self._dirty = True

    def _flash_card(self, index):
        """v3-31 (F35): a saved EDIT's card shows its ACCENT border for 1.5 s.

        ONE job at a time (a second save cancels the first), the card's own
        values are restored, a card a repaint destroyed is skipped, and a
        skipped-word WARN outline is never clobbered (it is the louder cue).
        """
        self._assert_main_thread()
        if self._flash_job is not None:
            try:
                self.root.after_cancel(self._flash_job)
            except Exception:              # noqa: BLE001 - the job already ran
                pass
            self._flash_job = None
        self._flash_restore = None
        entry = next((row for row in self.editor_rows if row["index"] == index),
                     None)
        card = entry.get("card") if entry is not None else None
        if card is None or not card.winfo_exists():
            return
        if entry.get("warn") is not None:
            return                         # the WARN outline wins
        self._flash_restore = (card, card.cget("border_width"),
                               card.cget("border_color"))
        card.configure(border_width=1, border_color=ui_theme.ACCENT)
        self._flash_job = self.root.after(LAST_FLASH_MS, self._end_flash)

    def _end_flash(self):
        """The 1.5 s is up: put the card's own border back (v3-31, F35)."""
        self._assert_main_thread()
        self._flash_job = None
        restore = self._flash_restore
        self._flash_restore = None
        if restore is None:
            return
        card, width, colour = restore
        if not card.winfo_exists():
            return                         # a repaint replaced it: nothing to do
        card.configure(border_width=width, border_color=colour)

    def check_model(self):
        """Re-check the model load on a timer; an idle drain stays free.

        ONE chain: a call cancels the job it replaces, so re-selecting the tab
        cannot stack timers. A chain is armed only while a load can still finish:
        a broken settings file starts none (gate 1), and a failed load is retried
        by the next tab selection (`ensure_editor_ready`).
        """
        self._assert_main_thread()
        if self._poll_job is not None:
            try:
                self.root.after_cancel(self._poll_job)
            except Exception:              # noqa: BLE001 - the job already ran
                pass
            self._poll_job = None
        if self._closed or self.tabs is None:
            return
        if self.current_tab != COMMANDS_TAB:
            return
        # The cards' skipped-word warning appears as soon as the model is known
        # (_render_editor is keyed, so this repaints only on that transition).
        self._paint_editor()
        if self.controller.editor_state()["errors"]:
            return                         # no model load will ever start
        if self.controller.model is None and self.controller.model_error is None:
            self._poll_job = self.root.after(MODEL_POLL_MS, self.check_model)

    # ---- painting (only what changed) -------------------------------------
    def _render(self):
        self._assert_main_thread()
        self._render_theme()
        snapshot = self.controller.snapshot()
        self._render_status(snapshot)
        self._render_banners(snapshot)
        self._render_last(snapshot)
        self._render_mic_card(snapshot)
        self._render_recent(snapshot["history"])
        self._render_autostart(snapshot)
        self._sync_commands_tab(self._count_commands(snapshot))
        self._paint_editor()
        self._render_settings()

    def _render_autostart(self, snapshot):
        """The App section's switch follows the REAL Run-key state (L19).

        Compared with the WIDGET (like the Listening switch): a click flips it
        before the worker answers, so a failed or refused write must revert it.
        """
        self._assert_main_thread()
        available = snapshot["autostart_available"]
        reason = snapshot["autostart_reason"] if available else AUTOSTART_UNAVAILABLE
        # A refused or failed write reverts the switch; say why (v1-03 minor 3).
        if snapshot["autostart_problem"]:
            reason = snapshot["autostart_problem"]
        if self._rendered.get("autostart_reason") != reason:
            self._rendered["autostart_reason"] = reason
            self._notice(self.autostart_reason_label, reason)
        wanted = 1 if snapshot["autostart_enabled"] else 0
        if self.autostart_switch.get() != wanted:
            if wanted:
                self.autostart_switch.select()
            else:
                self.autostart_switch.deselect()
        state = "normal" if available else "disabled"
        if self.autostart_switch.cget("state") != state:
            self.autostart_switch.configure(state=state)

    def _render_microphone(self, state):
        """(Re)build the picker's list only when the saved mic or the list changed.

        A repaint on every drain must NOT rebuild it: that would silently reset a
        half-made choice. The labels that are not device names map back to the
        setting they display, so a pick can never save a label as a device name.
        """
        self._assert_main_thread()
        self._set_mic_notice(self.mic_message)
        wanted = "disabled" if (bool(state["errors"]) or self.apply_running
                                or self.refreshing) else "normal"
        for widget in (self.mic_menu, self.mic_refresh_button):
            # Only on a change: an option menu redraws on every configure (:225-230)
            # and an idle drain must stay free.
            if widget.cget("state") != wanted:
                widget.configure(state=wanted)
        if self.mic_names is None:
            return
        saved = state["mic_device"]
        names = list(self.mic_names)
        key = (saved, tuple(names))
        if key == self._mic_key:
            return
        self._mic_key = key
        labels = [MIC_DEFAULT] + names
        self._mic_values = {MIC_DEFAULT: None, **{name: name for name in names}}
        selected = MIC_DEFAULT
        if isinstance(saved, str) and saved not in names:
            selected = MIC_NOT_CONNECTED.format(name=saved)
            labels.append(selected)
            self._mic_values[selected] = saved
        elif isinstance(saved, str):
            selected = saved
        elif isinstance(saved, int) and not isinstance(saved, bool):
            selected = MIC_LEGACY.format(index=saved)
            labels.append(selected)
            self._mic_values[selected] = saved
        self.mic_menu.configure(values=labels)
        self.mic_menu.set(selected)

    def _set_mic_notice(self, text):
        if text == self._mic_notice:
            return
        self._mic_notice = text
        self._notice(self.mic_notice_label, text)

    def _mic_choice(self):
        """The setting the picker's shown label means (a label is display only)."""
        self._assert_main_thread()
        label = self.mic_menu.get()
        return self._mic_values.get(label, label)

    def _on_mic_selected(self, label):
        """A dropdown pick applies at once, through the ONE apply path.

        A pick that changes nothing does nothing -- no write, no listener
        restart: the device already in use, or the "(not connected)" label that
        stands for the saved name. A pick while paused saves the file and the
        app stays paused, because `apply_settings` restarts only a run that was
        listening. The one exception is a broken settings file / a save already
        running: the shared guards in `mic_apply_clicked` refuse it, exactly as
        they refused the v1 Apply button.
        """
        self._assert_main_thread()
        choice = self._mic_values.get(label, label)
        state = self.controller.editor_state()
        if state["errors"] or self.apply_running or self.refreshing:
            return
        if choice == state["mic_device"]:
            return
        self.mic_apply_clicked()

    def mic_apply_clicked(self):
        """The Microphone section's Apply: save this choice via the one apply path."""
        self._assert_main_thread()
        state = self.controller.editor_state()
        if state["errors"] or self.apply_running or self.refreshing:
            return
        self._start_apply(list(state["commands"]), state,
                          mic_device=self._mic_choice(), closes_form=False)

    def refresh_microphones_clicked(self):
        """Refresh: re-read the device list on a worker thread, never on Tk.

        A microphone plugged in after start is only visible after PortAudio is
        re-initialized (listener.reinitialize_audio), a measured 57-262 ms, and
        the controller does that with the listener stopped (one apply path).
        """
        self._assert_main_thread()
        state = self.controller.editor_state()
        if self.refreshing or self.apply_running or state["errors"]:
            return
        self.refreshing = True
        self.mic_message = ""
        self._render_microphone(state)
        threading.Thread(target=self._refresh_worker, name=DEVICES_THREAD,
                         daemon=True).start()

    def _refresh_worker(self):
        """On DEVICES_THREAD: no Tk at all; the result goes through the queue."""
        try:
            names, message = self.controller.refresh_input_devices()
        except Exception as exc:               # noqa: BLE001 - shown in the tab
            names, message = None, MIC_UNREADABLE.format(exc)
        self.requests.put((REQUEST_DEVICES, names, message))

    def _finish_refresh(self, names, message):
        """On the main thread: adopt the new list and repaint the picker."""
        self._assert_main_thread()
        self.refreshing = False
        previous = self.mic_menu.get()     # a half-made pick survives a Refresh
        if names is not None:
            self.mic_names = list(names)
        self.mic_message = message or MIC_REFRESHED
        self._mic_key = None                   # the list may have changed
        self._paint_editor()
        if previous in self.mic_menu.cget("values"):
            self.mic_menu.set(previous)
        self._dirty = True

    def _render_status(self, snapshot):
        """The state itself: the header (orb/title) and the master switch."""
        self._assert_main_thread()
        # The status line moved into the header in v2; `status_text` stays the one
        # value every test compares with the controller's (L19).
        self._rendered["status"] = snapshot["status_text"]
        self._state = snapshot["state"]
        self._render_header(snapshot)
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
        # Gate 1 (v2-01): the master switch is disabled on an error; the
        # Activity tab's error banner carries the "Try again" retry (v2-02).
        # v3-38 (I67): and with 0 commands there is nothing to switch on.
        no_commands = bool(snapshot.get("no_commands"))
        state = ("disabled" if no_commands or snapshot["state"] == STATE_ERROR
                 else "normal")
        if self.listening_switch.cget("state") != state:
            self.listening_switch.configure(state=state)
        hint = NO_COMMANDS_SWITCH_HINT if no_commands else LISTENING_LABEL
        if self.listening_label.cget("text") != hint:
            self.listening_label.configure(text=hint)
        self._listening = snapshot["state"] == STATE_LISTENING
        self._render_last_start(snapshot)
        self._sync_animation()

    def _render_last_start(self, snapshot):
        """v3-31 (F3): the Start-listening button, with the header's guards.

        Offered only while paused with no last trigger (a trigger of its own
        replaces the empty card), and disabled exactly when the header switch
        is (an error state), so the two controls can never disagree.
        """
        self._assert_main_thread()
        # v3-38 (I67): with 0 commands the empty card offers the Commands tab,
        # never a switch that has nothing to start.
        no_commands = bool(snapshot.get("no_commands"))
        visible = (snapshot["last_trigger"] is None and not self._listening
                   and not no_commands)
        self._update_visible(self.last_start_button, visible)
        self._update_state(self.last_start_button,
                           snapshot["state"] == STATE_ERROR)
        link = getattr(self, "last_add_link", None)
        if link is not None:
            self._update_visible(
                link, snapshot["last_trigger"] is None and no_commands)

    def _render_theme(self):
        """Adopt the loaded settings' theme once; a LOST save reverts with a why.

        The first adoption (the saved theme arrives with the loaded settings) is
        silent; a change the file does not hold is never left applied without a
        message, which is what the audit's m4 measured.
        """
        self._assert_main_thread()
        if self.apply_running:
            return
        theme = self.controller.theme
        if theme is None:
            return
        if theme != self.current_theme:
            self.apply_theme(theme)
            if self._theme_loaded:
                self._render_theme_message(THEME_NOT_SAVED)
        self._theme_loaded = True

    def _render_header(self, snapshot):
        """The header: the mark E, the title and the subtitle (design .header)."""
        self._assert_main_thread()
        state = snapshot["state"]
        if snapshot.get("no_commands"):
            # v3-38 (I67): the header never says "Paused" with 0 commands.
            title = NO_COMMANDS_TITLE
        else:
            title = HEADER_TITLES.get(state, TITLE_PAUSED)
        if self._rendered.get("header_title") != title:
            self._rendered["header_title"] = title
            self.header_title.configure(text=title)
        subtitle = (NO_COMMANDS_SUBTITLE if snapshot.get("no_commands")
                    else self._header_subtitle(snapshot))
        if self._rendered.get("header_subtitle") != subtitle:
            self._rendered["header_subtitle"] = subtitle
            self.header_subtitle.configure(text=subtitle)

    def _header_subtitle(self, snapshot):
        """"<n> command(s) \u00b7 <mic>", paused with the same shape, or the error."""
        state = snapshot["state"]
        if snapshot.get("reconnecting"):
            # v3-23: the controller is polling for the microphone itself.
            return RECONNECT_WAITING
        if state == STATE_ERROR:
            return snapshot["message"] or snapshot["status_text"]
        if state != STATE_LISTENING:
            # v3-31 (F36): the paused copy keeps the count and the device the
            # listening copy shows, so the header never loses the context.
            count = self._count_commands(snapshot)
            suffix = "" if count == 1 else "s"
            return (f"{TITLE_PAUSED} \u00b7 {count} command{suffix} \u00b7 "
                    f"{self._mic_label(snapshot, MIC_DEFAULT)}")
        count = snapshot["command_count"]
        suffix = "" if count == 1 else "s"
        return (f"{count} command{suffix} \u00b7 "
                f"{self._mic_label(snapshot, MIC_DEFAULT_MIC)}")

    def _mic_label(self, snapshot, fallback=MIC_DEFAULT):
        """The device IN USE (design:374/497), from the loaded settings.

        After the v1-01b mic fallback (`mic_warning`) the device actually in use
        is the Windows default: naming the saved, missing one would be a lie.
        """
        if snapshot["mic_warning"]:
            return fallback
        device = self.controller.editor_state()["mic_device"]
        if device is None:
            return MIC_DEFAULT
        if isinstance(device, str):
            return mic_display_name(device)
        return MIC_LEGACY.format(index=device)

    # ---- the header mark and its listening animation (v3-05) --------------
    def _on_root_map(self, event):
        """A root <Map>: the window is no longer minimised; re-sync the mark."""
        self._assert_main_thread()
        if event.widget is not self.root or self._closed:
            return
        self._minimised = False
        self._sync_animation()

    def _on_root_unmap(self, event):
        """A root <Unmap>: withdraw is handled by _visible; iconic is a minimise."""
        self._assert_main_thread()
        if event.widget is not self.root or self._closed:
            return
        self._minimised = self.root.wm_state() == "iconic"
        self._sync_animation()

    def _bounce_active(self):
        """Visible, listening and not minimised -- the timer's own predicate.

        The reduced-motion SPI value is read ONCE per arm (in _sync_animation),
        never on every tick.
        """
        return (self._visible and self._listening and not self._closed
                and not self._minimised)

    def _sync_animation(self):
        """Arm the mark's bounce while visible + listening, else stop it.

        Hidden (withdrawn) carries _visible False; a minimise sets _minimised
        from the root's <Unmap>. Either way NO animation `after` job survives.
        A visible pause plays the bars -> V morph, then the still V; an error
        shows the still red V at once. A CTk root always has its own pending
        `after` job (AppearanceModeTracker), so the animation is tracked by its
        OWN id (measured).
        """
        self._assert_main_thread()
        if self._closed or self.mark_label is None:
            return
        motion = not reduced_motion()
        active = self._bounce_active() and motion
        if active:
            self._show_mark()
            if self._anim_mode == "reverse":
                self._cancel_animation()
            if self._anim_job is None:
                self._start_animation()
            return
        can_reverse = (motion and self._visible and not self._minimised
                       and not self._closed and self._state != STATE_ERROR)
        if can_reverse and self._anim_mode == "reverse":
            return                      # the reverse morph already runs
        if can_reverse and self._mark_kind == "on":
            self._start_reverse_morph()
            return
        self._cancel_animation()
        self._show_still()

    def _mark_pixel_size(self):
        """The frame's pixel side: the 42 px cell at the window's DPI scaling.

        CTkImage resizes its source to `size * widget scaling`, so a source
        drawn at exactly that size is a no-op resize at scaling > 1.0 (no blur).
        """
        self._assert_main_thread()
        try:
            scaling = ScalingTracker.get_window_scaling(self.root)
        except Exception:                  # noqa: BLE001 - no tracker entry
            scaling = 1.0
        return max(1, round(ORB_SIZE * scaling)), scaling

    def _mark_canvas(self):
        """(pixel side, mark size in canvas px); clears caches on a DPI change."""
        pixel, scaling = self._mark_pixel_size()
        if self._mark_scale != scaling:
            self._mark_stills = {}
            self._mark_loop = None
            self._mark_morph = None
            self._mark_unmorph = None
            self._mark_scale = scaling
        return pixel, MARK_SIZE * pixel / ORB_SIZE

    def _mark_photo(self, image):
        self._assert_main_thread()
        return _WindowImage(self.root, light_image=image, dark_image=image,
                            size=(ORB_SIZE, ORB_SIZE))

    def _still_image(self, kind):
        """The cached still mark for "off", "on" or "error"."""
        image = self._mark_stills.get(kind)
        if image is None:
            pixel, mark_px = self._mark_canvas()
            if kind == "error":
                colour, on = ui_theme.MARK_ERROR, False
            elif kind == "on":
                colour, on = ui_theme.MARK_ON, True
            else:
                colour, on = ui_theme.MARK_OFF, False
            image = self._mark_photo(
                icons.draw_mark(pixel, mark_px, colour,
                                icons.ON_STROKES if on else icons.OFF_STROKES))
            self._mark_stills[kind] = image
        return image

    def _loop_images(self):
        """36 pre-rendered frames: the bounce + halo, one 1.8 s period."""
        if self._mark_loop is None:
            pixel, mark_px = self._mark_canvas()
            frames = []
            half = ANIM_LOOP_FRAMES / 2
            for frame in range(ANIM_LOOP_FRAMES):
                strokes = []
                for stroke, offset in zip(icons.ON_STROKES, BAR_OFFSETS):
                    phase = ((frame - offset) % ANIM_LOOP_FRAMES) / half
                    value = 0.5 + 0.5 * math.cos(math.pi * phase)
                    strokes.append(icons.scaled_strokes(
                        (stroke,), BAR_MIN + (1 - BAR_MIN) * value)[0])
                progress = frame / ANIM_LOOP_FRAMES
                ease = 1 - (1 - progress) ** 3          # ease-out
                side = mark_px * (HALO_MIN + (HALO_MAX - HALO_MIN) * ease)
                halo = (side, side * 40 / HALO_REFERENCE,
                        max(1.0, 4 * pixel / HALO_REFERENCE),
                        HALO_ALPHA * (1 - ease))
                frames.append(self._mark_photo(icons.draw_mark(
                    pixel, mark_px, ui_theme.MARK_ON, tuple(strokes), halo)))
            self._mark_loop = frames
        return self._mark_loop

    def _morph_frames(self, start_strokes, end_strokes,
                      start_colour, end_colour):
        """9 frames from one stroke set to another, cubic-bezier eased."""
        pixel, mark_px = self._mark_canvas()
        frames = []
        for step in range(1, ANIM_MORPH_FRAMES + 1):
            amount = morph_ease(step / ANIM_MORPH_FRAMES)
            strokes = []
            for off, on in zip(start_strokes, end_strokes):
                start = icons.scaled_strokes((off,), 1)[0]
                end = icons.scaled_strokes((on,), 1)[0]
                strokes.append(tuple(
                    (a[0] + (b[0] - a[0]) * amount,
                     a[1] + (b[1] - a[1]) * amount)
                    for a, b in zip(start, end)))
            colour = icons.blend(start_colour, end_colour, amount)
            frames.append(self._mark_photo(icons.draw_mark(
                pixel, mark_px, colour, tuple(strokes))))
        return frames

    def _morph_images(self):
        """9 pre-rendered frames: the OFF V morphing into the ON bars."""
        if self._mark_morph is None:
            self._mark_morph = self._morph_frames(
                icons.OFF_STROKES, icons.ON_STROKES,
                ui_theme.MARK_OFF, ui_theme.MARK_ON)
        return self._mark_morph

    def _unmorph_images(self):
        """9 pre-rendered frames: the ON bars morphing back to the OFF V."""
        if self._mark_unmorph is None:
            self._mark_unmorph = self._morph_frames(
                icons.ON_STROKES, icons.OFF_STROKES,
                ui_theme.MARK_ON, ui_theme.MARK_OFF)
        return self._mark_unmorph

    def _start_animation(self):
        """Arm the forward morph. Cancel any pending job FIRST: a direct second
        call (or a future caller that forgets `_anim_job is None`) must never
        leave two chains armed, exactly like `_start_reverse_morph`.
        """
        self._assert_main_thread()
        job, self._anim_job = self._anim_job, None
        if job is not None:
            try:
                self.root.after_cancel(job)
            except Exception:           # noqa: BLE001 - the job already ran
                pass
        self._anim_frames = self._morph_images()
        self._anim_mode = "forward"
        self._anim_index = 0
        self._set_mark_image(self._anim_frames[0], "on")
        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)

    def _start_reverse_morph(self):
        """Pause: morph the bars back to the V, then show the still V.

        Cancel the pending forward job FIRST: overwriting `_anim_job` would
        leave that chain armed, so a later hide() would keep a timer.
        """
        self._assert_main_thread()
        job, self._anim_job = self._anim_job, None
        if job is not None:
            try:
                self.root.after_cancel(job)
            except Exception:           # noqa: BLE001 - the job already ran
                pass
        self._anim_frames = self._unmorph_images()
        self._anim_mode = "reverse"
        self._anim_index = 0
        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)

    def anim_tick(self):
        """One animation frame (plain method: a test calls it, no Tk loop needed)."""
        self._assert_main_thread()
        # Cancel the job this call replaces, so a manual tick can never stack a
        # second chain; >=1 job at most (L59).
        pending, self._anim_job = self._anim_job, None
        if pending is not None:
            try:
                self.root.after_cancel(pending)
            except Exception:               # noqa: BLE001 - this call IS that job
                pass
        if self._anim_mode == "reverse":
            self._reverse_tick()
            return
        if not self._bounce_active():
            # _sync_animation starts the reverse morph when paused visible.
            self._sync_animation()
            return
        self._anim_index += 1
        if self._anim_index >= len(self._anim_frames):
            self._anim_frames = self._loop_images()
            self._anim_mode = "loop"
            self._anim_index = 0
        self._set_mark_image(self._anim_frames[self._anim_index], "on")
        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)

    def _reverse_tick(self):
        """One frame of the bars -> V morph; the last frame is the still V."""
        self._assert_main_thread()
        if (not self._visible or self._minimised or self._closed
                or self._anim_index >= len(self._anim_frames)):
            self._cancel_animation()
            self._show_still()
            return
        self._set_mark_image(self._anim_frames[self._anim_index], "on")
        self._anim_index += 1
        if self._anim_index >= len(self._anim_frames):
            self._cancel_animation()
            self._show_still()
            return
        self._anim_job = self.root.after(ANIM_MS, self.anim_tick)

    def _cancel_animation(self):
        self._assert_main_thread()
        job, self._anim_job = self._anim_job, None
        if job is not None:
            try:
                self.root.after_cancel(job)
            except Exception:               # noqa: BLE001 - the job already ran
                pass
        self._anim_frames = None
        self._anim_index = 0
        self._anim_mode = None

    def _show_still(self):
        """The state's still mark: green bars (on), grey V or red V (error)."""
        if self._state == STATE_ERROR:
            kind = "error"
        elif self._listening:
            kind = "on"
        else:
            kind = "off"
        self._set_mark_image(self._still_image(kind), kind)

    def _show_mark(self):
        """While animating, keep the current frame (do not restart the morph)."""
        if self._anim_frames is not None:
            return
        self._show_still()

    def _set_mark_image(self, image, kind):
        if self._mark_image is not image:
            self._mark_image = image
            self.mark_label.configure(image=image)
        self._mark_kind = kind

    # ---- the Activity tab's four blocks (v2-02) ---------------------------
    def _render_banners(self, snapshot):
        """Rebuild the banner stack only when a banner appears or changes."""
        self._assert_main_thread()
        specs = self._banner_specs(snapshot)
        key = tuple((spec["kind"], spec["text"], spec["retry"],
                     spec["dismiss"], spec.get("install", False),
                     spec.get("update", False))
                    for spec in specs)
        if key == self.banner_key:
            return
        self.banner_key = key
        self.banners = []                      # drop the old widgets FIRST
        self._clear(self.banners_frame)
        if not specs:
            self.banners_frame.grid_remove()   # no gap above LAST TRIGGER
            return
        self.banners_frame.grid()
        for row, spec in enumerate(specs):
            self.banners.append(self._build_banner(spec, row))
        # v3-34 (F5): a banner's Try again/Update button takes focus too.
        self.focus_rings.register_tree(self.banners_frame)

    def _banner_specs(self, snapshot):
        """What the Activity tab must warn about, from the controller's state."""
        specs = []
        update = snapshot.get("update") or {}
        update_status = update.get("status")
        latest = update.get("latest_version")
        if (update_status in ("available", "downloading", "installing")
                and latest != self._update_dismissed):
            version = self._version_tag(latest)
            if update_status == "available":
                text = UPDATE_AVAILABLE.format(version=version)
            elif update_status == "downloading":
                progress = update.get("progress")
                if progress is None:
                    text = UPDATE_DOWNLOADING.format(version=version)
                else:
                    percent = int(round(max(0.0, min(1.0, progress)) * 100))
                    text = UPDATE_DOWNLOADING_PCT.format(version=version,
                                                         percent=percent)
            else:
                text = UPDATE_INSTALLING
            specs.append({"kind": "ok", "text": text, "retry": False,
                          "dismiss": update_status == "available",
                          "install": (update_status == "available"
                                      and bool(update.get("can_install"))),
                          "update": True})
        if snapshot["state"] == STATE_ERROR:
            # While the automatic retry poll runs, the banner says so instead
            # of implying the user must act; "Try again" stays (v3-23).
            if snapshot.get("reconnecting"):
                message = RECONNECT_WAITING
            else:
                message = snapshot["message"] or snapshot["status_text"]
            specs.append({"kind": "bad",
                          "text": f"{LISTENING_STOPPED} {message}",
                          "retry": True, "dismiss": False})
        mic = snapshot["mic_warning"]
        if mic and not snapshot["mic_warning_dismissed"]:
            specs.append({"kind": "warn", "text": mic,
                          "retry": False, "dismiss": True})
        for warning in snapshot["warnings"]:
            if warning == mic:
                continue                       # the mic banner carries it
            specs.append({"kind": "warn", "text": warning,
                          "retry": False, "dismiss": False})
        return specs

    def _build_banner(self, spec, row):
        """One design .banner: tinted box, icon, text and an optional action."""
        self._assert_main_thread()
        error = spec["kind"] == "bad"
        banner = ctk.CTkFrame(
            self.banners_frame, fg_color=ui_theme.BANNER_BG[spec["kind"]],
            corner_radius=ui_theme.RADIUS, border_width=1,
            border_color=ui_theme.BANNER_BORDER[spec["kind"]])
        banner.grid(row=row, column=0, sticky="ew", pady=(0, 10))
        banner.grid_columnconfigure(1, weight=1)
        icon = None
        if spec["kind"] == "ok":
            text, badge, icon_text = "", ui_theme.OK, "#ffffff"
            icon = self._icon_image("check", "#ffffff", size=11)
        elif error:
            text, badge, icon_text = "!", ui_theme.BAD, "#ffffff"
        else:
            text, badge, icon_text = "!", ui_theme.WARN, "#1a1a1a"
        ctk.CTkLabel(banner, text=text, image=icon, width=16, height=16,
                     corner_radius=8,
                     fg_color=badge, text_color=icon_text,
                     font=ui_theme.font(11, "bold")).grid(
            row=0, column=0, sticky="n", padx=(10, 8), pady=10)
        label = ctk.CTkLabel(banner, text=spec["text"], anchor="w",
                             justify="left", wraplength=300,
                             font=ui_theme.font(12), text_color=ui_theme.TEXT)
        label.grid(row=0, column=1, sticky="ew", pady=10)
        retry = dismiss = install = None
        if spec.get("install"):
            install = ctk.CTkButton(
                banner, text=UPDATE_ACTION, width=64, height=20,
                corner_radius=5, fg_color=ui_theme.PRIMARY,
                hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
                border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
                command=self.install_update_clicked)
            install.grid(row=0, column=2, sticky="e", padx=(4, 4), pady=10)
        if spec["retry"]:
            retry = ctk.CTkButton(
                banner, text=TRY_AGAIN, width=64, height=20, corner_radius=5,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                text_color=ui_theme.ACCENT_TEXT, border_width=0,
                font=ui_theme.font(ui_theme.FONT_LABEL),
                command=self.try_again_clicked)
            retry.grid(row=0, column=2, sticky="e", padx=(4, 10), pady=10)
        if spec["dismiss"]:
            dismiss = ctk.CTkButton(
                banner, text="", image=self._icon_image("close",
                                                         ui_theme.MUTED),
                width=20, height=20, corner_radius=5,
                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
                command=(self.dismiss_update_clicked
                         if spec.get("update")
                         else self.dismiss_mic_warning_clicked))
            dismiss.grid(row=0, column=3 if install is not None else 2,
                         sticky="ne", padx=(4, 6), pady=6)
            widgets.Tooltip(dismiss, DISMISS_TOOLTIP)
        return {"kind": spec["kind"], "frame": banner, "label": label,
                "retry": retry, "dismiss": dismiss, "install": install}

    def _render_last(self, snapshot):
        """The Last-trigger card: phrase, keycaps, pressed-at, the big %."""
        self._assert_main_thread()
        last = snapshot["last_trigger"]
        self._last_trigger = last
        key = None if last is None else (last.get("phrase"), last.get("hotkey"),
                                         last.get("confidence"),
                                         last.get("time"),
                                         last.get("action_type", "hotkey"),
                                         last.get("action_label", ""))
        # v3-31 (F3/F21): the EMPTY card's copy follows the state and the
        # commands, so it joins the cache key (a state or phrase change must
        # repaint it); an existing trigger keeps its own key.
        empty = None if last is not None else (self._listening,
                                               self._last_empty_text(snapshot))
        if (empty, key) == self._rendered.get("last"):
            return
        self._rendered["last"] = (empty, key)
        if last is None:
            self.last_detail.grid_remove()
            self.last_empty_label.grid()
            self.last_empty_label.configure(text=empty[1])
            self._rendered["age"] = ""
            self.last_age_label.configure(text="")
            return
        self.last_empty_label.grid_remove()
        self.last_detail.grid()
        self.last_phrase_label.configure(text=last["phrase"])
        confidence = last.get("confidence")
        self.last_pct_label.configure(
            text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
        moment = last.get("time")
        self.last_time_label.configure(
            text="" if moment is None else "pressed at " + self._clock(moment))
        self._set_keycaps(last.get("hotkey"),
                          last.get("action_type", "hotkey"),
                          last.get("action_label", ""))
        self._render_age()

    def _last_empty_text(self, snapshot):
        """The empty Last-trigger copy for the CURRENT state (v3-31, F3/F21).

        Paused: the app says it is paused. Listening: the invitation names up to
        three ENABLED phrases (then an ellipsis); with none enabled the old
        invitation stays. A trigger already shown is never touched.
        """
        self._assert_main_thread()
        if snapshot.get("no_commands"):
            return ACTIVITY_NO_COMMANDS
        if not self._listening:
            return LAST_PAUSED
        phrases = [row["phrase"] for row in snapshot["commands"]
                   if row["enabled"]]
        if not phrases:
            phrases = [command.phrase
                       for command in self.controller.editor_state()["commands"]
                       if command.enabled]
        if not phrases:
            return LAST_EMPTY
        shown = ["\u201c" + phrase + "\u201d"
                 for phrase in phrases[:LAST_PHRASES_MAX]]
        if len(shown) == 1:
            listed = shown[0]
        else:
            listed = ", ".join(shown[:-1]) + " or " + shown[-1]
        if len(phrases) > LAST_PHRASES_MAX:
            # the ellipsis takes the sentence's place: 'Say "a", "b" or "c"…'
            return LAST_PHRASES.format(phrases=listed + "\u2026", stop="")
        return LAST_PHRASES.format(phrases=listed, stop=".")

    def _set_keycaps(self, hotkey, action_type="hotkey", action_label=""):
        """Draw the trigger once per hotkey/action (rebuilt only on a change).

        A hotkey trigger keeps the keycaps; a non-hotkey one has no keycaps, so
        its action label is shown instead (v3-16).
        """
        self._assert_main_thread()
        cache_key = (action_type, hotkey, action_label)
        if cache_key == self._keys_hotkey:
            return
        self._keys_hotkey = cache_key
        self._clear(self.keys_holder)
        if action_type == actions.ACTION_HOTKEY:
            if hotkey:
                self.keys_frame = widgets.keycaps(self.keys_holder, hotkey)
                self.keys_frame.grid(row=0, column=0, sticky="w")
            else:
                self.keys_frame = None
        else:
            text = action_label or hotkey or ""
            if text:
                self.keys_frame = ctk.CTkLabel(
                    self.keys_holder, text=text, anchor="w",
                    font=ui_theme.font(ui_theme.FONT_SUB),
                    text_color=ui_theme.ACCENT_TEXT)
                self.keys_frame.grid(row=0, column=0, sticky="w")
            else:
                self.keys_frame = None

    def _render_age(self):
        """The age hint; repainted only when its text changes (at most 1/s)."""
        self._assert_main_thread()
        last = self._last_trigger
        if last is None or last.get("time") is None:
            text = ""
        else:
            text = self._age_text(time.time() - last["time"])
        if text == self._rendered.get("age"):
            return
        self._rendered["age"] = text
        self.last_age_label.configure(text=text)

    @staticmethod
    def _age_text(seconds):
        """The design's age hint: just now / N s ago / N min ago."""
        age = max(0, round(seconds))
        if age < 5:
            return "just now"
        if age < 60:
            return f"{age} s ago"
        return f"{age // 60} min ago"

    def _render_mic_card(self, snapshot):
        """The device in use (the same label the header's subtitle shows)."""
        self._assert_main_thread()
        name = self._mic_label(snapshot)
        if name == self._rendered.get("mic_name"):
            return
        self._rendered["mic_name"] = name
        self.mic_name_label.configure(text=name)

    def _render_level(self):
        """Poll the controller's LATEST level (a plain attribute, no snapshot).

        Called from drain while the Activity tab is on screen, so up to 10 times
        a second: one smoothed `set()` and one label, never a whole _render
        (measured 47.6 ms). `self._listening` is the state the last render showed.
        """
        self._assert_main_thread()
        self._render_meter("level", self.level_bar, self.level_db_label)

    def _render_settings_level(self):
        """The Settings tab's meter: the same data, its OWN cache key.

        A shared key would keep this copy at 0 whenever the Activity copy had
        already drawn that level; `level:settings` is polled only while the
        Settings tab is visible (drain does that), so a hidden tab costs zero
        polls.
        """
        self._assert_main_thread()
        self._render_meter("level:settings", self.settings_level_bar,
                           self.settings_level_db_label)

    def _render_meter(self, cache_key, bar, label):
        """Draw one meter pair, smoothed: fast rise, slow fall (cached).

        The controller hands over the LATEST 0.1 s level (up to 10/s). The bar
        jumps at once to a HIGHER level and decays toward a lower one with
        `METER_TAU` per elapsed second, snapping when the gap is below
        `METER_SNAP`; on the existing 100 ms drain that settles in ~0.4 s, so no
        faster timer chain exists while a meter is visible and none otherwise.
        The cache key is the DRAWN value, so each step of a fall repaints and a
        settled meter costs one dict lookup. Not listening draws "off" at once
        and forgets the drawn level.
        """
        self._assert_main_thread()
        target = self.controller.level if self._listening else None
        now = _meter_clock()
        state = self._meter_state.setdefault(cache_key, {"level": 0.0, "time": now})
        if target is None:
            level = None
            state["level"] = 0.0
        elif target >= state["level"]:
            level = target                 # fast rise: no delay at all
            state["level"] = level
        else:
            elapsed = now - state["time"]
            gap = state["level"] - target
            level = target + gap * math.exp(-max(0.0, elapsed) / METER_TAU)
            if level - target < METER_SNAP:
                level = target
            state["level"] = level
        state["time"] = now
        # v3-31 (F9): an off meter must show NO coloured fill, and "off" is
        # `level is None` -- which is ALSO listening-with-no-chunk yet, so the
        # colour keys on `_listening` and that joins the cache key.
        key = (None, self._listening) if level is None else round(level, 4)
        if key == self._rendered.get(cache_key):
            return
        self._rendered[cache_key] = key
        if level is None:
            bar.set(0)
            bar.configure(progress_color=(ui_theme.OK if self._listening
                                          else ui_theme.SURFACE_2))
            label.configure(text=LEVEL_OFF)
            return
        bar.set(level)
        bar.configure(
            progress_color=ui_theme.WARN if level > LEVEL_HOT else ui_theme.OK)
        label.configure(text=self._level_db(level))

    @staticmethod
    def _level_db(level):
        """0..1 RMS as decibels; the design's en dash for a silent chunk."""
        if level <= 0:
            return "\u2013"
        return f"{max(-96, round(20 * math.log10(level)))} dB"

    def _render_recent(self, history):
        """The Recent card: up to 20 rows, created once and UPDATED in place."""
        self._assert_main_thread()
        entries = list(history)[-HISTORY_ROWS:][::-1]        # newest first
        key = tuple((entry["time"], entry["phrase"], entry["confidence"],
                     entry["outcome"], entry.get("hotkey"),
                     entry.get("action_type", "hotkey"),
                     entry.get("action_label", ""),
                     self._recent_threshold(entry))
                    for entry in entries)
        if key == self._rendered.get("recent"):
            return
        self._rendered["recent"] = key
        for index, entry in enumerate(entries):
            self._update_recent_row(self._recent_row(index), entry)
        for row in self.recent_rows[len(entries):]:
            row["frame"].grid_remove()
        if entries:
            self.recent_empty.grid_remove()
        else:
            self.recent_empty.grid()
        # v3-33 (F32): nothing to clear on an empty list, so no active button.
        self._update_visible(self.clear_button, bool(entries))

    def _recent_row(self, index):
        """The row widget at `index`, built ONCE and then reused."""
        while len(self.recent_rows) <= index:
            self.recent_rows.append(self._build_recent_row(len(self.recent_rows)))
        return self.recent_rows[index]

    def _build_recent_row(self, index):
        """One plain-Tk row: 1 frame + 3 labels + 1 chip canvas (v3-03).

        The same geometry as the CTk row it replaces: a 28 px label with 7 px
        pady, so the frame is exactly as tall (scaled the way CTk scales:
        scaling_base_class.py:65; a CTkFont's scaled tuple, ctk_font.py:60-62).
        `grid_propagate(False)` keeps that height while the plain labels are
        shorter than a CTkLabel (whose canvas adds the empty 28 px box).
        """
        scale = ScalingTracker.get_widget_scaling(self.recent_frame)
        surface = self._recent_colour(ui_theme.SURFACE)
        height = (int(RECENT_LABEL_HEIGHT * scale)
                  + 2 * int(RECENT_ROW_PAD * scale))
        frame = tkinter.Frame(self.recent_frame, bg=surface, height=height,
                              borderwidth=0, highlightthickness=0)
        frame.grid(row=index, column=0, sticky="ew")
        frame.grid_propagate(False)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(
            0, minsize=int(RECENT_TIME_WIDTH * scale)
            + int(8 * scale))
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(
            2, minsize=int(RECENT_CONF_WIDTH * scale)
            + int(10 * scale))
        normal = ui_theme.font().create_scaled_tuple(scale)
        small = ui_theme.font(ui_theme.FONT_LABEL).create_scaled_tuple(scale)
        faint, text, muted = (self._recent_colour(ui_theme.FAINT),
                              self._recent_colour(ui_theme.TEXT),
                              self._recent_colour(ui_theme.MUTED))
        row = {"frame": frame,
               "time": tkinter.Label(frame, text="", anchor="w", bg=surface,
                                     fg=faint, font=small, borderwidth=0,
                                     highlightthickness=0),
               "phrase": tkinter.Label(frame, text="", anchor="w", bg=surface,
                                       fg=text, font=normal, borderwidth=0,
                                       highlightthickness=0),
               "confidence": tkinter.Label(frame, text="", anchor="e",
                                           bg=surface, fg=muted, font=small,
                                           borderwidth=0,
                                           highlightthickness=0),
               "chip": widgets.Chip(frame),
               "token": None,
               "entry": None,
               "link": False}
        row["time"].grid(row=0, column=0, sticky="w",
                         padx=(int(8 * scale), 0))
        row["phrase"].grid(row=0, column=1, sticky="w",
                           padx=(int(10 * scale), int(6 * scale)))
        row["confidence"].grid(row=0, column=2, sticky="e",
                               padx=(0, int(10 * scale)))
        row["chip"].canvas.grid(row=0, column=3, sticky="e",
                                padx=(0, int(8 * scale)))
        return row

    @staticmethod
    def _recent_colour(colour, mode=None):
        """The real colour a `(light, dark)` token takes in `mode`."""
        if not isinstance(colour, (tuple, list)):
            return colour
        mode = str(mode or ctk.get_appearance_mode()).lower()
        return colour[0] if mode == "light" else colour[1]

    def _recent_appearance(self, mode_string):
        """AppearanceModeTracker callback: recolour the plain-Tk Recent rows.

        ONE callback for the whole list (registered in `_build_status`), so the
        rows add no observer each; plain Tk widgets get no callback of their own
        (appearance_mode_base_class.py:25-27). A "system" flip calls this too.
        """
        self._assert_main_thread()
        surface = self._recent_colour(ui_theme.SURFACE, mode_string)
        faint = self._recent_colour(ui_theme.FAINT, mode_string)
        text = self._recent_colour(ui_theme.TEXT, mode_string)
        muted = self._recent_colour(ui_theme.MUTED, mode_string)
        for row in self.recent_rows:
            row["frame"].configure(bg=surface)
            row["time"].configure(bg=surface, fg=faint)
            row["phrase"].configure(
                bg=surface, fg=text if row["token"] == "ok" else muted)
            row["confidence"].configure(bg=surface, fg=muted)
            row["chip"].recolour(row["token"] or "ok", surface)

    def _forget_recent_appearance(self, event=None):
        """Unregister the list's one appearance callback (destroy path)."""
        if event is not None and event.widget is not self.recent_frame:
            return
        AppearanceModeTracker.remove(self._recent_appearance_callback)
        self._recent_appearance_callback = None

    def _update_recent_row(self, row, entry):
        """Give one reused row this entry's four cells (no widget is created)."""
        self._assert_main_thread()
        token, chip_text = self._row_outcome(entry)
        # v3-35 (F22): a low-confidence row names ITS command's threshold and
        # opens that command's editor; a deleted command keeps today's chip.
        index = None
        if token == "bad" and entry["confidence"] is not None:
            match = self._recent_command(entry["phrase"])
            if match is not None:
                index, command = match
                chip_text = LOW_CONFIDENCE_CHIP.format(
                    percent=round(entry["confidence"] * 100),
                    threshold=round(command.min_confidence * 100))
        surface = self._recent_colour(ui_theme.SURFACE)
        row["frame"].grid()
        row["time"].configure(text=self._clock(entry["time"]))
        row["phrase"].configure(
            text=self._ellipsis(entry["phrase"]),
            fg=self._recent_colour(ui_theme.TEXT if token == "ok"
                                   else ui_theme.MUTED))
        confidence = entry["confidence"]
        row["confidence"].configure(
            text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
        row["token"] = token
        row["entry"] = entry
        row["chip"].configure(text=chip_text, token=token, surface=surface)
        self._set_recent_link(row, index)

    def _recent_command(self, phrase):
        """(index, command) the row's phrase names, or None (never raises).

        The editor's own command list, so an index clicked from a row is the
        index `edit_command_clicked` expects (the running listener's copy is a
        different shape and may be empty while paused).
        """
        wanted = str(phrase or "").strip().lower()
        if not wanted:
            return None
        for index, command in enumerate(
                self.controller.editor_state()["commands"]):
            phrases = [command.phrase]
            phrases.extend(getattr(command, "aliases", ()) or ())
            if any(str(name).strip().lower() == wanted
                   for name in phrases if name):
                return index, command
        return None

    def _recent_threshold(self, entry):
        """The matching command's threshold, part of the render key (F22)."""
        match = self._recent_command(entry["phrase"])
        return None if match is None else match[1].min_confidence

    def _set_recent_link(self, row, index):
        """Make a row clickable only while its command exists (F22).

        Rows are reused in place, so a row that switches to a fired or a
        deleted command must lose the binding AND the hand cursor.
        """
        self._assert_main_thread()
        clickable = index is not None
        if bool(row.get("link")) == clickable:
            return
        row["link"] = clickable
        parts = (row["frame"], row["time"], row["phrase"], row["confidence"],
                 row["chip"].canvas)
        for widget in parts:
            if clickable:
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>",
                            lambda event, target=row:
                            self._recent_row_clicked(target))
            else:
                widget.configure(cursor="")
                widget.unbind("<Button-1>")

    def _recent_row_clicked(self, row):
        """A clickable Recent row: open that command's editor (F22)."""
        self._assert_main_thread()
        entry = row.get("entry")
        match = None if entry is None else self._recent_command(entry["phrase"])
        if match is None:
            return
        self.show_commands_tab()
        self.edit_command_clicked(match[0])

    @staticmethod
    def _row_outcome(entry):
        """(token, chip text) for one history row (design .chip.*)."""
        outcome = str(entry["outcome"])
        if outcome == "fired":
            if entry.get("action_type", "hotkey") != actions.ACTION_HOTKEY:
                return "ok", (entry.get("action_label")
                              or entry.get("hotkey") or "")
            keys = "+".join(widgets.hotkey_label(entry.get("hotkey") or ""))
            return "ok", ("Pressed " + keys).rstrip()
        if outcome.endswith("cooldown"):
            return "warn", "Cooldown"
        return "bad", "Low confidence"

    @staticmethod
    def _ellipsis(text, limit=RECENT_PHRASE_MAX):
        """The design's text-overflow: ellipsis for one line of text."""
        text = str(text)
        return text if len(text) <= limit else text[:limit - 1] + "\u2026"

    # ---- the Activity tab's actions ---------------------------------------
    def clear_recent_clicked(self):
        """The Recent card's Clear link: empty the controller's history."""
        self._assert_main_thread()
        self.controller.clear_history()

    def dismiss_mic_warning_clicked(self):
        """The microphone banner's dismiss: hidden until the next start."""
        self._assert_main_thread()
        self.controller.dismiss_mic_warning()

    def try_again_clicked(self):
        """The error banner's Try again: start on a worker, never on Tk (L31)."""
        self._assert_main_thread()
        threading.Thread(target=self._retry_worker, name=TOGGLE_THREAD,
                         daemon=True).start()

    def _retry_worker(self):
        """On TOGGLE_THREAD: a start may join a model load; Tk must not wait."""
        try:
            self.controller.start_listener()
        finally:
            self.request(REQUEST_REFRESH)   # paint the outcome, even after an error

    @staticmethod
    def _label(master, text, colour=None):
        return ctk.CTkLabel(master, text=text, anchor="w",
                            text_color=colour if colour is not None else None)

    @staticmethod
    def _clear(frame):
        """Destroy a frame's children and finalize their Tk objects HERE (L22).

        Every CTkLabel/button owns a CTkFont whose cycle is freed only by the
        cyclic collector, and `tkinter.font.Font.__del__` calls "font delete" on
        whatever thread collects it (font.py:121). A worker's next allocation can
        be that thread (measured: an apply's settings.save() blocked in that call
        and starved the listener), so the window collects its own Tk garbage
        while it still is the main thread.
        """
        while True:
            children = frame.winfo_children()
            if not children:
                break
            children.pop().destroy()       # no loop variable keeps the last one
        gc.collect()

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

    def _on_autostart_switch(self):
        """A click: the registry write runs on a worker, never on the Tk thread."""
        self._assert_main_thread()
        wanted = bool(self.autostart_switch.get())
        threading.Thread(target=self._write_autostart, args=(wanted,),
                         name=AUTOSTART_THREAD, daemon=True).start()

    def _write_autostart(self, wanted):
        """On AUTOSTART_THREAD: no Tk; the result is painted by drain()."""
        try:
            self.controller.set_autostart(wanted)
        finally:
            self.request(REQUEST_REFRESH)     # paint the REAL state, even on failure

    # ---- the appearance (v2-01) -------------------------------------------
    def _on_theme_selected(self, value):
        """The Settings tab's Dark/Light/System control: apply live, then save.

        A pick that cannot be saved is put back to the stored theme with the
        reason shown: the appearance never claims more than the file holds
        (audit m4).
        """
        self._assert_main_thread()
        theme = THEME_VALUES.get(value, settings.DEFAULT_THEME)
        self.apply_theme(theme)
        self.controller.ensure_editor_ready()   # the commands a save must keep
        state = self.controller.editor_state()
        if state["errors"]:
            reason = THEME_BROKEN_SETTINGS
        elif self.apply_running:
            reason = THEME_SAVE_RUNNING
        elif state["version"] is None:
            reason = THEME_NOT_LOADED
        else:
            reason = None
        if reason is not None:
            # Never save over a broken file (the settings.py rule) and never
            # interleave a second save (L32): go back to what the file holds.
            self.apply_theme(self.controller.theme or settings.DEFAULT_THEME)
            self._render_theme_message(reason)
            return
        self._render_theme_message("")
        self._start_apply(list(state["commands"]), dict(state, theme=theme),
                          closes_form=False)

    def _render_theme_message(self, message):
        self._assert_main_thread()
        if self.theme_message == message:
            return
        self.theme_message = message
        self._notice(self.theme_notice_label, message)

    # ---- sound on trigger (v2-04) -----------------------------------------
    def _on_sound_switch(self):
        """The Sound on trigger switch: saved through the ONE apply path.

        Like the theme: a pick that cannot be saved is put back to the stored
        value with the reason shown, so the switch never claims a setting the
        file does not hold (v2-01 audit m4).
        """
        self._assert_main_thread()
        wanted = bool(self.sound_switch.get())
        self.controller.ensure_settings_ready()   # the commands a save must keep
        state = self.controller.editor_state()
        if state["errors"]:
            reason = SOUND_BROKEN_SETTINGS
        elif self.apply_running:
            reason = SOUND_SAVE_RUNNING
        elif state["version"] is None:
            reason = SOUND_NOT_LOADED
        else:
            reason = None
        if reason is not None:
            # Never save over a broken file and never interleave a second save.
            self._render_sound(state)
            self._render_sound_message(reason)
            return
        self._sound_requested = wanted
        self._render_sound_message("")
        self._start_apply(list(state["commands"]),
                          dict(state, sound_on_trigger=wanted),
                          closes_form=False)

    def _render_sound(self, state):
        """The switch follows the saved value; a LOST save reverts with a why."""
        self._assert_main_thread()
        if self.apply_running:
            return                     # the worker still owns this value
        if self._sound_requested is not None:
            requested, self._sound_requested = self._sound_requested, None
            if requested != bool(state["sound_on_trigger"]):
                self._render_sound_message(SOUND_NOT_SAVED)
            else:
                self._render_sound_message("")
        # v2-07: a Test press that could not play explains itself in this row.
        # The `vcv-sound` thread only assigns it; reading and clearing it here
        # costs no poll (every repaint calls this).
        if self.controller.sound_test_error is not None:
            failure = self.controller.sound_test_error
            self.controller.sound_test_error = None
            self._render_sound_message(failure)
        wanted = 1 if state["sound_on_trigger"] else 0
        if self.sound_switch.get() != wanted:
            if wanted:
                self.sound_switch.select()
            else:
                self.sound_switch.deselect()

    def _on_sound_test(self):
        """The Test button: play the cue once on the controller's thread.

        Nothing is saved and nothing is read: it works with the switch on or
        off. `test_sound()` starts the `vcv-sound` thread, so this returns at
        once and Tk never waits for the blocking SND_MEMORY call.
        """
        self._assert_main_thread()
        self._render_sound_message("")
        self.controller.test_sound()

    def _render_sound_message(self, message):
        self._assert_main_thread()
        if self.sound_message == message:
            return
        self.sound_message = message
        self._notice(self.sound_notice_label, message)

    # ---- pause / resume hotkey (v3-13) -------------------------------------
    def _on_pause_hotkey_save(self):
        """The row's Save: the typed value, validated then saved via _start_apply."""
        self._assert_main_thread()
        self._save_pause_hotkey(self.pause_hotkey_var.get().strip())

    def _on_pause_hotkey_clear(self):
        """The row's Clear: save "" (off); the entry shows it even while focused."""
        self._assert_main_thread()
        self._save_pause_hotkey("")

    def _save_pause_hotkey(self, wanted):
        """Validate and save one pause hotkey through the ONE apply path.

        Invalid text never reaches the file: the REAL settings rule's own
        sentence is shown in ui_theme.BAD_TEXT. The same guards as the sound switch
        (broken file, a save already running, settings still loading) keep the
        serialised writes and never write over a broken file.
        """
        self._assert_main_thread()
        problem = settings.validate_pause_hotkey(wanted)
        if problem is not None:
            self._pause_hotkey_input_error = True
            self._render_pause_hotkey_message(problem, ui_theme.BAD_TEXT)
            return
        self.controller.ensure_settings_ready()   # the commands a save must keep
        state = self.controller.editor_state()
        if state["errors"]:
            reason = PAUSE_BROKEN_SETTINGS
        elif self.apply_running:
            reason = PAUSE_SAVE_RUNNING
        elif state["version"] is None:
            reason = PAUSE_NOT_LOADED
        else:
            reason = None
        if reason is not None:
            self._pause_hotkey_input_error = False
            self._render_pause_hotkey_message(reason, ui_theme.BAD_TEXT)
            return
        self._pause_hotkey_input_error = False
        self._pause_hotkey_requested = wanted
        self.pause_hotkey_var.set(wanted)   # Clear shows it even while focused
        self._render_pause_hotkey_message("", MUTED)
        self._start_apply(list(state["commands"]),
                          dict(state, pause_hotkey=wanted),
                          closes_form=False)

    def _render_pause_hotkey(self, state):
        """The entry follows the saved value; a lost save and a refusal explain.

        Runs on every drain, so it reconfigures only on a change: the label
        caches its text AND colour, and the entry is rewritten only when the
        saved value changed and the user is not typing in it. A typed value's
        validation error is never replaced by the registration state before the
        next save/clear/saved-value change.
        """
        self._assert_main_thread()
        if self.pause_hotkey_message_label is None:
            return
        if self.apply_running:
            return                     # the worker still owns this value
        saved = state["pause_hotkey"]
        if self._pause_hotkey_requested is not None:
            requested, self._pause_hotkey_requested = \
                self._pause_hotkey_requested, None
            self._pause_hotkey_input_error = False
            if requested != saved:
                self._render_pause_hotkey_message(PAUSE_NOT_SAVED,
                                                  ui_theme.BAD_TEXT)
            else:
                self._render_pause_hotkey_message("", MUTED)
        if saved != self._pause_hotkey_shown:
            self._pause_hotkey_shown = saved
            self._pause_hotkey_input_error = False
            self._pause_hotkey_shown_error = None
            if not self._pause_hotkey_entry_focused():
                self.pause_hotkey_var.set(saved)
        if self._pause_hotkey_input_error:
            return                     # keep the parser's message on screen
        snapshot = self.controller.snapshot()
        if saved and snapshot["pause_hotkey"] != saved:
            line = next((error for error in snapshot["errors"]
                         if "pause hotkey" in error), PAUSE_NOT_ACTIVE)
            self._pause_hotkey_shown_error = line
            self._render_pause_hotkey_message(line, ui_theme.BAD_TEXT)
        elif self._pause_hotkey_shown_error is not None:
            if self.pause_hotkey_message == self._pause_hotkey_shown_error:
                self._render_pause_hotkey_message("", MUTED)
            self._pause_hotkey_shown_error = None
        self._refresh_pause_recorder()

    def _pause_hotkey_entry_focused(self):
        """Is the keyboard focus in the row's entry (typing must not be reset)?"""
        self._assert_main_thread()
        if self.pause_hotkey_entry is None:
            return False
        try:
            focused = self.root.focus_get()
        except (KeyError, tkinter.TclError):
            return False
        inner = getattr(self.pause_hotkey_entry, "_entry", None)
        return focused is not None and focused in (self.pause_hotkey_entry, inner)

    def _render_pause_hotkey_message(self, message, color):
        """Configure the row's message only when its text or colour changed."""
        self._assert_main_thread()
        if (message == self.pause_hotkey_message
                and color == self.pause_hotkey_message_color):
            return
        self.pause_hotkey_message = message
        self.pause_hotkey_message_color = color
        self._notice(self.pause_hotkey_message_label, message, color)

    # ---- about (v2-04) ----------------------------------------------------
    def _render_about(self, state):
        """Version, the model folder's name and the settings path (ellipsized).

        The model label is `basename(resolve_model_path(...))`: it names the
        folder the app really opens, so it cannot claim another model. The path
        is the controller's own file, and it is shortened by MEASURING pixels
        (CTkFont.measure); CTk 6.0.0 has no tooltip class, so there is no hover
        text to fall back on.
        """
        self._assert_main_thread()
        self._ensure_about_logo()
        if state["model_path"] is None:
            return                     # the settings are not loaded yet
        model = os.path.basename(resolve_model_path(state["model_path"]))
        model_text = model + ABOUT_OFFLINE
        path = self.controller.settings_file
        self.settings_file = path
        shown = self._ellipsize_middle_px(path, self.about_path_label.cget("font"),
                                          ABOUT_PATH_WIDTH)
        key = (model_text, path, shown)
        if key == self._rendered.get("about"):
            return
        self._rendered["about"] = key
        if model_text != self.about_model_label.cget("text"):
            self.about_model_label.configure(text=model_text)
        if shown != self.about_path_label.cget("text"):
            self.about_path_label.configure(text=shown)

    @staticmethod
    def _ellipsize_middle_px(text, font, width):
        """`text` cut in the MIDDLE to `width` pixels, keeping the file name.

        v3-33 (F33): the tail-only cut lost "settings.json" -- the one part a
        user looks up -- because the real path measures 350 px against this
        column's 240. The head keeps the drive and as many folders as fit, the
        tail keeps the file name and its own folder. Measured with the REAL font
        (CTkFont subclasses tkinter.font.Font, so `measure` is Tk's own pixel
        width): a character budget would be wrong on a long path with narrow
        letters.
        """
        if font.measure(text) <= width:
            return text
        ellipsis = "\u2026"
        parts = [part for part in str(text).split(os.sep) if part]
        if not parts:
            return text
        # The tail is the file name and its own folder -- the mockup's shape
        # ("C:\Users\…\VoiceCommands\settings.json"); just the name if that
        # folder does not fit beside the ellipsis.
        if len(parts) > 1:
            tail = os.sep + os.sep.join(parts[-2:])
            head = parts[:-2]
            if font.measure(ellipsis + tail) > width:
                tail = os.sep + parts[-1]
                head = parts[:-1]
        else:
            tail = parts[-1]
            head = []
        # Keep as much of the FRONT as fits: the drive, then its folders.
        while head and font.measure(
                os.sep.join(head) + os.sep + ellipsis + tail) > width:
            head.pop()
        if head:
            shown = os.sep.join(head) + os.sep + ellipsis + tail
            if font.measure(shown) <= width:
                return shown
        shown = ellipsis + tail
        if font.measure(shown) <= width:
            return shown
        # Not even the name fits: cut it rather than return an empty column.
        name = parts[-1]
        while name and font.measure(ellipsis + name) > width:
            name = name[1:]
        return ellipsis + name

    def open_settings_folder_clicked(self):
        """About's "Show in folder": show the settings FOLDER (the injected
        opener, L27).

        `os.startfile` hands the folder to the shell, which opens it in Explorer
        (https://docs.python.org/3/library/os.html#os.startfile).
        """
        self._assert_main_thread()
        path = self.settings_file or self.controller.settings_file
        self.settings_file = path
        folder = os.path.dirname(path) or path
        self._open_settings(folder)

    def open_help_clicked(self):
        """About's Help link: open the repo README in the default browser.

        The opener is the injected `open_url` seam, resolved HERE (L67) so a
        test injects it and the real `actions._open_default_browser` is guarded
        by tests/conftest.py's no_real_action fixture.
        """
        self._assert_main_thread()
        (self._open_url or actions._open_default_browser)(HELP_URL)

    # ---- export / import the whole settings file (v3-22) -------------------
    def export_settings_clicked(self):
        """About's Export: pick a file, then write it on a worker thread.

        The seam is resolved HERE (not in __init__), so a monkeypatch of
        `tkinter.filedialog.asksaveasfilename` is intercepted too (L67). A
        cancelled dialog ("" / None) is a clean no-op.
        """
        self._assert_main_thread()
        choose = (self._browse_export_path
                  or tkinter.filedialog.asksaveasfilename)
        path = choose(defaultextension=".json",
                      filetypes=[("JSON files", "*.json")])
        if not path:
            return
        self._start_settings_transfer(REQUEST_EXPORTED, self._export_worker,
                                      os.fspath(path))

    def import_settings_clicked(self):
        """About's Import: pick a file, then validate/apply it off the Tk thread."""
        self._assert_main_thread()
        choose = (self._browse_import_path
                  or tkinter.filedialog.askopenfilename)
        path = choose(filetypes=[("JSON files", "*.json")])
        if not path:
            return
        self._start_settings_transfer(REQUEST_IMPORTED, self._import_worker,
                                      os.fspath(path))

    def _start_settings_transfer(self, kind, worker, path):
        """Disable both buttons and run `worker(path)` on SETTINGS_THREAD."""
        self._assert_main_thread()
        self.settings_transfer_running = True
        self._settings_transfer_path = path
        self.settings_notice = ""
        self._render_settings_notice(MUTED)
        for button in (self.export_settings_button,
                       self.import_settings_button):
            if button is not None:
                button.configure(state="disabled")
        threading.Thread(target=worker, args=(path,), name=SETTINGS_THREAD,
                         daemon=True).start()

    def _export_worker(self, path):
        """On SETTINGS_THREAD: no Tk; the result goes through the queue."""
        try:
            ok, message = self.controller.export_settings(path)
        except Exception as exc:               # noqa: BLE001 - shown in the tab
            ok, message = False, str(exc)
        self.requests.put((REQUEST_EXPORTED, ok, message))

    def _import_worker(self, path):
        """On SETTINGS_THREAD: no Tk; apply_settings may join a listener run."""
        try:
            ok, message = self.controller.import_settings(path)
        except Exception as exc:               # noqa: BLE001 - shown in the tab
            ok, message = False, str(exc)
        self.requests.put((REQUEST_IMPORTED, ok, message))

    def _finish_settings_transfer(self, kind, ok, message):
        """On the main thread: re-enable the buttons and show the outcome."""
        self._assert_main_thread()
        self.settings_transfer_running = False
        for button in (self.export_settings_button,
                       self.import_settings_button):
            if button is not None:
                button.configure(state="normal")
        if kind == REQUEST_EXPORTED:
            if ok:
                self.settings_notice = (SETTINGS_EXPORTED
                                        + (self._settings_transfer_path or ""))
            else:
                self.settings_notice = (SETTINGS_EXPORT_FAILED
                                        + (message or "Unknown error"))
        elif ok:
            # Adopt the imported theme BEFORE the next repaint, so _render_theme
            # does not report a theme change the file does not hold.
            theme = self.controller.theme
            if theme is not None:
                self.apply_theme(theme)
            self._editor_key = None
            self.settings_notice = SETTINGS_IMPORTED
        else:
            self.settings_notice = (SETTINGS_IMPORT_FAILED
                                    + (message or "Unknown error"))
        self._render_settings_notice(MUTED if ok else WARNING)
        if kind == REQUEST_IMPORTED and ok:
            self._paint_editor()
            self._paint_settings()
        self._dirty = True

    def _render_settings_notice(self, color):
        """The one Export/Import notice line (success muted, failure warned)."""
        self._assert_main_thread()
        if self.settings_notice_label is None:
            return
        self._notice(self.settings_notice_label, self.settings_notice, color)

    def apply_theme(self, theme):
        """Apply an appearance mode now; the widgets read tuple colours.

        CustomTkinter accepts "system" but get_appearance_mode() only reports
        the resolved "Light"/"Dark" (customtkinter/__init__.py:60-65).
        """
        self._assert_main_thread()
        self.current_theme = theme
        ctk.set_appearance_mode(theme)
        self._set_titlebar_colour(theme)
        if self.theme_selector is not None:
            self.theme_selector.set(THEME_LABELS.get(
                theme, THEME_LABELS[settings.DEFAULT_THEME]))

    def _set_titlebar_colour(self, theme):
        """Colour the DWM titlebar without CTk's withdraw + deiconify.

        The same call as customtkinter/windows/ctk_tk.py:300-320: attribute 20
        (DWMWA_USE_IMMERSIVE_DARK_MODE), 19 before Win10 20H1; the class flag
        set at import stops CTk's own withdraw (investigator: 561 -> 187 ms;
        this PC, off-screen alpha-0 root: 321 -> 207 ms). It is also the root's
        `_windows_set_titlebar_color`, which CTk calls with "Dark"/"Light" on a
        live OS change in "system" mode, hence the case-insensitive read.
        https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
        """
        self._assert_main_thread()
        if not sys.platform.startswith("win"):
            return
        try:
            mode = str(theme).lower()
            if mode not in ("dark", "light"):
                mode = str(ctk.get_appearance_mode()).lower()
            value = ctypes.c_int(1 if mode == "dark" else 0)
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            for attribute in (20, 19):
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                        ctypes.c_void_p(hwnd), ctypes.c_uint(attribute),
                        ctypes.byref(value), ctypes.sizeof(value)) == 0:
                    break
        except Exception:                  # noqa: BLE001 - a titlebar is cosmetic
            pass

    def _on_close(self):
        self.hide()

    def _shutdown(self):
        """The exit request, on the main thread: the app's own end-to-end stop."""
        self._running = False
        try:
            if self.on_exit is not None:
                self.on_exit()
            else:
                self.controller.exit()
                self.close()
        finally:
            # An update teardown may be waiting on `vcv-update-teardown`; the
            # app's own exit path has run, so it may let the setup resume.
            self._exit_requested = False
            self._teardown_done.set()

    # ---- the thread rule ---------------------------------------------------
    def _assert_main_thread(self):
        """Refuse a Tk call from any other thread (measured: it blocks or raises)."""
        current = threading.current_thread()
        if current is threading.main_thread():
            return
        self.tk_violations.append(current.name)
        raise RuntimeError("Tk was called from thread " + current.name)
