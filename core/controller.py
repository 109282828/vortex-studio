import time
import threading
import random
from datetime import datetime


class AccountController:
    """
    Управляет запуском/остановкой/перезапуском аккаунтов по очереди,
    чтобы не выглядело как бот-ферма.
    """

    def __init__(self, automation, accounts_manager, log_cb=None,
                 stop_interval=(30, 60), start_interval=(15, 40),
                 refresh_interval=(20, 50), silence_minutes=20):
        self.automation = automation
        self.accounts = accounts_manager
        self.log = log_cb or (lambda m: None)
        self.stop_interval = stop_interval
        self.start_interval = start_interval
        self.refresh_interval = refresh_interval
        self.silence_minutes = silence_minutes

        self.running = False
        self.silence_until = None
        self.paused_accounts = set()

    # ---------- Проверка тишины ----------
    def is_silence(self):
        if self.silence_until is None:
            return False
        if datetime.now() < self.silence_until:
            return True
        self.silence_until = None
        self.log("[Controller] Режим тишины завершён")
        return False

    def start_silence(self, minutes=None):
        minutes = minutes or self.silence_minutes
        self.silence_until = datetime.now() + __import__("datetime").timedelta(minutes=minutes)
        self.log(f"[Controller] Режим тишины на {minutes} минут")

    # ---------- Стоп / Старт / Перезапуск по очереди ----------
    def stop_all(self):
        self.log("[Controller] Останавливаю всех ботов по очереди...")

        def worker():
            for acc in self.accounts.list():
                uname = acc.get("username")
                if not uname:
                    continue
                try:
                    self.automation.stop_account(uname)
                    self.paused_accounts.add(uname)
                    self.log(f"[Controller] Остановлен: {uname}")
                except Exception as e:
                    self.log(f"[Controller] Ошибка остановки {uname}: {e}")
                time.sleep(random.uniform(*self.stop_interval))
            self.running = False
            self.log("[Controller] Все боты остановлены")

        threading.Thread(target=worker, daemon=True).start()

    def start_all(self):
        self.log("[Controller] Запускаю всех ботов по очереди...")

        def worker():
            for acc in self.accounts.list():
                uname = acc.get("username")
                if not uname:
                    continue
                try:
                    self.automation.start_account(uname)
                    self.paused_accounts.discard(uname)
                    self.log(f"[Controller] Запущен: {uname}")
                except Exception as e:
                    self.log(f"[Controller] Ошибка запуска {uname}: {e}")
                time.sleep(random.uniform(*self.start_interval))
            self.running = True
            self.log("[Controller] Все боты запущены")

        threading.Thread(target=worker, daemon=True).start()

    def restart_all(self):
        self.log("[Controller] Перезапуск страниц по очереди...")

        def worker():
            for acc in self.accounts.list():
                uname = acc.get("username")
                if not uname:
                    continue
                try:
                    self.automation.refresh_account(uname)
                    self.log(f"[Controller] Страница обновлена: {uname}")
                except Exception as e:
                    self.log(f"[Controller] Ошибка обновления {uname}: {e}")
                time.sleep(random.uniform(*self.refresh_interval))
            self.log("[Controller] Все страницы обновлены")

        threading.Thread(target=worker, daemon=True).start()

    # ---------- Ночная пауза (23:00–03:00) ----------
    def check_night_pause(self):
        now = datetime.now()
        t = now.strftime("%H:%M")
        if not ("23:00" <= t or t < "03:00"):
            return
        if not self.running:
            return
        self.log("[Controller] Ночная пауза — выключаю по очереди")

        def worker():
            for acc in self.accounts.list():
                uname = acc.get("username")
                if not uname:
                    continue
                try:
                    self.automation.stop_account(uname)
                    self.paused_accounts.add(uname)
                    self.log(f"[Controller] Ночь — остановлен {uname}")
                except Exception as e:
                    self.log(f"[Controller] Ошибка ночной остановки {uname}: {e}")
                time.sleep(random.uniform(*self.stop_interval))
            self.running = False

        threading.Thread(target=worker, daemon=True).start()
