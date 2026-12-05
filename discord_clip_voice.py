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
import sys
import threading

import instance_lock
import settings
from listener import Listener


def build_listener(config, **kwargs):
    """The Listener for every configured command; construction loads no model and
    opens no mic (run() does the vocabulary check and the recognition)."""
    return Listener(commands=config.commands,
                    mic_device=config.mic_device,
                    model_path=config.model_path,
                    **kwargs)


def main(settings_path=None, lock_name=None):
    """Run the console listener until Ctrl+C; returns the process exit code.

    The single-instance lock comes FIRST and is the same one the tray app
    (app.py) takes: a second start must not even load -- let alone create --
    settings.json, and two listeners would press the hotkey twice.
    """
    lock = instance_lock.InstanceLock(lock_name)
    if not lock.acquire():
        print("Voice Commands: already running")
        return 0
    try:
        config, errors = settings.load(settings_path)
        for error in errors:
            print(f"Settings: {error}")
        listener = build_listener(config)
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
                    # The post-vocabulary-check list: exactly what can fire now.
                    listing = "; ".join(f'"{command["phrase"]}" -> {command["hotkey"]}'
                                        for command in event["commands"])
                    print(f"Listening for {listing}... (Ctrl+C to quit)")
                elif kind == "warning":
                    # Not every warning names a command: the microphone warning
                    # has no "phrase" (the tray's controller reads it the same way).
                    phrase = event.get("phrase")
                    if phrase is None:
                        print(f"Warning: {event['message']}")
                    else:
                        print(f'Skipped "{phrase}": {event["message"]}')
                elif kind == "triggered":
                    print(f'Clipped! "{event["phrase"]}" -> {event["hotkey"]} '
                          f"(confidence {event['confidence']:.2f})")
                elif kind == "ignored":
                    print(f'Heard "{event["phrase"]}" but ignored: {event["reason"]} '
                          f"(confidence {event['confidence']:.2f})")
                elif kind == "error":
                    print(f"Error: {event['message']}")
                elif kind == "stopped":
                    break
        finally:
            listener.stop_event.set()
            worker.join(timeout=2)
        return 0
    finally:
        lock.release()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
