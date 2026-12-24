import random
import time
import threading
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False

from core import selectors as S


class HumanBehavior:
    """Имитация поведения человека: паузы, скроллы, клики."""

    @staticmethod
    def pause(a=0.6, b=1.8):
        time.sleep(random.uniform(a, b))

    @staticmethod
    def scroll(page, times=3):
        for _ in range(times):
            delta = random.randint(280, 620)
            page.mouse.wheel(0, delta)
            HumanBehavior.pause(0.4, 1.2)

    @staticmethod
    def move_mouse_random(page):
        try:
            w, h = page.viewport_size["width"], page.viewport_size["height"]
            for _ in range(2):
                page.mouse.move(random.randint(50, w - 50),
                                random.randint(50, h - 50))
                HumanBehavior.pause(0.1, 0.3)
        except Exception:
            pass


class TikTokAutomation:
    """Основной класс автоматизации. Работает через локальный Playwright."""

    def __init__(self, log_cb=None, headless=False):
        self.log = log_cb or (lambda m: None)
        self.headless = headless
        self.pw = None
        self.browser = None
        self.contexts = {}
        self.pages = {}
        self.running = False

    # ---------- Запуск браузера ----------
    def start(self):
        if not PLAYWRIGHT_OK:
            self.log("[Automation] Playwright не установлен. Запусти: pip install playwright && python -m playwright install chromium")
            return False
        if self.running:
            return True
        try:
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=self.headless)
            self.running = True
            self.log("[Automation] Браузер запущен")
            return True
        except Exception as e:
            self.log(f"[Automation] Ошибка запуска браузера: {e}")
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
        self.contexts.clear()
        self.pages.clear()
        self.log("[Automation] Остановлено")

    # ---------- Профиль и страница ----------
    def _get_context(self, username, data_dir):
        if username in self.contexts:
            return self.contexts[username]
        user_dir = Path(data_dir) / f"profile_{username.replace('@', '').replace(' ', '_')}"
        user_dir.mkdir(parents=True, exist_ok=True)
        ctx = self.browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="ru-RU",
            storage_state=str(user_dir / "state.json") if (user_dir / "state.json").exists() else None,
        )
        self.contexts[username] = ctx
        return ctx

    def _get_page(self, username, data_dir):
        if username in self.pages:
            return self.pages[username]
        ctx = self._get_context(username, data_dir)
        page = ctx.new_page()
        self.pages[username] = page
        return page

    def _save_state(self, username, data_dir):
        try:
            user_dir = Path(data_dir) / f"profile_{username.replace('@', '').replace(' ', '_')}"
            user_dir.mkdir(parents=True, exist_ok=True)
            self.contexts[username].storage_state(path=str(user_dir / "state.json"))
        except Exception as e:
            self.log(f"[Automation] Не удалось сохранить состояние {username}: {e}")

    # ---------- Вход ----------
    def login(self, username, data_dir, login=None, password=None):
        try:
            page = self._get_page(username, data_dir)
            page.goto("https://www.tiktok.com/", timeout=30000)
            HumanBehavior.pause(2, 3)
            # Проверка — уже вошли?
            if page.query_selector(S.FOLLOW_BUTTON) or page.query_selector(S.VIDEO_ITEM):
                self.log(f"[Login] {username} уже авторизован")
                return True
            if not login or not password:
                # Открываем окно логина для ручного входа (капча / Google)
                self.log(f"[Login] {username} — требуется ручной вход в открытом окне")
                page.goto("https://www.tiktok.com/login", timeout=30000)
                page.wait_for_timeout(120000)
                self._save_state(username, data_dir)
                return True
            page.click(S.LOGIN_BUTTON)
            HumanBehavior.pause(1, 2)
            page.fill(S.LOGIN_EMAIL, login)
            page.fill(S.LOGIN_PASSWORD, password)
            page.click(S.LOGIN_SUBMIT)
            HumanBehavior.pause(2, 4)
            # Капча?
            if page.query_selector(S.CAPTCHA_IFRAME):
                self.log(f"[Login] {username} — капча. Окно открыто, подтверди вручную.")
                page.wait_for_timeout(120000)
            self._save_state(username, data_dir)
            self.log(f"[Login] {username} — вход выполнен")
            return True
        except Exception as e:
            self.log(f"[Login] Ошибка {username}: {e}")
            return False

    # ---------- Прогрев (24 часа поведенческий) ----------
    def warmup_account(self, username, topic, data_dir, minutes=60):
        """Имитирует поведение реального пользователя."""
        try:
            page = self._get_page(username, data_dir)
            self.log(f"[Warmup] {username} — прогрев по теме '{topic}'")
            page.goto("https://www.tiktok.com/foryou", timeout=30000)
            HumanBehavior.pause(2, 3)
            start = time.time()
            while time.time() - start < minutes * 60:
                if not self.running:
                    break
                HumanBehavior.scroll(page, random.randint(1, 3))
                HumanBehavior.move_mouse_random(page)
                HumanBehavior.pause(4, 12)
                # Иногда смотрим видео целиком
                if random.random() < 0.25:
                    HumanBehavior.pause(8, 15)
                # Иногда лайк
                if random.random() < 0.15:
                    try:
                        btn = page.query_selector(S.LIKE_BUTTON)
                        if btn:
                            btn.click()
                            self.log(f"[Warmup] {username} — лайк")
                    except Exception:
                        pass
                # Иногда коммент
                if random.random() < 0.05:
                    try:
                        cbtn = page.query_selector(S.COMMENT_BUTTON)
                        if cbtn:
                            cbtn.click()
                            HumanBehavior.pause(0.8, 1.5)
                            cinput = page.query_selector(S.COMMENT_INPUT)
                            if cinput:
                                cinput.click()
                                cinput.type("🔥", delay=120)
                                HumanBehavior.pause(0.4, 0.9)
                                submit = page.query_selector(S.COMMENT_SUBMIT)
                                if submit:
                                    submit.click()
                                    self.log(f"[Warmup] {username} — коммент")
                    except Exception:
                        pass
                # Иногда «зависаем» в профиле
                if random.random() < 0.08:
                    self.log(f"[Warmup] {username} — пауза в профиле")
                    HumanBehavior.pause(60, 180)
            self._save_state(username, data_dir)
            self.log(f"[Warmup] {username} — прогрев завершён")
            return True
        except Exception as e:
            self.log(f"[Warmup] Ошибка {username}: {e}")
            return False

    # ---------- Публикация ----------
    def publish_video(self, username, video_path, caption, banner_path, data_dir):
        try:
            if not Path(video_path).exists():
                self.log(f"[Publish] Видео не найдено: {video_path}")
                return False
            page = self._get_page(username, data_dir)
            page.goto("https://www.tiktok.com/tiktokstudio/upload", timeout=30000)
            HumanBehavior.pause(2, 3)

            # Загрузка видео
            file_input = page.query_selector(S.UPLOAD_INPUT)
            if not file_input:
                self.log(f"[Publish] {username} — не найдено поле загрузки")
                return False
            file_input.set_input_files(video_path)
            self.log(f"[Publish] {username} — видео загружено")
            HumanBehavior.pause(5, 10)

            # Описание
            editor = page.query_selector(S.CAPTION_EDITOR)
            if editor and caption:
                editor.click()
                editor.type(caption, delay=random.randint(40, 90))
                self.log(f"[Publish] {username} — описание добавлено")
                HumanBehavior.pause(1, 2)

            # Баннер уже вшит в видео на этапе генерации,
            # поэтому отдельная вставка здесь не требуется.

            # Публикация
            post_btn = page.query_selector(S.POST_BUTTON)
            if not post_btn:
                self.log(f"[Publish] {username} — кнопка публикации не найдена")
                return False
            post_btn.click()
            HumanBehavior.pause(4, 8)
            self._save_state(username, data_dir)
            self.log(f"[Publish] {username} — видео опубликовано")
            return True
        except Exception as e:
            self.log(f"[Publish] Ошибка {username}: {e}")
            return False

    # ---------- Парсинг аналитики ----------
    def fetch_analytics(self, username, data_dir):
        """Возвращает список видео с метриками со страницы профиля."""
        try:
            page = self._get_page(username, data_dir)
            page.goto(f"https://www.tiktok.com/@{username.lstrip('@')}", timeout=30000)
            HumanBehavior.pause(2, 4)
            items = page.query_selector_all(S.VIDEO_ITEM)
            results = []
            for item in items[:20]:
                try:
                    text = item.inner_text()
                    parts = text.split("\n")
                    results.append({"video": " | ".join(parts[:2])[:80]})
                except Exception:
                    continue
            self.log(f"[Analytics] {username} — собрано {len(results)} видео")
            return results
        except Exception as e:
            self.log(f"[Analytics] Ошибка {username}: {e}")
            return []
