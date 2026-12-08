"""The one version number: the installer, the self-test header and (later) About.

`VERSION` is the only place the app's version is written. The installer takes it
from here (`build_installer.py` passes it to ISCC with `/DAppVersion=`), so an
`.iss` never holds a second copy that can drift, and `self_test.py` prints it in
the report header, so the installed .exe names the build it came from.

Format: MAJOR.MINOR.PATCH, digits and dots only -- the value ends up in a file
name (`VoiceCommandsSetup-<version>.exe`), in an Inno `/D` switch and in the
registry's Uninstall entry.
"""

VERSION = "2.3.0"
