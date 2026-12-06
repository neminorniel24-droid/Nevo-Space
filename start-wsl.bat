@echo off
setlocal
cd /d "%~dp0"
title Nevo Space (WSL)
color 0E
cls
rem ---- Edit these three lines if yours differ ----
set "WSLUSER=nemin"
set "WSLDIR=/home/%WSLUSER%/Nevo-Space"
set "DRIVE=d"
echo.
echo         .-~~~-.
echo     .- (       ) -.
echo    (     NEVO       )====.=.
echo     "-.  SPACE  .-"
echo         "~~~~~"
echo.
echo     Your cloud. Your key.
echo.
where wsl >nul 2>nul
if errorlevel 1 (
  echo WSL is not installed. Use start.bat instead.
  pause
  exit /b 1
)
wsl --cd "%WSLDIR%" -- test -x venv/bin/python
if errorlevel 1 (
  echo Could not find %WSLDIR%/venv in WSL.
  echo Open WSL, go to that folder, and run: sh start.sh   once.
  pause
  exit /b 1
)
echo Connecting drive %DRIVE%: to WSL.
wsl -u root -- sh -c "mountpoint -q /mnt/%DRIVE% || mount -t drvfs %DRIVE%: /mnt/%DRIVE% -o uid=$(id -u %WSLUSER%),gid=$(id -g %WSLUSER%)"
if errorlevel 1 echo Warning: drive %DRIVE%: could not be connected. Is it plugged in?
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep 5; Start-Process 'http://localhost:8000'"
:run
echo Starting Nevo Space at http://localhost:8000
echo Keep this window open. Press Ctrl+C to stop.
echo.
wsl --cd "%WSLDIR%" -- venv/bin/python main.py %*
if errorlevel 1 (
  echo.
  echo Nevo Space stopped unexpectedly. Restarting in 10 seconds.
  timeout /t 10 /nobreak >nul
  goto :run
)
exit /b 0
