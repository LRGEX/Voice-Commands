"""
Build the app, then the per-user installer: dist/VoiceCommandsSetup-<version>.exe

Run from the repo root (Inno Setup 6.7.3 is installed per-user here):
  py -3 build_installer.py
  py -3 build_installer.py --iscc "C:\\path\\ISCC.exe"
  py -3 build_installer.py --dist D:\\tmp\\dist --work D:\\tmp\\build

Output:
  dist/VoiceCommands/                     the app (build_exe.py, unchanged)
  dist/VoiceCommandsSetup-<version>.exe   one file, ~62 MB (lzma2, measured 47 s
                                          for the 179 MB app folder)

The version comes from version.py and is passed to ISCC with /DAppVersion= --
installer/VoiceCommands.iss deliberately holds no version of its own, so there is
one number and no second copy to drift.

ISCC is looked up in this order: --iscc, the ISCC environment variable, PATH,
then the per-user default %LOCALAPPDATA%\\Programs\\Inno Setup 6\\ISCC.exe (it is
not on PATH on this PC).

ISCC's /D switch (its own `/?` text: "Emulate #define public <name> <value>")
cannot carry a space in the value even when quoted (measured: a quoted argument
list came back as "Unknown option: --quit-event"), so iscc_args() refuses a
value that contains one with a clear message instead of an ISCC error -- and
anything that needs several flags builds them inside the .iss.
"""

import argparse
import os
import subprocess
import sys

import build_exe
from version import VERSION

REPO = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(REPO, "installer", "VoiceCommands.iss")
ISCC_NAME = "ISCC.exe"
ISCC_USER_DEFAULT = os.path.join("Programs", "Inno Setup 6", ISCC_NAME)


def default_iscc():
    """Where Inno Setup 6 installs itself for the current user."""
    return os.path.join(os.environ.get("LOCALAPPDATA", ""), ISCC_USER_DEFAULT)


def find_iscc(explicit=None):
    """The ISCC.exe to run: --iscc, $ISCC, PATH, then the per-user default."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("ISCC"):
        candidates.append(os.environ["ISCC"])
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if folder:
            candidates.append(os.path.join(folder, ISCC_NAME))
    candidates.append(default_iscc())
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return os.path.abspath(candidate)
    raise SystemExit("ISCC.exe not found: pass --iscc, set the ISCC variable, "
                     f"or install Inno Setup 6 (looked in {default_iscc()})")


def iscc_args(iscc, version=VERSION, script=SCRIPT, source_dir=None,
              output_dir=None, output_base=None, defines=None):
    """The ISCC command line as an argv list; pure, so the tests can read it."""
    source_dir = (os.path.join(REPO, "dist", build_exe.NAME)
                  if source_dir is None else source_dir)
    output_dir = os.path.join(REPO, "dist") if output_dir is None else output_dir
    output_base = (f"{build_exe.NAME}Setup-{version}"
                   if output_base is None else output_base)
    args = [iscc, script,
            f"/DAppVersion={version}",
            f"/DSourceDir={source_dir}",
            f"/DOutputDir={output_dir}",
            f"/DOutputBaseFilename={output_base}"]
    for name, value in (defines or {}).items():
        args.append(f"/D{name}={value}")
    for arg in args[2:]:
        if " " in arg:
            raise ValueError("ISCC cannot take a space in a /D value: " + arg)
    return args


def setup_path(version=VERSION, output_dir=None, output_base=None):
    """The file ISCC writes (matched by iscc_args' /DOutputDir + /DOutputBase)."""
    output_dir = os.path.join(REPO, "dist") if output_dir is None else output_dir
    output_base = (f"{build_exe.NAME}Setup-{version}"
                   if output_base is None else output_base)
    return os.path.join(output_dir, output_base + ".exe")


def build_installer(exe=None, iscc=None, version=VERSION, source_dir=None,
                    output_dir=None, output_base=None, defines=None):
    """compile the .iss (the app must already be built); returns the setup path."""
    if exe is not None:
        source_dir = os.path.dirname(exe) if source_dir is None else source_dir
    args = iscc_args(iscc, version, SCRIPT, source_dir, output_dir, output_base,
                     defines)
    completed = subprocess.run(args, cwd=REPO)
    if completed.returncode != 0:
        raise SystemExit(f"ISCC failed with exit code {completed.returncode}")
    path = setup_path(version, output_dir, output_base)
    if not os.path.isfile(path):
        raise SystemExit(f"ISCC produced no {path}")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the app and the installer.")
    parser.add_argument("--iscc", help="ISCC.exe (default: $ISCC, PATH, per-user)")
    parser.add_argument("--dist", help="the app build's output folder (default: dist/)")
    parser.add_argument("--work", help="PyInstaller's working folder (default: build/)")
    parser.add_argument("--spec", help="folder for the generated .spec")
    parser.add_argument("--model", help=f"model folder to copy (default: {build_exe.MODEL_DIR}/)")
    parser.add_argument("--entry", help=f"program to freeze (default: {build_exe.ENTRY})")
    parser.add_argument("--setup-dir", help="where the setup .exe goes (default: the --dist folder)")
    options = parser.parse_args(argv)

    exe = build_exe.build(options.dist, options.work, options.spec, options.model,
                          options.entry)
    app_dir = os.path.dirname(exe)        # what ISCC packs (Source: {#SourceDir}\*)
    setup_dir = (os.path.dirname(app_dir) if options.setup_dir is None
                 else options.setup_dir)
    path = build_installer(exe=exe, iscc=find_iscc(options.iscc),
                           source_dir=app_dir, output_dir=setup_dir)
    size = os.path.getsize(path) / (1024 * 1024)
    print(f"built: {path}")
    print(f"size: {size:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
