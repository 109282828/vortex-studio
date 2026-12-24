import threading
from PIL import Image
import pystray
from pystray import MenuItem as item

class TrayApp:
    def __init__(self, icon_path, on_show, on_quit):
        self.on_show = on_show
        self.on_quit = on_quit
        try:
            self.icon = Image.open(icon_path)
        except Exception:
            self.icon = Image.new("RGB", (64, 64), (10, 8, 16))
        self.tray = None

    def run(self):
        menu = pystray.Menu(
            item("Открыть VORTEX", lambda: self.on_show()),
            item("Выход", lambda: self.on_quit()),
        )
        self.tray = pystray.Icon("vortex", self.icon, "VORTEX Studio", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def stop(self):
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
