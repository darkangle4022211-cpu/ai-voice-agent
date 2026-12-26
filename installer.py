import os
import sys
import shutil
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()
DIST_DIR = BASE_DIR / "dist" / "AI_Voice_Agent"

USER_PROFILE = Path(os.getenv("USERPROFILE", Path.home()))
LOCAL_PROGRAMS = USER_PROFILE / "AppData" / "Local" / "Programs"
INSTALL_DIR = LOCAL_PROGRAMS / "AI_Voice_Agent"

# Shortcuts
_onedrive_desktop = USER_PROFILE / "OneDrive" / "Desktop"
_std_desktop = USER_PROFILE / "Desktop"
DESKTOP_DIR = _onedrive_desktop if _onedrive_desktop.exists() else _std_desktop
ALT_DESKTOP_DIR = _std_desktop if _onedrive_desktop.exists() else None

START_MENU_DIR = USER_PROFILE / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"

SHORTCUT_NAME = "AI Voice Agent.lnk"
DESKTOP_SHORTCUT = DESKTOP_DIR / SHORTCUT_NAME
ALT_DESKTOP_SHORTCUT = ALT_DESKTOP_DIR / SHORTCUT_NAME if ALT_DESKTOP_DIR else None
START_MENU_SHORTCUT = START_MENU_DIR / SHORTCUT_NAME

def install_app():
    print("========================================")
    print("  AI VOICE AGENT - PC INSTALLER        ")
    print("========================================")

    # 1. Ensure dist folder exists
    if not DIST_DIR.exists():
        print("Dist folder not found. Building executable first...")
        from build_exe import build_executable
        build_executable()

    if not DIST_DIR.exists():
        print("Error: Distribution directory missing!")
        return False

    # 2. Copy application files to Local Programs
    print(f"Installing to: {INSTALL_DIR}")
    try:
        if INSTALL_DIR.exists():
            shutil.rmtree(INSTALL_DIR, ignore_errors=True)
        shutil.copytree(DIST_DIR, INSTALL_DIR)
        print("Files copied successfully.")
    except Exception as e:
        print(f"Error copying application files: {e}")
        return False

    target_exe = INSTALL_DIR / "AI_Voice_Agent.exe"
    icon_file = INSTALL_DIR / "app_icon.ico"

    # 3. Create Windows Shortcuts (Desktop & Start Menu) using VBScript
    vbs_script = BASE_DIR / "create_install_shortcuts.vbs"
    q = '"'

    vbs_content = f'''Set WshShell = CreateObject("WScript.Shell")

' Desktop Shortcut
Set link1 = WshShell.CreateShortcut("{DESKTOP_SHORTCUT}")
link1.TargetPath = "{target_exe}"
link1.WorkingDirectory = "{INSTALL_DIR}"
link1.IconLocation = "{icon_file}"
link1.Description = "Alexander - AI Voice Agent"
link1.Save

' Start Menu Shortcut
Set link2 = WshShell.CreateShortcut("{START_MENU_SHORTCUT}")
link2.TargetPath = "{target_exe}"
link2.WorkingDirectory = "{INSTALL_DIR}"
link2.IconLocation = "{icon_file}"
link2.Description = "Alexander - AI Voice Agent"
link2.Save
'''

    if ALT_DESKTOP_SHORTCUT:
        vbs_content += f'''
Set link3 = WshShell.CreateShortcut("{ALT_DESKTOP_SHORTCUT}")
link3.TargetPath = "{target_exe}"
link3.WorkingDirectory = "{INSTALL_DIR}"
link3.IconLocation = "{icon_file}"
link3.Description = "Alexander - AI Voice Agent"
link3.Save
'''

    with open(vbs_script, "w", encoding="utf-8") as f:
        f.write(vbs_content)

    subprocess.run(["cscript", "//Nologo", str(vbs_script)], check=True)
    if vbs_script.exists():
        os.remove(vbs_script)

    print(f"[OK] Desktop Shortcut created at: {DESKTOP_SHORTCUT}")
    print(f"[OK] Start Menu Shortcut created at: {START_MENU_SHORTCUT}")

    # 4. Launch Installed Application Executable
    print("\nLaunching installed AI Voice Agent executable...")
    subprocess.Popen([str(target_exe)], cwd=str(INSTALL_DIR))

    print("\n========================================")
    print(" INSTALLATION COMPLETED SUCCESSFULLY!   ")
    print("========================================")
    return True

if __name__ == "__main__":
    install_app()
