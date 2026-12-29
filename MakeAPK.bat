@echo off

call %~dp0Engine/Source/Build/MakeAPK.bat soPath:%~dp0Engine/Binaries/Android-Release/libFuzzumEngine.so assetsDir:%~dp0Engine/Assets libName:FuzzumEngine outApk:%~dp0FuzzumGame.apk
cd %~dp0