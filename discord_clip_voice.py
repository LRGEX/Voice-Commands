"""
Voice trigger for Discord clips.
Say the trigger phrase -> presses Alt+C.

Console wrapper around listener.Listener: the recognition loop runs on a worker
thread and this file only prints the events and turns Ctrl+C into a clean stop.
The loop, the settings and the seams live in listener.py.

Setup (once):
  pip install vosk sounddevice keyboard
  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  and unzip it next to this script.

Run:
  python discord_clip_voice.py
"""

import queue
import threading

from listener import PHRASE, Listener


def main():
    listener = Listener()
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
                print(f'Listening for "{PHRASE}"... (Ctrl+C to quit)')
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
