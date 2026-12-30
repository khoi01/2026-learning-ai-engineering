@echo off
setlocal
cd /d "%~dp0\.."
echo Checking this PC for Git, GitHub Desktop and Docker Desktop.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup-windows.ps1" %*
set EXITCODE=%ERRORLEVEL%
echo.
pause
exit /b %EXITCODE%
