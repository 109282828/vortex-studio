import json
import random
from core.chat import Chat


class Generator:
    def __init__(self, log_cb=None, chat=None):
        self.log = log_cb or (lambda m: None)
        self.chat = chat or Chat(log_cb=log_cb)

    def _llm(self, prompt):
        try:
            resp = self.chat.send(prompt)
            if resp and "LLM недоступен" not in resp and "Не удалось получить ответ" not in resp:
                return resp
        except Exception as e:
            self.log(f"[Generator] LLM ошибка: {e}")
        return None

    def analyze_topic(self, topic, progress_cb=None, trend_parser=None):
        data = {
            "topic": topic,
            "videos_analyzed": 0,
            "avg_likes": 0,
            "top_hashtags": [],
            "top_authors": [],
            "best_duration": 15
        }
        if trend_parser is not None:
            try:
                self.log(f"[Анализ] Парсинг TikTok по теме: {topic}")
                parsed = trend_parser.analyze(topic, limit=30, progress_cb=progress_cb)
                data.update({
                    "videos_analyzed": parsed.get("videos_analyzed", 0),
                    "avg_likes": parsed.get("avg_likes", 0),
                    "top_hashtags": parsed.get("top_hashtags", []),
                    "top_authors": parsed.get("top_authors", []),
                })
                self.log(f"[Анализ] Готово: {data['videos_analyzed']} видео")
            except Exception as e:
                self.log(f"[Анализ] Ошибка парсера: {e}")
        if not data["top_hashtags"]:
            data["top_hashtags"] = ["#fyp", "#рекомендации", f"#{topic.lower().replace(' ', '')}"]
        return data

    def build_video_plan(self, topic, duration, hashtags=None):
        hashtags = hashtags or ["#fyp", f"#{topic.replace(' ', '').lower()}"]

        prompt = (
            f"Сгенерируй сценарий для TikTok-видео на тему: '{topic}'. "
            f"Длительность ~{duration} секунд. "
            f"Нужно 4 коротких сцены (по 2-4 слова), на русском, как подписи на экране. "
            f"Формат JSON: {{\"scenes\":[{{\"t\":0,\"text\":\"...\"}},{{\"t\":3,\"text\":\"...\"}},{{\"t\":7,\"text\":\"...\"}},{{\"t\":11,\"text\":\"...\"}}]}}"
        )
        resp = self._llm(prompt)
        scenes = None
        if resp:
            try:
                start = resp.find("{")
                end = resp.rfind("}")
                if start != -1 and end != -1:
                    parsed = json.loads(resp[start:end+1])
                    if isinstance(parsed.get("scenes"), list) and parsed["scenes"]:
                        scenes = parsed["scenes"]
                        self.log(f"[Генерация] LLM выдал {len(scenes)} сцен")
            except Exception as e:
                self.log(f"[Генерация] Не удалось распарсить JSON от LLM: {e}")

        if not scenes:
            scenes = [
                {"t": 0, "text": f"Хук: почему все говорят про {topic}"},
                {"t": 3, "text": "Главный факт"},
                {"t": 7, "text": "Второй факт"},
                {"t": 11, "text": "Подпишись, чтобы не пропустить"},
            ]
            self.log("[Генерация] Использую шаблонные сцены")

        return {
            "topic": topic,
            "duration": duration,
            "scenes": scenes,
            "banner_insert_time": max(3, duration // 3),
            "hashtags": hashtags,
        }

    def smart_hashtags(self, topic, trend_data=None):
        base = ["#fyp", "#рекомендации", f"#{topic.replace(' ', '').lower()}"]
        if trend_data and trend_data.get("top_hashtags"):
            base = list(trend_data["top_hashtags"])
        prompt = (
            f"Дай 5 релевантных хэштегов для TikTok на тему '{topic}' "
            f"на русском, через пробел, формат: #тег1 #тег2 #тег3 #тег4 #тег5"
        )
        resp = self._llm(prompt)
        if resp:
            tags = [t for t in resp.split() if t.startswith("#")][:7]
            if tags:
                self.log(f"[Генерация] LLM-хэштеги: {' '.join(tags)}")
                return tags
        return list(dict.fromkeys(base))[:7]
