"""
The "Sound on trigger" cue (v2-04, audible since v2-07): a ~150 ms WAV held in
memory, stdlib only.

Why the caller needs a worker thread: CPython's winsound module "does not
support playing from a memory image asynchronously, so a combination of this
flag [SND_MEMORY] and SND_ASYNC will raise RuntimeError"
(C:\\Program Files\\Python312\\Doc\\html\\library\\winsound.html, SND_MEMORY note;
measured here: SND_MEMORY == 4, SND_ASYNC == 1). The blocking SND_MEMORY call is
therefore the whole of `play_click()` and the controller runs it on its own
`vcv-sound` daemon thread, never on the listener's recognition path.

Why 150 ms (v2-07, measured on the user's PC 2026-12-05): the old 30 ms cue
(rms -13.2 dBFS) played with no error and was NOT heard, while a 400 ms 1 kHz
tone (rms -9.0 dBFS) played on the same endpoint WAS -- a level gap of only
4.2 dB, so the cue is length-bound. 150 ms is 5x the length reported silent and
2.7x under the reference tone, still a blip. Two notes (660 Hz then 990 Hz),
peak 0.5, and a 5 ms RAISED-COSINE fade in and out of each note: a linear fade
measured 6.4% of full scale in the first millisecond (an audible tick), the
raised cosine measures under 5%.

The WAV is generated once with the stdlib (`array` + `wave`); numpy is excluded
from the frozen build (L49). `wave.open(file, "wb")` is documented at
https://docs.python.org/3/library/wave.html#wave.open and
`winsound.PlaySound` at
https://docs.python.org/3/library/winsound.html#winsound.PlaySound.
SND_NODEFAULT keeps a missing sound device from falling back to the system
beep: a cue that cannot play is silent, not a wrong noise.
"""

import array
import io
import math
import wave

import winsound

SAMPLE_RATE = 16000          # the listener's rate; no resampling anywhere
# v2-07: 75 ms of 660 Hz then 75 ms of 990 Hz = 150 ms exactly (see the module
# docstring for why 150 ms and not the old 30 ms).
CUE_NOTES = ((660.0, 0.075), (990.0, 0.075))
# v3-14: the pause/resume state cues. Rising = listening resumed, falling =
# paused; 75 ms per note keeps the same 150 ms blip as the fired-command cue.
RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))
PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))
CUE_PEAK = 0.5             # of full scale, so it is audible but not harsh
FADE_SECONDS = 0.005       # 5 ms raised-cosine in and out of each note: no pop


def _fade(index, frames, fade):
    """A RAISED-COSINE envelope: 0 at the edge, 1 in the note's middle."""
    if index < fade:
        return 0.5 - 0.5 * math.cos(math.pi * index / fade)
    if index >= frames - fade:
        return 0.5 - 0.5 * math.cos(math.pi * (frames - 1 - index) / fade)
    return 1.0


def tone_wav(notes):
    """A valid mono 16-bit WAV of `notes` ((Hz, seconds)...), 150 ms for two.

    The same raised-cosine envelope per note as the v2-07 cue; built once per
    call (measured 1.2 ms).
    """
    fade = int(SAMPLE_RATE * FADE_SECONDS)
    samples = array.array("h")
    for frequency, seconds in notes:
        frames = int(SAMPLE_RATE * seconds)
        for index in range(frames):
            envelope = _fade(index, frames, fade)
            samples.append(int(CUE_PEAK * envelope * 32767 *
                               math.sin(2 * math.pi * frequency * index /
                                        SAMPLE_RATE)))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(samples.tobytes())
    return buffer.getvalue()


def click_wav():
    """The fired-command cue: unchanged bytes (v2-07)."""
    return tone_wav(CUE_NOTES)


def resume_wav():
    """Listening just turned ON: the rising cue (v3-14)."""
    return tone_wav(RESUME_NOTES)


def pause_wav():
    """Listening just turned OFF: the falling cue (v3-14)."""
    return tone_wav(PAUSE_NOTES)


class SoundPlayer:
    """Plays the cue: a BLOCKING SND_MEMORY call, so callers give it a thread.

    The WAV is built lazily once and kept, so the second trigger onwards skips
    the build.
    """

    def __init__(self):
        self._wavs = {}             # name -> the WAV, built lazily once

    def _play(self, name, build):
        data = self._wavs.get(name)
        if data is None:
            data = build()
            self._wavs[name] = data
        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_NODEFAULT)

    def play_click(self):
        self._play("click", click_wav)

    def play_resume(self):
        self._play("resume", resume_wav)

    def play_pause(self):
        self._play("pause", pause_wav)
