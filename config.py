import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.resolve()
ENV_FILE = BASE_DIR / ".env"

# Permanent user AppData directory for persistent settings across executable reloads
USER_APPDATA = os.getenv("APPDATA") or os.path.expanduser("~")
SETTINGS_DIR = Path(USER_APPDATA) / "AI_Voice_Agent"
SETTINGS_DIR.mkdir(parents=True, exist_ok=True)

SETTINGS_FILE = SETTINGS_DIR / "user_settings.json"

# Prevent pythonw.exe crashes when sys.stdout or sys.stderr are None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

# Gemini API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# 3-Stage Pipeline API Keys & Models
STT_API_KEY = os.getenv("STT_API_KEY", "")       # Groq / Grok API Key for STT
CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "") # Cerebras API Key for Thinking Engine
CEREBRAS_MODEL = "gemma-4-31b"                    # Gemma 4 31B Thinking Model
TTS_API_KEY = os.getenv("TTS_API_KEY", "")       # Groq / Grok API Key for TTS

# Grok / Groq API Keys (xAI / Groq)
GROK_API_KEY_1 = os.getenv("GROK_API_KEY_1", "")
GROK_API_KEY_2 = os.getenv("GROK_API_KEY_2", "")

# AI Engine Mode Selection: "cerebras", "grok", "offline"
AI_MODE = "cerebras"
OFFLINE_MODE = False

# Models
GROK_MODEL = "grok-beta"
PRIMARY_MODEL = "gemini-2.0-flash"

# Default System Instruction
DEFAULT_SYSTEM_INSTRUCTION = "You are Alexander, a helpful desktop voice assistant. Keep responses short (1-2 sentences max) suitable for voice audio."
SYSTEM_INSTRUCTION = DEFAULT_SYSTEM_INSTRUCTION

# Whisper STT Settings
WHISPER_MODEL_SIZE = "base.en"

# Edge-TTS Voice Options
DEFAULT_VOICE = "en-US-AndrewNeural"
VOICES = {
    "Andrew (Male - US)": "en-US-AndrewNeural",
    "Ava (Female - US)": "en-US-AvaNeural",
    "Brian (Male - UK)": "en-GB-BrianNeural",
    "Emma (Female - UK)": "en-GB-SoniaNeural",
    "Windows Native Voice": "windows_native"
}

# Customizable Hotkeys & Single Instance Lock Port
HOTKEY_TALK = "space"
HOTKEY_KILL = "esc"
SINGLE_INSTANCE_PORT = 65432

# Audio Recording & VAD Sensitivity Settings
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1
VAD_SILENCE_DURATION = 0.8   # Stops recording 0.8s after speech ends
VAD_RMS_THRESHOLD = 0.008    # Responsive RMS audio volume threshold
NO_SPEECH_TIMEOUT = 3.0      # Auto-stop if no speech after 3 seconds
MAX_RECORDING_SECONDS = 20   # Maximum fallback cap

# Assistant Settings
ASSISTANT_NAME = "Alexander"
WAKE_WORD_ENABLED = True
LOCAL_FILE_ACCESS_ENABLED = False
TERMINAL_ACCESS_ENABLED = False

# Speech Rate & Volume
SPEECH_RATE = 180
VOICE_VOLUME = 1.0

# Application & Shortcut Paths
APP_NAME = "AI Voice Agent"
ICON_NAME = "app_icon.ico"
ICON_PATH = BASE_DIR / ICON_NAME
PNG_ICON_PATH = BASE_DIR / "app_icon.png"
VBS_SCRIPT_NAME = "run_agent.vbs"
VBS_SCRIPT_PATH = BASE_DIR / VBS_SCRIPT_NAME

# Windows System Paths
USER_PROFILE = os.getenv("USERPROFILE", "")
_std_desktop = Path(USER_PROFILE) / "Desktop" if USER_PROFILE else Path.home() / "Desktop"
_onedrive_desktop = Path(USER_PROFILE) / "OneDrive" / "Desktop" if USER_PROFILE else Path.home() / "OneDrive" / "Desktop"

DESKTOP_DIR = _onedrive_desktop if _onedrive_desktop.exists() else _std_desktop
ALT_DESKTOP_DIR = _std_desktop if _onedrive_desktop.exists() else None
STARTUP_DIR = Path(USER_PROFILE) / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" if USER_PROFILE else None
SHORTCUT_NAME = f"{APP_NAME}.lnk"
DESKTOP_SHORTCUT_PATH = DESKTOP_DIR / SHORTCUT_NAME
STARTUP_SHORTCUT_PATH = STARTUP_DIR / SHORTCUT_NAME if STARTUP_DIR else None

def load_user_settings():
    """Loads custom dashboard settings from persistent user AppData SETTINGS_FILE."""
    global DEFAULT_VOICE, VAD_SILENCE_DURATION, VAD_RMS_THRESHOLD, ASSISTANT_NAME
    global SPEECH_RATE, OFFLINE_MODE, AI_MODE, MAX_RECORDING_SECONDS, WAKE_WORD_ENABLED
    global GROK_API_KEY_1, GROK_API_KEY_2, CEREBRAS_API_KEY, CEREBRAS_MODEL, STT_API_KEY, TTS_API_KEY
    global SYSTEM_INSTRUCTION, HOTKEY_TALK, HOTKEY_KILL, LOCAL_FILE_ACCESS_ENABLED, TERMINAL_ACCESS_ENABLED

    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                DEFAULT_VOICE = data.get("voice", DEFAULT_VOICE)
                VAD_SILENCE_DURATION = float(data.get("silence_duration", VAD_SILENCE_DURATION))
                VAD_RMS_THRESHOLD = float(data.get("vad_threshold", VAD_RMS_THRESHOLD))
                ASSISTANT_NAME = data.get("assistant_name", ASSISTANT_NAME)
                SPEECH_RATE = int(data.get("speech_rate", SPEECH_RATE))
                AI_MODE = data.get("ai_mode", "cerebras")
                OFFLINE_MODE = (AI_MODE == "offline")
                MAX_RECORDING_SECONDS = int(data.get("max_recording", MAX_RECORDING_SECONDS))
                WAKE_WORD_ENABLED = bool(data.get("wake_word_enabled", WAKE_WORD_ENABLED))
                
                # Pipeline Keys
                STT_API_KEY = data.get("stt_key", STT_API_KEY)
                CEREBRAS_API_KEY = data.get("cerebras_key", CEREBRAS_API_KEY)
                CEREBRAS_MODEL = data.get("cerebras_model", "gemma-4-31b")
                TTS_API_KEY = data.get("tts_key", TTS_API_KEY)

                GROK_API_KEY_1 = data.get("grok_key_1", GROK_API_KEY_1)
                GROK_API_KEY_2 = data.get("grok_key_2", GROK_API_KEY_2)
                SYSTEM_INSTRUCTION = data.get("system_instruction", DEFAULT_SYSTEM_INSTRUCTION)
                
                # Hotkeys
                HOTKEY_TALK = data.get("hotkey_talk", HOTKEY_TALK)
                HOTKEY_KILL = data.get("hotkey_kill", HOTKEY_KILL)
                LOCAL_FILE_ACCESS_ENABLED = bool(data.get("local_file_access", LOCAL_FILE_ACCESS_ENABLED))
                TERMINAL_ACCESS_ENABLED = bool(data.get("terminal_access", TERMINAL_ACCESS_ENABLED))
                print(f"Loaded persistent user settings from: {SETTINGS_FILE}")
        except Exception as e:
            print(f"Error loading settings from {SETTINGS_FILE}: {e}")

def save_user_settings(settings_dict: dict):
    """Saves dashboard settings to persistent user AppData SETTINGS_FILE."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings_dict, f, indent=4)
        load_user_settings()
        print(f"User settings saved successfully to {SETTINGS_FILE}.")
    except Exception as e:
        print(f"Error saving settings to {SETTINGS_FILE}: {e}")

load_user_settings()
