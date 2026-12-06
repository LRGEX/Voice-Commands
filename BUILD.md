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
- The model folder `vosk-model-small-en-us-0.15\` in the repo (copy it in from a
  working checkout: the build copies it beside the .exe).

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
dist\VoiceCommands\assets\                   a COPY of the two LRGEX logo PNGs
build\                                        PyInstaller's working files
```

The .exe's icon (also the window and tray logo) is drawn at build time by
`icons.py` into the work folder and passed to PyInstaller with `--icon`, so the
app icons are code, not files. The only committed images are the two LRGEX logo
PNGs in `assets/` (used by the About card); the build FAILS when either is
missing and copies the folder beside the .exe.

`build\` and `dist\` are gitignored. The build copies the source model folder and
the `assets\` folder and never changes them.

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
OK imports -- 13 modules
OK settings -- C:\Users\...\settings.json (1 command(s))
OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
OK grammar -- 1 phrase(s) + [unk]
OK devices -- 39 device(s)
OK tk -- withdrawn root created and destroyed
OK tray -- pystray 64x64 icon image
OK assets -- 2 logo(s) in C:\Users\...\dist\VoiceCommands\assets
OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: on
RESULT: ok
```

The report's header names the build: `version: 2.0.0` comes from `version.py`, the
single version number (the installer takes it from the same place).

The `autostart` line READS the user's `Run` value (and says whether it points at
this .exe); the self-test never writes the registry and never runs the migration.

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

## The installer (`VoiceCommandsSetup-<version>.exe`)

One per-user Inno Setup 6 package: no admin, `%LOCALAPPDATA%\Programs\VoiceCommands`,
one Start-menu shortcut, one Apps & features entry.

```
py -3 build_installer.py
```

It runs `build_exe.py` first, then Inno's compiler with the version from
`version.py`, and prints the setup path and size.

```
dist\VoiceCommands\                      the app (unchanged)
dist\VoiceCommandsSetup-2.0.0.exe         the installer (~62 MB, ~45 s to compile)
```

- **Script:** `installer\VoiceCommands.iss`. It holds no version literal: it needs
  `AppVersion` and `build_installer.py` always passes `/DAppVersion=`.
- **Compiler:** `ISCC.exe` is found via `--iscc`, the `ISCC` environment variable,
  `PATH`, or the per-user default `%LOCALAPPDATA%\Programs\Inno Setup 6\`. A `/D`
  value may not contain a space (Inno's own limit), so `build_installer.py`
  refuses one with a clear message.
- **Running app:** before any file is replaced (install/upgrade) and before the
  files are removed (uninstall), Setup runs `<install dir>\VoiceCommands.exe
  --quit` and waits for it. `--quit` asks the running instance to leave through
  its own Exit path (listener joined, window destroyed, lock released) and
  returns 0 once the app is gone; with no instance it returns 0 at once. An
  upgrade from a build without `--quit` returns 2, which Setup logs and ignores.
- **Uninstall:** removes the shortcut, the install folder and the `VoiceCommands`
  value from `HKCU\...\CurrentVersion\Run` (only that value; installing creates
  no Run value -- "Start with Windows" stays the app's own switch), and asks
  "Also delete your settings?" (default **No**). `/SILENT` and `/VERYSILENT`
  answer No without asking, so settings survive a silent uninstall.
- **Tested:** `tests/test_installer.py`. The fast tests parse the script and
  compare `version.py`, the `/DAppVersion=` call and the self-test header; the
  slow test
  (`VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`) builds the app and the setup
  and runs a SILENT install + uninstall into a temp folder with a test-only
  AppId, Run value, quit event and shortcut/settings folders, then proves the
  user's real Run values, Apps & features entries, Start-menu folder and settings
  folder are unchanged.

## Release (GitHub Releases)

A release is made ONLY when the user says "release" after an in-game test. There is no
CI on normal pushes: tests run locally in every forge item.

1. Set the new number in `version.py` (MAJOR.MINOR.PATCH: fix = 2.1.1, features = 2.2.0,
   big change = 3.0.0).
2. Local check: `py -3 build_installer.py`, run the exe `--self-test`, install the setup,
   the user tests in game.
3. Bring `main` up to `dev` (`git merge --ff-only dev`; never force).
4. Tag `main`: `git tag -a v<version> -m "Voice Commands <version>"` and push the tag.
5. GitHub runs `.github/workflows/release.yml` (tag pushes only): tag == `version.py`, full
   tests, build exe + setup, exe self-test, then a GitHub Release with
   `VoiceCommandsSetup-<version>.exe` attached and generated notes. Any failure publishes
   nothing.
6. Watch it: `gh run watch <id> --exit-status`; check `gh release view v<version>`.
7. A failed run with no release: fix, then move the unused tag to the fixed `main` commit
   (delete the tag locally and on origin, tag again, push).

Known CI differences: the CI machine has no audio devices (mic tests skip there) and no git
identity (the workflow sets one). Timing budgets are machine-independent since v3-00
(same-run ratios and thread barriers), so the release run runs the full suite.

## Why the model is copied, not bundled

PyInstaller's `--add-data` puts files under `_internal\` in a one-folder build,
not beside the .exe, and the app looks for a relative `model_path` in its own
folder (`listener.app_dir()`: the .exe's folder when frozen). So `build_exe.py`
copies `vosk-model-small-en-us-0.15\` to `dist\VoiceCommands\` after the build.

## Start with Windows

The app owns its own autostart: no .bat file, no Startup-folder script.

- **Switch:** "Start with Windows" in the tray menu, and the same switch in the
  window's **Commands** tab under **App**.
- **What it writes:** one value, `VoiceCommands`, in
  `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, whose data
  is the quoted absolute path of the running `VoiceCommands.exe`. HKCU needs no
  administrator rights. Moving or reinstalling the exe to another folder shows
  the switch unchecked with "points at another copy: <path>" until you turn it
  on again (it then writes the new path).
- **From source the switch is disabled** ("available in VoiceCommands.exe"): a
  Run key must never point at `python.exe` + `app.py`. Run the app from source
  with `py -3 app.py`.
- **Migration:** the first start of the frozen app looks for
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`.
  If it starts `Start.bat` (the pre-v1-03 autostart), the app writes the Run value
  FIRST and then deletes the .vbs, and the Status tab says "moved autostart to
  VoiceCommands.exe". Any other .vbs is left alone with a warning. There is no
  Enable-Startup.bat / Disable-Startup.bat any more.
- **Tray limit:** the tray menu is rebuilt when a menu item is clicked, not when
  the window changes a state, so a change made in the window shows in the tray at
  the next tray click (the same as "Listening" already did).

## Notes

- `--collect-all vosk` brings the native DLLs (`libvosk.dll`, `libstdc++-6.dll`,
  `libgcc_s_seh-1.dll`, `libwinpthread-1.dll`). sounddevice, customtkinter and
  pystray need no extra flag: the installed PyInstaller hooks collect their data.
- The build excludes modules the app never uses (`pandas`, `numpy`, `scipy`,
  `matplotlib`, `pytest`, …): `vosk` imports `tqdm`, whose `std` imports pandas,
  which would otherwise drag in the whole scientific stack. If a self-test ever
  fails after a dependency upgrade, remove the `EXCLUDES` list in `build_exe.py`
  and rebuild.
- The single-instance lock is unchanged: the .exe and the Python app are the same
  program, so do not run both at once. The batch files (`Start.bat`,
  `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat`) were removed
  in v1-03: start the .exe, or `py -3 app.py` from source.
