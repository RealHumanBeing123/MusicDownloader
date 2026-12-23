@echo off
setlocal
cd /d "%~dp0"
title TuneHarbor

if exist "runtime\Scripts\pythonw.exe" goto run

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo TuneHarbor needs Python 3.10 or newer, just once, to set itself up.
  echo Opening the download page. In the installer tick "Add python.exe to PATH",
  echo then double-click this file again.
  start "" https://www.python.org/downloads/windows/
  pause
  exit /b 1
)

echo First start: setting up TuneHarbor (one time, about a minute)...
%PY% -m venv runtime || goto fail
"runtime\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto fail

:run
start "" "runtime\Scripts\pythonw.exe" -m tuneharbor
exit /b 0

:fail
echo.
echo Setup failed - see the messages above.
pause
exit /b 1
