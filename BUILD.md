# Building the frozen app (`VoiceCommands.exe`)

`build_exe.py` runs PyInstaller and produces a **one-folder, windowed** build: the
app runs with no Python installed and no console window, and the Vosk model is
copied beside the executable.

## What you need

- Python 3.12 (the same one the app runs on) with the runtime packages from
  `requirements.txt` installed.
- PyInstaller 6.22.3: `py -3 -m pip install "pyinstaller==6.22.3"`.
  Its `Scripts\` folder is not on `PATH` here, which is why the build calls
  `py -3 -m PyInstaller`.
- The model folder `vosk-model-small-en-us-0.15\` in the repo (Start.bat
  downloads it on a fresh checkout).

## Build

From the repo root:

```
py -3 build_exe.py
```

The script prints the exe path, the folder size and the self-test command. It
also takes `--dist`, `--work`, `--spec` (where the output, the build's working
files and the generated `.spec` go) and `--model` (another model folder).

## Output

```
dist\VoiceCommands\VoiceCommands.exe          the app (no console window)
dist\VoiceCommands\_internal\                 PyInstaller 6 puts the program's files here
dist\VoiceCommands\vosk-model-small-en-us-0.15\   a COPY of the model
build\                                        PyInstaller's working files
```

`build\` and `dist\` are gitignored. The build copies the source model folder and
never changes it.

**Measured on this PC** (Windows 11, Python 3.12.10, PyInstaller 6.22.3):
**177 MB total**, **30 s** for the whole build (the cache is cleared first;
the first, cold build took 2 m 18 s) plus the frozen self-test run below.
Without the trimmed module list below the folder is 267 MB.

## Does it work? The self-test

A windowed .exe has no console, so the report file is the evidence:

```
dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.txt"
```

Exit code 0 means every check passed. The report lists one line per check:

```
OK imports -- 7 modules
OK settings -- C:\Users\...\settings.json (1 command(s))
OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
OK grammar -- 1 phrase(s) + [unk]
OK devices -- 39 device(s)
OK tk -- withdrawn root created and destroyed
OK tray -- pystray 64x64 icon image
RESULT: ok
```

The same checks run from source: `py -3 app.py --self-test --report FILE`
(add `--settings FILE` to check another settings file). The self-test opens no
microphone stream, presses no key, shows nothing on screen and writes no
settings file; it runs **before** the single-instance lock, so it also works
while the tray app is running.

The slow test builds the real .exe and runs it:

```
VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow
```

It builds into a temporary folder, runs the exe's self-test from another working
directory, deletes the temporary `dist`/`build` folders and prints the frozen
folder's size.

## Why the model is copied, not bundled

PyInstaller's `--add-data` puts files under `_internal\` in a one-folder build,
not beside the .exe, and the app looks for a relative `model_path` in its own
folder (`listener.app_dir()`: the .exe's folder when frozen). So `build_exe.py`
copies `vosk-model-small-en-us-0.15\` to `dist\VoiceCommands\` after the build.

## Notes

- `--collect-all vosk` brings the native DLLs (`libvosk.dll`, `libstdc++-6.dll`,
  `libgcc_s_seh-1.dll`, `libwinpthread-1.dll`). sounddevice, customtkinter and
  pystray need no extra flag: the installed PyInstaller hooks collect their data.
- The build excludes modules the app never uses (`pandas`, `numpy`, `scipy`,
  `matplotlib`, `pytest`, …): `vosk` imports `tqdm`, whose `std` imports pandas,
  which would otherwise drag in the whole scientific stack. If a self-test ever
  fails after a dependency upgrade, remove the `EXCLUDES` list in `build_exe.py`
  and rebuild.
- Start.bat, the autostart VBS and the single-instance lock are unchanged: the
  .exe and the Python app are the same program, so do not run both at once.
