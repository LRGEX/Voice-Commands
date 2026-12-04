@echo off
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat""", 7, False
echo Done. Discord Clip Voice will now start minimized with Windows.
pause
