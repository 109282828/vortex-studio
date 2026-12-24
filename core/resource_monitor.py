import time
import threading


class ResourceMonitor:
    """Мягкий лимит по железу: при 95% загрузки — снижаем активность."""

    def __init__(self, threshold=95, log_cb=None, on_high=None, on_normal=None):
        self.threshold = threshold
        self.log = log_cb or (lambda m: None)
        self.on_high = on_high
        self.on_normal = on_normal
        self.running = False
        self.high = False
        self._thread = None

    def _cpu_percent(self):
        try:
            import psutil
            return psutil.cpu_percent(interval=1)
        except Exception:
            return 0

    def _mem_percent(self):
        try:
            import psutil
            return psutil.virtual_memory().percent
        except Exception:
            return 0

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def _loop(self):
        while self.running:
            cpu = self._cpu_percent()
            mem = self._mem_percent()
            busy = cpu >= self.threshold or mem >= self.threshold
            if busy and not self.high:
                self.high = True
                self.log(f"[Resource] Нагрузка высокая (CPU {cpu}%, RAM {mem}%) — снижаю активность")
                if self.on_high:
                    try:
                        self.on_high()
                    except Exception as e:
                        self.log(f"[Resource] Ошибка on_high: {e}")
            elif not busy and self.high:
                self.high = False
                self.log("[Resource] Нагрузка нормализовалась — возвращаю активность")
                if self.on_normal:
                    try:
                        self.on_normal()
                    except Exception:
                        pass
            time.sleep(10)
