import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.resolve()))

import config
import startup_manager
from generate_icon import create_app_icon
import tools
from brain import AIBrain
from audio_engine import AudioEngine

def test_icon_generation():
    print("--- 1. Testing Icon Generation ---")
    create_app_icon()
    assert config.PNG_ICON_PATH.exists(), "PNG icon file missing!"
    assert config.ICON_PATH.exists(), "ICO icon file missing!"
    print("Icon generation PASSED.")

def test_startup_and_shortcuts():
    print("--- 2. Testing Shortcuts ---")
    startup_manager.create_vbs_launcher()
    success = startup_manager.create_desktop_shortcut()
    assert success, "Desktop shortcut creation failed!"
    print("Shortcut creation PASSED.")

def test_desktop_tools_direct():
    print("--- 3. Testing Desktop Tools Direct Actions ---")
    res1 = tools.execute_cmd("echo AI Voice Agent Tool Test")
    print("execute_cmd:", res1)
    assert "AI Voice Agent Tool Test" in res1, "execute_cmd test failed!"

    res2 = tools.take_screenshot("test_verify_shot.png")
    print("take_screenshot:", res2)
    test_shot_file = config.BASE_DIR / "test_verify_shot.png"
    assert test_shot_file.exists(), "Screenshot file was not created!"
    os.remove(test_shot_file)
    print("Desktop tools direct test PASSED.")

def test_100_percent_offline_brain():
    print("--- 4. Testing 100% Offline Brain (Zero API) ---")
    brain = AIBrain()
    
    # Test 1: App opening intent
    res1 = list(brain.stream_response("Open WhatsApp"))
    print("Offline response (Open WhatsApp):", res1)
    assert len(res1) > 0 and "whatsapp" in " ".join(res1).lower(), "Offline app open failed!"

    # Test 2: Time query
    res2 = list(brain.stream_response("What time is it?"))
    print("Offline response (Time):", res2)
    assert len(res2) > 0 and "time" in " ".join(res2).lower(), "Offline time query failed!"

    print("100% Offline Brain test PASSED.")

def test_audio_engine_tts():
    print("--- 5. Testing Audio Engine TTS ---")
    engine = AudioEngine()
    engine.speak_text("100 percent offline AI Voice Agent operational.")
    print("Audio Engine TTS test PASSED.")

if __name__ == "__main__":
    print("========================================")
    print(" 100% OFFLINE AGENT VERIFICATION TEST  ")
    print("========================================")
    try:
        test_icon_generation()
        test_startup_and_shortcuts()
        test_desktop_tools_direct()
        test_100_percent_offline_brain()
        test_audio_engine_tts()
        print("\nALL 100% OFFLINE VERIFICATION TESTS PASSED SUCCESSFULLY!")
    except Exception as e:
        print(f"\nVERIFICATION FAILED: {e}")
        sys.exit(1)
