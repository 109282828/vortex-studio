import time
import threading
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False


class TradingAutomation:
    """
    Вкладка «График». Заходит на сайт брокера по ссылке,
    логинится по почте/паролю, выбирает режим (демо/реал),
    сумму вывода, кошелёк. Обучается, запоминает ошибки.
    """

    def __init__(self, log_cb=None, ai=None, headless=False, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.ai = ai
        self.headless = headless
        self.data_dir = Path(data_dir or "data/trading")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.pw = None
        self.browser = None
        self.pages = {}
        self.running = False

    def start(self):
        if not PLAYWRIGHT_OK:
            self.log("[Trading] Playwright не установлен.")
            return False
        if self.running:
            return True
        try:
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=self.headless)
            self.running = True
            self.log("[Trading] Браузер запущен")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка запуска: {e}")
            return False

    def stop(self):
        try:
            if self.browser:
                self.browser.close()
            if self.pw:
                self.pw.stop()
        except Exception:
            pass
        self.running = False
        self.pages.clear()
        self.log("[Trading] Остановлено")

    def open_account(self, name, broker_url, email=None, password=None):
        try:
            if name not in self.pages:
                ctx = self.browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    locale="ru-RU",
                )
                page = ctx.new_page()
                self.pages[name] = page
            page = self.pages[name]
            page.goto(broker_url, timeout=30000)
            self.log(f"[Trading] {name} — открыт {broker_url}")
            # Поля входа — типовые селекторы; брокеры разные, поэтому пробуем разные варианты.
            if email and password:
                try:
                    page.fill('input[name="email"], input[type="email"]', email)
                    page.fill('input[name="password"], input[type="password"]', password)
                    page.click('button[type="submit"]')
                    page.wait_for_timeout(3000)
                    self.log(f"[Trading] {name} — попытка входа")
                except Exception as e:
                    self.log(f"[Trading] {name} — ошибка входа: {e}")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка open_account {name}: {e}")
            return False

    def tick(self, name):
        """Один шаг — имитация торговли через ИИ."""
        if not self.ai:
            return None
        try:
            result = self.ai.simulate_step()
            self.log(f"[Trading] {name} — {result['strategy']} → "
                     f"{'профит' if result['success'] else 'убыток'} {result['profit']}")
            return result
        except Exception as e:
            self.log(f"[Trading] Ошибка тика {name}: {e}")
            return None

    def run_cycle(self, name, broker_url, email, password, mode="demo",
                  withdraw_amount=0, wallet="", minutes=60):
        """Полный цикл: открыть, залогиниться, крутить до minutes."""
        if not self.start():
            return False
        self.open_account(name, broker_url, email, password)
        start = time.time()
        while time.time() - start < minutes * 60:
            if not self.running:
                break
            self.tick(name)
            time.sleep(5)
        return True

    def refresh_account(self, name):
        try:
            page = self.pages.get(name)
            if not page:
                return False
            page.reload(timeout=30000)
            self.log(f"[Trading] {name} — страница обновлена")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка refresh {name}: {e}")
            return False

    def stop_account(self, name):
        try:
            page = self.pages.pop(name, None)
            if page:
                try:
                    page.close()
                except Exception:
                    pass
            self.log(f"[Trading] {name} — закрыто")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка stop {name}: {e}")
            return False
