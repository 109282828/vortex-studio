import time
import random
import re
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
        self._last_balance = {}

    # ---------- Запуск браузера ----------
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

    # ---------- Вход в брокера ----------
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

            for _ in range(36):
                try:
                    if page.query_selector('input[placeholder*="код"], input[name*="code"], input[maxlength="6"]'):
                        self.log(f"[Trading] {name} — окно кода, введи код на почте (ждать 3 мин)")
                        page.wait_for_timeout(180000)
                        break
                except Exception:
                    pass
                time.sleep(5)

            try:
                page.wait_for_selector('text=Демо', timeout=15000)
                self.log(f"[Trading] {name} — вход выполнен (демо-счёт)")
            except Exception:
                self._shot(f"{name}_login", page)
                self.log(f"[Trading] {name} — не вижу 'Демо счёт', проверь скрин")

            self._remember_balance(name)
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка open_account {name}: {e}")
            if self.ai:
                try:
                    self.ai.remember_error(f"{name}: {e}")
                except Exception:
                    pass
            return False

    # ---------- Баланс ----------
    def _read_balance(self, name):
        """Пытается прочитать текущий баланс со страницы. Возвращает float или None."""
        try:
            page = self.pages.get(name)
            if not page:
                return None

            selectors = [
                '[data-testid="balance"]',
                'div[class*="balance" i]',
                'span[class*="balance" i]',
                'div[class*="Balance" i]',
                '[aria-label*="balance" i]',
                '[aria-label*="баланс" i]',
            ]
            for sel in selectors:
                try:
                    el = page.query_selector(sel)
                    if el:
                        txt = el.inner_text()
                        m = re.search(r'(\d[\d\s,\.]*)', txt)
                        if m:
                            num = m.group(1).replace(" ", "").replace(",", "")
                            return float(num)
                except Exception:
                    continue

            # Фолбэк: ищем текст типа "1 234.56" на странице
            try:
                body = page.inner_text("body")[:5000]
                for m in re.finditer(r'(\d{1,3}(?:[\s,]\d{3})+|\d+)(\.\d+)?', body):
                    val = float(m.group(0).replace(" ", "").replace(",", ""))
                    if 10 <= val <= 1000000:
                        return val
            except Exception:
                pass
            return None
        except Exception as e:
            self.log(f"[Trading] Ошибка чтения баланса {name}: {e}")
            return None

    def _remember_balance(self, name):
        bal = self._read_balance(name)
        if bal is not None:
            self._last_balance[name] = bal
            self.log(f"[Trading] {name} — баланс: {bal}")
        return bal

    # ---------- Демо-пополнение ----------
    def replenish_demo(self, name, amount=20000):
        try:
            page = self.pages.get(name)
            if not page:
                return False
            plus = page.query_selector('button:has-text("+")')
            if not plus:
                plus = page.query_selector('button:has-text("Пополнить")')
            if not plus:
                self.log(f"[Trading] {name} — кнопка '+' не найдена")
                return False
            plus.click()
            self._wait(1, 2)
            self._shot(f"{name}_replenish_open", page)

            inp = page.query_selector('input[type="number"], input[type="text"]')
            if not inp:
                self.log(f"[Trading] {name} — поле суммы не найдено")
                return False
            inp.click()
            inp.fill(str(amount))
            self._wait(1, 2)

            confirm = page.query_selector('button:has-text("Пополнить")')
            if not confirm:
                self.log(f"[Trading] {name} — кнопка подтверждения не найдена")
                return False
            confirm.click()
            self._wait(2, 4)
            self._shot(f"{name}_replenish_done", page)
            self.log(f"[Trading] {name} — демо пополнен на {amount}")
            self._remember_balance(name)
            return True
        except Exception as e:
            self.log(f"[Trading] Ошибка replenish {name}: {e}")
            return False

    # ---------- Сделка ----------
    def place_trade(self, name, direction="long", amount_btc=0.001):
        try:
            page = self.pages.get(name)
            if not page:
                return False

            qty = page.query_selector('input[placeholder*="Количество"], input[aria-label*="Количество"]')
            if qty:
                qty.click()
                qty.fill(str(amount_btc))
                self._wait(0.5, 1.5)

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

    # ---------- Чтение рынка ----------
    def read_market_data(self, name):
        """Собирает данные о цене с текущей страницы. Возвращает dict или {}."""
        try:
            page = self.pages.get(name)
            if not page:
                return {}
            data = {}
            try:
                price_sel = page.query_selector('[data-testid="price"], [class*="price" i], [class*="Price" i]')
                if price_sel:
                    txt = price_sel.inner_text()
                    m = re.search(r'(\d+[\.,]?\d*)', txt)
                    if m:
                        data["price"] = float(m.group(1).replace(",", "."))
            except Exception:
                pass
            try:
                body = page.inner_text("body")[:4000]
                nums = re.findall(r'\d{1,4}[.,]\d{3,5}', body)
                if nums:
                    if "price" not in data:
                        data["price"] = float(nums[0].replace(",", "."))
                    if len(nums) > 1:
                        data["prev"] = float(nums[1].replace(",", "."))
            except Exception:
                pass
            return data
        except Exception:
            return {}

    # ---------- Тик ----------
    def tick(self, name):
        """Один цикл: читаем данные, спрашиваем ИИ, ставим, ждём, считаем."""
        try:
            if not self.ai:
                self.log(f"[Trading] {name} — AI не подключён")
                return None

            market = self.read_market_data(name)
            decision = self.ai.decide(market)
            if not decision:
                self.log(f"[Trading] {name} — данных нет, сделка отменена")
                return None

            direction = decision["direction"]
            qty = round(random.uniform(0.001, 0.01), 4)

            self.log(f"[Trading] {name} — решение: {direction}, объём {qty} BTC")

            before = self._read_balance(name)
            ok = self.place_trade(name, direction=direction, amount_btc=qty)
            if not ok:
                return {"strategy": decision["strategy"], "success": False, "profit": 0}

            self._wait(15, 40)
            self._shot(f"{name}_after_trade", page=self.pages[name])
            after = self._read_balance(name)

            profit = 0.0
            if before is not None and after is not None:
                profit = round(after - before, 2)
            else:
                self.log(f"[Trading] {name} — не удалось прочитать баланс до/после")

            try:
                self.ai.record_result(
                    name=name, direction=direction, amount=qty,
                    profit=profit, pair=decision["pair"],
                    strategy=decision["strategy"]
                )
            except Exception as e:
                self.log(f"[Trading] Ошибка записи результата: {e}")

            success = profit > 0
            return {
                "strategy": decision["strategy"],
                "success": success,
                "profit": profit,
                "pair": decision["pair"],
            }
        except Exception as e:
            self.log(f"[Trading] Ошибка tick {name}: {e}")
            return None

    # ---------- Обслуживание ----------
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
