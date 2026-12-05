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
import threading
import time

import pytest
import sounddevice as sd

import app_helpers
import controller as controller_module
import listener
import settings

MIC_DEFAULT = "Windows default"
ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
MIC_COLUMNS = ("mic_menu", "mic_apply_button", "mic_refresh_button",
               "mic_notice_label")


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


# ---- files ----------------------------------------------------------------

def write_settings(path, **extra):
    data = {"commands": ONE_COMMAND}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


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
