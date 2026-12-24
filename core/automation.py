import random
import time
import base64
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False

from core import selectors as S


class HumanBehavior:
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
            w = page.viewport_size["width"]
            h = page.viewport_size["height"]
            for _ in range(2):
                page.mouse.move(random.randint(50, w - 50),
                                random.randint(50, h - 50))
                HumanBehavior.pause(0.1, 0.3)
        except Exception:
            pass

    @staticmethod
    def type_text(page, selector, text, min_delay=40, max_delay=120):
        try:
            el = page.query_selector(selector)
            if not el:
                return False
            el.click()
            for ch in text:
                page.keyboard.type(ch)
                HumanBehavior.pause(min_delay / 1000, max_delay / 1000)
            return True
        except Exception:
            return False


class TikTokAutomation:
    def __init__(self, log_cb=None, notify_cb=None, headless=False, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.notify = notify_cb or (lambda t, m: None)
        self.headless = headless
        self.data_dir = Path(data_dir or "data")
        self.pw = None
        self.browser = None
        self.contexts = {}
        self.pages = {}
        self.running = False
        # CDP-сессии для стрима
        self._cdp = {}
        self._frames = {}   # username → последний base64 JPEG-кадр

    # ---------- Запуск браузера ----------
    def start(self):
        if not PLAYWRIGHT_OK:
            self.log("[Automation] Playwright не установлен.")
            return False
        if self.running:
            return True
        try:
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-features=IsolateOrigins,site-per-process",
                    "--no-sandbox",
                ],
            )
            self.running = True
            self.log("[Automation] Браузер запущен")
            return True
        except Exception as e:
            self.log(f"[Automation] Ошибка запуска браузера: {e}")
            return False

    def stop(self):
        try:
            for u in list(self._cdp.keys()):
                self._stop_screencast(u)
        except Exception:
            pass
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
        self._cdp.clear()
        self._frames.clear()
        self.log("[Automation] Остановлено")

    # ---------- Профиль / страница ----------
    def _profile_dir(self, username):
        return self.data_dir / f"profile_{username.replace('@', '').replace(' ', '_')}"

    def _get_context(self, username):
        if username in self.contexts:
            return self.contexts[username]
        from core.stealth import random_fingerprint, apply_stealth
        fp = random_fingerprint()
        user_dir = self._profile_dir(username)
        user_dir.mkdir(parents=True, exist_ok=True)
        state_file = user_dir / "state.json"
        ctx = self.browser.new_context(
            viewport=fp["viewport"],
            user_agent=fp["user_agent"],
            locale=fp["locale"],
            timezone_id=fp["timezone_id"],
            storage_state=str(state_file) if state_file.exists() else None,
            permissions=[],
        )
        apply_stealth(ctx)
        self.contexts[username] = ctx
        return ctx

    def _get_page(self, username):
        if username in self.pages:
            return self.pages[username]
        ctx = self._get_context(username)
        page = ctx.new_page()
        self.pages[username] = page
        return page

    def _save_state(self, username):
        try:
            user_dir = self._profile_dir(username)
            user_dir.mkdir(parents=True, exist_ok=True)
            self.contexts[username].storage_state(path=str(user_dir / "state.json"))
        except Exception as e:
            self.log(f"[Automation] Не удалось сохранить состояние {username}: {e}")

    # ---------- CDP SCREENCAST (живая трансляция) ----------
    def start_screencast(self, username, quality=50, max_width=480, max_height=270):
        """Запускает живую трансляцию экрана страницы через CDP."""
        try:
            page = self.pages.get(username)
            if not page:
                return False
            if username in self._cdp:
                return True

            cdp = page.context.new_cdp_session(page)
            self._cdp[username] = cdp

            def on_frame(params):
                try:
                    data = params.get("data")
                    if data:
                        self._frames[username] = data
                except Exception:
                    pass

            cdp.on("Page.screencastFrame", on_frame)
            cdp.send("Page.startScreencast", {
                "format": "jpeg",
                "quality": quality,
                "maxWidth": max_width,
                "maxHeight": max_height,
                "everyNthFrame": 2,
            })

            # Подтверждаем первый кадр (иначе Chromium остановит поток)
            def ack(session_id):
                try:
                    cdp.send("Page.screencastFrameAck", {"sessionId": session_id})
                except Exception:
                    pass

            # На каждый кадр отвечаем ack через listener
            original = cdp.on

            def on_frame_wrap(params):
                on_frame(params)
                try:
                    ack(params.get("sessionId", 0))
                except Exception:
                    pass
            cdp.remove_listener("Page.screencastFrame", on_frame)
            cdp.on("Page.screencastFrame", on_frame_wrap)

            self.log(f"[Screen] {username} — трансляция запущена")
            return True
        except Exception as e:
            self.log(f"[Screen] Ошибка запуска {username}: {e}")
            return False

    def _stop_screencast(self, username):
        try:
            cdp = self._cdp.pop(username, None)
            if cdp:
                try:
                    cdp.send("Page.stopScreencast")
                except Exception:
                    pass
                try:
                    cdp.detach()
                except Exception:
                    pass
            self._frames.pop(username, None)
        except Exception:
            pass

    def stop_screencast(self, username):
        self._stop_screencast(username)
        self.log(f"[Screen] {username} — трансляция остановлена")

    def get_frame(self, username):
        """Возвращает base64 JPEG-кадр последнего состояния (или None)."""
        return self._frames.get(username)

    def take_screenshot(self, username, path):
        """Скриншот (запасной вариант)."""
        try:
            page = self.pages.get(username)
            if not page:
                return False
            page.screenshot(path=str(path), type="jpeg", quality=60)
            return True
        except Exception as e:
            self.log(f"[Automation] Скрин {username} не удался: {e}")
            return False

    # ---------- Капча ----------
    def _has_captcha(self, page):
        try:
            from core.stealth import has_captcha
            return has_captcha(page)
        except Exception:
            try:
                if page.query_selector(S.CAPTCHA_IFRAME):
                    return True
                if page.query_selector('div[class*="captcha"]'):
                    return True
            except Exception:
                pass
            return False

    def _handle_captcha(self, username, page, wait_seconds=120):
        if not self._has_captcha(page):
            return False
        self.log(f"[Captcha] {username} — капча, пауза")
        self.notify("VORTEX Studio", f"Капча на аккаунте {username} — нужно подтвердить")
        try:
            page.wait_for_timeout(wait_seconds * 1000)
        except Exception:
            pass
        return True

    # ---------- Вход ----------
    def login(self, username, login=None, password=None):
        try:
            page = self._get_page(username)
            page.goto("https://www.tiktok.com/", timeout=30000)
            HumanBehavior.pause(2, 3)
            if page.query_selector(S.FOLLOW_BUTTON) or page.query_selector(S.VIDEO_ITEM):
                self.log(f"[Login] {username} уже авторизован")
                return True
            if not login or not password:
                self.log(f"[Login] {username} — ручной вход, открываю окно")
                page.goto("https://www.tiktok.com/login", timeout=30000)
                page.wait_for_timeout(120000)
                self._save_state(username)
                return True
            page.click(S.LOGIN_BUTTON)
            HumanBehavior.pause(1, 2)
            page.fill(S.LOGIN_EMAIL, login)
            page.fill(S.LOGIN_PASSWORD, password)
            page.click(S.LOGIN_SUBMIT)
            HumanBehavior.pause(2, 4)
            self._handle_captcha(username, page)
            self._save_state(username)
            self.log(f"[Login] {username} — вход выполнен")
            return True
        except Exception as e:
            self.log(f"[Login] Ошибка {username}: {e}")
            return False

    # ---------- Управление аккаунтом ----------
    def stop_account(self, username):
        try:
            self._stop_screencast(username)
            page = self.pages.pop(username, None)
            if page:
                try:
                    page.close()
                except Exception:
                    pass
            self.log(f"[Automation] {username} — страница закрыта")
            return True
        except Exception as e:
            self.log(f"[Automation] Ошибка stop_account {username}: {e}")
            return False

    def start_account(self, username):
        try:
            page = self._get_page(username)
            page.goto("https://www.tiktok.com/foryou", timeout=30000)
            # Автоматически стартуем трансляцию
            self.start_screencast(username)
            self.log(f"[Automation] {username} — страница открыта")
            return True
        except Exception as e:
            self.log(f"[Automation] Ошибка start_account {username}: {e}")
            return False

    def refresh_account(self, username):
        try:
            page = self.pages.get(username)
            if not page:
                return False
            page.reload(timeout=30000)
            self.log(f"[Automation] {username} — страница обновлена")
            return True
        except Exception as e:
            self.log(f"[Automation] Ошибка refresh_account {username}: {e}")
            return False

    # ---------- Прогрев ----------
    def warmup_account(self, username, topic, minutes=60):
        try:
            page = self._get_page(username)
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
                if self._handle_captcha(username, page):
                    return False
                if random.random() < 0.25:
                    HumanBehavior.pause(8, 15)
                if random.random() < 0.15:
                    try:
                        btn = page.query_selector(S.LIKE_BUTTON)
                        if btn:
                            btn.click()
                            self.log(f"[Warmup] {username} — лайк")
                    except Exception:
                        pass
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
                if random.random() < 0.08:
                    self.log(f"[Warmup] {username} — пауза в профиле")
                    HumanBehavior.pause(60, 180)
            self._save_state(username)
            self.log(f"[Warmup] {username} — завершён")
            return True
        except Exception as e:
            self.log(f"[Warmup] Ошибка {username}: {e}")
            return False

    # ---------- Публикация ----------
    def publish_video(self, username, video_path, caption, banner_path=None):
        try:
            if not Path(video_path).exists():
                self.log(f"[Publish] Видео не найдено: {video_path}")
                return False
            page = self._get_page(username)
            page.goto("https://www.tiktok.com/tiktokstudio/upload", timeout=30000)
            HumanBehavior.pause(2, 3)

            file_input = page.query_selector(S.UPLOAD_INPUT)
            if not file_input:
                self.log(f"[Publish] {username} — поле загрузки не найдено")
                return False
            file_input.set_input_files(video_path)
            self.log(f"[Publish] {username} — видео загружено")
            HumanBehavior.pause(6, 12)

            editor = page.query_selector(S.CAPTION_EDITOR)
            if editor and caption:
                editor.click()
                editor.type(caption, delay=random.randint(40, 90))
                HumanBehavior.pause(1, 2)
                self.log(f"[Publish] {username} — описание добавлено")

            if self._handle_captcha(username, page):
                return False

            post_btn = page.query_selector(S.POST_BUTTON)
            if not post_btn:
                self.log(f"[Publish] {username} — кнопка публикации не найдена")
                return False
            post_btn.click()
            HumanBehavior.pause(4, 8)
            self._save_state(username)
            self.log(f"[Publish] {username} — опубликовано")
            return True
        except Exception as e:
            self.log(f"[Publish] Ошибка {username}: {e}")
            return False

    # ---------- Аналитика ----------
    def fetch_analytics(self, username):
        try:
            page = self._get_page(username)
            page.goto(f"https://www.tiktok.com/@{username.lstrip('@')}", timeout=30000)
            HumanBehavior.pause(2, 4)
            items = page.query_selector_all(S.PROFILE_VIDEO)
            results = []
            for item in items[:30]:
                try:
                    likes = item.query_selector(S.PROFILE_LIKE)
                    results.append({
                        "video": "—",
                        "views": likes.inner_text() if likes else "0",
                    })
                except Exception:
                    continue
            self.log(f"[Analytics] {username} — собрано {len(results)} видео")
            return results
        except Exception as e:
            self.log(f"[Analytics] Ошибка {username}: {e}")
            return []

    def check_shadowban(self, username):
        try:
            page = self._get_page(username)
            page.goto(f"https://www.tiktok.com/@{username.lstrip('@')}", timeout=30000)
            HumanBehavior.pause(2, 4)
            videos = page.query_selector_all(S.PROFILE_VIDEO)
            if len(videos) == 0:
                self.log(f"[Shadowban] {username} — видео не видны, возможен теневой бан")
                return True
            return False
        except Exception:
            return False

    def update_profile(self, username, nickname=None, bio=None, avatar_path=None):
        try:
            page = self._get_page(username)
            page.goto("https://www.tiktok.com/setting", timeout=30000)
            HumanBehavior.pause(2, 4)
            self.log(f"[Profile] {username} — открыты настройки")

            if nickname:
                try:
                    inp = page.query_selector('input[name="nickname"]')
                    if inp:
                        inp.fill(nickname)
                        self.log(f"[Profile] {username} — ник изменён на {nickname}")
                except Exception as e:
                    self.log(f"[Profile] Ошибка смены ника: {e}")

            if bio:
                try:
                    ta = page.query_selector('textarea[name="signature"]')
                    if ta:
                        ta.fill(bio)
                        self.log(f"[Profile] {username} — описание изменено")
                except Exception as e:
                    self.log(f"[Profile] Ошибка смены описания: {e}")

            if avatar_path and Path(avatar_path).exists():
                try:
                    inp = page.query_selector('input[type="file"]')
                    if inp:
                        inp.set_input_files(avatar_path)
                        self.log(f"[Profile] {username} — аватарка загружена")
                except Exception as e:
                    self.log(f"[Profile] Ошибка смены аватарки: {e}")

            self._save_state(username)
            return True
        except Exception as e:
            self.log(f"[Profile] Ошибка {username}: {e}")
            return False
