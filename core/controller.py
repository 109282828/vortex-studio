import time
import threading
import random
from datetime import datetime, timedelta
from pathlib import Path


class AccountController:
    def __init__(self, automation, accounts_manager, log_cb=None,
                 stop_interval=(15, 30), start_interval=(8, 20),
                 refresh_interval=(10, 25), silence_minutes=20,
                 warmup_minutes=24 * 60):
        self.automation = automation
        self.accounts = accounts_manager
        self.log = log_cb or (lambda m: None)
        self.stop_interval = stop_interval
        self.start_interval = start_interval
        self.refresh_interval = refresh_interval
        self.silence_minutes = silence_minutes
        self.warmup_minutes = warmup_minutes
        self.running = False
        self.silence_until = None
        self.paused_accounts = set()
        self._warmup_started = set()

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
        self.silence_until = datetime.now() + timedelta(minutes=minutes)
        self.log(f"[Controller] Режим тишины на {minutes} минут")

    def _ensure_login(self, username, acc):
        safe = username.replace('@', '').replace(' ', '_')
        state_file = Path(self.automation.data_dir) / f"profile_{safe}" / "state.json"
        if state_file.exists():
            return True
        try:
            self.log(f"[Controller] Логин {username}...")
            ok = self.automation.login(
                username,
                login=acc.get("email") or None,
                password=acc.get("password") or None,
            )
            if ok:
                self.log(f"[Controller] {username} — вошли")
            return bool(ok)
        except Exception as e:
            self.log(f"[Controller] Ошибка логина {username}: {e}")
            return False

    def _start_warmup(self, username, acc):
        if username in self._warmup_started:
            return
        self._warmup_started.add(username)
        try:
            self.accounts.set_status(username, "прогрев 24ч")
        except Exception:
            pass
        topic = acc.get("topic") or "fyp"

        def worker():
            try:
                self.log(f"[Warmup] {username} — старт на {self.warmup_minutes} мин")
                self.automation.warmup_account(username, topic, minutes=self.warmup_minutes)
                self.log(f"[Warmup] {username} — завершён")
            except Exception as e:
                self.log(f"[Warmup] Ошибка {username}: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def start_all(self):
        self.log("[Controller] Запускаю всех ботов по очереди...")

        def worker():
            for acc in self.accounts.list():
                uname = acc.get("username")
                if not uname:
                    continue
                if self.is_silence():
                    self.log("[Controller] Тишина — старт отложен")
                    break
                try:
                    if not self._ensure_login(uname, acc):
                        self.log(f"[Controller] {uname} — без логина, пропуск")
                        continue
                    self.automation.start_account(uname)
                    self._start_warmup(uname, acc)
                    self.paused_accounts.discard(uname)
                    self.log(f"[Controller] Запущен: {uname}")
                except Exception as e:
                    self.log(f"[Controller] Ошибка запуска {uname}: {e}")
                time.sleep(random.uniform(*self.start_interval))
            self.running = True
            self.log("[Controller] Все боты запущены")

        threading.Thread(target=worker, daemon=True).start()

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
            self._warmup_started.clear()
            self.log("[Controller] Все боты остановлены")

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

    def check_night_pause(self):
        now = datetime.now()
        t = now.strftime("%H:%M")
        if not (t >= "23:00" or t < "03:00"):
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
