@echo off

call %~dp0Engine/Source/Build/MakeAPK.bat soPath:%~dp0Engine/Binaries/Android-Release/libLaunch.so assetsDir:%~dp0Engine/Assets outApk:%~dp0FuzzumGame.apk
cd %~dp0