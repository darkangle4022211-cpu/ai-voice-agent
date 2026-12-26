# AI Voice Agent (Alexander Desktop Assistant) — Architecture & Knowledge Graph Report

- **Generated:** 2026-09-24T18:29:42Z
- **Version:** `1.0.0`
- **Architecture Pattern:** Event-Driven Desktop AI Assistant with Hotkey Hooks, Speech Recognition & Gemini Vision
- **Total Nodes:** 12
- **Total Edges:** 12
- **Subsystem Groups:** 5

---

## 1. Executive Summary
Autonomous desktop voice assistant with floating CustomTkinter UI, global double-space hotkey activation, faster-whisper local STT, Gemini GenAI reasoning with local fallback, Edge-TTS audio playback, vision screen inspection, and tool automation.

---

## 2. Subsystems & Component Communities

### 📦 Subsystem: Application Controller
*Single-instance lock, global keyboard hooks, and orchestrator.*

- **`main.py`** (`entrypoint`): Application controller, single-instance socket lock, and pynput double-space listener. *(Path: `main.py`)*
- **`startup_manager.py`** (`os_service`): Creates desktop shortcut and registers system startup entry. *(Path: `startup_manager.py`)*
- **`config.py`** (`config`): App settings, audio sample rates, hotkey thresholds, and prompts. *(Path: `config.py`)*

### 📦 Subsystem: Desktop UI & System Tray
*CustomTkinter floating pill interface and Pystray tray menu.*

- **`gui.py`** (`ui_widget`): CustomTkinter floating desktop widget with real-time waveform glow. *(Path: `gui.py`)*
- **`tray_icon.py`** (`system_tray`): Pystray system tray icon manager and daemon menu. *(Path: `tray_icon.py`)*

### 📦 Subsystem: Audio I/O & Speech
*Sounddevice recording, local Faster-Whisper, and Edge-TTS synthesis.*

- **`recorder.py`** (`audio_in`): Sounddevice microphone audio capture with automatic silence detection. *(Path: `recorder.py`)*
- **`faster-whisper`** (`stt_engine`): Fast local transformer speech recognition model. *(Path: `faster_whisper`)*
- **`audio_engine.py`** (`audio_out`): Edge-TTS cloud speech synthesis and PyGame streaming audio player. *(Path: `audio_engine.py`)*

### 📦 Subsystem: AI Brain & Reasoning
*Google GenAI Gemini 2.0 with local fallback and SQLite memory.*

- **`brain.py`** (`llm_agent`): Google GenAI Gemini conversational agent with function calling. *(Path: `brain.py`)*
- **`local_brain.py`** (`fallback_llm`): Offline local model provider when internet connection is unavailable. *(Path: `local_brain.py`)*
- **`memory.py`** (`persistence`): Persistent conversational context and user preferences in SQLite. *(Path: `memory.py`)*

### 📦 Subsystem: Desktop Automation Tools
*Screen vision capture, volume control, and app launcher.*

- **`tools.py`** (`os_tools`): Screen capture (stream_shot.png), browser opener, system shell execution. *(Path: `tools.py`)*

---

## 3. Communication Protocols & Edge Relationships

- **`main_entry`** ➜ **`startup_mgr`**: OS Autostart *(Protocol: `File I/O`)*
- **`main_entry`** ➜ **`floating_gui`**: UI State Transitions *(Protocol: `Tkinter Loop`)*
- **`main_entry`** ➜ **`tray_manager`**: Tray Menu Hooks *(Protocol: `Threading`)*
- **`main_entry`** ➜ **`audio_recorder`**: Double-Space Press *(Protocol: `Pynput Hook`)*
- **`audio_recorder`** ➜ **`whisper_stt`**: PCM 16kHz *(Protocol: `NumPy Array`)*
- **`whisper_stt`** ➜ **`ai_brain`**: User Query Text *(Protocol: `Python Call`)*
- **`ai_brain`** ➜ **`local_brain`**: Offline Fallback *(Protocol: `Local Provider`)*
- **`ai_brain`** ➜ **`screen_tools`**: Capture Screen / Exec *(Protocol: `Tool Call`)*
- **`ai_brain`** ➜ **`memory_store`**: Chat Turn History *(Protocol: `SQLite`)*
- **`ai_brain`** ➜ **`audio_engine`**: Response Text *(Protocol: `Edge-TTS API`)*
- **`audio_engine`** ➜ **`floating_gui`**: Audio Waveform Amplitude *(Protocol: `Event Loop`)*
- **`main_entry`** ➜ **`config_file`**: Config Settings *(Protocol: `Import`)*

---

## 4. End-to-End Data & Lifecycle Flows

### 🔄 Double-Space Activation to Spoken Response
- 1. User presses double-space on keyboard anywhere in the OS
- 2. pynput hook in main.py catches event and invokes recorder.py
- 3. Floating GUI glows cyan and displays active listening waveform
- 4. User speaks; speech detected via VAD until 0.6s silence threshold
- 5. faster-whisper transcribes audio to text query locally in <300ms
- 6. AIBrain calls Gemini API (with screen snapshot if vision requested)
- 7. edge-tts synthesizes voice response streamed concurrently to pygame audio player
