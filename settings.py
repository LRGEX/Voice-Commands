"""
Voice-command settings for the Discord clip voice trigger.

The commands (phrase -> hotkey), the confidence and cooldown, the microphone and
the model path live in a JSON file -- %APPDATA%\\VoiceCommands\\settings.json by
default -- so the app can load and save them. A fresh install starts with NO
commands (v3-38, I67): the user adds the first one in the window.

Every function takes an optional path; the tests pass a tmp_path, so the real
file is never read or written.

External API used here (both real, no fallback):
  keyboard.parse_hotkey -- installed package 0.13.5,
  %APPDATA%\\Python\\Python312\\site-packages\\keyboard\\__init__.py:328
  (it calls key_to_scan_codes at :298, which raises ValueError for an unknown
  key name, so an unknown hotkey is rejected by the REAL parser).
  os.replace -- https://docs.python.org/3/library/os.html#os.replace
  (a failed replace leaves the target untouched; the swap is atomic).
"""

import dataclasses
import json
import math
import os
import re

import keyboard

import actions
import global_hotkey

# Command (one phrase -> one hotkey) and the default command live in
# listener.py, which recognises them; they are re-exported here, where the
# settings file is read and written.
from listener import (DEFAULT_SILENCE_DELAY_SEC, MAX_SILENCE_DELAY_SEC,
                      MIC_DEVICE, MIN_CONFIDENCE, MIN_SILENCE_DELAY_SEC,
                      MODEL_PATH, Command, command_phrases)

DEFAULT_VERSION = 1
# The window's appearance (v2-01). CustomTkinter stores a mode, and
# get_appearance_mode() only ever reports "Light"/"Dark" (customtkinter
# __init__.py:60-65), so "system" is remembered here and resolved by Tk.
THEMES = ("dark", "light", "system")
DEFAULT_THEME = "dark"
# A short click when a command fires (v2-04). Off by default, and an old file
# without the key means off too.
DEFAULT_SOUND_ON_TRIGGER = False
# The one global pause/resume hotkey (v3-12): "" = off, anything else is a
# global_hotkey.parse_pause_hotkey string (blank in the spec: no hotkey).
DEFAULT_PAUSE_HOTKEY = ""
SETTINGS_FOLDER = "VoiceCommands"
SETTINGS_FILE = "settings.json"
# lowercase letters, single spaces, apostrophes; anchored by fullmatch below.
PHRASE_RE = re.compile(r"[a-z']+(?: [a-z']+)*")


@dataclasses.dataclass
class Settings:
    """Everything a run needs. `commands` first: a default field may not follow
    a required one (dataclass rule), and a list needs default_factory."""

    # v3-38 (I67): a fresh file has NO command; 0 commands is a normal state.
    commands: list[Command] = dataclasses.field(default_factory=list)
    version: int = DEFAULT_VERSION
    mic_device: int | str | None = MIC_DEVICE
    model_path: str = MODEL_PATH
    theme: str = DEFAULT_THEME
    sound_on_trigger: bool = DEFAULT_SOUND_ON_TRIGGER
    pause_hotkey: str = DEFAULT_PAUSE_HOTKEY


def default_path():
    """%APPDATA%\\VoiceCommands\\settings.json -- the only place APPDATA is read."""
    return os.path.join(os.environ["APPDATA"], SETTINGS_FOLDER, SETTINGS_FILE)


def _is_number(value):
    # True is an int in Python, so bools are rejected on purpose.
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _phrase_problem(phrase):
    if not isinstance(phrase, str):
        return "must be text"
    if phrase != phrase.strip():
        return "must not start or end with a space"
    if "  " in phrase:
        # Vosk returns single-spaced text, so a double space can never match.
        return "must use single spaces"
    if PHRASE_RE.fullmatch(phrase) is None:
        return "may only use lowercase letters, spaces and apostrophes"
    if len(phrase.split(" ")) < 2:
        return "must be at least two words"
    return None


def _hotkey_problem(hotkey):
    if not isinstance(hotkey, str):
        return "must be text"
    try:
        keyboard.parse_hotkey(hotkey)
    except ValueError:
        return f"{hotkey!r} is not a keyboard shortcut"
    return None


def _confidence_problem(value):
    if not _is_number(value) or not 0 <= value <= 1:
        return "must be a number between 0 and 1"
    return None


def _cooldown_problem(value):
    if not _is_number(value) or value < 0:
        return "must be a number 0 or more"
    return None


def _theme_problem(value):
    """One rule: a stored theme is one of THEMES (anything else -> default)."""
    if value in THEMES:
        return None
    return f"must be one of {', '.join(THEMES)}, using the default"


def _sound_problem(value):
    """One rule: sound_on_trigger is a JSON boolean (anything else -> default)."""
    if isinstance(value, bool):
        return None
    return "must be true or false, using false"


def _mic_problem(value):
    """The one mic_device rule: null, an index >= 0, or a device name.

    A name is the durable form (a Windows device INDEX changes when a headset is
    plugged in); an int is the legacy setting and is still honoured.
    """
    if value is None:
        return None
    if isinstance(value, str) and value:
        return None
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return None
    return "must be a device name, a device index or null"


def validate_pause_hotkey(value):
    """None when `value` is a usable pause hotkey ("" = off), else the reason.

    The one rule the editor, load() and the controller share: an empty string
    is the "no hotkey" state, and anything else must be a string the REAL
    global_hotkey.parse_pause_hotkey accepts (it raises ValueError with the
    reason, which becomes the field-sized problem here).
    """
    if not isinstance(value, str):
        return "must be text"
    if value == "":
        return None
    try:
        global_hotkey.parse_pause_hotkey(value)
    except ValueError as exc:
        return str(exc)
    return None


def _enabled_problem(value):
    """One rule: enabled is a JSON boolean, never 0/1 or a string."""
    if isinstance(value, bool):
        return None
    return "must be true or false"


def validate_silence_refire(refire_on_silence, silence_delay_sec):
    """Every problem with one command's silence re-fire settings; [] = usable.

    The ONE rule load(), validate_command() (Save) and the v3-21 editor share:
    refire_on_silence is a JSON boolean (never 0/1 or "true") and
    silence_delay_sec is a finite number (never a bool, which is an int in
    Python) in [MIN_SILENCE_DELAY_SEC, MAX_SILENCE_DELAY_SEC]. The delay is
    checked even when the feature is off, so a stored value can never be
    silently unusable later. Problems are field-prefixed (the v3-11 shape).
    """
    problems = []
    if not isinstance(refire_on_silence, bool):
        problems.append("refire_on_silence: must be true or false")
    if not _is_number(silence_delay_sec) or not math.isfinite(silence_delay_sec):
        problems.append("silence_delay_sec: must be a number of seconds")
    elif not MIN_SILENCE_DELAY_SEC <= silence_delay_sec <= MAX_SILENCE_DELAY_SEC:
        problems.append(f"silence_delay_sec: must be between "
                        f"{MIN_SILENCE_DELAY_SEC} and {MAX_SILENCE_DELAY_SEC}")
    return problems


def validate_aliases(aliases, primary_phrase=None):
    """Every problem with one command's aliases; [] means they are usable.

    Each alias obeys the same rule as a command phrase (`_phrase_problem`) and
    may not duplicate the command's own primary phrase or an earlier alias. A
    non-list/tuple (a JSON string, number, bool or null) is one problem: the
    JSON form must be a list.
    """
    if not isinstance(aliases, (list, tuple)):
        return ["must be a list of phrases"]
    problems = []
    seen = []
    for index, alias in enumerate(aliases):
        reason = _phrase_problem(alias)
        if reason is not None:
            problems.append(f"alias {index} {reason}")
        elif primary_phrase is not None and alias == primary_phrase:
            problems.append(f"alias {alias!r} duplicates the command phrase")
        elif alias in seen:
            problems.append(f"duplicate alias {alias!r}")
        else:
            seen.append(alias)
    return problems


def _duplicate_problem(phrase, phrases):
    """The one duplicate rule: a phrase belongs to exactly one command."""
    for other in phrases:
        if other == phrase:
            return f"duplicate phrase {phrase!r}"
    return None


# The per-command foreground filter (v3-10): a plain executable basename such
# as "Wow.exe". Reusable by the commands editor (v3-11): it takes the JSON list
# AND Command.apps' tuple, so load() and validate_command() can never disagree.
APPS_MAX_CHARS = 128


def validate_apps(apps):
    """Every problem with one command's `apps`; [] means it is usable.

    Each entry must be a plain executable basename: text, non-empty, no leading
    or trailing space, no path separator (/, \\ or :), at most APPS_MAX_CHARS
    characters, and no case-insensitive duplicate ("Wow.exe" and "wow.exe" are
    the same application). A non-list/tuple (a JSON string, number, bool or
    null) is one problem: the JSON form must be a list.
    """
    if not isinstance(apps, (list, tuple)):
        return ["must be a list of executable names"]
    problems = []
    seen = set()
    for index, entry in enumerate(apps):
        if not isinstance(entry, str):
            problems.append(f"entry {index} must be text")
        elif not entry.strip():
            problems.append(f"entry {index} must not be empty")
        elif entry != entry.strip():
            problems.append(f"{entry!r} must not start or end with a space")
        elif any(char in entry for char in "/\\:"):
            problems.append(f"{entry!r} must be a plain executable name, not a path")
        elif len(entry) > APPS_MAX_CHARS:
            problems.append(f"{entry!r} must be at most {APPS_MAX_CHARS} characters")
        elif entry.lower() in seen:
            problems.append(f"duplicate app {entry!r}")
        else:
            seen.add(entry.lower())     # only a valid, first spelling counts
    return problems


def _apps_problem(apps):
    """validate_apps as one field-sized reason, like _phrase_problem."""
    problems = validate_apps(apps)
    return None if not problems else "; ".join(problems)


def _action_type_problem(value):
    """The one action-type rule: one of actions.ACTION_TYPES."""
    if isinstance(value, str) and value in actions.ACTION_TYPES:
        return None
    return "must be one of " + ", ".join(actions.ACTION_TYPES)


def validate_action(action_type, hotkey, action_value, action_args="", *,
                    check_exists=False):
    """Every problem with one command's action fields; [] means it is usable.

    The ONE rule load(), validate_command() (Save) and the v3-16 editor share,
    per action type: a hotkey command keeps the keyboard short-cut rule; media
    needs one of actions.MEDIA_KEYS; type needs non-empty text (at most
    actions.TYPE_MAX_CHARS, no NUL); launch needs a path (and, with
    `check_exists` on Save, an existing FILE -- load() leaves it off so a moved
    exe does not delete the user's command); url needs http(s) with a host.
    Problems are field-prefixed ("action_value: ..."), the v3-11 shape.
    """
    reason = _action_type_problem(action_type)
    if reason is not None:
        return [f"action_type: {reason}"]
    if action_type == actions.ACTION_HOTKEY:
        reason = _hotkey_problem(hotkey)
        return [] if reason is None else [f"hotkey: {reason}"]
    problems = []
    if not isinstance(hotkey, str):
        problems.append("hotkey: must be text")
    if action_type == actions.ACTION_MEDIA:
        reason = actions.media_problem(action_value)
    elif action_type == actions.ACTION_TYPE:
        reason = actions.type_problem(action_value)
    elif action_type == actions.ACTION_LAUNCH:
        reason = actions.launch_problem(action_value, check_exists=check_exists)
    else:
        reason = actions.url_problem(action_value)
    if reason is not None:
        problems.append(f"action_value: {reason}")
    if not isinstance(action_args, str):
        problems.append("action_args: must be text")
    elif action_type == actions.ACTION_LAUNCH:
        reason = actions.args_problem(action_args)
        if reason is not None:
            problems.append(f"action_args: {reason}")
    return problems


def _parse_command(index, entry):
    """(Command, None) or (None, 'commands[i]: <reason>') for one entry."""
    if not isinstance(entry, dict):
        return None, f"commands[{index}]: must be a JSON object"
    checks = (("phrase", _phrase_problem), ("min_confidence", _confidence_problem),
              ("cooldown_sec", _cooldown_problem))
    for name, problem in checks:
        reason = problem(entry.get(name))
        if reason is not None:
            return None, f"commands[{index}]: {name} {reason}"
    # "action_type" is optional: an old file without it is a hotkey command
    # (v3-15), so the short-cut rule below still applies to it unchanged.
    action_type = entry.get("action_type", actions.ACTION_HOTKEY)
    if action_type == actions.ACTION_HOTKEY:
        reason = _hotkey_problem(entry.get("hotkey"))
        if reason is not None:
            return None, f"commands[{index}]: hotkey {reason}"
        action_value = ""
        action_args = ""
        hotkey = entry["hotkey"]
    else:
        reason = _action_type_problem(action_type)
        if reason is not None:
            return None, f"commands[{index}]: action_type {reason}"
        action_value = entry.get("action_value", "")
        action_args = entry.get("action_args", "")
        hotkey = entry.get("hotkey", "")
        problems = validate_action(action_type, hotkey, action_value,
                                   action_args)
        if problems:
            field, reason = problems[0].split(": ", 1)
            return None, f"commands[{index}]: {field} {reason}"
    # v3-19: both keys are optional; an old file without them is enabled and
    # alias-free.
    enabled = entry.get("enabled", True)
    reason = _enabled_problem(enabled)
    if reason is not None:
        return None, f"commands[{index}]: enabled {reason}"
    aliases = entry.get("aliases", [])
    problems = validate_aliases(aliases, entry["phrase"])
    if problems:
        return None, f"commands[{index}]: aliases {problems[0]}"
    # v3-20: both keys are optional; an old file without them never re-fires.
    refire_on_silence = entry.get("refire_on_silence", False)
    silence_delay_sec = entry.get("silence_delay_sec", DEFAULT_SILENCE_DELAY_SEC)
    problems = validate_silence_refire(refire_on_silence, silence_delay_sec)
    if problems:
        field, reason = problems[0].split(": ", 1)
        return None, f"commands[{index}]: {field} {reason}"
    # "apps" is optional: an old file without the key (or with []) is ().
    apps = entry.get("apps", [])
    reason = _apps_problem(apps)
    if reason is not None:
        return None, f"commands[{index}]: apps {reason}"
    return Command(phrase=entry["phrase"], hotkey=hotkey,
                   min_confidence=entry["min_confidence"],
                   cooldown_sec=entry["cooldown_sec"],
                   apps=tuple(apps), action_type=action_type,
                   action_value=action_value, action_args=action_args,
                   enabled=enabled, aliases=tuple(aliases),
                   refire_on_silence=refire_on_silence,
                   silence_delay_sec=silence_delay_sec), None


def validate_command(command, others=(), *, check_exists=True):
    """Every problem with one command, field-prefixed; [] means it is usable.

    `others` are the commands that stay (the editor's other rows): a phrase may
    only be used once. Built from the same rules load() applies, so the editor
    and the file can never disagree (v3-10 added `apps` to BOTH; v3-15 added
    the action fields). `check_exists` is on for a Save (a launch path must be
    a file now) and off for load() (a moved exe keeps its command).
    """
    problems = []
    reason = _phrase_problem(command.phrase)
    if reason is not None:
        problems.append(f"phrase: {reason}")
    reason = _enabled_problem(command.enabled)
    if reason is not None:
        problems.append(f"enabled: {reason}")
    problems.extend(f"aliases: {problem}"
                    for problem in validate_aliases(command.aliases,
                                                    command.phrase))
    problems.extend(validate_action(command.action_type, command.hotkey,
                                    command.action_value, command.action_args,
                                    check_exists=check_exists))
    problems.extend(validate_silence_refire(command.refire_on_silence,
                                            command.silence_delay_sec))
    checks = (("min_confidence", _confidence_problem, command.min_confidence),
              ("cooldown_sec", _cooldown_problem, command.cooldown_sec),
              ("apps", _apps_problem, command.apps))
    for name, problem, value in checks:
        reason = problem(value)
        if reason is not None:
            problems.append(f"{name}: {reason}")
    # Cross-command uniqueness covers BOTH the primary phrases and the aliases
    # of every other command (v3-19).
    other_texts = [text for other in others for text in command_phrases(other)]
    duplicate = _duplicate_problem(command.phrase, other_texts)
    if duplicate is not None:
        problems.append(f"phrase: {duplicate}")
    for alias in command.aliases:
        duplicate = _duplicate_problem(alias, other_texts)
        if duplicate is not None:
            problems.append(f"aliases: {duplicate}")
    return problems


def load(path=None):
    """Return (Settings, list[str] errors). Never raises for a bad file, never
    rewrites an existing one: a broken file is left exactly as it is."""
    target = os.fspath(default_path() if path is None else path)
    errors = []
    if not os.path.exists(target):
        settings = Settings()
        try:
            save(settings, target)
        except OSError as exc:
            errors.append(f"{target}: could not be created ({exc})")
        return settings, errors

    try:
        with open(target, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        return Settings(), [f"{target}: {exc}"]

    if not isinstance(data, dict):
        return Settings(), [f"{target}: the file must contain a JSON object"]

    entries = data.get("commands")
    if not isinstance(entries, list):
        return Settings(), [f"{target}: 'commands' must be a JSON list"]

    commands = []
    first_index = {}
    for index, entry in enumerate(entries):
        command, problem = _parse_command(index, entry)
        if problem is not None:
            errors.append(problem)
            continue
        # Atomic per command: check the phrase AND every alias before adding
        # any of them, so a rejected command never pollutes first_index.
        texts = command_phrases(command)
        collision = next((text for text in texts if text in first_index), None)
        if collision is not None:
            errors.append(f"commands[{index}]: "
                          f"{_duplicate_problem(collision, first_index)} "
                          f"(first at index {first_index[collision]})")
            continue
        for text in texts:
            first_index[text] = index
        commands.append(command)
    # v3-38 (I67): an empty list is a VALID settings file (0 commands). Entries
    # that all failed simply leave 0 commands next to their own errors; the old
    # silent fallback to a shipped default command is gone.
    settings = Settings(commands=commands,
                        # unknown keys are ignored; version is kept as stored.
                        version=data.get("version", DEFAULT_VERSION),
                        mic_device=data.get("mic_device", MIC_DEVICE),
                        model_path=data.get("model_path", MODEL_PATH),
                        # an old file without the key loads as the default (v2-01)
                        theme=data.get("theme", DEFAULT_THEME),
                        # an old file without the key loads as false (v2-04)
                        sound_on_trigger=data.get("sound_on_trigger",
                                                  DEFAULT_SOUND_ON_TRIGGER),
                        # an old file without the key loads as off (v3-12)
                        pause_hotkey=data.get("pause_hotkey",
                                              DEFAULT_PAUSE_HOTKEY))
    theme_problem = _theme_problem(settings.theme)
    if theme_problem is not None:
        errors.append(f"theme {theme_problem}")
        settings.theme = DEFAULT_THEME
    sound_problem = _sound_problem(settings.sound_on_trigger)
    if sound_problem is not None:
        errors.append(f"sound_on_trigger {sound_problem}")
        settings.sound_on_trigger = DEFAULT_SOUND_ON_TRIGGER
    mic_problem = _mic_problem(settings.mic_device)
    if mic_problem is not None:
        errors.append(f"mic_device {mic_problem}, using the default")
        settings.mic_device = MIC_DEVICE
    if not isinstance(settings.model_path, str) or not settings.model_path:
        errors.append("model_path must be a non-empty string, using the default")
        settings.model_path = MODEL_PATH
    pause_problem = validate_pause_hotkey(settings.pause_hotkey)
    if pause_problem is not None:
        errors.append(f"pause_hotkey {pause_problem}, using the default")
        settings.pause_hotkey = DEFAULT_PAUSE_HOTKEY
    return settings, errors


def save(settings, path=None):
    """Write atomically: a temp file next to the target, then os.replace."""
    target = os.fspath(default_path() if path is None else path)
    folder = os.path.dirname(target)
    if folder:
        os.makedirs(folder, exist_ok=True)
    temp = target + ".tmp"
    try:
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(_as_dict(settings), handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
    finally:
        if os.path.exists(temp):
            try:
                os.remove(temp)
            except OSError:
                pass


def _settings_problem(config):
    """Every problem with a Settings about to be EXPORTED; [] means usable.

    The SAME rules load() applies to a file: each command is checked with
    validate_command (its own fields, and its phrase/aliases against every
    earlier command) and each scalar field with load()'s own field rule. A
    launch path is NOT required to exist (check_exists=False), because moving
    an exe must not make a settings file that loaded fine impossible to back up.
    """
    if not isinstance(config, Settings):
        return ["the settings must be a Settings object"]
    commands = config.commands
    # v3-38 (I67): an empty list is valid (0 commands) for save/export/import.
    if not isinstance(commands, (list, tuple)):
        return ["commands: must be a list of commands"]
    problems = []
    accepted = []
    for index, command in enumerate(commands):
        if not isinstance(command, Command):
            problems.append(f"commands[{index}]: must be a Command")
            continue
        problems.extend(f"commands[{index}]: {problem}" for problem in
                        validate_command(command, accepted, check_exists=False))
        accepted.append(command)
    checks = (("theme", _theme_problem(config.theme)),
              ("sound_on_trigger", _sound_problem(config.sound_on_trigger)),
              ("mic_device", _mic_problem(config.mic_device)),
              ("pause_hotkey", validate_pause_hotkey(config.pause_hotkey)))
    for name, reason in checks:
        if reason is not None:
            problems.append(f"{name}: {reason}")
    if not isinstance(config.model_path, str) or not config.model_path:
        problems.append("model_path: must be a non-empty string")
    return problems


def export_settings(config, path):
    """Validate `config` and write it atomically to `path` (save's temp swap).

    Raises ValueError, WITHOUT writing anything, when `config` is not a valid
    Settings (see _settings_problem): an export must never hand the user a
    file this app would load with errors.
    """
    problems = _settings_problem(config)
    if problems:
        raise ValueError("; ".join(problems))
    save(config, path)


def import_settings(path):
    """(Settings, []) for a fully valid file, else (None, errors).

    A MISSING file is an error here: load() would CREATE it with defaults,
    which would turn "I picked the wrong file" into "import the defaults".
    The picked file is only read -- nothing is written and no active settings
    change; the caller decides what to do with the validated Settings.
    """
    target = os.fspath(path)
    if not os.path.exists(target):
        return None, [f"{target}: no such file"]
    config, errors = load(target)
    if errors:
        return None, errors
    return config, []


def _as_dict(settings):
    return {
        "version": settings.version,
        "mic_device": settings.mic_device,
        "model_path": settings.model_path,
        "theme": settings.theme,
        "sound_on_trigger": settings.sound_on_trigger,
        "pause_hotkey": settings.pause_hotkey,
        "commands": [dataclasses.asdict(command) for command in settings.commands],
    }
