@echo off
rem Installs Desktop Cat for the current Windows user: Start Menu shortcut + start at login.
rem Run again any time after moving the Cat folder. "install.bat --uninstall" removes both.
setlocal
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; assert sys.version_info >= (3, 7)" >nul 2>nul
if errorlevel 1 (
  echo Python 3 was not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer, then run this again.
  pause
  exit /b 1
)

if /i "%~1"=="--uninstall" (
  %PY% desktop_cat.py --uninstall
  pause
  exit /b 0
)

if not exist "..\sprites\" (
  echo No sprites folder next to this folder. Keep "windows" inside the Cat folder.
  pause
  exit /b 1
)

%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 (
  echo Tkinter is missing. Re-run the Python installer, choose Modify,
  echo and tick "tcl/tk and IDLE".
  pause
  exit /b 1
)

%PY% -c "import PIL" >nul 2>nul
if errorlevel 1 (
  echo Installing Pillow...
  %PY% -m pip install --user pillow
  if errorlevel 1 (
    echo Could not install Pillow. Try: %PY% -m pip install pillow
    pause
    exit /b 1
  )
)

rem pystray gives the cat a tray icon. It's optional: without it there's just no icon.
%PY% -c "import pystray" >nul 2>nul
if errorlevel 1 (
  echo Installing pystray for the tray icon...
  %PY% -m pip install --user pystray
  if errorlevel 1 echo Could not install pystray. The cat works, but without a tray icon.
)

%PY% desktop_cat.py --install
if errorlevel 1 (
  echo Install failed, see the message above.
  pause
  exit /b 1
)
timeout /t 3 >nul
