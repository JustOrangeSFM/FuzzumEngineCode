@echo off
echo making dirs
if not exist "%~dp0Engine\Temp\EngineBuild" mkdir "%~dp0Engine\Temp\EngineBuild"
if not exist "%~dp0Engine\Binaries" mkdir "%~dp0Engine\Binaries"

call %~dp0Engine/Source/Build/Build.bat platform=Windows mode=Release binDir=%~dp0Engine/Binaries outDir=%~dp0Engine/Temp/EngineBuild engineDir=%~dp0
cd %~dp0