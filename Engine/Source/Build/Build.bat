@echo off
cd /d "%~dp0"

set PY=py-win32
if "%PROCESSOR_ARCHITECTURE%"=="AMD64" set PY=py-amd64
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set PY=py-arm64

%PY%\python.exe Build.py %*
pause