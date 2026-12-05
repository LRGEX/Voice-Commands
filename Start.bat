@echo off
title Discord Clip Voice
cd /d "%~dp0"

rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
if "%VCV_DRY_RUN%"=="1" (
  echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
  echo start "" pyw -3 app.py
  exit /b 0
)

rem --- find Python, install it if missing ---
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
  echo Installing Python...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe -3"
)

rem --- the windowless launcher (pyw.exe) sits next to the launcher py.exe ---
set "PYW=pyw"
if not "%PY%"=="py -3" set "PYW=%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe"

rem --- download the English speech model once ---
if not exist "vosk-model-small-en-us-0.15" (
  echo Downloading speech model...
  curl.exe -L -o model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  tar -xf model.zip
  del model.zip
)

rem --- install packages (fast after the first time) ---
%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
if errorlevel 1 (
  echo The package install failed. Fix the error above, then run Start.bat again.
  >> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
  pause
  exit /b 1
)

rem --- start the tray app with no console window ---
start "" "%PYW%" -3 app.py
if errorlevel 1 (
  echo The tray app did not start. See start-error.log.
  >> "%~dp0start-error.log" echo [%DATE% %TIME%] could not start %PYW%
  pause
  exit /b 1
)
