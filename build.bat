@echo off
rem Double-click to build the Xbox 360 menu mod and install it into openPR06.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" %*
set RC=%ERRORLEVEL%
if "%~1"=="" pause
exit /b %RC%
