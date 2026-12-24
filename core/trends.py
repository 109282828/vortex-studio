import random
import urllib.parse

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except Exception:
    PLAYWRIGHT_OK = False

from core import selectors as S


class TrendParser:
    def __init__(self, log_cb=None):
        self.log = log_cb or (lambda m: None)
        self.pw = None
        self.browser = None
        self._cache = {}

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
            if self.browser: self.browser.close()
            if self.pw: self.pw.stop()
        except Exception:
            pass
        self.browser = None
        self.pw = None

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

    def _num(self, s):
        if not s: return 0
        s = s.lower().replace(",", "").replace(" ", "")
        mult = 1
        if "k" in s: mult = 1000
        elif "m" in s: mult = 1000000
        n = "".join(c for c in s if c.isdigit())
        try:
            return int(float(n) * mult)
        except Exception:
            return 0

    def parse_topic(self, topic, limit=30, progress_cb=None):
        key = f"{topic}:{limit}"
        if key in self._cache:
            self.log(f"[Trends] Кеш: '{topic}'")
            return self._cache[key]

        if not self.browser:
            if not self.start(headless=True):
                return []
        results = []
        try:
            ctx = self.browser.new_context(
                locale="ru-RU", viewport={"width": 1280, "height": 900},
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/124.0.0.0 Safari/537.36")
            )
            page = ctx.new_page()
            page.goto("https://www.tiktok.com/search?q=" + urllib.parse.quote(topic), timeout=30000)
            page.wait_for_timeout(2500)

            for _ in range(8):
                cards = page.query_selector_all(S.SEARCH_RESULT_VIDEO)
                for c in cards:
                    if len(results) >= limit: break
                    item = self._parse_card(c)
                    if item and item.get("url"): results.append(item)
                if len(results) >= limit: break
                if progress_cb: progress_cb(min(100, int(len(results) / limit * 100)))
                page.mouse.wheel(0, 1400)
                page.wait_for_timeout(random.randint(1500, 2600))

            ctx.close()
            self._cache[key] = results
            self.log(f"[Trends] Собрано {len(results)} видео по теме '{topic}'")
            return results
        except Exception as e:
            self.log(f"[Trends] Ошибка парсинга: {e}")
            return results

    def analyze(self, topic, limit=30, progress_cb=None):
        videos = self.parse_topic(topic, limit=limit, progress_cb=progress_cb)
        hashtags, authors, total_likes = {}, {}, 0
        for v in videos:
            for w in v.get("desc", "").split():
                if w.startswith("#"): hashtags[w.lower()] = hashtags.get(w.lower(), 0) + 1
            if v.get("author"): authors[v["author"]] = authors.get(v["author"], 0) + 1
            total_likes += self._num(v.get("likes", "0"))
        top_tags = sorted(hashtags.items(), key=lambda x: -x[1])[:10]
        top_authors = sorted(authors.items(), key=lambda x: -x[1])[:10]
        return {
            "topic": topic,
            "videos_analyzed": len(videos),
            "avg_likes": int(total_likes / len(videos)) if videos else 0,
            "top_hashtags": [h for h, _ in top_tags],
            "top_authors": [a for a, _ in top_authors],
            "raw": videos,
        }

    def find_competitors(self, topic, limit=5):
        return (self.analyze(topic).get("top_authors") or [])[:limit]

    def leaderboard(self, topic, limit=10):
        raw = self.analyze(topic).get("raw") or []
        board = [{"author": v.get("author", ""), "likes": self._num(v.get("likes", "0")),
                  "desc": v.get("desc", "")[:80], "url": v.get("url", "")} for v in raw]
        board.sort(key=lambda x: -x["likes"])
        return board[:limit]

    def trending_sounds(self, topic, limit=10):
        raw = self.analyze(topic).get("raw") or []
        sounds = {}
        for v in raw:
            for w in v.get("desc", "").split():
                if w.startswith("#") and ("sound" in w.lower() or "звук" in w.lower()):
                    sounds[w.lower()] = sounds.get(w.lower(), 0) + 1
        return [s for s, _ in sorted(sounds.items(), key=lambda x: -x[1])[:limit]]
