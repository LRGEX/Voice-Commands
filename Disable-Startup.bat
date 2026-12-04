@echo off
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
if exist "%S%" (del "%S%" & echo Done. Discord Clip Voice will no longer start with Windows.) else (echo It was not set to start with Windows.)
pause
