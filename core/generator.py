import random
import time


class Generator:
    def __init__(self, log_cb=None):
        self.log = log_cb or (lambda m: None)

    def analyze_topic(self, topic, progress_cb=None, trend_parser=None):
        if trend_parser is not None:
            try:
                self.log(f"[Анализ] Парсинг TikTok по теме: {topic}")
                data = trend_parser.analyze(topic, limit=30, progress_cb=progress_cb)
                self.log(f"[Анализ] Готово: {data['videos_analyzed']} видео, "
                         f"средние лайки: {data['avg_likes']}")
                return data
            except Exception as e:
                self.log(f"[Анализ] Ошибка парсера: {e}")

        total = 1200
        for i in range(0, total, 100):
            if progress_cb:
                progress_cb(min(100, int((i + 100) / total * 100)))
            time.sleep(0.05)
        return {
            "topic": topic,
            "videos_analyzed": total,
            "avg_likes": random.randint(12000, 90000),
            "top_hashtags": ["#fyp", "#тренды", "#рекомендации",
                             f"#{topic.lower().replace(' ', '')}"],
            "top_authors": [],
        }

    def build_video_plan(self, topic, duration, hashtags=None):
        hashtags = hashtags or ["#fyp", f"#{topic.replace(' ', '').lower()}"]
        return {
            "topic": topic,
            "duration": duration,
            "scenes": [
                {"t": 0, "text": f"Хук: почему все говорят про {topic}"},
                {"t": 3, "text": "Главный факт"},
                {"t": 7, "text": "Второй факт"},
                {"t": 11, "text": "Подпишись, чтобы не пропустить"},
            ],
            "banner_insert_time": 5,
            "hashtags": hashtags,
        }

    def smart_hashtags(self, topic, trend_data=None):
        base = ["#fyp", "#рекомендации", f"#{topic.replace(' ', '').lower()}"]
        if trend_data:
            base = trend_data.get("top_hashtags") or base
            base = base[:7]
        return list(dict.fromkeys(base))
