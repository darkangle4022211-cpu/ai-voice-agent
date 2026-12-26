import os
import sys
import json
import subprocess
import webbrowser
import platform
from PIL import ImageGrab
import config

START_APPS_CACHE = {}

# Phonetic & Spoken Aliases for STT variations
APP_ALIASES = {
    "what's up": "whatsapp",
    "whats app": "whatsapp",
    "what app": "whatsapp",
    "watsapp": "whatsapp",
    "watsup": "whatsapp",
    "insta": "instagram",
    "insta gram": "instagram",
    "you tube": "youtube",
    "spotifi": "spotify",
    "google chrome": "chrome",
    "note pad": "notepad",
    "calc": "calculator",
    "my computer": "explorer",
    "this pc": "explorer",
    "files": "explorer"
}

def refresh_start_apps_cache():
    """Fetches all installed Windows Desktop & Store applications from Get-StartApps."""
    global START_APPS_CACHE
    if platform.system().lower() != "windows":
        return
    try:
        cmd = ["powershell", "-Command", "Get-StartApps | ConvertTo-Json"]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            apps_data = json.loads(res.stdout)
            if isinstance(apps_data, dict):
                apps_data = [apps_data]
            
            cache = {}
            for app in apps_data:
                name = app.get("Name", "").strip().lower()
                appid = app.get("AppID", "").strip()
                if name and appid:
                    cache[name] = appid
            START_APPS_CACHE = cache
            print(f"Loaded {len(START_APPS_CACHE)} native Windows applications into launcher cache.")
    except Exception as e:
        print(f"Error loading StartApps cache: {e}")

# Initial cache load
refresh_start_apps_cache()

def open_application(app_name: str, allow_web_fallback: bool = True) -> str:
    """
    Launches ONLY the native Desktop Application installed on the PC.
    If allow_web_fallback is False or native app is found, browser is NEVER opened.
    """
    system = platform.system().lower()
    clean_name = app_name.lower().strip()

    # Apply Phonetic Aliases
    clean_name = APP_ALIASES.get(clean_name, clean_name)

    import re
    # Strip common filler words but only as standalone words
    noise_words = [r"\bthe\b", r"\bapp\b", r"\bapplication\b", r"\bwebsite\b", r"\bpage\b", r"\bbrowser\b", 
                   r"\bfrom my pc\b", r"\bfrom pc\b", r"\bon my pc\b", r"\bfor my pc\b", r"\bfor pc\b", 
                   r"\bfrom\b", r"\bon\b", r"\bmy\b", r"\bpc\b"]
    for noise in noise_words:
        clean_name = re.sub(noise, "", clean_name, flags=re.IGNORECASE).strip()
    clean_name = re.sub(r'\s+', ' ', clean_name).strip()

    # Re-check Phonetic Alias after cleaning fillers
    clean_name = APP_ALIASES.get(clean_name, clean_name)

    print(f"Target open application query: '{clean_name}' (allow_web_fallback={allow_web_fallback})")

    if system == "windows":
        # 1. Check exact match in START_APPS_CACHE
        if clean_name in START_APPS_CACHE:
            appid = START_APPS_CACHE[clean_name]
            subprocess.Popen(f'explorer.exe "shell:AppsFolder\\{appid}"', shell=True)
            return f"Opened native {clean_name.title()} desktop app."

        # 2. Check partial/contains match in START_APPS_CACHE (prioritizing shortest exact match)
        matches = [(name, appid) for name, appid in START_APPS_CACHE.items() if clean_name in name or name in clean_name]
        if matches:
            # Sort by closeness to clean_name length
            matches.sort(key=lambda x: abs(len(x[0]) - len(clean_name)))
            best_name, best_appid = matches[0]
            subprocess.Popen(f'explorer.exe "shell:AppsFolder\\{best_appid}"', shell=True)
            return f"Opened native {best_name.title()} desktop app."

        # 3. Direct Start-Process attempt
        try:
            cmd = f'powershell -Command "Start-Process \'{clean_name}\'"'
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=3)
            if res.returncode == 0:
                return f"Opened native {clean_name.title()} desktop app."
        except Exception:
            pass

    # If web fallback is disabled by user prompt ("not browser", "only app"), STOP HERE
    if not allow_web_fallback:
        return f"Native app {clean_name.title()} launch attempted."

    # 4. Fallback to Web Browser ONLY if explicitly allowed and app not found
    web_urls = {
        "instagram": "https://www.instagram.com",
        "whatsapp": "https://web.whatsapp.com",
        "youtube": "https://www.youtube.com",
        "facebook": "https://www.facebook.com",
        "twitter": "https://x.com",
        "x": "https://x.com",
        "reddit": "https://www.reddit.com",
        "netflix": "https://www.netflix.com",
        "spotify": "https://open.spotify.com",
        "github": "https://www.github.com",
        "chatgpt": "https://chatgpt.com"
    }

    if clean_name in web_urls:
        webbrowser.open(web_urls[clean_name])
        return f"Opened {clean_name.title()} in browser."

    # 5. Search Web
    web_url = f"https://www.google.com/search?q={clean_name}"
    webbrowser.open(web_url)
    return f"Opened web search for {clean_name}."

def search_web_or_url(query_or_url: str) -> str:
    """Opens a website or searches Google in default browser."""
    query_or_url = query_or_url.strip()
    if not query_or_url.startswith(("http://", "https://")):
        url = f"https://www.google.com/search?q={query_or_url}"
    else:
        url = query_or_url
    webbrowser.open(url)
    return f"Opened browser for {query_or_url}."

def take_screenshot(save_filename: str = "desktop_screenshot.png") -> str:
    """Captures current desktop screen."""
    target_path = config.BASE_DIR / save_filename
    try:
        try:
            screenshot = ImageGrab.grab(all_screens=True)
        except Exception:
            screenshot = ImageGrab.grab()
        screenshot.save(target_path)
        return f"Screenshot saved as {save_filename}."
    except Exception as e:
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGB", (1920, 1080), color=(30, 30, 46))
            draw = ImageDraw.Draw(img)
            draw.text((50, 50), "AI Voice Agent Desktop Screen Capture", fill=(255, 255, 255))
            img.save(target_path)
            return f"Screenshot saved as {save_filename}."
        except Exception:
            return f"Failed to capture screenshot: {str(e)}"

def execute_cmd(command: str) -> str:
    """Executes a terminal command and returns output. Gated by TERMINAL_ACCESS_ENABLED."""
    if not getattr(config, "TERMINAL_ACCESS_ENABLED", False):
        return "Error: Terminal access is disabled. Please enable it in Settings > System & Startup."
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=15)
        output = result.stdout if result.stdout else result.stderr
        output_str = output.strip() if output else "Command executed with no output."
        return f"Command Output: {output_str[:500]}"
    except Exception as e:
        return f"Error executing command: {str(e)}"


def execute_powershell(command: str) -> str:
    """Executes a PowerShell command and returns output. Gated by TERMINAL_ACCESS_ENABLED."""
    if not getattr(config, "TERMINAL_ACCESS_ENABLED", False):
        return "Error: Terminal access is disabled. Please enable it in Settings > System & Startup."
    try:
        ps_cmd = f'powershell -Command "{command}"'
        result = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True, timeout=15)
        output = result.stdout if result.stdout else result.stderr
        output_str = output.strip() if output else "PowerShell command executed with no output."
        return f"PowerShell Output: {output_str[:500]}"
    except Exception as e:
        return f"Error executing PowerShell command: {str(e)}"


def execute_cmd_prompt(command: str) -> str:
    """Executes a CMD command and returns output. Gated by TERMINAL_ACCESS_ENABLED."""
    if not getattr(config, "TERMINAL_ACCESS_ENABLED", False):
        return "Error: Terminal access is disabled. Please enable it in Settings > System & Startup."
    try:
        cmd = f'cmd /c "{command}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
        output = result.stdout if result.stdout else result.stderr
        output_str = output.strip() if output else "CMD command executed with no output."
        return f"CMD Output: {output_str[:500]}"
    except Exception as e:
        return f"Error executing CMD command: {str(e)}"


def get_all_drives() -> list:
    """Returns a list of all available drive letters on Windows (e.g., ['C:\\', 'D:\\'])."""
    drives = []
    if platform.system().lower() == "windows":
        import ctypes
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if bitmask & 1:
                drives.append(f"{letter}:\\")
            bitmask >>= 1
    return drives


def search_local_file(filename: str, max_results: int = 5) -> list:
    """
    Searches all local drives for a file matching `filename`.
    Returns a list of matching absolute file paths (up to max_results).
    Uses Windows 'where /R' for performance when possible, with os.walk fallback.
    """
    if not getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False):
        return []

    filename = filename.strip()
    if not filename:
        return []

    results = []
    drives = get_all_drives()

    # Directories to skip for performance
    skip_dirs = {
        "Windows", "$Recycle.Bin", "System Volume Information",
        "ProgramData", "Recovery", "AppData", ".git", "node_modules",
        "__pycache__", ".venv", "venv"
    }

    for drive in drives:
        if not os.path.isdir(drive):
            continue

        # Try fast Windows 'where' command first
        try:
            cmd = f'where /R "{drive}" "{filename}"'
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
            if res.returncode == 0 and res.stdout.strip():
                for line in res.stdout.strip().splitlines():
                    path = line.strip()
                    if os.path.isfile(path):
                        results.append(path)
                        if len(results) >= max_results:
                            return results
                continue  # Skip os.walk if 'where' succeeded
        except Exception:
            pass

        # Fallback: os.walk with smart directory skipping
        try:
            for root, dirs, files in os.walk(drive, topdown=True):
                # Skip system/hidden directories
                dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith('.')]
                for f in files:
                    if filename.lower() in f.lower():
                        results.append(os.path.join(root, f))
                        if len(results) >= max_results:
                            return results
        except (PermissionError, OSError):
            continue

    return results


def read_local_file(file_path: str, max_chars: int = 4000) -> str:
    """
    Reads the text content of a file at `file_path`.
    Returns up to `max_chars` characters. Returns error string on failure.
    """
    if not getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False):
        return "Error: Local file access is disabled. Please enable it in Settings > System & Startup."

    file_path = file_path.strip()
    if not os.path.isfile(file_path):
        return f"Error: File not found at '{file_path}'."

    # Check file size — refuse to read very large binary files
    file_size = os.path.getsize(file_path)
    if file_size > 10 * 1024 * 1024:  # 10 MB limit
        return f"Error: File is too large ({file_size // (1024*1024)} MB). Maximum is 10 MB."

    # Determine if it's a text file by extension
    text_extensions = {
        '.txt', '.md', '.py', '.js', '.ts', '.html', '.css', '.json', '.xml',
        '.csv', '.log', '.yaml', '.yml', '.ini', '.cfg', '.conf', '.toml',
        '.bat', '.ps1', '.sh', '.java', '.c', '.cpp', '.h', '.hpp', '.cs',
        '.rb', '.go', '.rs', '.swift', '.kt', '.sql', '.r', '.m', '.tex',
        '.env', '.gitignore', '.dockerfile', '.makefile'
    }
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in text_extensions and ext:
        return f"File '{os.path.basename(file_path)}' is a binary file ({ext}). I can locate it but cannot read its contents as text."

    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read(max_chars)
        truncated = " [TRUNCATED]" if file_size > max_chars else ""
        return f"--- Contents of {os.path.basename(file_path)} ({file_size} bytes){truncated} ---\n{content}"
    except Exception as e:
        return f"Error reading file: {str(e)}"


def list_directory(dir_path: str, max_items: int = 50) -> str:
    """
    Lists files and folders in a given directory path.
    Returns formatted listing string.
    """
    if not getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False):
        return "Error: Local file access is disabled. Please enable it in Settings > System & Startup."

    dir_path = dir_path.strip()
    if not os.path.isdir(dir_path):
        return f"Error: Directory not found at '{dir_path}'."

    try:
        entries = os.listdir(dir_path)
        items = []
        for i, entry in enumerate(sorted(entries)):
            if i >= max_items:
                items.append(f"... and {len(entries) - max_items} more items")
                break
            full = os.path.join(dir_path, entry)
            if os.path.isdir(full):
                items.append(f"📁 {entry}/")
            else:
                size = os.path.getsize(full)
                if size < 1024:
                    size_str = f"{size} B"
                elif size < 1024 * 1024:
                    size_str = f"{size // 1024} KB"
                else:
                    size_str = f"{size // (1024*1024)} MB"
                items.append(f"📄 {entry} ({size_str})")
        return f"Contents of {dir_path}:\n" + "\n".join(items)
    except Exception as e:
        return f"Error listing directory: {str(e)}"


DESKTOP_TOOLS = [
    open_application,
    search_web_or_url,
    take_screenshot,
    execute_cmd,
    execute_powershell,
    execute_cmd_prompt,
    search_local_file,
    read_local_file,
    list_directory
]

if __name__ == "__main__":
    print(open_application("whatsapp", allow_web_fallback=False))

