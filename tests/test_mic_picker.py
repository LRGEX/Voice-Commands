"""The microphone picker (v1-01b): a saved device NAME, resolved at every start.

`mic_device` may be null (the Windows default mic, unchanged), a legacy index
(int) or a device name (str). The picker lists the input devices of ONE host API
-- `sounddevice`'s default one, MME on this PC -- because MME is the only host
API whose every input takes the listener's 16000 Hz / 1 channel / int16
(measured: WASAPI raises "Invalid sample rate [-9997]", WDM-KS "Sample format not
supported [-9994]") and it is the family `device=None` already opens.

Everything here is real: sounddevice's own device list and `check` calls (which
open NO stream: `check_input_settings` ends in `Pa_IsFormatSupported`,
sounddevice.py:691-694), real CustomTkinter on the pytest main thread with a
withdrawn root, real settings files under tmp_path, the session's real Vosk model
and a real Listener on an injected audio source. tests/conftest.py forbids the
real keyboard, microphone and APPDATA path, so no stream is ever opened.

A test file is copied onto the pre-fix tree as it is, so nothing here imports a
name this item adds at module level: `input_device_names()` / `resolve_input_device()`
/ the window's `mic_menu` are reached through `_require` guards that fail as a
plain assertion ("not built yet"), never as a load error (L18).
"""

import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import sounddevice as sd

import app_helpers
import controller as controller_module
import discord_clip_voice
import editor_helpers
import listener
import settings

REPO_ROOT = Path(__file__).resolve().parents[1]

MIC_DEFAULT = "Windows default"
ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                "action_type": "hotkey", "action_value": "", "action_args": "",
                "enabled": True, "aliases": [],
                "refire_on_silence": False, "silence_delay_sec": 2.0}]
MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")


# ---- what this PC really has ---------------------------------------------

def mme_inputs():
    """(index, name) of every real INPUT device of the picker's host API.

    Read from the real `query_devices()` / `query_hostapis()`
    (sounddevice.py:462, :615; both are plain PortAudio queries: no stream).
    """
    devices = []
    for index in sd.query_hostapis(sd.default.hostapi)["devices"]:
        info = sd.query_devices(index)
        if info["max_input_channels"] > 0:
            devices.append((index, info["name"]))
    return devices


def output_only_index():
    """The index of a real OUTPUT-only device (any host API), or None."""
    for index, info in enumerate(sd.query_devices()):
        if info["max_input_channels"] == 0:
            return index
    return None


def input_device_names():
    """`listener.input_device_names()` with an L18 guard."""
    names = getattr(listener, "input_device_names", None)
    if names is None:
        pytest.fail("the microphone picker is not built yet", pytrace=False)
    return names()


def input_host_api():
    """`listener.input_host_api()` with an L18 guard."""
    accessor = getattr(listener, "input_host_api", None)
    if accessor is None:
        pytest.fail("the microphone picker is not built yet", pytrace=False)
    return accessor()


def wait_for_refresh(window, timeout=30.0):
    """Drain the main thread until Refresh's result arrived and was painted."""
    def finished():
        window.drain()
        return window.refreshing is False

    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
        "the device refresh never finished")


def resolve_input_device(mic_device):
    """`listener.resolve_input_device()` with an L18 guard."""
    resolve = getattr(listener, "resolve_input_device", None)
    if resolve is None:
        pytest.fail("the microphone picker is not built yet", pytrace=False)
    return resolve(mic_device)


def require_picker(window):
    """The window with its Microphone section, or a plain assertion (L18)."""
    for name in MIC_COLUMNS:
        if not hasattr(window, name):
            pytest.fail("the microphone picker is not built yet", pytrace=False)
    return window


def open_settings_tab(window):
    """Click the Settings segment the way a real click does (v2-04)."""
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    return window


def pick(window, value):
    """A real dropdown pick (v2-04: the pick IS the apply).

    MEASURED (customtkinter 6.0.0, ctk_optionmenu.py:365-395): `set()` writes
    the shown value and runs no command, while `_dropdown_callback` is what a
    real pick runs -- it sets the value AND calls `command=`.
    """
    window.mic_menu._dropdown_callback(value)


# ---- files ----------------------------------------------------------------

write_settings = app_helpers.write_settings


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


def make_controller(settings_path, model, chunks=app_helpers.never_ending_audio):
    """A real AppController that records every Listener's settings object.

    The factory keeps `config`, so a test can assert what the ONE apply path
    handed the restarted run -- and resolve it exactly as the run would.
    """
    made = []

    def factory(config, events, stop_event):
        made.append(config)
        return listener.Listener(events=events, stop_event=stop_event,
                                 send_key=app_helpers.Sender(),
                                 audio_source=chunks(), model=model,
                                 commands=config.commands,
                                 mic_device=config.mic_device)

    controller = controller_module.AppController(settings_path=settings_path,
                                                 listener_factory=factory)
    controller.use_model(model)
    controller.made_configs = made
    return controller


def seen_device(config):
    """The device index a run built from `config` opens (no stream: a recorder)."""
    seen = {}

    class Recorder:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    original = sd.RawInputStream
    sd.RawInputStream = Recorder
    try:
        run = controller_module.build_listener(config, queue.Queue(),
                                               threading.Event())
        run._open_source(queue.Queue(), threading.Event())
    finally:
        sd.RawInputStream = original
    return seen.get("device", "<no device passed>")


# ---- the regression -------------------------------------------------------

def test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG(tmp_path):
    """REGRESSION: MICNAME_REG - a saved NAME is loaded and resolved at start.

    A settings.json holding a real MME device name must load with no error and
    keep the name; the run's audio source then opens that name's INDEX, never the
    name itself: `sd.query_devices("<name>")` raises "Multiple input/output
    devices found" here (4 host APIs list the same mic), and a WASAPI index
    cannot open 16000 Hz at all.
    """
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    index, name = inputs[-1]              # a real MME mic, not the Sound Mapper
    path = write_settings(tmp_path / "settings.json", mic_device=name)

    config, errors = settings.load(path)

    assert errors == []
    assert config.mic_device == name

    assert type(seen_device(config)) is int
    assert seen_device(config) == index


# ---- the resolver (real device list of this PC) ---------------------------

def test_the_resolver_answers_every_form_of_the_setting():
    """null / an input index / an output-only index / a name / an unknown name."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    index, name = inputs[-1]
    output_only = output_only_index()
    if output_only is None:
        pytest.skip("this PC has no output-only device")

    assert resolve_input_device(None) == (None, None)
    assert resolve_input_device(index) == (index, None)
    assert resolve_input_device(output_only) == (
        None, f"microphone device {output_only} is not an input device, "
              "using the Windows default")
    assert resolve_input_device(999999) == (
        None, "microphone device 999999 not found, using the Windows default")
    assert resolve_input_device(name) == (index, None)
    assert resolve_input_device("Microphone (gone)") == (
        None, "microphone 'Microphone (gone)' not found, "
              "using the Windows default")


def test_the_device_list_is_each_input_of_the_one_host_api_once():
    """Every input device of the picker's host API, and no name twice."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")

    expected = []
    for _, name in inputs:
        if name not in expected:
            expected.append(name)

    assert input_device_names() == expected


# ---- settings.json --------------------------------------------------------

@pytest.mark.parametrize("value, expected_errors, expected_mic", [
    (None, [], None),
    (2, [], 2),
    ("Microphone (test device)", [], "Microphone (test device)"),
    (-1, ["mic_device must be a device name, a device index or null, "
          "using the default"], None),
    ("", ["mic_device must be a device name, a device index or null, "
          "using the default"], None),
    (3.5, ["mic_device must be a device name, a device index or null, "
           "using the default"], None),
    ([], ["mic_device must be a device name, a device index or null, "
          "using the default"], None),
])
def test_mic_device_validation(tmp_path, value, expected_errors, expected_mic):
    """null | an index >= 0 | a non-empty name; anything else = error + default."""
    path = write_settings(tmp_path / "settings.json", mic_device=value)
    before = path.read_text(encoding="utf-8")

    config, errors = settings.load(path)

    assert errors == expected_errors
    assert config.mic_device == expected_mic
    assert path.read_text(encoding="utf-8") == before      # never rewritten


def test_a_saved_name_round_trips_through_the_file(tmp_path):
    """save() writes the name as JSON text and load() gives it back unchanged."""
    path = tmp_path / "settings.json"

    settings.save(settings.Settings(mic_device="Microphone (test device)"), path)
    config, errors = settings.load(path)

    assert errors == []
    assert config.mic_device == "Microphone (test device)"
    assert written(path)["mic_device"] == "Microphone (test device)"


# ---- the picker in the window --------------------------------------------

@pytest.fixture(scope="session")
def mic_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(mic_root):
    with app_helpers.windows_on(mic_root) as build:
        yield build


def test_the_picker_lists_the_default_and_every_input_name_once(tmp_path, model,
                                                               windows):
    """The menu is "Windows default" + this host API's input names, no duplicates."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)

        names_read = input_device_names()
        values = list(window.mic_menu.cget("values"))

        assert values[0] == MIC_DEFAULT
        assert values[1:] == names_read
        assert values[1:] == input_device_names()
        assert len(values) == len(set(values))
        assert window.mic_menu.get() == MIC_DEFAULT      # the saved null
    finally:
        app_helpers.close_controller(controller)


def test_the_picker_preselects_the_saved_name(tmp_path, model, windows):
    """A saved name that this PC still has is the menu's selected value."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json", mic_device=name)
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)

        assert window.mic_menu.get() == name
        assert name in window.mic_menu.cget("values")
    finally:
        app_helpers.close_controller(controller)


def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, model,
                                                                    windows):
    """The "(not connected)" label is display only: nothing is saved for it.

    A pick of that label changes nothing (gate 1: the label stands for the value
    already saved, so no write, no restart); the retained apply path still maps
    it back to the NAME, never to the label.
    """
    saved = "Microphone (gone)"
    path = write_settings(tmp_path / "settings.json", mic_device=saved)
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        label = saved + " (not connected)"

        assert window.mic_menu.get() == label
        assert label in window.mic_menu.cget("values")
        assert label not in input_device_names()

        pick(window, label)                    # a real dropdown pick
        window.drain()

        assert written(path)["mic_device"] == saved
        assert controller.snapshot()["listening"] is False   # paused stays paused
        assert app_helpers.listener_threads() == []
        assert window.apply_running is False                 # no apply was started

        window.mic_apply_clicked()             # the one apply path, on the label
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == saved
        assert window.mic_message == ""                      # a clean apply
    finally:
        app_helpers.close_controller(controller)


def test_a_legacy_index_is_shown_as_a_label_and_apply_keeps_it(tmp_path, model,
                                                              windows):
    """A legacy int is not a name: it shows as such and stays that int."""
    path = write_settings(tmp_path / "settings.json", mic_device=4)
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)

        assert window.mic_menu.get() == "device 4 (legacy index)"
        assert window.mic_menu.get() in window.mic_menu.cget("values")

        pick(window, "device 4 (legacy index)")   # already saved: a no-op
        window.drain()
        assert written(path)["mic_device"] == 4
        assert window.apply_running is False

        window.mic_apply_clicked()                 # the retained apply path
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == 4
    finally:
        app_helpers.close_controller(controller)


def test_apply_while_listening_restarts_one_listener_with_that_microphone(tmp_path,
                                                                        model,
                                                                        windows):
    """A pick + Apply saves the name and restarts ONE run that opens its index."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    index, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")     # mic_device: null
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: len(app_helpers.listener_threads()) == 1)
        window.show_commands_tab()
        require_picker(window)
        assert window.mic_menu.get() == MIC_DEFAULT

        # a real dropdown pick (v2-04: no Apply button any more)
        pick(window, name)
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == name
        assert controller.listening is True
        assert len(app_helpers.listener_threads()) == 1     # never two listeners
        assert window.mic_menu.get() == name
        config = controller.made_configs[-1]
        assert config.mic_device == name
        assert seen_device(config) == index                 # resolved at start
    finally:
        app_helpers.close_controller(controller)


def test_a_missing_microphone_warns_and_the_run_uses_the_default(monkeypatch):
    """No name match: a warning event and device=None, never a crash."""
    seen = {}

    class Recorder:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)
    events = queue.Queue()
    run = listener.Listener(events=events, mic_device="Microphone (gone)")

    run._open_source(queue.Queue(), threading.Event())

    assert seen["device"] is None
    assert events.get_nowait() == {
        "type": "warning",
        "message": "microphone 'Microphone (gone)' not found, "
                   "using the Windows default"}


def test_a_phraseless_warning_reaches_the_status_tab_and_the_tooltip(tmp_path,
                                                                     model):
    """The mic warning has no "phrase": it must not be swallowed as an error."""
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    try:
        controller.events.put({"type": "warning",
                               "message": "microphone 'gone' not found"})
        assert app_helpers.wait_until(
            lambda: bool(controller.snapshot()["warnings"]))
        snapshot = controller.snapshot()
        assert snapshot["warnings"] == ("microphone 'gone' not found",)
        assert snapshot["errors"] == ()
        assert "microphone 'gone' not found" in controller.tooltip

        # a warning that DOES name a command keeps its prefix
        controller.events.put({"type": "warning", "phrase": "discord clip that",
                               "message": "ignoring this command"})
        assert app_helpers.wait_until(
            lambda: len(controller.snapshot()["warnings"]) == 2)
        assert controller.snapshot()["warnings"][1] == (
            "discord clip that: ignoring this command")
    finally:
        app_helpers.close_controller(controller)


def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, windows,
                                                          monkeypatch):
    """Refresh re-initializes PortAudio with the listener stopped, on a worker.

    Machine-independent: the re-init is held on an Event the test owns, so the
    click and a drain must return while the worker is still inside it. The old
    100 ms budget flaked 4/5 runs on a loaded PC (v2-06 11-auditor) for work
    that is not on the Tk thread; the barrier measures that intent directly.
    """
    release = threading.Event()
    reinitializing = threading.Event()
    real_reinitialize = controller_module.reinitialize_audio

    def blocked_reinitialize():
        reinitializing.set()
        release.wait()
        real_reinitialize()

    monkeypatch.setattr(controller_module, "reinitialize_audio",
                        blocked_reinitialize)
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        assert controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: len(app_helpers.listener_threads()) == 1)
        window.drain()      # the first paint (new rows) is the window's, not Refresh's

        app_helpers.returns_while_blocked(
            release, window.refresh_microphones_clicked,
            what="the Refresh click blocked Tk on the device re-init")
        assert reinitializing.wait(10.0), "the refresh never reached PortAudio"
        assert window.refreshing is True
        app_helpers.returns_while_blocked(
            release, window.drain,
            what="a drain blocked Tk on the device refresh")
        assert window.refreshing is True

        release.set()                          # positive control: it still finishes

        def refreshed():
            window.drain()
            return window.refreshing is False

        assert app_helpers.wait_until(refreshed, timeout=15.0, step=0.02)
        # The _terminate()/_initialize() pair itself is pinned by a call count in
        # test_refresh_terminates_and_reinitializes_portaudio_once below: the
        # global counter is 1 again whether or not the pair ran.
        assert window.mic_names == input_device_names()
        assert list(window.mic_menu.cget("values"))[0] == MIC_DEFAULT
        assert window.mic_message == "microphones refreshed"
        assert controller.listening is True
        assert len(app_helpers.listener_threads()) == 1
    finally:
        app_helpers.close_controller(controller)


# ---- the host API and PortAudio's fixed device list -----------------------

def test_the_listener_audio_format_is_valid_on_every_input_of_the_host_api():
    """The premise the picker rests on: 16000/1/int16 works on every input.

    `sd.check_input_settings` ends in `Pa_IsFormatSupported` and opens NO stream
    (sounddevice.py:691-694): it returns None on success and raises otherwise.
    """
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")

    assert input_host_api() == sd.default.hostapi
    for index, _ in inputs:
        assert sd.check_input_settings(device=index, samplerate=16000,
                                       channels=1, dtype="int16") is None


def test_the_first_device_read_is_cheap_in_a_fresh_process():
    """A cold first call, as the Tk thread makes it, stays far under 100 ms (L31).

    `import listener` pays sounddevice's Pa_Initialize (pre-existing, at app
    start); the read itself is what must be cheap, so it is timed here first.
    Kept budget measured 0.2 ms idle and 0.1 ms under 31 CPU hogs (cores-1): the
    100 ms bound only catches a real device enumeration on the Tk thread.
    """
    script = (
        "import time\n"
        "import listener\n"
        "started = time.perf_counter()\n"
        "listener.input_device_names()\n"
        "print((time.perf_counter() - started) * 1000)\n"
    )
    done = subprocess.run([sys.executable, "-c", script], cwd=str(REPO_ROOT),
                          capture_output=True, text=True, timeout=120)

    assert done.returncode == 0, "a fresh process could not read the devices"
    cold_ms = float(done.stdout.strip().splitlines()[-1])
    print(f"\ncold device read: {cold_ms:.1f} ms")
    assert cold_ms < 100, f"a cold device read took {cold_ms:.0f} ms"


def test_importing_listener_does_not_query_the_host_api():
    """A box with no host API must still let the app start (no import-time read)."""
    script = (
        "import sounddevice as sd\n"
        "class BrokenDefault:\n"
        "    @property\n"
        "    def hostapi(self):\n"
        "        raise RuntimeError('no host api on this box')\n"
        "sd.default = BrokenDefault()\n"
        "import listener\n"
        "print('imported')\n"
    )
    done = subprocess.run([sys.executable, "-c", script], cwd=str(REPO_ROOT),
                          capture_output=True, text=True, timeout=120)

    assert done.returncode == 0, "importing listener failed without a host API"
    assert "imported" in done.stdout


# ---- Refresh: stop -> re-initialize -> read -> restart if listening -------

def test_refresh_stops_the_stream_before_it_reinitializes_portaudio(
        tmp_path, model, windows, monkeypatch):
    """Gate 1 note 3's order: the run is stopped BEFORE Pa_Initialize runs."""
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    reinitialized = []

    def recording_reinitialize():
        # the listener is stopped and its thread joined already
        reinitialized.append((controller.listening,
                              len(app_helpers.listener_threads())))
        listener.reinitialize_audio()

    monkeypatch.setattr(controller_module, "reinitialize_audio",
                        recording_reinitialize)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: len(app_helpers.listener_threads()) == 1)
        window.show_commands_tab()
        require_picker(window)

        window.refresh_microphones_clicked()
        wait_for_refresh(window)

        assert reinitialized == [(False, 0)]
        assert controller.listening is True
        assert len(app_helpers.listener_threads()) == 1
    finally:
        app_helpers.close_controller(controller)


def test_refresh_terminates_and_reinitializes_portaudio_once(
        tmp_path, model, windows, monkeypatch):
    """The re-init pair runs exactly once per Refresh -- counting the calls.

    The global `sd._initialized` counter is 1 again whether or not the pair ran,
    so it cannot tell "ran" from "skipped"; the call counts can.
    """
    counts = {"terminate": 0, "initialize": 0}
    real_terminate, real_initialize = sd._terminate, sd._initialize

    def terminate():
        counts["terminate"] += 1
        real_terminate()

    def initialize():
        counts["initialize"] += 1
        real_initialize()

    monkeypatch.setattr(sd, "_terminate", terminate)
    monkeypatch.setattr(sd, "_initialize", initialize)
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)

        window.refresh_microphones_clicked()
        wait_for_refresh(window)

        assert counts == {"terminate": 1, "initialize": 1}
        assert window.mic_message == "microphones refreshed"
    finally:
        app_helpers.close_controller(controller)


def test_refresh_while_paused_never_starts_the_listener(tmp_path, model, windows):
    """Refresh only restarts a run that was listening before it."""
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        assert controller.listening is False

        window.refresh_microphones_clicked()
        wait_for_refresh(window)

        assert controller.listening is False
        assert controller.snapshot()["state"] == "paused"
        assert app_helpers.listener_threads() == []
        assert window.mic_names == input_device_names()
    finally:
        app_helpers.close_controller(controller)


def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
        tmp_path, model, windows):
    """A Refresh must not silently drop the selection the user just made."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")      # mic_device: null
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        window.mic_menu.set(name)              # shown, not applied yet

        window.refresh_microphones_clicked()
        wait_for_refresh(window)

        assert window.mic_menu.get() == name   # the pick survived the refresh
        assert written(path).get("mic_device") is None
        assert window.mic_message == "microphones refreshed"

        pick(window, name)                     # the real pick applies it
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == name
        assert window.mic_message == ""        # the old notice is stale
    finally:
        app_helpers.close_controller(controller)


def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows):
    """A mic pick is not the form's Save: an open draft must survive it."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        editor_helpers.add_command(window, "clip that now", "ctrl+shift+k")
        assert window.form_open is True

        pick(window, name)                     # a mic pick is not the form's Save
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == name
        assert window.form_open is True
        assert window.phrase_var.get() == "clip that now"
        assert window.hotkey_var.get() == "ctrl+shift+k"
        assert written(path)["commands"] == ONE_COMMAND
    finally:
        app_helpers.close_controller(controller)


# ---- the console wrapper, the other consumer of a warning ----------------

def test_the_console_wrapper_prints_a_phraseless_warning(tmp_path, unique_lock_name,
                                                        monkeypatch, capsys):
    """The mic warning has no "phrase": the console wrapper must not raise."""
    message = "microphone 'Microphone (gone)' not found, using the Windows default"
    events = queue.Queue()
    events.put({"type": "warning", "phrase": "discord clip that",
                "message": "ignoring this command"})
    events.put({"type": "warning", "message": message})
    events.put({"type": "stopped"})

    class FakeListener:
        def __init__(self):
            self.events = events
            self.stop_event = threading.Event()

        def run(self):
            pass

    monkeypatch.setattr(discord_clip_voice, "build_listener",
                        lambda config: FakeListener())
    try:
        code = discord_clip_voice.main(settings_path=tmp_path / "settings.json",
                                       lock_name=unique_lock_name)
    except KeyError as exc:
        pytest.fail(f"the console wrapper raised {exc!r} on a warning without "
                    "a phrase", pytrace=False)

    out = capsys.readouterr().out
    assert code == 0
    assert 'Skipped "discord clip that": ignoring this command' in out
    assert message in out


# ---- v2-04: the dropdown pick IS the apply --------------------------------

def test_a_pick_of_the_device_in_use_starts_no_apply(tmp_path, model, windows):
    """Gate 1: a pick that changes nothing writes nothing and restarts nothing."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json", mic_device=name)
    before = path.read_text(encoding="utf-8")
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        assert window.mic_menu.get() == name

        pick(window, name)

        assert window.apply_running is False, "a pick of the device in use applied"
        window.drain()
        assert path.read_text(encoding="utf-8") == before
        assert window.apply_message == ""
    finally:
        app_helpers.close_controller(controller)


def test_a_pick_while_paused_saves_the_file_and_keeps_it_paused(tmp_path, model,
                                                               windows):
    """Gate 1: the pick applies through the one path; a paused app stays paused."""
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")          # mic_device: null
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        window.show_commands_tab()
        require_picker(window)
        assert controller.listening is False

        pick(window, name)
        editor_helpers.wait_for_apply(window, controller)

        assert written(path)["mic_device"] == name
        assert controller.listening is False
        assert controller.snapshot()["state"] == "paused"
        assert app_helpers.listener_threads() == []
    finally:
        app_helpers.close_controller(controller)


def test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab(
        tmp_path, model, windows, monkeypatch):
    """REGRESSION: MICERR_REG - a refused pick reports ON THE SETTINGS TAB.

    The pick applies through the ONE path with `closes_form=False`, so a save
    failure used to put its text in `apply_message` -- painted only on the
    Commands tab -- while `_mic_key` stayed the saved value (unchanged by a
    failed save), leaving the option menu on the UNSAVED pick: the screen
    claimed a device the file does not hold.
    """
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")          # mic_device: null
    before = path.read_bytes()
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        open_settings_tab(window)
        require_picker(window)
        assert window.mic_menu.get() == MIC_DEFAULT
        assert window.mic_message == ""

        def boom(*args, **kwargs):
            raise OSError("disk full (injected)")

        monkeypatch.setattr(settings, "save", boom)
        pick(window, name)                       # the save really runs and fails
        editor_helpers.wait_for_apply(window, controller)

        expected = "could not save the settings: disk full (injected)"
        assert window.mic_message == expected
        assert window.mic_notice_label.cget("text") == expected
        assert window.mic_menu.get() == MIC_DEFAULT   # the SAVED device, not the pick
        assert window.apply_message == ""            # nothing was saved on Commands
        assert path.read_bytes() == before
        assert controller.listening is False
        assert controller.snapshot()["state"] == "paused"
        assert app_helpers.listener_threads() == []
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_mic_save_while_listening_does_not_restart_the_run(
        tmp_path, model, windows, monkeypatch):
    """A refused pick leaves the one running listener exactly as it was.

    `apply_settings` returns before any stop/start (controller.py:552-555), so
    the same thread object keeps running and the picker still shows the saved
    device.
    """
    inputs = mme_inputs()
    if not inputs:
        pytest.skip("this PC has no input device")
    _, name = inputs[-1]
    path = write_settings(tmp_path / "settings.json")
    before = path.read_bytes()
    controller = make_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: len(app_helpers.listener_threads()) == 1)
        running = app_helpers.listener_threads()[0]
        open_settings_tab(window)
        require_picker(window)

        def boom(*args, **kwargs):
            raise OSError("disk full (injected)")

        monkeypatch.setattr(settings, "save", boom)
        pick(window, name)
        editor_helpers.wait_for_apply(window, controller)

        assert window.mic_message == (
            "could not save the settings: disk full (injected)")
        assert window.mic_menu.get() == MIC_DEFAULT
        assert path.read_bytes() == before
        assert controller.listening is True
        assert controller.snapshot()["state"] == "listening"
        threads = app_helpers.listener_threads()
        assert len(threads) == 1
        assert threads[0] is running               # never restarted
    finally:
        app_helpers.close_controller(controller)
