import time
from datetime import datetime

PAUSE_START = "23:00"
PAUSE_END = "03:00"

BEST_HOURS = [9, 12, 15, 18, 21]

def in_pause_window(now=None):
    now = now or datetime.now()
    t = now.strftime("%H:%M")
    if PAUSE_START <= PAUSE_END:
        return PAUSE_START <= t < PAUSE_END
    return t >= PAUSE_START or t < PAUSE_END


class Scheduler:
    def __init__(self, accounts_manager, log_cb=None):
        self.accounts = accounts_manager
        self.log = log_cb or (lambda m: None)
        self.running = False
        self.last_publish_minute = None
        self.publish_callbacks = []   # функции, вызываемые в момент публикации

    def start(self):
        self.running = True
        self.log("[Scheduler] Запущен")

    def stop(self):
        self.running = False
        self.log("[Scheduler] Остановлен")

    def register_publish_callback(self, cb):
        self.publish_callbacks.append(cb)

    def _should_publish_now(self, now):
        for hour in BEST_HOURS:
            if now.hour == hour and self.last_publish_minute != now.strftime("%Y-%m-%d %H"):
                return True
        return False

    def tick(self):
        if not self.running:
            return
        if in_pause_window():
            self.log("[Scheduler] Пауза 23:00–03:00 — пропуск")
            return
        now = datetime.now()
        if self._should_publish_now(now):
            self.last_publish_minute = now.strftime("%Y-%m-%d %H")
            self.log(f"[Scheduler] Окно публикации: {now.strftime('%H:%M')}")
            for cb in self.publish_callbacks:
                try:
                    cb(now)
                except Exception as e:
                    self.log(f"[Scheduler] Ошибка callback: {e}")

    def get_best_time(self, account):
        """Возвращает ближайшее лучшее время для аккаунта."""
        now = datetime.now()
        for hour in BEST_HOURS:
            t = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if t > now:
                return t
        t = now.replace(hour=BEST_HOURS[0], minute=0, second=0, microsecond=0)
        return t.replace(day=now.day + 1)
