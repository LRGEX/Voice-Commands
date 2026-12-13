"""
Recognition loop for the Discord clip voice trigger.
Say the trigger phrase -> sends the clip hotkey (Alt+C by default).

The loop lives here so a UI can run it on a worker thread, watch what happens
as plain-data events on a queue.Queue, and stop it with a threading.Event.
`run()` is the whole loop; nothing happens at import time.

Uses Vosk (offline speech recognition). The grammar holds every active command
phrase plus "[unk]": anything else is matched to "[unk]" (unknown) and ignored,
so Arabic speech won't fire a command.

Setup (once):
  pip install vosk sounddevice keyboard
  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  and unzip it next to this file.

Run:
  python discord_clip_voice.py      (console wrapper, Ctrl+C to quit)

vosk API used here (Model, KaldiRecognizer, SetWords, AcceptWaveform, Result and
Model.vosk_model_find_word) is the installed package:
%APPDATA%\\Python\\Python312\\site-packages\\vosk\\__init__.py
vosk_model_find_word (:62) returns the model's word id, or -1 when the model does
not know the word -- Vosk then silently drops it from the grammar, so a phrase
with such a word could never match; run() checks every word and warns instead.

sounddevice API used for the microphone (installed 0.5.6,
%APPDATA%\\Python\\Python312\\site-packages\\sounddevice.py):
  query_hostapis (:615) -> {'devices': [device indexes], ...}
  query_devices (:462)  -> {'name', 'max_input_channels', ...} (raises
    PortAudioError for an index PortAudio does not have, :598-608)
  _initialize (:2918) / _terminate (:2946): PortAudio reads the device list
  inside Pa_Initialize and keeps it, so only this pair refreshes it (a mic
  plugged in after start is invisible until then). Neither opens a stream.
A device NAME can never be passed to RawInputStream: `sd.query_devices("<name>")`
raises ValueError "Multiple input/output devices found" as soon as the mic is
listed by more than one host API (:2882-2895), which is the case on this PC.
"""

import array
import dataclasses
import json
import math
import os
import queue
import sys
import threading
import time

import actions
import foreground_app as foreground_app_module
import keyboard
import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

# ---- Settings ----
PHRASE = "discord clip that"          # trigger phrase (lowercase English words)
HOTKEY = "alt+c"                       # Discord clip shortcut
MIN_CONFIDENCE = 0.90                  # raise if it still false-triggers, lower if it misses you
COOLDOWN_SEC = 3                       # ignore repeats within this many seconds
MODEL_PATH = "vosk-model-small-en-us-0.15"
MIC_DEVICE = None                      # None = Windows default mic; or a device name / legacy index
# ------------------

SetLogLevel(-1)

# How long a read waits before re-checking the stop event. A timeout never loses
# a chunk of audio: nothing arrived, so there is nothing to skip.
READ_TIMEOUT = 0.25
MIC_BLOCKSIZE = 8000                   # frames per recognizer chunk (16000 int16 bytes)
MIC_BLOCK_FRAMES = 1600                # frames per mic callback (3200 int16 bytes)
END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
# The level meter's unit: 1600 frames are 0.1 s of 16 kHz audio, so at most 10
# level events per second however fast the chunks arrive (a WAV fixture decodes
# faster than real time, so counting FRAMES is the only cap a fixture can
# measure). One event per FULL block: a trailing partial block emits none.
LEVEL_FRAMES = MIC_BLOCK_FRAMES
LEVEL_BYTES = LEVEL_FRAMES * 2         # 3200 bytes: one level block
RECOGNIZER_BYTES = MIC_BLOCKSIZE * 2   # 16000 bytes: one AcceptWaveform chunk
FULL_SCALE = 32768                     # int16 samples: -32768..32767
# v3-20: the per-command automatic re-fire after a stretch of microphone
# silence. LEVEL_SEC is the length of one level block (the only clock the
# state machine uses: a WAV fixture decodes ~46x faster than real time, so a
# wall clock would make it untestable, L49).
LEVEL_SEC = LEVEL_FRAMES / 16000       # 0.1 s per LEVEL_BYTES block
# v3-37 (F8): a card's "Test voice" window. It is measured in the same level
# blocks (5 s = 50 x 0.1 s), never on a wall clock: a WAV fixture decodes far
# faster than real time, so only the audio clock makes the timeout testable.
VOICE_TEST_BLOCKS = 50
DEFAULT_SILENCE_DELAY_SEC = 2.0
MIN_SILENCE_DELAY_SEC = 0.5
MAX_SILENCE_DELAY_SEC = 10.0
# A quiet room measures well below this; speech and most music above it.
# Kept for callers/tests that pass an explicit fixed threshold (v3-24, I57).
SILENCE_RMS_THRESHOLD = 0.02
# v3-24 (I57): the production default adapts to the room instead of using one
# compile-time cutoff. A -34 dBFS cutoff counted soft speech on a quiet desk
# microphone as silence. The active threshold is SILENCE_SPEECH_MARGIN above a
# rolling ambient noise floor, clamped to a sane range: a quiet room (~0.002)
# gives ~0.005, so soft speech (0.012) resets the counter while genuine silence
# still counts; a noisy room (~0.012) gives ~0.030, so its ambient noise still
# counts as silence. The floor falls fast (DOWN) and rises very slowly (UP, with
# an absolute per-block cap) so sustained speech never drags it up.
MIN_SILENCE_RMS = 0.004
MAX_SILENCE_RMS = 0.05
SILENCE_SPEECH_MARGIN = 2.5
NOISE_FLOOR_SEED_CAP = MAX_SILENCE_RMS / SILENCE_SPEECH_MARGIN   # 0.02
# A block below this is a DIGITAL gap (a WAV's zero padding), not room
# ambience: letting it drag the floor down would then make a noisy room's own
# hum read as speech until the slow upward adaptation recovers (~20 s).
NOISE_FLOOR_MIN_RMS = MIN_SILENCE_RMS / SILENCE_SPEECH_MARGIN    # 0.0016
NOISE_FLOOR_DOWN_ALPHA = 0.5                                   # per 0.1 s block
NOISE_FLOOR_UP_ALPHA = 0.005                                   # per 0.1 s block
NOISE_FLOOR_UP_STEP = 0.00004      # absolute cap per block (0.0004 RMS / s)


def input_level(chunk):
    """The RMS of one int16 mono chunk, normalised to 0..1 (the level meter).

    `array.array('h').frombytes` reads the chunk in the machine's native byte
    order, which is little-endian on Windows (that is what PortAudio's int16
    stream and the WAV fixtures deliver): https://docs.python.org/3/library/
    array.html#array.array.frombytes. A chunk whose byte count is not a whole
    number of samples is truncated (frombytes raises ValueError otherwise).
    Stdlib only: numpy is EXCLUDED from the frozen build (build_exe.py:67), and
    this costs 0.54 ms per 8000-frame chunk (measured).
    """
    samples = array.array("h")
    samples.frombytes(chunk[:len(chunk) - len(chunk) % 2])
    if not samples:
        return 0.0
    total = sum(sample * sample for sample in samples)
    return min(1.0, math.sqrt(total / len(samples)) / FULL_SCALE)


def app_dir():
    """The folder this app lives in: the .exe's folder when frozen, else this file's.

    A relative model_path in settings.json resolves against THIS, never the
    working directory: a shortcut or the login autostart entry gives the process
    another cwd, and the frozen app keeps its model beside VoiceCommands.exe.
    PyInstaller sets `sys.frozen` and `sys.executable` = the .exe
    (https://pyinstaller.org/en/stable/runtime-information.html).
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resolve_model_path(path):
    """`path` like settings.json stores it: absolute is kept, relative joins app_dir()."""
    path = os.fspath(path)
    return path if os.path.isabs(path) else os.path.join(app_dir(), path)


def input_host_api():
    """The one host API the picker lists and the resolver searches: this PC's MME.

    Read on demand, never at import: `sd.default.hostapi` ends in
    `Pa_GetDefaultHostApi` + `_check` (sounddevice.py:2238-2240), which raises on
    a machine that has no host API at all -- an import-time failure there would
    stop the whole app before it could show the problem. Measured here: every
    input of this host API accepts 16000 Hz / 1 ch / int16, while WASAPI refuses
    the rate ("Invalid sample rate [-9997]") and WDM-KS the format ([-9994]).
    """
    return sd.default.hostapi


@dataclasses.dataclass(frozen=True)
class Command:
    """One trigger phrase, the action it runs and the apps it fires in.

    `apps`: the foreground executables (basenames like "Wow.exe") this command
    may fire in, compared case-insensitively; () = any application (v3-10).
    `action_type` / `action_value` / `action_args` (v3-15): the five action
    types of actions.py. The defaults keep every old Command a hotkey command,
    so a hotkey command still carries its short-cut in `hotkey` (and an empty
    action_value); a non-hotkey command may leave `hotkey` empty.
    """

    phrase: str
    hotkey: str
    min_confidence: float
    cooldown_sec: float
    apps: tuple[str, ...] = ()
    action_type: str = actions.ACTION_HOTKEY
    action_value: str = ""
    action_args: str = ""
    # v3-19: a command can be switched off without deleting it, and can carry
    # extra trigger phrasings that share its action, confidence, apps and
    # cooldown. Defaults keep every old caller correct.
    enabled: bool = True
    aliases: tuple[str, ...] = ()
    # v3-20: fire the action ONE more time after the microphone stays quiet for
    # silence_delay_sec (a toggle such as dictation stops without the user
    # saying the phrase again). Off by default, so every old caller is unchanged.
    refire_on_silence: bool = False
    silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC


def command_phrases(command):
    """(primary phrase, *aliases): every spoken text that fires `command`."""
    return (command.phrase, *command.aliases)


def unknown_words(model, phrase):
    """The words of `phrase` this model's vocabulary lacks (find_word < 0).

    Vosk drops a grammar word that is missing from its vocabulary without a
    sound (SetLogLevel(-1) mutes its log), so a phrase with such a word could
    never match. The listener and the commands editor use this one rule.
    """
    return [word for word in phrase.split(" ")
            if model.vosk_model_find_word(word) < 0]


def default_commands():
    """Today's single command, read from this module's constants."""
    return [Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=MIN_CONFIDENCE,
                    cooldown_sec=COOLDOWN_SEC)]


def _input_devices():
    """(index, name) of every input device of input_host_api(), in list order."""
    devices = []
    for index in sd.query_hostapis(input_host_api())["devices"]:
        info = sd.query_devices(index)
        if info["max_input_channels"] > 0:
            devices.append((index, info["name"]))
    return devices


def input_device_names():
    """The input device NAMES of input_host_api(), each name once.

    MME truncates a name to 31 characters, so two identical microphones can
    share one name; the first match in list order wins, here and in the resolver.
    """
    names = []
    for _, name in _input_devices():
        if name not in names:
            names.append(name)
    return names


def resolve_input_device(mic_device):
    """(device index | None, warning | None) for one saved mic_device setting.

    None -> the Windows default (device=None, unchanged). An int is the legacy
    index: honoured on any host API while it is an input device. A str is an
    exact input device NAME of input_host_api() -- first match in list order, so
    two microphones truncated to the same 31-character name pick the first.
    """
    if mic_device is None:
        return None, None
    if isinstance(mic_device, int) and not isinstance(mic_device, bool):
        try:
            info = sd.query_devices(mic_device)
        except (sd.PortAudioError, ValueError):
            return None, (f"microphone device {mic_device} not found, "
                          "using the Windows default")
        if info["max_input_channels"] > 0:
            return mic_device, None
        return None, (f"microphone device {mic_device} is not an input device, "
                      "using the Windows default")
    for index, name in _input_devices():
        if name == mic_device:
            return index, None
    return None, (f"microphone {mic_device!r} not found, "
                  "using the Windows default")


def reinitialize_audio():
    """Make PortAudio re-read its device list (a microphone plugged in later).

    PortAudio builds the list inside Pa_Initialize and keeps it, so only
    Pa_Terminate + Pa_Initialize refreshes it (sounddevice.py:2918/2946). Never
    call this while a stream is open: the controller stops the listener first.
    """
    sd._terminate()
    sd._initialize()


class Listener:
    """The recognition loop, with injectable key sender / audio source / events.

    events: queue.Queue of plain dicts:
      {"type": "listening", "commands": [{"phrase": str, "hotkey": str}, ...]}
      {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float,
       "action_type": str, "action_label": str}[, "auto_refire": True]
       (action_label: the card's
       short label, e.g. "Play / Pause"; the action's own error is a warning;
       auto_refire marks the v3-20 automatic re-fire after silence)
      {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
       "reason": "low-confidence" | "cooldown" | "wrong-app"}
      {"type": "warning", "phrase": str | absent, "message": str}   (a
       phrase with a word this model does not know: left out of the grammar;
       the microphone warning has no phrase at all)
      {"type": "level", "rms": float}   (the input level of the 0.1 s block
       just read, 0..1, at most 10 times per second; the meter only, it changes
       no decision and every other consumer ignores it)
      {"type": "error", "message": str[, "recoverable": True]}
       ("recoverable" marks a microphone/stream failure the controller may
       retry; a missing model, no enabled command and no known phrase stay
       plain)
      {"type": "stopped"}                (always the last event of a run)
      {"type": "voice-test", "token": int, "phrase": str, "spoken": str,
       "confidence": float}   (v3-37: a card's voice test HEARD its
       phrase/alias; nothing was pressed, no cooldown spent, no history row:
       the hold only REPORTS, it never acts)
      {"type": "voice-test-timeout", "token": int}   (its 5 s of audio ended
       with nothing heard)

    commands: the voice commands (settings.Command is this class). None means
    today's single default command.
    audio_source: iterable of bytes chunks (the tests), or None for the real
    microphone. send_key: called with the hotkey string.
    run_action: called with the command to run its action (v3-15); None runs
    actions.execute(command, send_key=self._send_key), so every old test that
    injects send_key keeps working.
    foreground_app: the probe that names the foreground executable for a
    command's `apps` gate; None means foreground_app.foreground_exe (the real
    Win32 call). It is only ever called for a command WITH apps, and only on
    the recognition path.
    mic_device / model_path: the real microphone (None = Windows default, a
    device name, or a legacy index -- resolved at every start) and the model
    directory (settings.py supplies them per run; the defaults are today's values).
    silence_threshold: the RMS below which a 0.1 s block counts as silence
    (v3-20); an explicit number is used exactly as given, while None (the
    production default, v3-24) adapts to the room's noise floor.
    """

    def __init__(self, events=None, stop_event=None, send_key=None,
                 audio_source=None, model=None, commands=None,
                 mic_device=MIC_DEVICE, model_path=MODEL_PATH,
                 foreground_app=None, run_action=None,
                 silence_threshold=None):
        self.events = events if events is not None else queue.Queue()
        self.stop_event = stop_event if stop_event is not None else threading.Event()
        self._send_key = send_key if send_key is not None else keyboard.press_and_release
        self._run_action = (run_action if run_action is not None
                            else lambda command: actions.execute(
                                command, send_key=self._send_key))
        # Resolved HERE, not as a default argument: the parameter name would
        # shadow the module of the same name inside __init__ (v3-10).
        self._foreground_app = (foreground_app if foreground_app is not None
                                else foreground_app_module.foreground_exe)
        self.audio_source = audio_source
        self.model = model
        self.commands = list(default_commands() if commands is None else commands)
        self.mic_device = mic_device
        self.model_path = resolve_model_path(model_path)
        self._silence_threshold = silence_threshold
        # The real stream's finished_callback event (set by _open_source); None
        # for an injected iterable source or a test that overrides _open_source.
        self._stream_finished = None
        # v3-37 (F8): the ONE card's voice test, or None. A plain attribute
        # (no lock): the controller writes it from another thread and the run
        # reads it in _accept, so the Tk thread never waits for anything.
        self._voice_test = None

    # ---- a card's voice test (v3-37) -------------------------------------
    def begin_voice_test(self, phrases, token=None):
        """Hold ONE command's phrases for VOICE_TEST_BLOCKS level blocks.

        While the hold lasts, `_accept` REPORTS a match (its confidence) instead
        of running the action, playing the sound, spending the cooldown or
        writing history, and the hold is cleared at once so normal recognition
        resumes. Every other command, and every run with no hold, behaves
        exactly as before (`_voice_test is None`).
        """
        self._voice_test = {"phrases": tuple(phrases), "token": token,
                            "blocks_left": VOICE_TEST_BLOCKS}

    def end_voice_test(self):
        """Drop the hold (a cancelled test, a tab change, a run ending)."""
        self._voice_test = None

    def run(self):
        """Run the loop until the stop event is set, the source ends, or an error."""
        if not self.commands:
            # v3-38 (I67): 0 commands is a normal state, not the "no enabled
            # command" error: there is nothing to recognise, so the microphone
            # is never opened (the controller does not even build a Listener).
            self.events.put({"type": "stopped"})
            return
        audio = queue.Queue()
        source_done = threading.Event()
        self._stream_finished = None
        try:
            model = self.model if self.model is not None else Model(self.model_path)
            if not any(command.enabled for command in self.commands):
                self.events.put({"type": "error",
                                 "message": "no enabled command: enable at least one "
                                            "command to listen"})
                return
            active = self._known_commands(model)
            if not active:
                self.events.put({"type": "error",
                                 "message": "no command left: every phrase has a word "
                                            "this model does not know"})
                return
            # Only two possible results: one known phrase/alias, or "[unk]" for
            # everything else -- so other speech (Arabic included) never matches.
            # (command, its known spoken texts): a command with an unknown
            # primary phrase stays active through a known alias.
            phrases = [text for _, texts in active for text in texts]
            rec = KaldiRecognizer(model, 16000,
                                  json.dumps([*phrases, "[unk]"]))
            rec.SetWords(True)
            by_phrase = {text: command for command, texts in active
                         for text in texts}
            # One cooldown per command: an alias and the primary phrase share it.
            last_fire = {command.phrase: 0.0 for command, _ in active}

            with self._open_source(audio, source_done) as source:
                self.events.put({"type": "listening",
                                 "commands": [{"phrase": command.phrase,
                                               "hotkey": command.hotkey}
                                              for command, _ in active]})
                level_tail = b""
                chunk_tail = b""
                # v3-37: the level blocks read in the current iteration. The
                # hold is decremented AFTER _accept (gate 1 note 2), so a phrase
                # spoken in the window's last chunk is still seen.
                hold_blocks = 0
                # v3-20: ONE pending automatic re-fire, run-local, so a stop or
                # the end of the audio discards it for free. It is armed only by
                # a command with refire_on_silence, and it is single-shot.
                refire = {"command": None, "quiet_blocks": 0, "target_blocks": 0}
                # v3-24 (I57): the adaptive room estimate, run-local. None until
                # the first level block seeds it, and unused when the caller
                # passed an explicit fixed silence_threshold.
                noise_floor = None
                while True:
                    if self.stop_event.is_set():
                        break
                    try:
                        chunk = audio.get(timeout=READ_TIMEOUT)
                    except queue.Empty:
                        # A real stream PortAudio has shut down (an unplugged
                        # or out-of-range microphone) never delivers again:
                        # raise the ONE error this run reports, recoverable
                        # while the user did not ask to stop (v3-23).
                        if not self.stop_event.is_set() and self._stream_dead(source):
                            raise sd.PortAudioError(
                                "audio input stream stopped unexpectedly")
                        continue
                    if chunk is END_OF_AUDIO:
                        # A short tail (< 0.5 s) is passed to the recognizer
                        # exactly as it always was: the pre-v2-06 loop read the
                        # real mic in 8000-frame blocks and handed the last
                        # partial chunk to AcceptWaveform too.
                        if chunk_tail:
                            self._accept(rec, chunk_tail, by_phrase, last_fire,
                                         refire)
                        break
                    # The level of each 0.1 s block, on the SAME bytes that go
                    # to AcceptWaveform below: no second stream, no extra mic
                    # access, and recognition is untouched.
                    level_tail += chunk
                    hold_blocks = 0
                    while len(level_tail) >= LEVEL_BYTES:
                        block = level_tail[:LEVEL_BYTES]
                        level_tail = level_tail[LEVEL_BYTES:]
                        hold_blocks += 1
                        rms = input_level(block)
                        self.events.put({"type": "level", "rms": rms})
                        # v3-24: the fixed cutoff is only for an explicit
                        # caller; production follows the room. The floor seed is
                        # capped so a stream opening on loud speech cannot pin
                        # it high, and downward adaptation is fast while upward
                        # is rate-limited so sustained speech never reads as
                        # ambient noise.
                        if self._silence_threshold is not None:
                            silence_threshold = self._silence_threshold
                        else:
                            if noise_floor is None:
                                noise_floor = min(
                                    max(rms, NOISE_FLOOR_MIN_RMS),
                                    NOISE_FLOOR_SEED_CAP)
                            elif rms < noise_floor:
                                if rms >= NOISE_FLOOR_MIN_RMS:
                                    noise_floor += NOISE_FLOOR_DOWN_ALPHA * (
                                        rms - noise_floor)
                            else:
                                noise_floor += min(
                                    NOISE_FLOOR_UP_ALPHA * (rms - noise_floor),
                                    NOISE_FLOOR_UP_STEP)
                            silence_threshold = min(
                                MAX_SILENCE_RMS,
                                max(MIN_SILENCE_RMS,
                                    noise_floor * SILENCE_SPEECH_MARGIN))
                        # The silence re-fire counts these blocks, never a clock:
                        # a fixture decoding faster than real time stays exact.
                        if refire["command"] is not None:
                            if rms < silence_threshold:
                                refire["quiet_blocks"] += 1
                            else:
                                refire["quiet_blocks"] = 0
                            if refire["quiet_blocks"] >= refire["target_blocks"]:
                                # A stop arriving mid-chunk wins: the pending
                                # re-fire is dropped, never fired.
                                if self.stop_event.is_set():
                                    break
                                command = refire["command"]
                                # Disarm FIRST: one re-fire per arm, never a loop.
                                refire["command"] = None
                                refire["quiet_blocks"] = 0
                                refire["target_blocks"] = 0
                                self._refire(command, last_fire)
                    # Rejoin the blocks into the recognizer's 0.5 s chunks, so
                    # its input (bytes AND boundaries) is what the 8000-frame
                    # stream gave before.
                    chunk_tail += chunk
                    while len(chunk_tail) >= RECOGNIZER_BYTES:
                        piece = chunk_tail[:RECOGNIZER_BYTES]
                        chunk_tail = chunk_tail[RECOGNIZER_BYTES:]
                        self._accept(rec, piece, by_phrase, last_fire, refire)
                    # v3-37: the hold's own clock, on the audio's blocks (never
                    # a wall clock), and AFTER this iteration's _accept calls.
                    hold = self._voice_test
                    if hold is not None and hold_blocks:
                        hold["blocks_left"] -= hold_blocks
                        if hold["blocks_left"] <= 0:
                            self._voice_test = None
                            self.events.put({"type": "voice-test-timeout",
                                             "token": hold["token"]})
        except sd.PortAudioError as exc:
            # The microphone failed (open or mid-run). It is RECOVERABLE only
            # when the user did not ask to stop: the controller may retry it.
            # A missing model / no command / no known phrase never reaches here.
            event = {"type": "error", "message": str(exc)}
            if not self.stop_event.is_set():
                event["recoverable"] = True
            self.events.put(event)
        except Exception as exc:                      # noqa: BLE001 - reported as an event
            self.events.put({"type": "error", "message": str(exc)})
        finally:
            self.events.put({"type": "stopped"})

    def _stream_dead(self, source):
        """Has the real input stream ended while we did not ask it to?

        sounddevice's RawInputStream sets `.active` False once the stream
        stops on its own (sounddevice.py:1022-1035) and calls
        `finished_callback` when PortAudio finishes it (:936-948); a device
        removal is exactly one of those. `_IterableSource` (and a test
        subclass) has neither attribute, so it is never reported as dead.
        """
        finished = getattr(self, "_stream_finished", None)
        if finished is not None and finished.is_set():
            return True
        try:
            return getattr(source, "active", None) is False
        except Exception:                      # noqa: BLE001 - a closed stream
            return True

    def _accept(self, rec, chunk, by_phrase, last_fire, refire):
        """Feed ONE recognizer chunk and run today's fire path on its result."""
        if not rec.AcceptWaveform(chunk):
            return
        result = json.loads(rec.Result())
        words = result.get("result", [])
        # Exact text equality with one command phrase: a result holding
        # two phrases or extra words fires nothing (load-bearing).
        command = by_phrase.get(result.get("text"))
        if command is None or not words:
            return
        conf = min(w["conf"] for w in words)
        # v3-37 (F8): a running card's voice test REPORTS this command's own
        # confidence and nothing else -- no action, no trigger sound, no
        # cooldown, no history row. The hold clears on the match, so speech
        # after it is recognised (and acted on) exactly as always.
        hold = self._voice_test
        if hold is not None and result.get("text") in hold["phrases"]:
            self._voice_test = None
            self.events.put({"type": "voice-test", "token": hold["token"],
                             "phrase": command.phrase,
                             "spoken": result.get("text"),
                             "confidence": conf})
            return
        if conf < command.min_confidence:
            self._ignore(command, conf, "low-confidence")
            return
        # Per-command app filter (v3-10): only a command WITH apps probes the
        # foreground, and a miss sends nothing and spends no cooldown -- the
        # next recognition can still fire (the cooldown write is below).
        if command.apps:
            current = self._foreground_app()
            allowed = {app.lower() for app in command.apps}
            if current is None or current.lower() not in allowed:
                self._ignore(command, conf, "wrong-app")
                return
        now = time.time()
        if now - last_fire[command.phrase] <= command.cooldown_sec:
            self._ignore(command, conf, "cooldown")
            return
        try:
            self._run_action(command)
        except Exception as exc:                      # noqa: BLE001 - a bad action is data
            # A broken action (a deleted exe, a refused browser call) warns
            # instead of killing the loop; the cooldown is spent so it warns at
            # most once per window instead of on every recognition.
            last_fire[command.phrase] = now
            self.events.put({"type": "warning", "phrase": command.phrase,
                             "message": str(exc)})
            return
        last_fire[command.phrase] = now
        self.events.put({"type": "triggered", "phrase": command.phrase,
                         "hotkey": command.hotkey, "confidence": conf,
                         "action_type": command.action_type,
                         "action_label": actions.action_summary(command)})
        # v3-20 arm/cancel. A second manual fire of the SAME command before the
        # silence delay expires CANCELS the pending re-fire and never re-arms
        # it, so a manual toggle-off can never be toggled back ON by silence.
        # A command without refire_on_silence never arms and never clears
        # another command's pending re-fire (its speech resets the counter).
        if command.refire_on_silence:
            if refire["command"] is command:
                refire["command"] = None
                refire["quiet_blocks"] = 0
                refire["target_blocks"] = 0
            else:
                refire["command"] = command
                refire["quiet_blocks"] = 0
                refire["target_blocks"] = max(
                    1, round(command.silence_delay_sec / LEVEL_SEC))

    def _refire(self, command, last_fire):
        """Fire `command` ONE more time after a stretch of microphone silence.

        Deliberately ignores `command.apps` and the cooldown: this is the other
        half of a toggle (stop dictation after the user switched windows), so it
        must reach the action their own trigger reached. Same warning handling as
        the normal fire path: a broken action warns instead of stopping the loop.
        """
        try:
            self._run_action(command)
        except Exception as exc:                      # noqa: BLE001 - a bad action is data
            last_fire[command.phrase] = time.time()
            self.events.put({"type": "warning", "phrase": command.phrase,
                             "message": str(exc)})
            return
        last_fire[command.phrase] = time.time()
        self.events.put({"type": "triggered", "phrase": command.phrase,
                         "hotkey": command.hotkey, "confidence": 1.0,
                         "action_type": command.action_type,
                         "action_label": actions.action_summary(command),
                         "auto_refire": True})

    def _known_commands(self, model):
        """The enabled commands with at least one known phrase/alias.

        Vosk drops grammar words that are missing from its vocabulary without a
        sound (SetLogLevel(-1) mutes its log), so such a phrase could never match.
        A disabled command is dropped BEFORE the word check (no warning), and a
        command stays active while at least one of its phrases is known.
        """
        active = []
        for command in self.commands:
            if command.enabled is False:
                continue
            known = []
            for text in command_phrases(command):
                unknown = unknown_words(model, text)
                if unknown:
                    self.events.put({"type": "warning", "phrase": text,
                                     "message": "ignoring this phrase, the model does "
                                                "not know: " + ", ".join(unknown)})
                    continue
                known.append(text)
            if not known:
                continue
            active.append((command, known))
        return active

    def _ignore(self, command, conf, reason):
        self.events.put({"type": "ignored", "phrase": command.phrase,
                         "hotkey": command.hotkey, "confidence": conf,
                         "reason": reason})

    def _open_source(self, audio, source_done):
        if self.audio_source is None:
            # Resolved at EVERY start: a saved name survives a replug or reboot
            # (an index does not), and a missing one falls back to the default
            # with a warning instead of failing the run.
            device, warning = resolve_input_device(self.mic_device)
            if warning is not None:
                self.events.put({"type": "warning", "message": warning})
            # finished_callback (sounddevice.py:936-948, installed 0.5.6) fires
            # when PortAudio ends the stream itself (e.g. the mic was removed),
            # so run() can tell a device loss from the user's own stop.
            finished = threading.Event()
            self._stream_finished = finished
            return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCK_FRAMES,
                                     dtype="int16", channels=1, device=device,
                                     finished_callback=finished.set,
                                     callback=lambda indata, frames, time_info, status:
                                     audio.put(bytes(indata)))
        return _IterableSource(self.audio_source, audio, source_done)


class _IterableSource:
    """Feed the chunks of a plain bytes iterable into the audio queue."""

    def __init__(self, chunks, audio, source_done):
        self.chunks = chunks
        self.audio = audio
        self.source_done = source_done
        self.thread = None

    def __enter__(self):
        self.thread = threading.Thread(target=self._feed, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.source_done.set()
        return False

    def _feed(self):
        try:
            for chunk in self.chunks:
                if self.source_done.is_set():
                    return
                self.audio.put(chunk)
        finally:
            self.audio.put(END_OF_AUDIO)
