"""
The "Sound on trigger" click (v2-04): a ~30 ms WAV held in memory, stdlib only.

Why the caller needs a worker thread: CPython's winsound module "does not
support playing from a memory image asynchronously, so a combination of this
flag [SND_MEMORY] and SND_ASYNC will raise RuntimeError"
(C:\\Program Files\\Python312\\Doc\\html\\library\\winsound.html, SND_MEMORY note;
measured here: SND_MEMORY == 4, SND_ASYNC == 1). The blocking SND_MEMORY call is
therefore the whole of `play_click()` and the controller runs it on its own
`vcv-sound` daemon thread, never on the listener's recognition path.

The WAV is generated once with the stdlib (`array` + `wave`); numpy is excluded
from the frozen build (L49). `wave.open(file, "wb")` is documented at
https://docs.python.org/3/library/wave.html#wave.open and
`winsound.PlaySound` at
https://docs.python.org/3/library/winsound.html#winsound.PlaySound.
SND_NODEFAULT keeps a missing sound device from falling back to the system
beep: a click that cannot play is silent, not a wrong noise.
"""

import array
import io
import math
import wave

import winsound

SAMPLE_RATE = 16000          # the listener's rate; no resampling anywhere
CLICK_SECONDS = 0.03         # ~30 ms: the design's "short click"
CLICK_PEAK = 0.5             # of full scale, so it is audible but not harsh
# A fast attack and a smooth decay (the ear hears a tick, not a pop).
DECAY = 40.0


def click_wav():
    """A valid mono 16-bit WAV of ~30 ms, built once per call (measured 0.36 ms)."""
    frames = int(SAMPLE_RATE * CLICK_SECONDS)
    samples = array.array("h")
    for index in range(frames):
        envelope = math.exp(-DECAY * index / SAMPLE_RATE)
        samples.append(int(CLICK_PEAK * envelope * 32767 *
                           math.sin(2 * math.pi * 1000 * index / SAMPLE_RATE)))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(samples.tobytes())
    return buffer.getvalue()


class SoundPlayer:
    """Plays the click: a BLOCKING SND_MEMORY call, so callers give it a thread.

    The WAV is built lazily once and kept, so the second trigger onwards skips
    the 0.36 ms build.
    """

    def __init__(self):
        self._wav = None

    def play_click(self):
        if self._wav is None:
            self._wav = click_wav()
        winsound.PlaySound(self._wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
