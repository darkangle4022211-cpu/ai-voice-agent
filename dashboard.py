import os
import sys
import json
import math
import tkinter as tk
import customtkinter as ctk
import config
import startup_manager
import memory

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AIDashboard(ctk.CTkToplevel):
    """
    Control Center Dashboard for AI Voice Agent.
    Supports 3-Stage Pipeline (STT -> Cerebras Gemma 4 31B -> TTS), Double-Space Activation,
    Custom Kill Hotkey, Voice Test, VAD Sensitivity, Terminal Access, and Windows Registry Startup.
    """

    COLOR_BG = "#181825"
    COLOR_FRAME = "#1e1e2e"
    COLOR_CARD = "#313244"
    COLOR_ACCENT = "#89b4fa"
    COLOR_TEXT = "#cdd6f4"
    COLOR_SUBTEXT = "#a6adc8"
    COLOR_SIDEBAR = "#11111b"

    HOTKEY_KILL_OPTIONS = ["esc", "shift+esc", "ctrl+alt+k", "f12"]

    def __init__(self, master=None, on_settings_updated=None):
        super().__init__(master)

        self.on_settings_updated = on_settings_updated

        self.title("AI Voice Agent Dashboard - Control Center")
        self.geometry("850x760")
        self.resizable(False, False)
        self.configure(fg_color=self.COLOR_BG)
        # NOT setting -topmost so the dashboard goes behind other windows normally

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        start_x = max(50, (screen_width // 2) - 425)
        start_y = max(50, (screen_height // 2) - 380)
        self.geometry(f"850x760+{start_x}+{start_y}")

        self._build_ui()
        self._load_current_values()
        
        # Start with the first tab selected
        self.select_tab("Assistant & Hotkeys")

    def _build_ui(self):
        # ----------------------------------------------------
        # SIDEBAR FRAME
        # ----------------------------------------------------
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=self.COLOR_SIDEBAR)
        self.sidebar_frame.pack(side="left", fill="y")
        self.sidebar_frame.pack_propagate(False)
        
        self.sidebar_title_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="\u2699\ufe0f AI Voice Agent",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=self.COLOR_TEXT
        )
        self.sidebar_title_label.pack(padx=20, pady=(30, 20), anchor="w")
        
        self.nav_buttons = {}
        nav_items = [
            ("Assistant & Hotkeys", "\U0001f916"),
            ("3-Stage AI Pipeline", "\U0001f511"),
            ("Voice & Speech", "\U0001f399\ufe0f"),
            ("Mic & VAD", "\U0001f39b\ufe0f"),
            ("System & Startup", "\u2699\ufe0f"),
            ("Memory & Skills", "\U0001f9e0")
        ]
        
        for tab_name, icon in nav_items:
            btn = ctk.CTkButton(
                self.sidebar_frame,
                text=f"{icon}  {tab_name}",
                anchor="w",
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color="transparent",
                text_color=self.COLOR_SUBTEXT,
                hover_color=self.COLOR_FRAME,
                corner_radius=8,
                command=lambda name=tab_name: self.select_tab(name)
            )
            btn.pack(fill="x", padx=10, pady=4)
            self.nav_buttons[tab_name] = btn

        self.sidebar_bottom = ctk.CTkLabel(
            self.sidebar_frame,
            text="Control Center v1.0",
            font=ctk.CTkFont(size=11),
            text_color="#6c7086"
        )
        self.sidebar_bottom.pack(side="bottom", pady=20)
            
        # ----------------------------------------------------
        # MAIN CONTENT AREA
        # ----------------------------------------------------
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=self.COLOR_BG)
        self.main_frame.pack(side="right", fill="both", expand=True)
        
        # Header in Main Area
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=30, pady=(30, 10))
        
        self.tab_title_label = ctk.CTkLabel(
            self.header_frame,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=self.COLOR_TEXT
        )
        self.tab_title_label.pack(side="left")
        
        # Container for tab content
        self.tab_content_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.tab_content_container.pack(fill="both", expand=True, padx=30, pady=(10, 20))
        
        self.frames = {}
        for tab_name, _ in nav_items:
            f = ctk.CTkFrame(self.tab_content_container, fg_color="transparent")
            self.frames[tab_name] = f
            
        self._build_assistant_tab(self.frames["Assistant & Hotkeys"])
        self._build_pipeline_tab(self.frames["3-Stage AI Pipeline"])
        self._build_voice_tab(self.frames["Voice & Speech"])
        self._build_vad_tab(self.frames["Mic & VAD"])
        self._build_system_tab(self.frames["System & Startup"])
        self._build_memory_tab(self.frames["Memory & Skills"])
        
        # Bottom Save Area
        self.bottom_bar = ctk.CTkFrame(self.main_frame, fg_color=self.COLOR_FRAME, corner_radius=12)
        self.bottom_bar.pack(fill="x", padx=30, pady=(0, 30))
        
        self.status_msg_var = tk.StringVar(value="")
        self.status_msg_label = ctk.CTkLabel(self.bottom_bar, textvariable=self.status_msg_var, text_color="#a6e3a1", font=ctk.CTkFont(size=13, weight="bold"))
        self.status_msg_label.pack(side="left", padx=20)
        
        self.save_btn = ctk.CTkButton(
            self.bottom_bar,
            text="\U0001f4be Save & Apply Settings",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.COLOR_ACCENT,
            hover_color="#74c7ec",
            text_color="#11111b",
            width=220,
            height=44,
            corner_radius=8,
            command=self._save_settings
        )
        self.save_btn.pack(side="right", padx=20, pady=12)

    def select_tab(self, name):
        # Update Title
        self.tab_title_label.configure(text=name)
        
        # Hide all frames
        for f in self.frames.values():
            f.pack_forget()
            
        # Update Button Styles
        for tab_name, btn in self.nav_buttons.items():
            if tab_name == name:
                btn.configure(fg_color=self.COLOR_CARD, text_color=self.COLOR_ACCENT)
            else:
                btn.configure(fg_color="transparent", text_color=self.COLOR_SUBTEXT)
                
        # Show selected frame
        self.frames[name].pack(fill="both", expand=True)

    def _build_assistant_tab(self, parent):
        ctk.CTkLabel(parent, text="Assistant Name:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.name_entry = ctk.CTkEntry(parent, width=400, height=40, font=ctk.CTkFont(size=14), fg_color=self.COLOR_CARD, text_color=self.COLOR_TEXT, border_width=0, corner_radius=8)
        self.name_entry.pack(anchor="w", pady=(0, 20))

        # Double-Space Activation Info Card
        self.activation_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.activation_card.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(
            self.activation_card,
            text="\u26a1 Activation: Double-tap SPACE to activate",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#a6e3a1"
        ).pack(anchor="w", padx=16, pady=(16, 4))
        ctk.CTkLabel(
            self.activation_card,
            text="Press the Space bar twice quickly to activate the agent. It will listen until you stop speaking, then respond.",
            font=ctk.CTkFont(size=13),
            text_color=self.COLOR_SUBTEXT,
            wraplength=500
        ).pack(anchor="w", padx=16, pady=(0, 16))

        # Kill Hotkey Selector
        self.hotkey_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.hotkey_card.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(self.hotkey_card, text="\u2328\ufe0f Emergency Kill Hotkey:", font=ctk.CTkFont(size=14, weight="bold"), text_color=self.COLOR_ACCENT).pack(anchor="w", padx=16, pady=(16, 8))
        hk_row = ctk.CTkFrame(self.hotkey_card, fg_color="transparent")
        hk_row.pack(fill="x", padx=16, pady=(0, 16))
        ctk.CTkLabel(hk_row, text="Kill Key:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=(0, 10))
        self.hotkey_kill_option = ctk.CTkOptionMenu(hk_row, values=self.HOTKEY_KILL_OPTIONS, width=160, height=32, font=ctk.CTkFont(size=13), fg_color="#181825", button_color="#f38ba8")
        self.hotkey_kill_option.pack(side="left")

        # Persona System Instruction
        ctk.CTkLabel(parent, text="AI System Instruction / Personality Prompt:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.instruction_textbox = ctk.CTkTextbox(
            parent,
            width=540,
            height=140,
            fg_color=self.COLOR_CARD,
            text_color=self.COLOR_TEXT,
            border_width=0,
            corner_radius=8,
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word"
        )
        self.instruction_textbox.pack(anchor="w", fill="both", expand=True)

    def _build_pipeline_tab(self, parent):
        ctk.CTkLabel(parent, text="\U0001f3d7\ufe0f 3-Stage AI Voice Pipeline Architecture", font=ctk.CTkFont(size=16, weight="bold"), text_color=self.COLOR_ACCENT).pack(anchor="w", pady=(0, 16))

        # Stage 1: STT
        self.stt_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.stt_card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(self.stt_card, text="1\ufe0f\u20e3 Speech-To-Text (STT) Input Slot:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#a6e3a1").pack(anchor="w", padx=16, pady=(16, 8))
        self.stt_key_entry = ctk.CTkEntry(self.stt_card, height=40, font=ctk.CTkFont(size=13), fg_color="#181825", border_width=0, text_color=self.COLOR_TEXT, placeholder_text="Groq / Grok STT API Key (gsk_...)")
        self.stt_key_entry.pack(fill="x", padx=16, pady=(0, 16))

        # Stage 2: Processing / Thinking Model
        self.proc_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.proc_card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(self.proc_card, text="2\ufe0f\u20e3 AI Processing Slot (Thinking Model):", font=ctk.CTkFont(size=14, weight="bold"), text_color="#f9e2af").pack(anchor="w", padx=16, pady=(16, 8))
        self.cerebras_key_entry = ctk.CTkEntry(self.proc_card, height=40, font=ctk.CTkFont(size=13), fg_color="#181825", border_width=0, text_color=self.COLOR_TEXT, placeholder_text="\u26a1 Cerebras API Key (csk-...)")
        self.cerebras_key_entry.pack(fill="x", padx=16, pady=(0, 8))
        ctk.CTkLabel(self.proc_card, text="Active Model: Cerebras Gemma 4 31B (gemma-4-31b / 2,000 tok/sec)", font=ctk.CTkFont(size=12), text_color=self.COLOR_SUBTEXT).pack(anchor="w", padx=16, pady=(0, 16))

        # Stage 3: TTS Output
        self.tts_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.tts_card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(self.tts_card, text="3\ufe0f\u20e3 Text-To-Speech (TTS) Output Slot:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#89b4fa").pack(anchor="w", padx=16, pady=(16, 8))
        self.tts_key_entry = ctk.CTkEntry(self.tts_card, height=40, font=ctk.CTkFont(size=13), fg_color="#181825", border_width=0, text_color=self.COLOR_TEXT, placeholder_text="Groq / Grok / Edge-TTS Output Key")
        self.tts_key_entry.pack(fill="x", padx=16, pady=(0, 16))

    def _build_voice_tab(self, parent):
        self.voice_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.voice_card.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(self.voice_card, text="Select Active Voice:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))
        self.voice_names = list(config.VOICES.keys())
        self.voice_option = ctk.CTkOptionMenu(
            self.voice_card,
            values=self.voice_names,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#181825",
            button_color=self.COLOR_ACCENT,
            dropdown_fg_color="#1e1e2e"
        )
        self.voice_option.pack(fill="x", padx=16, pady=(0, 16))

        self.rate_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.rate_card.pack(fill="x", pady=(0, 20))
        
        self.rate_label_var = tk.StringVar(value="Speech Rate: 180 WPM")
        ctk.CTkLabel(self.rate_card, textvariable=self.rate_label_var, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))
        self.rate_slider = ctk.CTkSlider(
            self.rate_card,
            from_=100,
            to=260,
            number_of_steps=16,
            height=16,
            button_color=self.COLOR_ACCENT,
            command=self._on_rate_slider_change
        )
        self.rate_slider.pack(fill="x", padx=16, pady=(0, 20))

        self.test_speech_btn = ctk.CTkButton(
            parent,
            text="\U0001f50a Test Selected Voice Output",
            fg_color=self.COLOR_CARD,
            hover_color="#45475a",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=300,
            height=44,
            corner_radius=8,
            command=self._test_voice
        )
        self.test_speech_btn.pack(anchor="w", pady=(10, 0))

    def _build_vad_tab(self, parent):
        self.silence_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.silence_card.pack(fill="x", pady=(0, 16))
        
        self.silence_label_var = tk.StringVar(value="Silence Stop Duration: 0.8 seconds")
        ctk.CTkLabel(self.silence_card, textvariable=self.silence_label_var, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))
        self.silence_slider = ctk.CTkSlider(
            self.silence_card,
            from_=0.4,
            to=2.0,
            number_of_steps=16,
            button_color=self.COLOR_ACCENT,
            command=self._on_silence_slider_change
        )
        self.silence_slider.pack(fill="x", padx=16, pady=(0, 20))
        
        self.vad_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.vad_card.pack(fill="x", pady=(0, 16))

        self.vad_label_var = tk.StringVar(value="Mic VAD Threshold: -42 dBFS (Responsive)")
        ctk.CTkLabel(self.vad_card, textvariable=self.vad_label_var, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))
        self.vad_slider = ctk.CTkSlider(
            self.vad_card,
            from_=0.003,
            to=0.025,
            number_of_steps=22,
            button_color=self.COLOR_ACCENT,
            command=self._on_vad_slider_change
        )
        self.vad_slider.pack(fill="x", padx=16, pady=(0, 20))

        self.max_rec_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.max_rec_card.pack(fill="x", pady=(0, 16))

        self.max_rec_var = tk.StringVar(value="Max Recording Limit: 20 seconds")
        ctk.CTkLabel(self.max_rec_card, textvariable=self.max_rec_var, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(16, 8))
        self.max_rec_slider = ctk.CTkSlider(
            self.max_rec_card,
            from_=5,
            to=30,
            number_of_steps=25,
            button_color=self.COLOR_ACCENT,
            command=self._on_max_rec_slider_change
        )
        self.max_rec_slider.pack(fill="x", padx=16, pady=(0, 20))

    def _build_system_tab(self, parent):
        self.startup_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.startup_card.pack(fill="x", pady=(0, 16))
        
        self.startup_switch = ctk.CTkSwitch(
            self.startup_card,
            text="Launch on Windows Startup (Registry)",
            font=ctk.CTkFont(size=14, weight="bold"),
            progress_color=self.COLOR_ACCENT
        )
        self.startup_switch.pack(anchor="w", padx=16, pady=20)

        # Local File Access Toggle
        self.file_access_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.file_access_card.pack(fill="x", pady=(0, 16))

        self.file_access_switch_var = tk.BooleanVar(value=False)
        self.file_access_switch = ctk.CTkSwitch(
            self.file_access_card,
            text="\U0001f513 Enable Full PC File System Access",
            font=ctk.CTkFont(size=14, weight="bold"),
            progress_color="#f38ba8",
            variable=self.file_access_switch_var
        )
        self.file_access_switch.pack(anchor="w", padx=16, pady=(16, 8))
        ctk.CTkLabel(
            self.file_access_card,
            text="\u26a0\ufe0f Gives the AI access to search, read, and list all files on your local drives (C:, D:, etc).",
            font=ctk.CTkFont(size=12),
            text_color="#fab387",
            wraplength=500
        ).pack(anchor="w", padx=16, pady=(0, 16))

        # Terminal Access Toggle
        self.terminal_card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD, corner_radius=12)
        self.terminal_card.pack(fill="x", pady=(0, 16))

        self.terminal_access_switch_var = tk.BooleanVar(value=False)
        self.terminal_access_switch = ctk.CTkSwitch(
            self.terminal_card,
            text="\U0001f5a5\ufe0f Enable Terminal Access (PowerShell / CMD)",
            font=ctk.CTkFont(size=14, weight="bold"),
            progress_color="#f38ba8",
            variable=self.terminal_access_switch_var
        )
        self.terminal_access_switch.pack(anchor="w", padx=16, pady=(16, 8))
        ctk.CTkLabel(
            self.terminal_card,
            text="\u26a0\ufe0f Gives the AI access to run commands in PowerShell and CMD on your PC.",
            font=ctk.CTkFont(size=12),
            text_color="#fab387",
            wraplength=500
        ).pack(anchor="w", padx=16, pady=(0, 16))

    def _build_memory_tab(self, parent):
        ctk.CTkLabel(parent, text="\U0001f9e0 Long-term Memory & Skills", font=ctk.CTkFont(size=16, weight="bold"), text_color=self.COLOR_ACCENT).pack(anchor="w", pady=(0, 16))

        # Clear History
        self.clear_history_btn = ctk.CTkButton(
            parent,
            text="Clear Conversation History",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#f38ba8",
            hover_color="#eba0ac",
            text_color="#11111b",
            command=self._clear_history
        )
        self.clear_history_btn.pack(anchor="w", pady=(0, 20))

        # Profile Facts
        ctk.CTkLabel(parent, text="Learned Profile Facts:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.profile_textbox = ctk.CTkTextbox(
            parent,
            width=540,
            height=140,
            fg_color=self.COLOR_CARD,
            text_color=self.COLOR_TEXT,
            border_width=0,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            wrap="word"
        )
        self.profile_textbox.pack(anchor="w", fill="x", expand=False, pady=(0, 10))
        
        self.clear_profile_btn = ctk.CTkButton(
            parent,
            text="Clear Profile Facts",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#f38ba8",
            hover_color="#eba0ac",
            text_color="#11111b",
            command=self._clear_profile_facts
        )
        self.clear_profile_btn.pack(anchor="w", pady=(0, 20))

        # Skills
        ctk.CTkLabel(parent, text="Created Skills:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.skills_textbox = ctk.CTkTextbox(
            parent,
            width=540,
            height=140,
            fg_color=self.COLOR_CARD,
            text_color=self.COLOR_TEXT,
            border_width=0,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            wrap="word"
        )
        self.skills_textbox.pack(anchor="w", fill="x", expand=False, pady=(0, 10))

        self.clear_skills_btn = ctk.CTkButton(
            parent,
            text="Clear Skills",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#f38ba8",
            hover_color="#eba0ac",
            text_color="#11111b",
            command=self._clear_skills
        )
        self.clear_skills_btn.pack(anchor="w", pady=(0, 20))

        self._refresh_memory_display()

    def _clear_history(self):
        memory.MemoryManager().clear_conversations()
        self.status_msg_var.set("\u2713 Conversation History Cleared!")
        self.after(2500, lambda: self.status_msg_var.set(""))

    def _clear_profile_facts(self):
        mem = memory.MemoryManager()
        for fact in mem.get_profile_facts():
            mem.delete_profile_fact(fact['id'])
        self._refresh_memory_display()
        self.status_msg_var.set("\u2713 Profile Facts Cleared!")
        self.after(2500, lambda: self.status_msg_var.set(""))

    def _clear_skills(self):
        mem = memory.MemoryManager()
        for skill in mem.get_skills():
            mem.delete_skill(skill['id'])
        self._refresh_memory_display()
        self.status_msg_var.set("\u2713 Skills Cleared!")
        self.after(2500, lambda: self.status_msg_var.set(""))

    def _refresh_memory_display(self):
        mem_mgr = memory.MemoryManager()
        
        self.profile_textbox.configure(state="normal")
        self.profile_textbox.delete("1.0", "end")
        facts = mem_mgr.get_profile_facts()
        if facts:
            self.profile_textbox.insert("1.0", "\n".join(f"- {f['fact']}" for f in facts))
        else:
            self.profile_textbox.insert("1.0", "No profile facts learned yet.")
        self.profile_textbox.configure(state="disabled")

        self.skills_textbox.configure(state="normal")
        self.skills_textbox.delete("1.0", "end")
        skills = mem_mgr.get_skills()
        if skills:
            self.skills_textbox.insert("1.0", "\n".join(f"- {s['name']}" for s in skills))
        else:
            self.skills_textbox.insert("1.0", "No skills created yet.")
        self.skills_textbox.configure(state="disabled")

    def _on_rate_slider_change(self, value):
        self.rate_label_var.set(f"Speech Rate: {int(value)} WPM")

    def _on_silence_slider_change(self, value):
        self.silence_label_var.set(f"Silence Stop Duration: {value:.1f} seconds")

    def _on_vad_slider_change(self, value):
        # Convert linear RMS to dBFS for display
        if value > 0:
            db = 20 * math.log10(value)
        else:
            db = -100
        # Human-readable sensitivity label
        if db <= -45:
            label = "Very Sensitive (quiet room)"
        elif db <= -38:
            label = "Responsive"
        elif db <= -34:
            label = "Normal"
        else:
            label = "Low Sensitivity (noisy)"
        self.vad_label_var.set(f"Mic VAD Threshold: {db:.0f} dBFS \u2014 {label}")

    def _on_max_rec_slider_change(self, value):
        self.max_rec_var.set(f"Max Recording Limit: {int(value)} seconds")

    def _load_current_values(self):
        config.load_user_settings()

        inv_voices = {v: k for k, v in config.VOICES.items()}
        current_disp = inv_voices.get(config.DEFAULT_VOICE, self.voice_names[0])
        self.voice_option.set(current_disp)

        self.rate_slider.set(config.SPEECH_RATE)
        self._on_rate_slider_change(config.SPEECH_RATE)

        self.silence_slider.set(config.VAD_SILENCE_DURATION)
        self._on_silence_slider_change(config.VAD_SILENCE_DURATION)

        self.vad_slider.set(config.VAD_RMS_THRESHOLD)
        self._on_vad_slider_change(config.VAD_RMS_THRESHOLD)

        self.max_rec_slider.set(config.MAX_RECORDING_SECONDS)
        self._on_max_rec_slider_change(config.MAX_RECORDING_SECONDS)

        # Assistant Name
        active_name = getattr(config, "ASSISTANT_NAME", "Alexander")
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, active_name)

        self.instruction_textbox.delete("1.0", "end")
        self.instruction_textbox.insert("1.0", getattr(config, "SYSTEM_INSTRUCTION", config.DEFAULT_SYSTEM_INSTRUCTION))

        # Kill Hotkey
        self.hotkey_kill_option.set(getattr(config, "HOTKEY_KILL", "esc"))

        # Pipeline API Keys
        self.stt_key_entry.delete(0, "end")
        self.stt_key_entry.insert(0, getattr(config, "STT_API_KEY", ""))

        self.cerebras_key_entry.delete(0, "end")
        self.cerebras_key_entry.insert(0, getattr(config, "CEREBRAS_API_KEY", ""))

        self.tts_key_entry.delete(0, "end")
        self.tts_key_entry.insert(0, getattr(config, "TTS_API_KEY", ""))

        if startup_manager.is_startup_enabled():
            self.startup_switch.select()
        else:
            self.startup_switch.deselect()

        # File Access Toggle
        if getattr(config, "LOCAL_FILE_ACCESS_ENABLED", False):
            self.file_access_switch.select()
        else:
            self.file_access_switch.deselect()

        # Terminal Access Toggle
        if getattr(config, "TERMINAL_ACCESS_ENABLED", False):
            self.terminal_access_switch.select()
        else:
            self.terminal_access_switch.deselect()

    def _test_voice(self):
        """Runs test speech synthesis using selected voice directly in AudioEngine."""
        selected_disp = self.voice_option.get()
        rate = int(self.rate_slider.get())
        voice_code = config.VOICES.get(selected_disp, config.DEFAULT_VOICE)

        def run_test():
            try:
                from audio_engine import AudioEngine
                eng = AudioEngine(voice=voice_code, rate=rate)
                eng.speak_text(f"Testing {selected_disp}. Voice synthesis operational.", voice_override=voice_code)
            except Exception as e:
                print(f"Voice test error: {e}")

        import threading
        threading.Thread(target=run_test, daemon=True).start()

    def _save_settings(self):
        """Saves configuration changes and applies them immediately."""
        selected_disp = self.voice_option.get()
        voice_code = config.VOICES.get(selected_disp, config.DEFAULT_VOICE)

        settings_data = {
            "voice": voice_code,
            "speech_rate": int(self.rate_slider.get()),
            "silence_duration": float(f"{self.silence_slider.get():.1f}"),
            "vad_threshold": float(f"{self.vad_slider.get():.3f}"),
            "max_recording": int(self.max_rec_slider.get()),
            "assistant_name": self.name_entry.get().strip() or "Alexander",
            "wake_word_enabled": False,
            "system_instruction": self.instruction_textbox.get("1.0", "end").strip(),
            "ai_mode": "cerebras",
            "cerebras_key": self.cerebras_key_entry.get().strip(),
            "cerebras_model": "gemma-4-31b",
            "stt_key": self.stt_key_entry.get().strip(),
            "tts_key": self.tts_key_entry.get().strip(),
            "hotkey_talk": "space",
            "hotkey_kill": self.hotkey_kill_option.get(),
            "local_file_access": bool(self.file_access_switch.get()),
            "terminal_access": bool(self.terminal_access_switch.get())
        }

        target_startup = bool(self.startup_switch.get())
        startup_manager.toggle_startup(target_startup)

        config.save_user_settings(settings_data)

        self.status_msg_var.set("\u2713 Settings saved & applied!")
        self.after(2500, lambda: self.status_msg_var.set(""))

        if self.on_settings_updated:
            self.on_settings_updated()

if __name__ == "__main__":
    root = ctk.CTk()
    app = AIDashboard(master=root)
    root.mainloop()
