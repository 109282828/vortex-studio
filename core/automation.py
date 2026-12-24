class AutomationStub:
    """
    Заглушка под Playwright. Здесь будет реальная автоматизация TikTok.
    Пока — интерфейс для вызова из UI.
    """
    def __init__(self, log_cb=None):
        self.log = log_cb or (lambda m: None)
        self.running = False

    def start(self):
        self.running = True
        self.log("[Automation] Запущена (демо-режим)")

    def stop(self):
        self.running = False
        self.log("[Automation] Остановлена")

    def warmup_account(self, username, topic):
        self.log(f"[Автоматизация] Прогрев {username} по теме '{topic}'")
        self.log(f"[Автоматизация] Просмотр видео, паузы, лайки — демо")

    def publish_video(self, username, video_plan):
        self.log(f"[Автоматизация] Публикация {video_plan['topic']} в {username} — демо")
