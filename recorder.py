import os
import wave
import time
import math
import numpy as np
import sounddevice as sd
import tempfile
import urllib.request
import urllib.parse
import json
import uuid
import config
from faster_whisper import WhisperModel

try:
    from scipy.signal import butter, sosfilt
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False


def bandpass_filter(audio_data, sample_rate=16000, lowcut=300, highcut=3400, order=5):
    """
    Applies a Butterworth bandpass filter to isolate human vocal frequencies (300-3400 Hz).
    This strips out low-frequency hums (fans, AC, motors) and high-frequency hisses.
    """
    if not SCIPY_AVAILABLE:
        return audio_data
    try:
        nyquist = 0.5 * sample_rate
        low = lowcut / nyquist
        high = highcut / nyquist
        sos = butter(order, [low, high], btype='band', output='sos')
        filtered = sosfilt(sos, audio_data.astype(np.float64)).astype(audio_data.dtype)
        return filtered
    except Exception:
        return audio_data

class AudioRecorder:
    def __init__(self, sample_rate=16000, silence_duration=0.8, rms_threshold=0.008):
        self.sample_rate = sample_rate
        self.silence_duration = silence_duration
        self.rms_threshold = rms_threshold
        
        self.is_recording = False
        self.frames = []
        self.stream = None
        self.model = None

    def start_recording(self):
        """Starts manual push-to-talk recording."""
        self.is_recording = True
        self.frames = []
        self.stream = sd.InputStream(samplerate=self.sample_rate, channels=1, dtype='int16', callback=self._audio_callback)
        self.stream.start()

    def _audio_callback(self, indata, frames, time_info, status):
        if self.is_recording:
            self.frames.append(indata.copy())

    def stop_recording(self):
        """Stops manual recording and returns the audio file path."""
        self.is_recording = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            
        if not self.frames:
            return None

        audio_data = np.concatenate(self.frames, axis=0)
        return self._save_wav(audio_data)

    def _save_wav(self, audio_data):
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        file_path = temp_file.name
        temp_file.close()

        with wave.open(file_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2) # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_data.tobytes())
            
        return file_path

    def listen_for_wake_word_and_command(self):
        """
        Listens continuously using VAD until speech is detected, then records until silence.
        Applies a bandpass DSP filter (300-3400 Hz) to reject background noise before VAD analysis.
        Returns the recorded audio file path.
        """
        frames = []
        silence_start = None
        recording = False
        
        # Read small chunks
        chunk_duration = 0.1
        chunk_samples = int(self.sample_rate * chunk_duration)
        
        print("VAD Listener Active. Waiting for speech...")
        
        with sd.InputStream(samplerate=self.sample_rate, channels=1, dtype='int16') as stream:
            while True:
                data, overflowed = stream.read(chunk_samples)
                
                # Apply bandpass filter to strip background noise before VAD
                filtered = bandpass_filter(data.flatten(), self.sample_rate)
                
                # Calculate RMS on filtered signal
                data_float = filtered.astype(np.float32) / 32768.0
                rms = np.sqrt(np.mean(data_float**2))
                
                if rms > self.rms_threshold:
                    if not recording:
                        recording = True
                        print("Speech detected, recording...")
                    silence_start = None
                else:
                    if recording:
                        if silence_start is None:
                            silence_start = time.time()
                        elif time.time() - silence_start > self.silence_duration:
                            print("Silence detected, stopping recording.")
                            break
                
                if recording:
                    frames.append(data.copy())
                    
                # Hard limit 15 seconds to avoid memory overflow
                if len(frames) * chunk_duration > 15.0:
                    break
                    
        if frames:
            audio_data = np.concatenate(frames, axis=0)
            return self._save_wav(audio_data)
        return None

    def transcribe_whisper(self, audio_file):
        """Transcribes using Groq if key starts with gsk_, else local Whisper."""
        if not audio_file or not os.path.exists(audio_file):
            return ""

        # Reload config to pick up latest API keys from dashboard
        config.load_user_settings()

        stt_key = getattr(config, "STT_API_KEY", "").strip()
        
        if stt_key.startswith("gsk_"):
            print(f"[STT] Using Groq cloud STT with key ({stt_key[:8]}...)")
            return self._transcribe_groq(audio_file, stt_key)
        else:
            if stt_key:
                print(f"[STT] STT key set but not Groq format — using local Whisper.")
            else:
                print("[STT] No STT key configured — using local Whisper (slower).")
            return self._transcribe_local(audio_file)

    def _transcribe_groq(self, audio_file, api_key):
        print("Transcribing using Groq STT...")
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        boundary = uuid.uuid4().hex
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}"
        }
        
        try:
            with open(audio_file, "rb") as f:
                file_content = f.read()
                
            data = []
            
            data.append(f"--{boundary}".encode())
            data.append(b'Content-Disposition: form-data; name="model"')
            data.append(b'')
            data.append(b"whisper-large-v3")
            
            data.append(f"--{boundary}".encode())
            filename = os.path.basename(audio_file)
            data.append(f'Content-Disposition: form-data; name="file"; filename="{filename}"'.encode())
            data.append(b'Content-Type: audio/wav')
            data.append(b'')
            data.append(file_content)
            
            data.append(f"--{boundary}--".encode())
            data.append(b'')
            
            body = b'\r\n'.join(data)
            
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                res_data = json.loads(resp.read().decode('utf-8'))
                text = res_data.get('text', '').strip()
                return text
                
        except Exception as e:
            print(f"Groq STT failed: {e}. Falling back to local faster-whisper.")
            return self._transcribe_local(audio_file)

    def _transcribe_local(self, audio_file):
        print("Transcribing using local Faster-Whisper...")
        try:
            if not self.model:
                model_size = getattr(config, "WHISPER_MODEL_SIZE", "base.en")
                print(f"Loading Whisper model '{model_size}'...")
                self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
            
            segments, info = self.model.transcribe(audio_file, beam_size=5)
            text = " ".join([segment.text for segment in segments]).strip()
            return text
        except Exception as e:
            print(f"Local Whisper STT failed: {e}")
            return ""
