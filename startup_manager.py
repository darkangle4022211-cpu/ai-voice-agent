import os
import sys
import winreg
from pathlib import Path
import config

REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_NAME = config.APP_NAME

def set_registry_startup(enable: bool) -> bool:
    """Adds or removes application from Windows Registry startup (HKCU)."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_ALL_ACCESS)
        exe_path = f'"{sys.executable}"' if getattr(sys, 'frozen', False) else f'"{sys.executable}" "{config.BASE_DIR / "main.py"}"'
        
        if enable:
            winreg.SetValueEx(key, REG_NAME, 0, winreg.REG_SZ, exe_path)
            print(f"Windows Registry startup enabled: {exe_path}")
        else:
            try:
                winreg.DeleteValue(key, REG_NAME)
                print("Windows Registry startup disabled.")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Registry startup error: {e}")
        return False

def is_startup_enabled() -> bool:
    """Checks if application is registered in Windows Startup folder or Windows Registry."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        try:
            val, _ = winreg.QueryValueEx(key, REG_NAME)
            winreg.CloseKey(key)
            if val:
                return True
        except FileNotFoundError:
            winreg.CloseKey(key)
    except Exception:
        pass

    if config.STARTUP_SHORTCUT_PATH and config.STARTUP_SHORTCUT_PATH.exists():
        return True

    return False

def toggle_startup(enable: bool) -> bool:
    """Enables or disables startup in both Registry and Startup folder."""
    reg_ok = set_registry_startup(enable)
    shortcut_ok = create_startup_shortcut() if enable else remove_startup_shortcut()
    return reg_ok or shortcut_ok

def create_vbs_launcher():
    """Creates silent Windows VBScript background launcher."""
    try:
        vbs_content = f'''Set WshShell = CreateObject("WScript.Shell")
WshShell.Run """" & "{sys.executable}" & """ """" & "{config.BASE_DIR / "main.py"}" & """", 0, False
'''
        with open(config.VBS_SCRIPT_PATH, "w", encoding="utf-8") as f:
            f.write(vbs_content)
        return True
    except Exception as e:
        print(f"Error creating VBS launcher: {e}")
        return False

def create_shortcut(target_path: Path, shortcut_path: Path, args: str = "", working_dir: Path = None) -> bool:
    """Creates a Windows .lnk shortcut using PowerShell WScript.Shell."""
    try:
        work_dir = working_dir or target_path.parent
        ps_cmd = f"$s=(New-Object -COM WScript.Shell).CreateShortcut('{shortcut_path}'); $s.TargetPath='{target_path}'; $s.Arguments='{args}'; $s.WorkingDirectory='{work_dir}'; $s.IconLocation='{config.ICON_PATH},0'; $s.Save()"
        os.system(f'powershell -WindowStyle Hidden -Command "{ps_cmd}"')
        print(f"Created shortcut at: {shortcut_path}")
        return True
    except Exception as e:
        print(f"Shortcut creation error: {e}")
        return False

def create_desktop_shortcut() -> bool:
    """Creates desktop shortcut for AI Voice Agent."""
    exe_target = config.BASE_DIR / "dist" / "AI_Voice_Agent.exe"
    if exe_target.exists():
        return create_shortcut(exe_target, config.DESKTOP_SHORTCUT_PATH)
    else:
        return create_shortcut(Path(sys.executable), config.DESKTOP_SHORTCUT_PATH, f'"{config.BASE_DIR / "main.py"}"', config.BASE_DIR)

def create_startup_shortcut() -> bool:
    """Creates Windows Startup folder shortcut."""
    if not config.STARTUP_SHORTCUT_PATH:
        return False
    exe_target = config.BASE_DIR / "dist" / "AI_Voice_Agent.exe"
    if exe_target.exists():
        return create_shortcut(exe_target, config.STARTUP_SHORTCUT_PATH)
    else:
        return create_shortcut(Path(sys.executable), config.STARTUP_SHORTCUT_PATH, f'"{config.BASE_DIR / "main.py"}"', config.BASE_DIR)

def remove_startup_shortcut() -> bool:
    """Removes Windows Startup folder shortcut."""
    if config.STARTUP_SHORTCUT_PATH and config.STARTUP_SHORTCUT_PATH.exists():
        try:
            config.STARTUP_SHORTCUT_PATH.unlink()
            print(f"Removed startup shortcut: {config.STARTUP_SHORTCUT_PATH}")
            return True
        except Exception as e:
            print(f"Error removing startup shortcut: {e}")
            return False
    return True
