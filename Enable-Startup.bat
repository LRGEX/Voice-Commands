@echo off
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat"" /hidden", 0, False
echo Done. Discord Clip Voice will now start hidden with Windows (tray icon, no console).
pause
