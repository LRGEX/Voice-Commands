"""
Recognition loop for the Discord clip voice trigger.
Say the trigger phrase -> sends the clip hotkey (Alt+C by default).

The loop lives here so a UI can run it on a worker thread, watch what happens
as plain-data events on a queue.Queue, and stop it with a threading.Event.
`run()` is the whole loop; nothing happens at import time.

Uses Vosk (offline speech recognition). Anything that isn't the exact
trigger phrase is matched to "[unk]" (unknown) and ignored, so Arabic
speech won't fire it.

Setup (once):
  pip install vosk sounddevice keyboard
  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  and unzip it next to this file.

Run:
  python discord_clip_voice.py      (console wrapper, Ctrl+C to quit)

vosk API used here (Model, KaldiRecognizer, SetWords, AcceptWaveform, Result)
is the installed package: %APPDATA%\\Python\\Python312\\site-packages\\vosk\\__init__.py
"""

import json
import queue
import threading
import time

import keyboard
import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

# ---- Settings ----
PHRASE = "discord clip that"          # trigger phrase (lowercase English words)
HOTKEY = "alt+c"                       # Discord clip shortcut
MIN_CONFIDENCE = 0.90                  # raise if it still false-triggers, lower if it misses you
COOLDOWN_SEC = 3                       # ignore repeats within this many seconds
MODEL_PATH = "vosk-model-small-en-us-0.15"
MIC_DEVICE = None                      # None = Windows default mic; or set an index from sd.query_devices()
# ------------------

SetLogLevel(-1)

# How long a read waits before re-checking the stop event. A timeout never loses
# a chunk of audio: nothing arrived, so there is nothing to skip.
READ_TIMEOUT = 0.25
MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
END_OF_AUDIO = object()                # sentinel: the injected source is exhausted


class Listener:
    """The recognition loop, with injectable key sender / audio source / events.

    events: queue.Queue of plain dicts:
      {"type": "listening"}
      {"type": "triggered", "phrase": str, "confidence": float}
      {"type": "ignored", "phrase": str, "confidence": float,
       "reason": "low-confidence" | "cooldown"}
      {"type": "error", "message": str}
      {"type": "stopped"}                (always the last event of a run)

    audio_source: iterable of bytes chunks (the tests), or None for the real
    microphone. send_key: called with the hotkey string.
    mic_device / model_path: the real microphone and the model directory
    (settings.py supplies them per run; the defaults are today's values).
    """

    def __init__(self, events=None, stop_event=None, send_key=None,
                 audio_source=None, model=None, phrase=PHRASE, hotkey=HOTKEY,
                 min_confidence=MIN_CONFIDENCE, cooldown_sec=COOLDOWN_SEC,
                 mic_device=MIC_DEVICE, model_path=MODEL_PATH):
        self.events = events if events is not None else queue.Queue()
        self.stop_event = stop_event if stop_event is not None else threading.Event()
        self._send_key = send_key if send_key is not None else keyboard.press_and_release
        self.audio_source = audio_source
        self.model = model
        self.phrase = phrase
        self.hotkey = hotkey
        self.min_confidence = min_confidence
        self.cooldown_sec = cooldown_sec
        self.mic_device = mic_device
        self.model_path = model_path

    def run(self):
        """Run the loop until the stop event is set, the source ends, or an error."""
        audio = queue.Queue()
        source_done = threading.Event()
        try:
            model = self.model if self.model is not None else Model(self.model_path)
            # Only two possible results: the phrase, or "[unk]" for everything else.
            rec = KaldiRecognizer(model, 16000, json.dumps([self.phrase, "[unk]"]))
            rec.SetWords(True)
            last_fire = 0.0

            with self._open_source(audio, source_done):
                self.events.put({"type": "listening"})
                while True:
                    if self.stop_event.is_set():
                        break
                    try:
                        chunk = audio.get(timeout=READ_TIMEOUT)
                    except queue.Empty:
                        continue
                    if chunk is END_OF_AUDIO:
                        break
                    if not rec.AcceptWaveform(chunk):
                        continue
                    result = json.loads(rec.Result())
                    words = result.get("result", [])
                    if result.get("text") != self.phrase or not words:
                        continue
                    conf = min(w["conf"] for w in words)
                    if conf < self.min_confidence:
                        self._ignore(conf, "low-confidence")
                        continue
                    now = time.time()
                    if now - last_fire <= self.cooldown_sec:
                        self._ignore(conf, "cooldown")
                        continue
                    self._send_key(self.hotkey)
                    last_fire = now
                    self.events.put({"type": "triggered", "phrase": result.get("text"),
                                     "confidence": conf})
        except Exception as exc:                      # noqa: BLE001 - reported as an event
            self.events.put({"type": "error", "message": str(exc)})
        finally:
            self.events.put({"type": "stopped"})

    def _ignore(self, conf, reason):
        self.events.put({"type": "ignored", "phrase": self.phrase,
                         "confidence": conf, "reason": reason})

    def _open_source(self, audio, source_done):
        if self.audio_source is None:
            return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCKSIZE,
                                     dtype="int16", channels=1, device=self.mic_device,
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
