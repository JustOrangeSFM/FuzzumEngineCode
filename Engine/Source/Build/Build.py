import subprocess
import sys
import os
import shutil

class Config:
    platform = "" # Windows/Android
    mode = "" # Release
    projectGameDir = "" # Empty - Engine(Some dlls), Fill - Game(Monolit)
    # arch: Windows - x64, Android - arm64
    # compiler: clang
    clangBin = os.path.abspath("Clang/bin")
    ndkDir = os.environ.get("ANDROID_NDK_HOME", "")
    engineDir = "../../../"
    outDir = "."
    binDir = "."
    androidMin = "android-24" #android-24

def CheckCMake():
    if not shutil.which("cmake"):
        print("[Build.py] [BuildCMake] [CheckCMake] CMake is not found! Please install CMake 3.14 and high to continue: https://cmake.org")
        return False
    return True

def BuildWinCMake():
    return f' -G "MinGW Makefiles" -DCMAKE_C_COMPILER="{Config.clangBin}/clang.exe" -DCMAKE_CXX_COMPILER="{Config.clangBin}/clang++.exe"'

def BuildAndroidCMake():
    if Config.ndkDir == "":
        print("[Build.py] [BuildCMake] [BuildAndroidCMake] NDK Dir == nullptr")
        return ""
            
    print(f"[Build.py] [BuildCMake] [BuildAndroidCMake] Building for Android: arm64-v8a, {Config.androidMin}")

    tcmd = f' -G "MinGW Makefiles" -DCMAKE_MAKE_PROGRAM="{Config.clangBin}/mingw32-make.exe" -DCMAKE_TOOLCHAIN_FILE="{Config.ndkDir}/build/cmake/android.toolchain.cmake"'
    tcmd += f' -DANDROID_ABI=arm64-v8a'
    tcmd += f' -DANDROID_PLATFORM={Config.androidMin}'

    return tcmd

def BaseArgsCMake(cdir, outDir, binDir):
    cmd = f'cmake -S "{cdir}" -B "{outDir}" -DCMAKE_BUILD_TYPE={Config.mode} '
    cmd += f'-DCMAKE_RUNTIME_OUTPUT_DIRECTORY="{binDir}" '
    cmd += f'-DCMAKE_LIBRARY_OUTPUT_DIRECTORY="{binDir}" '
    cmd += f'-DCMAKE_ARCHIVE_OUTPUT_DIRECTORY="{binDir}"'
    return cmd

def norm_path(path) -> str:
    return str(path).rstrip("\\/").replace("\\", "/")

def GetProjectDir(isGame):
    cdir = Config.projectGameDir if isGame else Config.engineDir
    cdir = norm_path(cdir)
    return cdir

def genPathes():
    subDir = f"{Config.platform}-{Config.mode}"
    outDir = norm_path(os.path.join(Config.outDir, subDir))
    binDir = norm_path(os.path.join(Config.binDir, subDir))
    return outDir, binDir

def GenProjectDir():
    isGame = bool(Config.projectGameDir)
    projectDir = GetProjectDir(isGame)
    return isGame, projectDir

def BuildCMake():
    if not CheckCMake():
        return False
    
    isGame, projectDir = GenProjectDir()
    outDir, binDir = genPathes()
    
    print(f"[Build.py] [BuildCMake] Building: root {projectDir}, outDir {outDir}, buildType {Config.mode}, isGame {isGame}")
    
    cmd = BaseArgsCMake(projectDir, outDir, binDir)

    if Config.platform == "Windows":
        cmd += BuildWinCMake()
    elif Config.platform == "Android":
        androidFlags = BuildAndroidCMake()
        if androidFlags == "":
            return False
        cmd += androidFlags
    else:
        print("[Build.py] [BuildCMake] unknown platform")

   # if isGame:
        #something

    if subprocess.call(f'{cmd} && cmake --build "{outDir}"', shell=True):
        return False
    
    print("[Build.py] [BuildCMake] CMake finished work...")
    return True

def Build():
    print("[Build.py] [Build] Starting build...")

    if BuildCMake():
        print("[Build.py] [Build] CMake build finished!")
        return True
    else:
        print("[Build.py] [Build] CMake build failed!")
        return False

def Usage():
    print("[Build.py] [ParseArgs] Error: No arguments! Usage: Build.py platform=[Windows/Android] mode=[Debug/Release] projectDir=[...] [additional args]")
    print("[Build.py] [ParseArgs] Example: BuildGameWin: Build.py platform=Windows mode=Release projectDir=D:/Game")
    print("[Build.py] [ParseArgs] Example: BuildGameAndroid: Build.py platform=Android mode=Release projectDir=D:/Game")
    print("[Build.py] [ParseArgs] Example: BuildEngineWin: Build.py platform=Windows mode=Release")
    print("[Build.py] [ParseArgs] AdditionalArgs: " \
    "bindir=[...] - binaries completed; " \
    "outDir=[...] - tempdir cmake files; " \
    "engineDir=[...] - eng dir; " \
    "projectDir=[...] - game project dir")

def ParseArgs():
    args = sys.argv[1:]
    if not args:
        return False

    mapping = {
        "platform":   "platform",
        "mode":       "mode",
        "projectdir": "projectGameDir",
        "bindir":     "binDir",
        "outdir":     "outDir",
        "enginedir":  "engineDir"
    }

    for arg in args:
        if "=" not in arg:
            print(f"[Build.py] [ParseArgs] Invalid format: {arg} (expected key=value)")
            return False

        key, val = arg.split("=", 1)
        key = key.lower()

        if key in mapping:
            setattr(Config, mapping[key], val)
        else:
            print(f"[Build.py] [ParseArgs] Unknown argument: {key}")
            return False

    return True


if __name__ == "__main__":
    print("[Build.py] [main] Starting BuildTool")
    if not ParseArgs():
        Usage()
        sys.exit(1)
    if not Build():
        sys.exit(1)