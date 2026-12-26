import os
import asyncio
import threading
import tempfile
import queue
import pygame
import pyttsx3
import config

class AudioEngine:
    """
    Audio Engine supporting Edge-TTS Neural Voices with offline SAPI5 fallback.
    Now features an asynchronous queue to support real-time streaming LLM playback.
    """

    def __init__(self, voice: str = None, rate: int = None):
        self.lock = threading.Lock()
        pygame.mixer.init()

        self.current_voice = voice or getattr(config, "DEFAULT_VOICE", "en-US-AndrewNeural")
        self.speech_rate = rate or getattr(config, "SPEECH_RATE", 180)
        
        self.is_speaking = False
        self.tts_queue = queue.Queue()
        self.worker_thread = threading.Thread(target=self._tts_worker, daemon=True)
        self.worker_thread.start()

    def update_settings(self, voice: str = None, rate: int = None):
        if voice:
            self.current_voice = voice
        if rate:
            self.speech_rate = rate

    def stop(self):
        """Stops active audio playback immediately and clears queue."""
        self.is_speaking = False
        with self.tts_queue.mutex:
            self.tts_queue.queue.clear()
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def speak_text(self, text: str, voice_override: str = None):
        """Queues text to be spoken."""
        if not text or not text.strip():
            return
        self.tts_queue.put((text, voice_override))

    def wait_until_done(self):
        """Blocks until the TTS queue is empty and audio has finished playing."""
        self.tts_queue.join()
        # Wait a tiny bit extra for pygame to finish the last chunks
        while pygame.mixer.music.get_busy() and self.is_speaking:
            pygame.time.Clock().tick(10)

    def _tts_worker(self):
        while True:
            text, voice_override = self.tts_queue.get()
            self.is_speaking = True
            try:
                self._synthesize_and_play(text, voice_override)
            except Exception as e:
                print(f"TTS Worker Error: {e}")
            finally:
                self.tts_queue.task_done()
                if self.tts_queue.empty():
                    self.is_speaking = False

    def _synthesize_and_play(self, text: str, voice_override: str = None) -> bool:
        """Internal blocking method to synthesize and play a single chunk of text."""
        with self.lock:
            active_voice = voice_override or self.current_voice or getattr(config, "DEFAULT_VOICE", "en-US-AndrewNeural")
            print(f"[TTS] Synthesizing: '{text[:30]}...'")

            # 0. Try Grok / OpenAI compatible TTS API
            tts_key = getattr(config, "TTS_API_KEY", "").strip()
            if tts_key and active_voice != "windows_native":
                try:
                    import urllib.request
                    import json
                    temp_audio = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    temp_audio_path = temp_audio.name
                    temp_audio.close()
                    
                    if tts_key.startswith("xai-"):
                        url = "https://api.x.ai/v1/audio/speech"
                    elif tts_key.startswith("gsk_"):
                        url = "https://api.groq.com/openai/v1/audio/speech"
                    else:
                        url = "https://api.openai.com/v1/audio/speech"
                        
                    payload = {
                        "model": "tts-1",
                        "input": text,
                        "voice": "alloy" if "Ava" not in active_voice and "Emma" not in active_voice else "nova"
                    }
                    
                    req = urllib.request.Request(
                        url,
                        data=json.dumps(payload).encode('utf-8'),
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {tts_key}"
                        },
                        method="POST"
                    )
                    
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        if resp.status == 200:
                            with open(temp_audio_path, 'wb') as f:
                                f.write(resp.read())
                                
                            pygame.mixer.music.load(temp_audio_path)
                            pygame.mixer.music.play()
                            while pygame.mixer.music.get_busy() and self.is_speaking:
                                pygame.time.Clock().tick(20)
                            pygame.mixer.music.unload()
                            try: os.remove(temp_audio_path)
                            except: pass
                            return True
                except Exception as e:
                    print(f"TTS API failed: {e}. Falling back to Edge-TTS...")

            # 1. Try Edge-TTS High Quality Neural Speech
            if active_voice != "windows_native":
                try:
                    import edge_tts
                    temp_audio = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    temp_audio_path = temp_audio.name
                    temp_audio.close()

                    async def _generate():
                        communicate = edge_tts.Communicate(text, active_voice)
                        await communicate.save(temp_audio_path)

                    asyncio.run(_generate())

                    if os.path.exists(temp_audio_path) and os.path.getsize(temp_audio_path) > 0:
                        pygame.mixer.music.load(temp_audio_path)
                        pygame.mixer.music.play()
                        while pygame.mixer.music.get_busy() and self.is_speaking:
                            pygame.time.Clock().tick(20)
                        pygame.mixer.music.unload()
                        try: os.remove(temp_audio_path)
                        except: pass
                        return True
                except Exception as e:
                    print(f"Edge-TTS failed ({e}). Falling back to pyttsx3...")

            # 2. Offline Fallback (SAPI5 pyttsx3)
            try:
                import pythoncom
                pythoncom.CoInitialize()

                engine = pyttsx3.init()
                engine.setProperty('rate', self.speech_rate)

                sapi_voices = engine.getProperty('voices')
                if sapi_voices:
                    if "Ava" in active_voice or "Emma" in active_voice or "Female" in active_voice:
                        for v in sapi_voices:
                            if "female" in v.name.lower() or "zira" in v.name.lower() or "hazel" in v.name.lower():
                                engine.setProperty('voice', v.id)
                                break
                    else:
                        for v in sapi_voices:
                            if "male" in v.name.lower() or "david" in v.name.lower() or "george" in v.name.lower():
                                engine.setProperty('voice', v.id)
                                break

                engine.say(text)
                engine.runAndWait()
                return True
            except Exception as sapi_err:
                print(f"Offline pyttsx3 fallback error: {sapi_err}")
                return False

if __name__ == "__main__":
    import time
    engine = AudioEngine()
    print("Testing Audio Engine Streaming...")
    engine.speak_text("Hello there.")
    engine.speak_text("This is a test of the streaming queue.")
    engine.wait_until_done()
    print("Done!")
