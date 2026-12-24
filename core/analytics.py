import json
from datetime import datetime
from pathlib import Path

try:
    from core.chat import Chat
    CHAT_OK = True
except Exception:
    CHAT_OK = False


class Analytics:
    def __init__(self, log_cb=None, data_dir=None, chat=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/analytics")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file = self.data_dir / "analytics.json"
        self.videos = []
        self.chat = chat
        self._load()

    def _load(self):
        if self.file.exists():
            try:
                with open(self.file, "r", encoding="utf-8") as f:
                    self.videos = json.load(f)
            except Exception:
                self.videos = []

    def _save(self):
        try:
            tmp = self.file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.videos, f, ensure_ascii=False, indent=2)
            tmp.replace(self.file)
        except Exception as e:
            self.log(f"[Analytics] Ошибка сохранения: {e}")

    def add(self, video, views=0, likes=0, comments=0, reposts=0):
        item = {"video": video, "views": views, "likes": likes,
                "comments": comments, "reposts": reposts,
                "date": datetime.now().isoformat(timespec="seconds")}
        self.videos.append(item)
        self._save()
        return item

    def list(self):
        return list(self.videos)

    def update(self, video_title, views=None, likes=None, comments=None, reposts=None):
        for v in self.videos:
            if v["video"] == video_title:
                if views is not None: v["views"] = views
                if likes is not None: v["likes"] = likes
                if comments is not None: v["comments"] = comments
                if reposts is not None: v["reposts"] = reposts
                self._save()
                return v
        return None

    def summary(self):
        if not self.videos:
            return {"count": 0, "total_views": 0, "total_likes": 0,
                    "total_comments": 0, "total_reposts": 0,
                    "avg_views": 0, "top_video": None}
        c = len(self.videos)
        tv = sum(v.get("views", 0) for v in self.videos)
        tl = sum(v.get("likes", 0) for v in self.videos)
        tc = sum(v.get("comments", 0) for v in self.videos)
        tr = sum(v.get("reposts", 0) for v in self.videos)
        top = max(self.videos, key=lambda x: x.get("views", 0))
        return {"count": c, "total_views": tv, "total_likes": tl,
                "total_comments": tc, "total_reposts": tr,
                "avg_views": tv // c if c else 0, "top_video": top}

    def recommendations(self):
        s = self.summary()
        if not s["count"]:
            return ["Пока нет опубликованных видео — начни с генерации."]
        if self.chat and CHAT_OK:
            try:
                prompt = (
                    f"Оцени видео-статистику и дай 3 коротких совета (по 1 предложению) для TikTok: "
                    f"видео: {s['count']}, средние просмотры: {s['avg_views']}, "
                    f"лучшее: «{s['top_video']['video']}» — {s['top_video'].get('views',0)} просмотров."
                )
                resp = self.chat.send(prompt)
                if resp and "LLM недоступен" not in resp and "Не удалось" not in resp:
                    lines = [l.strip("• -") for l in resp.splitlines() if l.strip()][:5]
                    if lines:
                        return lines
            except Exception:
                pass
        recs = [f"Всего видео: {s['count']}, средние просмотры: {s['avg_views']}."]
        if s.get("top_video"):
            recs.append(f"Лучшее видео: «{s['top_video']['video']}» — {s['top_video'].get('views', 0)}.")
        if s["avg_views"] < 1000:
            recs.append("Просмотры низкие — смени тему или длительность.")
        elif s["avg_views"] < 10000:
            recs.append("Просмотры стабильные — масштабируй.")
        else:
            recs.append("Хорошие просмотры — делай похожие видео.")
        recs.append("Добавляй баннер в интригующий момент.")
        return recs

    def leaderboard(self, limit=10):
        return sorted(self.videos, key=lambda x: x.get("views", 0), reverse=True)[:limit]

    def daily_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        today_videos = [v for v in self.videos if v.get("date", "").startswith(today)]
        s = self.summary()
        return {"date": today, "videos_today": len(today_videos),
                "views_today": sum(v.get("views", 0) for v in today_videos),
                "likes_today": sum(v.get("likes", 0) for v in today_videos),
                "total_videos": s["count"], "total_views": s["total_views"],
                "avg_views": s["avg_views"], "top_video": s.get("top_video"),
                "recommendations": self.recommendations()}
