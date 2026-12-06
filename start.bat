@echo off
setlocal
cd /d "%~dp0"
title Nevo Space
color 0E
cls
echo.
echo         .-~~~-.
echo     .- (       ) -.
echo    (     NEVO       )====.=.
echo     "-.  SPACE  .-"
echo         "~~~~~"
echo.
echo     Your cloud. Your key.
echo.
where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.10 or newer is needed. Opening the download page.
  start "" https://www.python.org/downloads/
  echo Install it, tick "Add python.exe to PATH", then run this again.
  pause
  exit /b 1
)
if not exist "venv\Scripts\python.exe" (
  echo Creating the private Python environment. First run only.
  %PY% -m venv venv
  if errorlevel 1 goto :fail
)
"venv\Scripts\python.exe" -c "import fastapi, uvicorn" >nul 2>nul
if errorlevel 1 (
  echo Installing libraries. This needs internet.
  "venv\Scripts\python.exe" -m pip install -q -r requirements.txt
  if errorlevel 1 goto :fail
)
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep 4; Start-Process 'http://localhost:8000'"
:run
echo Starting Nevo Space at http://localhost:8000
echo Keep this window open. Press Ctrl+C to stop.
echo.
"venv\Scripts\python.exe" main.py %*
if errorlevel 1 (
  echo.
  echo Nevo Space stopped unexpectedly. Restarting in 10 seconds.
  timeout /t 10 /nobreak >nul
  goto :run
)
exit /b 0
:fail
echo.
echo Something went wrong. Read the messages above.
pause
exit /b 1
