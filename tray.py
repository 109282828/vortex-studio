try:
    from PIL import Image
    import pystray
    from pystray import MenuItem as item
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False


class TrayApp:
    def __init__(self, icon_path, on_show, on_quit):
        self.on_show = on_show
        self.on_quit = on_quit
        self.tray = None
        self.icon_path = icon_path

    def run(self):
        if not HAS_TRAY:
            return
        try:
            try:
                img = Image.open(self.icon_path)
            except Exception:
                img = Image.new("RGB", (64, 64), (10, 8, 16))
            menu = pystray.Menu(
                item("Открыть VORTEX", lambda: self.on_show()),
                item("Выход", lambda: self.on_quit()),
            )
            self.tray = pystray.Icon("vortex", img, "VORTEX Studio", menu)
            import threading
            threading.Thread(target=self.tray.run, daemon=True).start()
        except Exception:
            self.tray = None

    def stop(self):
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
