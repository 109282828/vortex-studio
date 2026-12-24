import time
import random
import urllib.parse
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False

from core import selectors as S


class TrendParser:
    """Парсит тренды TikTok: поиск, звуки, конкуренты, лидерство."""

    def __init__(self, log_cb=None):
        self.log = log_cb or (lambda m: None)
        self.pw = None
        self.browser = None

    def start(self, headless=True):
        if not PLAYWRIGHT_OK:
            self.log("[Trends] Playwright не установлен")
            return False
        try:
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=headless)
            return True
        except Exception as e:
            self.log(f"[Trends] Ошибка запуска браузера: {e}")
            return False

    def stop(self):
        try:
            if self.browser:
                self.browser.close()
            if self.pw:
                self.pw.stop()
        except Exception:
            pass

    # ---------- Карточка ----------
    def _parse_card(self, card):
        try:
            likes = card.query_selector(S.CARD_LIKE)
            comments = card.query_selector(S.CARD_COMMENT)
            shares = card.query_selector(S.CARD_SHARE)
            author = card.query_selector(S.CARD_AUTHOR)
            desc = card.query_selector(S.CARD_DESC)
            link = card.query_selector(S.CARD_LINK)
            return {
                "likes": likes.inner_text() if likes else "0",
                "comments": comments.inner_text() if comments else "0",
                "shares": shares.inner_text() if shares else "0",
                "author": author.inner_text() if author else "",
                "desc": desc.inner_text() if desc else "",
                "url": link.get_attribute("href") if link else "",
            }
        except Exception:
            return None

    # ---------- Поиск по теме ----------
    def parse_topic(self, topic: str, limit: int = 30, progress_cb=None):
        if not self.browser:
            if not self.start(headless=True):
                return []
        results = []
        try:
            ctx = self.browser.new_context(
                locale="ru-RU",
                viewport={"width": 1280, "height": 900},
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/124.0.0.0 Safari/537.36"),
            )
            page = ctx.new_page()
            url = "https://www.tiktok.com/search?q=" + urllib.parse.quote(topic)
            page.goto(url, timeout=30000)
            page.wait_for_timeout(2500)

            for _ in range(8):
                cards = page.query_selector_all(S.SEARCH_RESULT_VIDEO)
                for c in cards:
                    if len(results) >= limit:
                        break
                    item = self._parse_card(c)
                    if item and item.get("url"):
                        results.append(item)
                if len(results) >= limit:
                    break
                if progress_cb:
                    progress_cb(min(100, int(len(results) / limit * 100)))
                page.mouse.wheel(0, 1400)
                page.wait_for_timeout(random.randint(1500, 2600))

            ctx.close()
            self.log(f"[Trends] Собрано {len(results)} видео по теме '{topic}'")
            return results
        except Exception as e:
            self.log(f"[Trends] Ошибка парсинга: {e}")
            return results

    # ---------- Анализ темы ----------
    def analyze(self, topic: str, limit: int = 30, progress_cb=None):
        videos = self.parse_topic(topic, limit=limit, progress_cb=progress_cb)
        hashtags = {}
        authors = {}
        total_likes = 0
        for v in videos:
            desc = v.get("desc", "")
            for word in desc.split():
                if word.startswith("#"):
                    hashtags[word.lower()] = hashtags.get(word.lower(), 0) + 1
            a = v.get("author", "")
            if a:
                authors[a] = authors.get(a, 0) + 1
            try:
                lk = v.get("likes", "0").replace("K", "000").replace("M", "000000")
                lk = int("".join(ch for ch in lk if ch.isdigit()) or 0)
                total_likes += lk
            except Exception:
                pass

        top_hashtags = sorted(hashtags.items(), key=lambda x: -x[1])[:10]
        top_authors = sorted(authors.items(), key=lambda x: -x[1])[:10]

        return {
            "topic": topic,
            "videos_analyzed": len(videos),
            "avg_likes": int(total_likes / len(videos)) if videos else 0,
            "top_hashtags": [h for h, _ in top_hashtags],
            "top_authors": [a for a, _ in top_authors],
            "raw": videos,
        }

    # ---------- Конкуренты (сам находит по теме) ----------
    def find_competitors(self, topic: str, limit: int = 5):
        data = self.analyze(topic, limit=30)
        authors = data.get("top_authors") or []
        return authors[:limit]

    # ---------- Лидерство (кто больше лайков) ----------
    def leaderboard(self, topic: str, limit: int = 10):
        data = self.analyze(topic, limit=30)
        raw = data.get("raw") or []
        board = []
        for v in raw:
            try:
                lk = v.get("likes", "0").replace("K", "000").replace("M", "000000")
                lk = int("".join(ch for ch in lk if ch.isdigit()) or 0)
            except Exception:
                lk = 0
            board.append({
                "author": v.get("author", ""),
                "likes": lk,
                "desc": v.get("desc", "")[:80],
                "url": v.get("url", ""),
            })
        board.sort(key=lambda x: -x["likes"])
        return board[:limit]

    # ---------- Звуки (тренды аудио) ----------
    def trending_sounds(self, topic: str, limit: int = 10):
        data = self.analyze(topic, limit=30)
        raw = data.get("raw") or []
        sounds = {}
        for v in raw:
            desc = v.get("desc", "")
            for word in desc.split():
                if word.startswith("#") and ("sound" in word.lower() or "звук" in word.lower()):
                    sounds[word.lower()] = sounds.get(word.lower(), 0) + 1
        top = sorted(sounds.items(), key=lambda x: -x[1])[:limit]
        return [s for s, _ in top]
