import random
import time

class Generator:
    def __init__(self, log_cb=None):
        self.log = log_cb or (lambda m: None)

    def analyze_topic(self, topic, progress_cb=None):
        total = 1200
        for i in range(0, total, 100):
            if progress_cb:
                progress_cb(min(100, int((i + 100) / total * 100)))
            self.log(f"[Анализ] {min(total, i+100)}/{total} видео по теме '{topic}'")
            time.sleep(0.05)
        return {
            "topic": topic,
            "videos_analyzed": total,
            "best_duration": random.choice([15, 20, 25, 30]),
            "top_hashtags": ["#fyp", "#тренды", f"#{topic.lower().replace(' ', '')}"],
        }

    def build_video_plan(self, topic, duration):
        return {
            "topic": topic,
            "duration": duration,
            "scenes": [
                {"t": 0, "text": f"Хук: почему все говорят про {topic}"},
                {"t": 3, "text": "Факт 1"},
                {"t": 7, "text": "Факт 2"},
                {"t": 11, "text": "Призыв подписаться"},
            ],
            "banner_insert_time": 5,
        }
