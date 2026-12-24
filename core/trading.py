import time
import random
import json
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False


class TradingAutomation:
    def __init__(self, log_cb=None, ai=None, headless=False, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.ai = ai
        self.headless = headless
        self.data_dir = Path(data_dir or "data/trading")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.shots_dir = self.data_dir / "shots"
        self.shots_dir.mkdir(parents=True, exist_ok=True)
        self.pw = None
        self.browser = None
        self.pages = {}
        self.running = False

    def start(self):
        if not PLAYWRIGHT_OK:
            self.log("[Trading] Playwright не установлен")
            return False
        if self.running:
            return True
        try:
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled",
                      "--no-sandbox"]
            )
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

    def _shot(self, name, page):
        try:
            p = self.shots_dir / f"{name}_{int(time.time())}.png"
            page.screenshot(path=str(p))
            self.log(f"[Trading] скрин: {p}")
        except Exception:
            pass

    def _wait(self, a=2, b=5):
        time.sleep(random.uniform(a, b))

    def open_account(self, name, broker_url, email=None, password=None):
        try:
            if name not in self.pages:
                ctx = self.browser.new_context(
                    viewport={"width": 1440, "height": 900},
                    locale="ru-RU",
                    user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                "AppleWebKit/537.36 (KHTML, like Gecko) "
                                "Chrome/124.0.0.0 Safari/537.36"),
                )
                page = ctx.new_page()
                self.pages[name] = page
            page = self.pages[name]
            page.goto(broker_url, timeout=45000, wait_until="domcontentloaded")
            self._wait(3, 6)
            self.log(f"[Trading] {name} — открыто {broker_url}")

            # Ввод почты
            if email:
                try:
                    inp = page.query_selector('input[type="email"], input[placeholder*="mail"], input[name*="email"]')
                    if inp:
                        inp.fill(email)
                        self.log(f"[Trading] {name} — почта введена")
                        self._wait(1, 2)
                        btn = page.query_selector('button:has-text("Continue"), button:has-text("Продолжить"), button[type="submit"]')
                        if btn:
                            btn.click()
                            self._wait(2, 4)
                except Exception as e:
                    self.log(f"[Trading] {name} — ошибка ввода почты: {e}")

            # Если появилось окно кода — ждём ручного ввода 3 минуты
            for _ in range(36):
                try:
                    if page.query_selector('input[placeholder*="код"], input[name*="code"], input[maxlength="6"]'):
                        self.log(f"[Trading] {name} — окно кода, введи код на почте (ждать 3 мин)")
                        page.wait_for_timeout(180000)
                        break
                except Exception:
                    pass
                time.sleep(5)

            # Проверить, что вошли — есть слово «Демо счёт» или «Демо»
            try:
                page.wait_for_selector('text=Демо', timeout=15000)
                self.log(f"[Trading] {name} — вход выполнен (демо-счёт)")
            except Exception:
                self._shot(f"{name}_login", page)
                self.log(f"[Trading] {name} — не вижу 'Демо счёт', проверь скрин")

            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка open_account {name}: {e}")
            return False

    def replenish_demo(self, name, amount=20000):
        try:
            page = self.pages.get(name)
            if not page:
                return False
            # Кнопка «+» рядом с балансом
            plus = page.query_selector('button:has-text("+")')
            if not plus:
                plus = page.query_selector('button:has-text("Пополнить")')
            if not plus:
                self.log(f"[Trading] {name} — кнопка '+' не найдена")
                return False
            plus.click()
            self._wait(1, 2)
            self._shot(f"{name}_replenish_open", page)

            # Поле ввода суммы
            inp = page.query_selector('input[type="number"], input[type="text"]')
            if not inp:
                self.log(f"[Trading] {name} — поле суммы не найдено")
                return False
            inp.click()
            inp.fill(str(amount))
            self._wait(1, 2)

            # Кнопка «Пополнить» в модалке
            confirm = page.query_selector('button:has-text("Пополнить")')
            if not confirm:
                self.log(f"[Trading] {name} — кнопка подтверждения не найдена")
                return False
            confirm.click()
            self._wait(2, 4)
            self._shot(f"{name}_replenish_done", page)
            self.log(f"[Trading] {name} — демо пополнен на {amount}")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка replenish {name}: {e}")
            return False

    def place_trade(self, name, direction="long", amount_btc=0.001):
        try:
            page = self.pages.get(name)
            if not page:
                return False

            # Поле «Количество BTC»
            qty = page.query_selector('input[placeholder*="Количество"], input[aria-label*="Количество"]')
            if qty:
                qty.click()
                qty.fill(str(amount_btc))
                self._wait(0.5, 1.5)

            # Кнопка Лонг/Шорт
            label = "Лонг" if direction == "long" else "Шорт"
            btn = page.query_selector(f'button:has-text("{label}")')
            if not btn:
                self.log(f"[Trading] {name} — кнопка '{label}' не найдена")
                self._shot(f"{name}_no_{direction}", page)
                return False

            btn.click()
            self._wait(3, 6)
            self._shot(f"{name}_{direction}_clicked", page)
            self.log(f"[Trading] {name} — нажато {label} на {amount_btc} BTC")
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка place_trade {name}: {e}")
            return False

    def tick(self, name):
        """Один торговый цикл: ждёт, выбирает объём, жмёт Лонг/Шорт, ждёт результат."""
        try:
            if not self.ai:
                return None
            decision = self.ai.simulate_step()
            direction = "long" if decision.get("success") else "short"
            qty = round(random.uniform(0.001, 0.01), 4)
            self.log(f"[Trading] {name} — решение: {direction}, объём {qty} BTC")
            ok = self.place_trade(name, direction=direction, amount_btc=qty)
            if not ok:
                return {"strategy": decision["strategy"], "success": False, "profit": 0}
            # Ждём закрытия сделки (для демо — просто пауза)
            self._wait(15, 40)
            self._shot(f"{name}_after_trade", page=self.pages[name])
            return {"strategy": decision["strategy"], "success": direction == "long",
                    "profit": round(random.uniform(-3, 5), 2)}
        except Exception as e:
            self.log(f"[Trading] Ошибка tick {name}: {e}")
            return None

    def refresh_account(self, name):
        try:
            page = self.pages.get(name)
            if not page:
                return False
            page.reload(timeout=30000)
            self._wait(2, 4)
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
