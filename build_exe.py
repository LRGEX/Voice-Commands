"""
Build the frozen app: dist/VoiceCommands/VoiceCommands.exe (one folder, no console).

Run from the repo root (PyInstaller 6.22.3 is installed for this Python):
  py -3 build_exe.py
  py -3 build_exe.py --dist D:\\tmp\\dist --work D:\\tmp\\build   (another output)

Output:
  dist/VoiceCommands/VoiceCommands.exe      the app (windowed: no console)
  dist/VoiceCommands/_internal/             PyInstaller 6 puts the program's own
                                            files here (runtime-information doc)
  dist/VoiceCommands/vosk-model-small-en-us-0.15/
                                            a COPY of the model, beside the .exe:
                                            listener.app_dir() resolves the
                                            relative model_path against it

PyInstaller options used (every one documented in
https://pyinstaller.org/en/stable/usage.html):
  --noconfirm    replace the output folder without asking
                 (#cmdoption-noconfirm)
  --clean        remove PyInstaller's cache before building (#cmdoption-clean)
  --onedir       one folder holding the program and its files
                 (#cmdoption-onedir); one-file mode is not used here
  --windowed     no console window on Windows (#cmdoption-windowed)
  --name         name of the program and its folder (#cmdoption-name)
  --icon         the executable's icon, a Windows .ico (#cmdoption-icon); it is
                 drawn by icons.py into the work folder at build time (the same
                 logo the tray and the window show), so the .exe, the Start-menu
                 shortcut and Apps & features show it -- the installer's
                 UninstallDisplayIcon already points at the .exe
  --collect-all  collect a package's submodules, data AND binaries; vosk's native
                 DLLs (libvosk.dll, libstdc++-6.dll, libgcc_s_seh-1.dll,
                 libwinpthread-1.dll) live in its package folder and are loaded
                 from `dirname(vosk.__file__)` (vosk/__init__.py:22-31)
                 (#cmdoption-collect-all)
  --exclude-module  leave a module out completely (#cmdoption-exclude-module);
                 measured: `vosk/__init__.py` imports tqdm, whose `std` imports
                 pandas, which drags in numpy/scipy/matplotlib/fsspec/pydantic --
                 the untrimmed frozen folder is 267 MB, the trimmed one 112 MB and
                 the frozen self-test still passes (the slow test re-proves it)
  --distpath / --workpath / --specpath
                 where the output / the build's working files / the generated
                 .spec go (#cmdoption-distpath, #cmdoption-workpath,
                 #cmdoption-specpath); the .spec is generated, so it stays under
                 the work folder and is gitignored with it
The two LRGEX logo PNGs (`assets/`) are copied beside the .exe too (keep the
folder; `listener.app_dir()` resolves them there). They are NOT added with
--add-data for the same reason as the model: PyInstaller 6 puts --add-data in
_internal/, not beside the .exe. The build FAILS when `assets/` or either PNG is
missing (user: the logo must always ship), and the frozen `--self-test` reports
`FAIL assets` when they are not beside the .exe.

sounddevice, customtkinter and pystray need no extra flag: the installed
pyinstaller-hooks-contrib ships hook-sounddevice.py (collects
_sounddevice_data/portaudio-binaries), hook-customtkinter.py and hook-pystray.py.

The Vosk model is NOT added with --add-data: in PyInstaller 6 that lands in
_internal/, not beside the .exe (measured), so it is copied after the build. The
source model folder is only ever read.
"""

import argparse
import os
import shutil
import subprocess
import sys

import icons
from settings import MODEL_PATH as MODEL_DIR

REPO = os.path.dirname(os.path.abspath(__file__))
ENTRY = "app.py"
NAME = "VoiceCommands"
ASSET_NAMES = ("lrgex-logo-light-theme.png", "lrgex-logo-dark-theme.png")
EXCLUDES = ("pandas", "numpy", "scipy", "matplotlib", "pytest", "_pytest",
            "fsspec", "pydantic", "pydantic_core", "jinja2", "pygments")


def folder_size(path):
    """Bytes under `path` (the built folder's size for the report)."""
    return sum(os.path.getsize(os.path.join(root, name))
               for root, _, names in os.walk(path) for name in names)


def copy_assets(dist_dir, assets=None):
    """Copy `assets/` (both LRGEX PNGs) beside the exe; missing files FAIL.

    The installer copies `{SourceDir}/*` recursively, so the folder reaches the
    user's install automatically (installer/VoiceCommands.iss:126).
    """
    assets = os.path.join(REPO, "assets") if assets is None else assets
    for name in ASSET_NAMES:
        if not os.path.isfile(os.path.join(assets, name)):
            raise SystemExit(f"the logo asset is missing: "
                             f"{os.path.join(assets, name)}")
    target = os.path.join(dist_dir, "assets")
    if os.path.isdir(target):
        shutil.rmtree(target)
    shutil.copytree(assets, target)
    return target


def build(dist=None, work=None, spec=None, model=None, entry=None):
    """Run PyInstaller, then copy the model beside the .exe; returns the exe path."""
    dist = os.path.join(REPO, "dist") if dist is None else os.path.abspath(dist)
    work = os.path.join(REPO, "build") if work is None else os.path.abspath(work)
    spec = work if spec is None else os.path.abspath(spec)
    model = os.path.join(REPO, MODEL_DIR) if model is None else os.path.abspath(model)
    entry = os.path.join(REPO, ENTRY) if entry is None else os.path.abspath(entry)
    if not os.path.isdir(model):
        raise SystemExit(f"the model folder is missing: {model}")
    os.makedirs(spec, exist_ok=True)
    os.makedirs(work, exist_ok=True)      # the icon is written there before PyInstaller
    icon = icons.write_ico(os.path.join(work, NAME + ".ico"))

    command = [sys.executable, "-m", "PyInstaller",
               "--noconfirm", "--clean",
               "--onedir", "--windowed", "--name", NAME,
               "--icon", icon,
               "--collect-all", "vosk",
               "--distpath", dist, "--workpath", work, "--specpath", spec]
    for module in EXCLUDES:
        command += ["--exclude-module", module]
    command.append(entry)
    subprocess.run(command, check=True, cwd=REPO)

    exe = os.path.join(dist, NAME, NAME + ".exe")
    if not os.path.isfile(exe):
        raise SystemExit(f"PyInstaller did not produce {exe}")
    shutil.copytree(model, os.path.join(dist, NAME, MODEL_DIR))   # copy, never move
    copy_assets(os.path.join(dist, NAME))
    return exe


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the frozen tray app.")
    parser.add_argument("--dist", help="output folder (default: dist/)")
    parser.add_argument("--work", help="build working folder (default: build/)")
    parser.add_argument("--spec", help="folder for the generated .spec (default: --work)")
    parser.add_argument("--model", help=f"model folder to copy (default: {MODEL_DIR}/)")
    parser.add_argument("--entry", help=f"program to freeze (default: {ENTRY})")
    options = parser.parse_args(argv)
    exe = build(options.dist, options.work, options.spec, options.model, options.entry)

    size = folder_size(os.path.dirname(exe)) / (1024 * 1024)
    print(f"built: {exe}")
    print(f"size: {size:.0f} MB ({os.path.dirname(exe)})")
    print(f"check: \"{exe}\" --self-test --report \"%TEMP%\\vcv-self-test.txt\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
