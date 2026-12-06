@echo off
cd /d "%~dp0"
title Nevo Space shortcut
echo This puts a Nevo Space icon on your desktop.
echo.
choice /c NW /n /m "Press N to run on Windows, or W to run inside WSL: "
if errorlevel 2 (set "T=start-wsl.bat") else (set "T=start.bat")
choice /c YN /n /m "Also start Nevo Space when you sign in to Windows? (Y/N) "
set "S=-Startup"
if errorlevel 2 set "S="
powershell -NoProfile -ExecutionPolicy Bypass -File "tools\make-shortcut.ps1" -Target %T% %S%
echo.
pause
