import os
import sys
import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
import config
from dashboard import AIDashboard

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FloatingWidget(ctk.CTk):
    """
    Tiny, unobtrusive dot widget for AI Voice Agent.
    Draggable, changes color based on status, right-click for menu.
    """

    STATUS_COLORS = {
        "Idle": "#89b4fa",
        "Listening...": "#a6e3a1",
        "Thinking...": "#f9e2af",
        "Speaking...": "#cba6f7",
        "Processing...": "#fab387",
        "Killed": "#f38ba8"
    }

    def __init__(self, on_talk_press=None, on_talk_release=None, on_kill=None, on_voice_change=None):
        super().__init__()

        self.on_talk_press = on_talk_press
        self.on_talk_release = on_talk_release
        self.on_kill = on_kill
        self.on_voice_change = on_voice_change

        self.current_status = "Idle"
        self.dashboard_window = None

        # Window Setup
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-transparentcolor", "#000001")
        self.configure(fg_color="#000001")
        
        self.geometry("30x30")
        self._position_on_screen()

        self.protocol("WM_DELETE_WINDOW", self._quit_app)

        self._build_ui()
        self._make_draggable()
        self._build_context_menu()

    def _position_on_screen(self):
        screen_width = self.winfo_screenwidth()
        pos_x = screen_width - 100
        pos_y = 60
        self.geometry(f"+{pos_x}+{pos_y}")

    def _build_ui(self):
        self.dot = ctk.CTkFrame(
            self,
            width=30,
            height=30,
            corner_radius=15,
            bg_color="#000001",
            fg_color=self.STATUS_COLORS["Idle"]
        )
        self.dot.pack(fill="both", expand=True)

    def _build_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0, font=("Segoe UI", 10))
        self.context_menu.add_command(label="⚙️ Open Control Center", command=self.open_dashboard)
        self.context_menu.add_command(label="🛑 Emergency Kill", command=self._trigger_kill)

        # Bind right-click
        self.dot.bind("<Button-3>", self._show_context_menu)

    def _show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def _make_draggable(self):
        self.dot.bind("<ButtonPress-1>", self._start_drag)
        self.dot.bind("<B1-Motion>", self._do_drag)

    def _start_drag(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _do_drag(self, event):
        x = self.winfo_x() + (event.x - self._drag_start_x)
        y = self.winfo_y() + (event.y - self._drag_start_y)
        self.geometry(f"+{x}+{y}")

    def set_status(self, status: str, detail_text: str = None):
        def update():
            self.current_status = status
            color = self.STATUS_COLORS.get(status, self.STATUS_COLORS["Idle"])
            self.dot.configure(fg_color=color)
        self.after(0, update)

    def refresh_from_settings(self):
        def update():
            voice_code = getattr(config, "DEFAULT_VOICE", "en-US-AndrewNeural")
            if self.on_voice_change:
                self.on_voice_change(voice_code)
        self.after(0, update)

    def open_dashboard(self):
        if self.dashboard_window is None or not self.dashboard_window.winfo_exists():
            self.dashboard_window = AIDashboard(master=self, on_settings_updated=self.refresh_from_settings)
        else:
            self.dashboard_window.focus()
            self.dashboard_window.attributes("-topmost", True)

    def _trigger_kill(self):
        if self.on_kill:
            self.on_kill()

    def _quit_app(self):
        print("Closing application UI. Performing hard process exit...")
        os._exit(0)

if __name__ == "__main__":
    app = FloatingWidget()
    app.mainloop()
