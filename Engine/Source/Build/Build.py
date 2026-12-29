import subprocess
import sys

class Config:
    platform = "" # Windows/Android
    mode = "" # Release
    projectGameDir = "" # Empty - Engine(Some dlls), Fill - Game(Monolit)

def CheckCMake():
    if subprocess.run("cmake --version", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        print("[Build.py] [CheckCMake] CMake is not found! Please install CMake 3.14 and high to continue: https://cmake.org")
        return False
    return True
    
def BuildCMake():
    if not CheckCMake:
        return False
    print ("[Build.py] [BuildCMake] CMake finished work...")
    return True

def Build():
    print("[Build.py] [Build] Starting build...")

    if BuildCMake():
        print("[Build.py] [Build] CMake build finished!")
        return True
    else:
        print("[Build.py] [Build] CMake build failed!")
        return False

def ParseArgs():
    args = sys.argv[1:]

    if not args:
        print("[Build.py] [ParseArgs] Error: No arguments!")
        return False
    
    return True

if __name__ == "__main__":
    print("[Build.py] [main] Starting BuildTool")
    if not ParseArgs() or not Build():
        sys.exit(1)
