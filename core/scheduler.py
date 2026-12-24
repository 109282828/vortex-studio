import time
from datetime import datetime, timedelta

PAUSE_START = "23:00"
PAUSE_END = "03:00"

def in_pause_window(now=None):
    now = now or datetime.now()
    t = now.strftime("%H:%M")
    return PAUSE_START <= t < PAUSE_END

class Scheduler:
    def __init__(self, accounts_manager, log_cb=None):
        self.accounts = accounts_manager
        self.log = log_cb or (lambda m: None)
        self.running = False

    def start(self):
        self.running = True
        self.log("[Scheduler] Запущен")

    def stop(self):
        self.running = False
        self.log("[Scheduler] Остановлен")

    def tick(self):
        if not self.running:
            return
        if in_pause_window():
            self.log("[Scheduler] Пауза 23:00–03:00 — пропуск")
            return
        self.log("[Scheduler] Проверка аккаунтов...")
