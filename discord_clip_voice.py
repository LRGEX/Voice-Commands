"""
Voice trigger for Discord clips.
Say the trigger phrase -> presses Alt+C.

Console wrapper around listener.Listener: the recognition loop runs on a worker
thread and this file only prints the events and turns Ctrl+C into a clean stop.
The loop and its seams live in listener.py; the commands live in settings.py.

Setup (once):
  pip install vosk sounddevice keyboard
  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  and unzip it next to this script.

Run:
  python discord_clip_voice.py
"""

import queue
import threading

import settings
from listener import Listener


def build_listener(config, **kwargs):
    """The Listener for commands[0]; construction loads no model and opens no mic."""
    command = config.commands[0]
    return Listener(phrase=command.phrase, hotkey=command.hotkey,
                    min_confidence=command.min_confidence,
                    cooldown_sec=command.cooldown_sec,
                    mic_device=config.mic_device,
                    model_path=config.model_path,
                    **kwargs)


def main(settings_path=None):
    config, errors = settings.load(settings_path)
    for error in errors:
        print(f"Settings: {error}")
    listener = build_listener(config)
    phrase = config.commands[0].phrase
    worker = threading.Thread(target=listener.run, daemon=True)
    worker.start()
    try:
        while True:
            try:
                event = listener.events.get(timeout=0.25)
            except queue.Empty:
                continue
            kind = event["type"]
            if kind == "listening":
                print(f'Listening for "{phrase}"... (Ctrl+C to quit)')
            elif kind == "triggered":
                print(f"Clipped! (confidence {event['confidence']:.2f})")
            elif kind == "ignored":
                print(f"Heard it but ignored (confidence {event['confidence']:.2f})")
            elif kind == "error":
                print(f"Error: {event['message']}")
            elif kind == "stopped":
                break
    finally:
        listener.stop_event.set()
        worker.join(timeout=2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
