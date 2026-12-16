@echo off
rem Double-click to build openPR06 with the Xbox 360 menu's engine patches and install it.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build-engine.ps1" %*
set RC=%ERRORLEVEL%
if "%~1"=="" pause
exit /b %RC%
