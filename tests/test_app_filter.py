"""v3-10: the per-command foreground app filter (probe, settings rule, gate).

Everything real: the REAL Win32 calls in foreground_app (this machine's own
process is opened and queried; no window is ever shown and nothing outside the
repo is touched), the REAL settings.load/save on tmp_path files, the REAL
AppController and the REAL Vosk model with the WAV fixtures. Only the seams the
product already has are injected: the foreground probe, the key sender and the
sound player (a test never presses a key or plays a sound).

The new module is imported through app_helpers.tray_module, so a tree without
foreground_app.py fails these tests as plain assertions, never as load errors.
"""

import dataclasses
import json
import os
import queue
import time

import pytest

import app_helpers
import listener
import settings
from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Command

FIXTURES_BLOCK = 16000          # bytes per chunk: what the mic callback delivers


def foreground_module():
    """foreground_app.py, or a plain assertion when the item has not built it."""
    return app_helpers.tray_module("foreground_app")


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def run_listener(chunks, model, **kwargs):
    """One real run with an injected sender: (sender, events)."""
    events = queue.Queue()
    sender = app_helpers.Sender()
    listen = listener.Listener(events=events, send_key=sender,
                               audio_source=chunks, model=model, **kwargs)
    listen.run()
    return sender, drain(events)


class RecordingPlayer:
    """The injected player: records instead of playing (L27: never real sound)."""

    def __init__(self):
        self.calls = []

    def play_click(self):
        self.calls.append("click")


# ---- foreground_app: the real Win32 round trip -----------------------------

def test_foreground_exe_live_is_a_basename_or_none():
    """Real GetForegroundWindow path: never raises; a name is a bare basename."""
    name = foreground_module().foreground_exe()

    assert name is None or (isinstance(name, str) and name
                            and os.path.basename(name) == name
                            and "/" not in name and "\\" not in name
                            and ":" not in name)


def test_the_real_process_query_names_this_process():
    """OpenProcess + QueryFullProcessImageNameW + CloseHandle on our own pid."""
    foreground = foreground_module()

    name = foreground._exe_of_pid(os.getpid())

    assert name is not None and name.endswith(".exe")
    assert os.path.basename(name) == name
    assert foreground._exe_of_pid(0) is None          # pid 0 is never opened
    assert foreground._exe_of_pid(4000000000) is None  # no such process


def test_no_foreground_window_is_none_and_opens_no_process(monkeypatch):
    foreground = foreground_module()
    opened = []
    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0)
    monkeypatch.setattr(foreground, "_open_process", lambda pid: opened.append(pid))

    assert foreground.foreground_exe() is None
    assert opened == []


def test_a_window_without_a_process_is_none_and_opens_no_process(monkeypatch):
    foreground = foreground_module()
    opened = []
    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 0)
    monkeypatch.setattr(foreground, "_open_process", lambda pid: opened.append(pid))

    assert foreground.foreground_exe() is None
    assert opened == []


def test_a_process_that_will_not_open_is_none_and_closes_nothing(monkeypatch):
    """OpenProcess returning 0 (access denied / gone): None, no CloseHandle."""
    foreground = foreground_module()
    closed = []
    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 4242)
    monkeypatch.setattr(foreground, "_open_process", lambda pid: 0)
    monkeypatch.setattr(foreground, "_close_handle",
                        lambda handle: closed.append(handle))

    assert foreground.foreground_exe() is None
    assert closed == []


def _query_raises(handle):
    raise RuntimeError("access denied")


@pytest.mark.parametrize("query, expected", [
    (lambda handle: "C:\\Games\\Wow.exe", "Wow.exe"),
    (lambda handle: None, None),
    (_query_raises, None),
])
def test_the_open_handle_is_always_closed(monkeypatch, query, expected):
    """The handle CloseHandle pairs with: closed on success, failure and raise."""
    foreground = foreground_module()
    closed = []
    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 4242)
    monkeypatch.setattr(foreground, "_open_process", lambda pid: 424242)
    monkeypatch.setattr(foreground, "_query_image_path", query)
    monkeypatch.setattr(foreground, "_close_handle",
                        lambda handle: closed.append(handle))

    assert foreground.foreground_exe() == expected
    assert closed == [424242]


def test_a_broken_probe_never_raises(monkeypatch):
    foreground = foreground_module()

    def boom():
        raise OSError("no window station")

    monkeypatch.setattr(foreground, "_get_foreground_window", boom)

    assert foreground.foreground_exe() is None


def test_every_win32_signature_is_configured():
    """ctypes reads every untyped return as c_int: a 64-bit HANDLE would truncate."""
    import ctypes
    from ctypes import wintypes

    foreground_module()                       # importing runs _configure()
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    assert user32.GetForegroundWindow.restype is wintypes.HWND
    assert user32.GetWindowThreadProcessId.argtypes is not None
    assert user32.GetWindowThreadProcessId.restype is wintypes.DWORD
    assert user32.EnumWindows.argtypes is not None
    assert user32.EnumWindows.restype is wintypes.BOOL
    assert user32.IsWindowVisible.argtypes is not None
    assert user32.GetWindowTextLengthW.argtypes is not None
    assert user32.GetWindowTextW.argtypes is not None
    assert kernel32.OpenProcess.argtypes is not None
    assert kernel32.OpenProcess.restype is wintypes.HANDLE
    assert kernel32.QueryFullProcessImageNameW.argtypes is not None
    assert kernel32.CloseHandle.argtypes is not None
    assert kernel32.CloseHandle.restype is wintypes.BOOL


# ---- running_app_names -----------------------------------------------------

def test_running_app_names_live_is_sorted_deduplicated_text():
    """Real EnumWindows walk: a sorted, case-insensitively unique list, no raise."""
    names = foreground_module().running_app_names()

    assert isinstance(names, list)
    assert all(isinstance(name, str) and name for name in names)
    assert names == sorted(names, key=str.lower)
    lowered = [name.lower() for name in names]
    assert len(set(lowered)) == len(lowered)
    assert all(os.path.basename(name) == name for name in names)


def test_running_app_names_skips_hidden_empty_and_own_windows(monkeypatch):
    """One window of each kind: only a visible, titled, foreign, opened one counts."""
    foreground = foreground_module()
    own_pid = os.getpid()
    visible = {1: True, 2: False, 3: True, 4: True, 5: True, 6: True,
               7: True, 8: True, 9: True}
    titles = {1: "Game", 2: "hidden window", 3: "", 4: "my own window",
              5: "the game again", 6: "Discord", 7: "no process",
              8: "denied process", 9: "second game"}
    pids = {1: 100, 2: 200, 3: 300, 4: own_pid, 5: 600, 6: 400, 7: 0,
            8: 500, 9: 100}
    exe_by_pid = {100: "Wow.exe", 400: "Discord.exe", 600: "WOW.EXE",
                  500: None}
    opened = []

    def exe_of_pid(pid):
        opened.append(pid)
        return exe_by_pid.get(pid)

    monkeypatch.setattr(foreground, "_enum_windows",
                        lambda procedure: [procedure(hwnd) for hwnd in titles])
    monkeypatch.setattr(foreground, "_is_window_visible",
                        lambda hwnd: visible[hwnd])
    monkeypatch.setattr(foreground, "_window_text", lambda hwnd: titles[hwnd])
    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: pids[hwnd])
    monkeypatch.setattr(foreground, "_exe_of_pid", exe_of_pid)

    names = foreground.running_app_names()

    # sorted case-insensitively; "WOW.EXE" is the same app as "Wow.exe"
    assert names == ["Discord.exe", "Wow.exe"]
    # hidden / empty-title / own-pid / pid-0 windows never even open a process
    assert opened == [100, 600, 400, 500, 100]


def test_running_app_names_never_raises(monkeypatch):
    foreground = foreground_module()

    def boom(procedure):
        raise RuntimeError("window station gone")

    monkeypatch.setattr(foreground, "_enum_windows", boom)

    assert foreground.running_app_names() == []


# ---- settings: the "apps" rule --------------------------------------------

def test_an_old_file_without_apps_loads_cleanly(tmp_path):
    """A pre-v3-10 settings.json: no key, no error, apps=()."""
    path = app_helpers.write_settings(tmp_path / "old.json")   # no "apps"

    config, errors = settings.load(path)

    assert errors == []
    assert config.commands[0].apps == ()


def test_an_explicit_empty_apps_list_is_the_same_as_absent(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text(json.dumps({"commands": [
        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
         "cooldown_sec": 3, "apps": []}]}), encoding="utf-8")

    config, errors = settings.load(path)

    assert errors == []
    assert config.commands[0].apps == ()


def test_apps_round_trip_through_save_and_load(tmp_path):
    path = tmp_path / "settings.json"
    original = settings.Settings(commands=[
        settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
                         cooldown_sec=3, apps=("Wow.exe", "Discord.exe"))])

    settings.save(original, path)
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    loaded, errors = settings.load(path)

    assert on_disk["commands"][0]["apps"] == ["Wow.exe", "Discord.exe"]
    assert errors == []
    assert loaded == original
    assert loaded.commands[0].apps == ("Wow.exe", "Discord.exe")


LONG_APP = "x" * 129


@pytest.mark.parametrize("apps, reason", [
    ("Wow.exe", "must be a list of executable names"),
    (7, "must be a list of executable names"),
    (True, "must be a list of executable names"),
    (None, "must be a list of executable names"),
    ({"Wow.exe": 1}, "must be a list of executable names"),
    ([5], "entry 0 must be text"),
    ([""], "entry 0 must not be empty"),
    (["   "], "entry 0 must not be empty"),
    ([" Wow.exe"], "' Wow.exe' must not start or end with a space"),
    (["Wow.exe "], "'Wow.exe ' must not start or end with a space"),
    ([r"C:\Wow.exe"], r"'C:\\Wow.exe' must be a plain executable name, not a path"),
    (["a/b.exe"], "'a/b.exe' must be a plain executable name, not a path"),
    (["Wow:exe"], "'Wow:exe' must be a plain executable name, not a path"),
    ([LONG_APP], f"'{LONG_APP}' must be at most 128 characters"),
    (["Wow.exe", "wow.exe"], "duplicate app 'wow.exe'"),
    (["Discord.exe", "DISCORD.EXE"], "duplicate app 'DISCORD.EXE'"),
])
def test_a_bad_apps_list_drops_the_command(tmp_path, apps, reason):
    """One broken apps rule each: the entry is dropped, the reason names it."""
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"commands": [
        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
         "cooldown_sec": 3},
        {"phrase": "the weather is nice today", "hotkey": "ctrl+f1",
         "min_confidence": 0.9, "cooldown_sec": 3, "apps": apps}]}),
        encoding="utf-8")

    config, errors = settings.load(path)

    assert errors == [f"commands[1]: apps {reason}"]
    assert [command.phrase for command in config.commands] == [PHRASE]


def test_validate_apps_takes_the_list_and_the_tuple():
    """The reusable helper (v3-11's picker): same rule for both container types."""
    assert settings.validate_apps(("Wow.exe", "Discord.exe")) == []
    assert settings.validate_apps([]) == []
    assert settings.validate_apps(["Wow.exe"]) == []
    assert settings.validate_apps("Wow.exe") == [
        "must be a list of executable names"]
    assert settings.validate_apps([5]) == ["entry 0 must be text"]


def test_validate_command_checks_apps_for_the_editor():
    """The editor's Save path validates apps exactly like load() does."""
    bad = settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
                           cooldown_sec=3, apps=("a/b.exe",))
    good = settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
                            cooldown_sec=3, apps=("Wow.exe",))

    assert settings.validate_command(bad) == [
        "apps: 'a/b.exe' must be a plain executable name, not a path"]
    assert settings.validate_command(good) == []


# ---- listener: the gate itself --------------------------------------------

def test_foreground_none_blocks_the_command_and_keeps_the_cooldown(model):
    """No foreground name = no fire, and the missed fire spends no cooldown."""
    seen = []
    probe = iter([None, "wow.exe"])

    def foreground():
        name = next(probe)
        seen.append(name)
        return name

    sender, events = run_listener(
        app_helpers.wav_chunks("phrase_twice.wav"), model,
        commands=[Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC,
                          apps=("Wow.exe",))],
        foreground_app=foreground)

    ignored = [event for event in events if event["type"] == "ignored"]
    triggered = [event for event in events if event["type"] == "triggered"]
    assert seen == [None, "wow.exe"]
    assert [event["reason"] for event in ignored] == ["wrong-app"]
    assert len(triggered) == 1
    # The second utterance fired at once: the blocked first one spent no cooldown.
    assert sender.calls == ["alt+c"]


def test_a_command_without_apps_never_probes_the_foreground(model):
    """apps=(): today's exact behaviour, and not one Win32 call."""
    def foreground():
        raise AssertionError("the probe must not run for a command with apps=()")

    sender, events = run_listener(
        app_helpers.wav_chunks("phrase.wav"), model,
        commands=[Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)],
        foreground_app=foreground)

    triggered = [event for event in events if event["type"] == "triggered"]
    assert len(triggered) == 1
    assert sender.calls == ["alt+c"]


# ---- controller: snapshot, Activity Recent, restart ------------------------

def test_snapshot_commands_carry_the_apps_filter(tmp_path, model):
    path = app_helpers.write_settings(tmp_path / "settings.json", [
        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
         "cooldown_sec": 3, "apps": ["Wow.exe"]}])
    controller = app_helpers.make_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        rows = controller.snapshot()["commands"]
        assert [row["phrase"] for row in rows] == [PHRASE]
        assert rows[0]["apps"] == ("Wow.exe",)
    finally:
        app_helpers.close_controller(controller)


def test_a_wrong_app_event_stays_silent_in_recent_and_plays_no_click(
        tmp_path, model):
    """Activity Recent never shows a wrong-app phrase; sound fires only on a trigger."""
    path = app_helpers.write_settings(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    seam = getattr(controller, "use_sound_player", None)
    if seam is None:
        pytest.fail("sound on trigger is not built yet", pytrace=False)
    player = RecordingPlayer()
    seam(player)
    controller.sound_on_trigger = True
    try:
        controller.events.put({"type": "ignored", "phrase": PHRASE,
                               "hotkey": HOTKEY, "confidence": 1.0,
                               "reason": "wrong-app"})
        # A second, ordinary ignored event: its row is the positive control that
        # the queue really drained past the wrong-app one (L40).
        controller.events.put({"type": "ignored", "phrase": PHRASE,
                               "hotkey": HOTKEY, "confidence": 1.0,
                               "reason": "cooldown"})
        assert app_helpers.wait_until(
            lambda: len(controller.snapshot()["history"]) == 1)
        outcomes = [entry["outcome"]
                    for entry in controller.snapshot()["history"]]
        assert outcomes == ["ignored: cooldown"]
        time.sleep(0.2)                        # room for a click that must not come
        assert player.calls == []

        controller.events.put({"type": "triggered", "phrase": PHRASE,
                               "hotkey": HOTKEY, "confidence": 1.0})
        assert app_helpers.wait_until(lambda: bool(player.calls))
        time.sleep(0.2)                        # room for a second, wrong, click
        assert player.calls == ["click"]       # positive control: exactly one
        assert [entry["outcome"]
                for entry in controller.snapshot()["history"]] == [
            "ignored: cooldown", "fired"]
    finally:
        app_helpers.close_controller(controller)


def test_changing_only_apps_restarts_the_listener(tmp_path, model):
    """Command.apps is part of the restart diff; the same settings restart nothing."""
    controller_module = app_helpers.tray_module("controller")
    path = app_helpers.write_settings(tmp_path / "settings.json")
    starts = []

    def factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(
            events=events, stop_event=stop_event, send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands)

    controller = controller_module.AppController(settings_path=path,
                                                 listener_factory=factory)
    if hasattr(controller, "use_model"):
        controller.use_model(model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(starts) == 1

        same, errors = settings.load(path)
        assert errors == []
        ok, message = controller.apply_settings(same)
        assert ok, message
        assert len(starts) == 1, "the very same settings restarted the listener"

        changed = dataclasses.replace(
            same, commands=[dataclasses.replace(same.commands[0],
                                                apps=("Wow.exe",))])
        ok, message = controller.apply_settings(changed)
        assert ok, message
        assert len(starts) == 2, "an apps-only change did not restart the listener"
        assert starts[1].commands[0].apps == ("Wow.exe",)
    finally:
        app_helpers.close_controller(controller)
