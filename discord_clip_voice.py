"""
Voice trigger for Discord clips.
Say the trigger phrase -> presses Alt+C.

Uses Vosk (offline speech recognition). Anything that isn't the exact
trigger phrase is matched to "[unk]" (unknown) and ignored, so Arabic
speech won't fire it.

Setup (once):
  pip install vosk sounddevice keyboard
  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  and unzip it next to this script.

Run:
  python discord_clip_voice.py
"""

import json
import queue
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
audio = queue.Queue()


def on_audio(indata, frames, time_info, status):
    audio.put(bytes(indata))


def main():
    model = Model(MODEL_PATH)
    # Only two possible results: the phrase, or "[unk]" for everything else.
    rec = KaldiRecognizer(model, 16000, json.dumps([PHRASE, "[unk]"]))
    rec.SetWords(True)
    last_fire = 0.0

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
                           channels=1, device=MIC_DEVICE, callback=on_audio):
        print(f'Listening for "{PHRASE}"... (Ctrl+C to quit)')
        while True:
            if not rec.AcceptWaveform(audio.get()):
                continue
            result = json.loads(rec.Result())
            words = result.get("result", [])
            if result.get("text") != PHRASE or not words:
                continue
            conf = min(w["conf"] for w in words)
            now = time.time()
            if conf >= MIN_CONFIDENCE and now - last_fire > COOLDOWN_SEC:
                keyboard.press_and_release(HOTKEY)
                last_fire = now
                print(f"Clipped! (confidence {conf:.2f})")
            else:
                print(f"Heard it but ignored (confidence {conf:.2f})")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
