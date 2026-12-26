import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()

def build_executable():
    print("========================================")
    print("  BUILDING STANDALONE AI VOICE AGENT EXE ")
    print("========================================")

    # 1. Ensure icons exist
    from generate_icon import create_app_icon
    create_app_icon()

    # PyInstaller Arguments
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "-y",
        "--noconsole",
        "--onefile",
        "--name=AI_Voice_Agent",
        f"--icon={BASE_DIR / 'app_icon.ico'}",
        f"--add-data={BASE_DIR / 'app_icon.png'};.",
        f"--add-data={BASE_DIR / 'app_icon.ico'};.",
        "--collect-data=customtkinter",
        "--hidden-import=customtkinter",
        "--hidden-import=pystray",
        "--hidden-import=PIL",
        "--hidden-import=pygame",
        "--hidden-import=sounddevice",
        "--hidden-import=scipy",
        "--hidden-import=pyttsx3",
        "--hidden-import=edge_tts",
        "--hidden-import=pynput",
        "--hidden-import=faster_whisper",
        str(BASE_DIR / "main.py")
    ]

    print("Running PyInstaller command:")
    print(" ".join(cmd))

    res = subprocess.run(cmd, cwd=BASE_DIR)
    
    if res.returncode == 0:
        exe_path = BASE_DIR / "dist" / "AI_Voice_Agent.exe"
        if not exe_path.exists():
            exe_path = BASE_DIR / "dist" / "AI_Voice_Agent" / "AI_Voice_Agent.exe"
        print(f"\nBUILD SUCCESSFUL! Standalone Executable created at:\n{exe_path}")
        return True
    else:
        print("\nBUILD FAILED!")
        return False

if __name__ == "__main__":
    build_executable()
