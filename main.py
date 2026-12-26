import os
import sys
import time
import socket
import threading
from pathlib import Path
from pynput import keyboard

import config
import startup_manager
from gui import FloatingWidget
from audio_engine import AudioEngine
from recorder import AudioRecorder
from brain import AIBrain
from tray_icon import TrayManager

def enforce_single_instance():
    """Enforces single application instance using localhost TCP socket lock."""
    try:
        lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        lock_socket.bind(('127.0.0.1', config.SINGLE_INSTANCE_PORT))
        lock_socket.listen(1)
        return lock_socket
    except OSError:
        print(f"Another instance of {config.APP_NAME} is already running. Exiting cleanly.")
        os._exit(0)

class AIVoiceAgentApp:
    """
    Main Application Controller for AI Voice Agent / Alexander.
    Orchestrates GUI, Double-Space Activation, 3-Stage Pipeline, Audio Recording, and Voice Synthesis.
    """

    def __init__(self):
        self.lock = enforce_single_instance()

        startup_manager.create_desktop_shortcut()

        self.gui = FloatingWidget(
            on_talk_press=self.start_listening,
            on_talk_release=self.stop_listening_and_process,
            on_kill=self.handle_kill_switch,
            on_voice_change=self.on_voice_changed
        )

        self.audio_engine = AudioEngine(
            voice=config.DEFAULT_VOICE,
            rate=config.SPEECH_RATE
        )

        self.recorder = AudioRecorder(
            sample_rate=config.AUDIO_SAMPLE_RATE,
            silence_duration=config.VAD_SILENCE_DURATION,
            rms_threshold=config.VAD_RMS_THRESHOLD
        )

        self.brain = AIBrain()

        self.is_recording = False
        self.is_processing = False
        self.conversation_active = False
        self.kb_listener = None
        self.pressed_keys = set()

        # Double-space activation state
        self._last_space_time = 0.0
        self._space_tap_count = 0
        self._double_tap_window = 0.4  # 400ms window for double-tap
        self._space_handled = False  # Prevents re-triggering on key repeat

        self.tray = TrayManager(
            on_show_ui=self.show_ui,
            on_settings=self.open_settings,
            on_kill=self.handle_kill_switch,
            on_quit=self.handle_quit
        )
        self.tray.start()

        self._setup_hotkeys()

    def show_ui(self):
        self.gui.after(0, lambda: self.gui.deiconify())

    def open_settings(self):
        self.gui.after(0, lambda: self.gui.open_dashboard())

    def on_voice_changed(self, new_voice: str):
        print(f"Dynamic voice updated in Audio Engine: '{new_voice}'")
        self.audio_engine.update_settings(
            voice=new_voice,
            rate=getattr(config, "SPEECH_RATE", 180)
        )
        self._setup_hotkeys()

    def handle_kill_switch(self):
        """Emergency Kill Switch: Stops audio playback, ends conversation, and resets to Idle."""
        print("\U0001f6d1 EMERGENCY KILL SWITCH ACTIVATED!")
        self.conversation_active = False
        self.audio_engine.stop()
        self.recorder.stop_recording()
        self.is_recording = False
        self.is_processing = False
        self.gui.set_status("Idle")

    def handle_quit(self):
        """Hard process termination to ensure zero orphan background processes."""
        print("Quitting AI Voice Agent. Performing hard process exit...")
        if self.tray:
            self.tray.stop()
        os._exit(0)

    def _setup_hotkeys(self):
        """Sets up global pynput keyboard listener for double-space activation and kill hotkey."""
        if self.kb_listener and self.kb_listener.running:
            try:
                self.kb_listener.stop()
            except Exception:
                pass

        kill_hk = getattr(config, "HOTKEY_KILL", "esc").lower()

        def on_press(key):
            try:
                k_name = key.char.lower() if hasattr(key, 'char') and key.char else key.name.lower()
            except AttributeError:
                k_name = str(key).replace("Key.", "").lower()

            self.pressed_keys.add(k_name)

            # Check Kill Hotkey
            if k_name == kill_hk or (kill_hk == "shift+esc" and "shift" in self.pressed_keys and "esc" in self.pressed_keys):
                self.handle_kill_switch()
                return

            # Double-Space Activation Detection
            if k_name == "space":
                if self._space_handled:
                    return  # Ignore key repeats
                self._space_handled = True

                now = time.time()
                elapsed = now - self._last_space_time

                if elapsed <= self._double_tap_window:
                    # Double-tap detected!
                    self._space_tap_count = 0
                    self._last_space_time = 0.0
                    print("\u26a1 Double-Space Activation Detected!")
                    if not self.is_recording and not self.is_processing:
                        self._activate_voice_agent()
                else:
                    # First tap — start waiting for second
                    self._space_tap_count = 1
                    self._last_space_time = now

        def on_release(key):
            try:
                k_name = key.char.lower() if hasattr(key, 'char') and key.char else key.name.lower()
            except AttributeError:
                k_name = str(key).replace("Key.", "").lower()

            if k_name in self.pressed_keys:
                self.pressed_keys.remove(k_name)

            if k_name == "space":
                self._space_handled = False  # Reset on release so next press is detected

        self.kb_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self.kb_listener.start()
        print(f"Global hotkeys active: Activation='DOUBLE-SPACE', Kill='{kill_hk.upper()}'.")

    def _activate_voice_agent(self):
        """
        Activates a ChatGPT-style continuous conversation loop.
        Double-tap Space starts it. The agent keeps listening → thinking → speaking → listening
        until the user says goodbye, presses Escape (kill switch), or 3 silent rounds occur.
        """
        if self.is_recording or self.is_processing:
            return

        self.conversation_active = True
        self.audio_engine.stop()
        print("\n🟢 CONVERSATION MODE ACTIVATED — Talk naturally, I'll keep listening.")

        def conversation_loop():
            silent_rounds = 0
            max_silent_rounds = 3  # End conversation after 3 rounds of no speech

            while self.conversation_active:
                try:
                    # --- LISTEN ---
                    self.is_recording = True
                    self.gui.set_status("Listening...")

                    audio_file = self.recorder.listen_for_wake_word_and_command()
                    self.is_recording = False

                    if not audio_file:
                        silent_rounds += 1
                        if silent_rounds >= max_silent_rounds:
                            print("No speech detected for multiple rounds. Ending conversation.")
                            break
                        continue

                    # --- TRANSCRIBE ---
                    self.is_processing = True
                    self.gui.set_status("Processing...")

                    user_text = self.recorder.transcribe_whisper(audio_file)

                    if not user_text or not user_text.strip():
                        silent_rounds += 1
                        self.is_processing = False
                        if silent_rounds >= max_silent_rounds:
                            print("No speech detected for multiple rounds. Ending conversation.")
                            break
                        continue

                    # Reset silent counter — user spoke
                    silent_rounds = 0
                    print(f"User: '{user_text}'")

                    # --- CHECK FOR EXIT PHRASES ---
                    text_lower = user_text.strip().lower()
                    exit_phrases = [
                        "goodbye", "good bye", "bye bye", "bye",
                        "stop listening", "stop talking", "stop conversation",
                        "end conversation", "that's all", "that is all",
                        "go to sleep", "shut up", "i'm done", "im done",
                        "no more", "thank you bye", "thanks bye",
                        "you can stop", "stop", "exit", "quit"
                    ]
                    if any(text_lower == phrase or text_lower.endswith(phrase) for phrase in exit_phrases):
                        self.gui.set_status("Speaking...")
                        self.audio_engine.speak_text("Alright, talk to you later! Double-tap Space whenever you need me.")
                        print("🔴 User ended conversation.")
                        break

                    # --- THINK & SPEAK (STREAMING) ---
                    self.gui.set_status("Thinking...")
                    first_sentence = True
                    for sentence in self.brain.stream_response(user_text):
                        if sentence.strip():
                            if first_sentence:
                                self.gui.set_status("Speaking...")
                                first_sentence = False
                            print(f"Agent (Chunk): '{sentence.strip()}'")
                            self.audio_engine.speak_text(sentence.strip())

                    # Wait for TTS queue to drain before returning to listening
                    self.audio_engine.wait_until_done()
                    self.is_processing = False

                    # Small pause before listening again to avoid picking up tail-end of TTS
                    if self.conversation_active:
                        import time
                        time.sleep(0.3)

                except Exception as e:
                    print(f"Error in conversation loop: {e}")
                    self.is_processing = False
                    import time
                    time.sleep(0.5)

            # --- CONVERSATION ENDED ---
            self.conversation_active = False
            self.is_recording = False
            self.is_processing = False
            self.gui.set_status("Idle")
            print("🔴 Conversation mode ended. Double-tap Space to start again.\n")

        threading.Thread(target=conversation_loop, daemon=True).start()

    def start_listening(self):
        if self.is_recording or self.is_processing:
            return

        self.is_recording = True
        self.audio_engine.stop()
        self.gui.set_status("Listening...")
        self.recorder.start_recording()

    def stop_listening_and_process(self):
        if not self.is_recording:
            return

        self.is_recording = False
        self.gui.set_status("Processing...")

        audio_file = self.recorder.stop_recording()

        threading.Thread(target=self._process_pipeline, args=(audio_file,), daemon=True).start()

    def _process_pipeline(self, audio_file: str):
        self.is_processing = True

        try:
            user_text = self.recorder.transcribe_whisper(audio_file)

            if not user_text or not user_text.strip():
                print("No speech detected.")
                self.gui.set_status("Idle")
                self.is_processing = False
                return

            print(f"User Input Transcribed: '{user_text}'")

            self.gui.set_status("Thinking...")

            ai_responses = list(self.brain.stream_response(user_text))
            full_response = " ".join(ai_responses).strip()

            if full_response:
                print(f"AI Response Output: '{full_response}'")
                self.gui.set_status("Speaking...")
                self.audio_engine.speak_text(full_response)

        except Exception as e:
            print(f"Error in processing pipeline: {e}")
            self.gui.set_status("Idle", "Error")

        finally:
            self.gui.set_status("Idle")
            self.is_processing = False

    def run(self):
        self.gui.mainloop()

if __name__ == "__main__":
    app = AIVoiceAgentApp()
    app.run()

