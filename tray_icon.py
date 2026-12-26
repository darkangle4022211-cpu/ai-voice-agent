import os
import threading
from PIL import Image
import pystray
from pystray import MenuItem as item
import config

class TrayManager:
    """Manages the Windows System Tray Icon."""
    
    def __init__(self, on_show_ui, on_settings, on_kill, on_quit):
        self.on_show_ui = on_show_ui
        self.on_settings = on_settings
        self.on_kill = on_kill
        self.on_quit = on_quit
        self.icon = None
        self.thread = None

    def _create_menu(self):
        return pystray.Menu(
            item('Show Floating Widget', self.on_show_ui),
            item('Settings Dashboard', self.on_settings),
            item('Emergency Kill Switch', self.on_kill),
            item('Quit', self.on_quit)
        )

    def _get_image(self):
        try:
            return Image.open(config.PNG_ICON_PATH)
        except Exception:
            # Fallback placeholder if missing
            img = Image.new('RGB', (64, 64), color=(137, 180, 250))
            return img

    def start(self):
        """Starts the tray icon in a separate thread."""
        def run_tray():
            self.icon = pystray.Icon(
                "AIVoiceAgent",
                self._get_image(),
                "AI Voice Agent (Alexander)",
                self._create_menu()
            )
            self.icon.run()

        self.thread = threading.Thread(target=run_tray, daemon=True)
        self.thread.start()

    def stop(self):
        """Stops the tray icon."""
        if self.icon:
            self.icon.stop()
