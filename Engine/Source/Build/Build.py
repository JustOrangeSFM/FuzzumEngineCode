import subprocess
import sys
import os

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
    if subprocess.run("cmake --version", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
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
           
    return (
        f' -G "MinGW Makefiles"'
        f' -DCMAKE_MAKE_PROGRAM="{Config.clangBin}/mingw32-make.exe"'
        f' -DCMAKE_TOOLCHAIN_FILE="{Config.ndkDir}/build/cmake/android.toolchain.cmake"'
        f' -DANDROID_ABI=arm64-v8a'
        f' -DANDROID_PLATFORM={Config.androidMin}'
    )

def BaseArgsCMake(cdir, outDir, binDir):
    cmd = f'cmake -S "{cdir}" -B "{outDir}" '
    cmd += f'-DCMAKE_BUILD_TYPE={Config.mode} '
    cmd += f'-DCMAKE_RUNTIME_OUTPUT_DIRECTORY="{binDir}" '
    cmd += f'-DCMAKE_LIBRARY_OUTPUT_DIRECTORY="{binDir}" '
    cmd += f'-DCMAKE_ARCHIVE_OUTPUT_DIRECTORY="{binDir}"'
    return cmd


def BuildCMake():
    if not CheckCMake():
        return False
    
    isGame = bool(Config.projectGameDir)
    cdir = Config.projectGameDir if isGame else Config.engineDir
    cdir = cdir.rstrip("\\/").replace("\\", "/")

    subDir = f"{Config.platform}-{Config.mode}"
    outDir = f"{Config.outDir.rstrip('\\/')}/{subDir}".replace("\\", "/")
    binDir = f"{Config.binDir.rstrip('\\/')}/{subDir}".replace("\\", "/")

    print(f"[Build.py] [BuildCMake] Building: root {cdir}, outDir {outDir}, buildType {Config.mode}, isGame {isGame}")
    
    cmd = BaseArgsCMake(cdir, outDir, binDir)

    if Config.platform == "Windows":
        cmd += BuildWinCMake()
    elif Config.platform == "Android":
        androidFlags = BuildAndroidCMake()
        if not androidFlags:
            return False
        cmd += androidFlags

    if isGame:
        cmd += f' -DGAME_PROJECT_DIR="{Config.projectGameDir}"'

    if subprocess.run(f'{cmd} && cmake --build "{outDir}"', shell=True).returncode != 0:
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
    
    for arg in args:
        if "=" not in arg:
            print(f"[Build.py] [ParseArgs] Invalid format: {arg} (expected key=value)")
            return False

        key, val = arg.split("=", 1)
        key = key.lower()

        if key == "platform":
            Config.platform = val
        elif key == "mode":
            Config.mode = val
        elif key == "projectdir":
            Config.projectGameDir = val
        elif key == "bindir":
            Config.binDir = val
        elif key == "outdir":
            Config.outDir = val
        elif key == "enginedir":
            Config.engineDir = val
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
