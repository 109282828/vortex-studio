import os
import threading
import time
from datetime import datetime
from pathlib import Path


class Publisher:
    """
    Связывает генерацию и автоматическую публикацию.
    Хранит очередь видео на публикацию по аккаунтам.
    """

    def __init__(self, automation, accounts_manager, scheduler,
                 notifier, log_cb=None, queue_dir=None):
        self.automation = automation
        self.accounts = accounts_manager
        self.scheduler = scheduler
        self.notifier = notifier
        self.log = log_cb or (lambda m: None)
        self.queue_dir = Path(queue_dir or "data/queue")
        self.queue_dir.mkdir(parents=True, exist_ok=True)
        self.queue = []  # [{"username":..., "video":..., "caption":..., "banner":...}]

    def enqueue(self, username, video_path, caption, banner_path=None):
        item = {
            "username": username,
            "video": str(video_path),
            "caption": caption,
            "banner": str(banner_path) if banner_path else None,
            "added": datetime.now().isoformat(timespec="seconds"),
        }
        self.queue.append(item)
        self.log(f"[Publisher] В очередь: {username} → {Path(video_path).name}")
        return item

    def _next_for(self, username):
        for i, it in enumerate(self.queue):
            if it["username"] == username:
                return self.queue.pop(i)
        return None

    def publish_next(self, username, data_dir):
        """Публикует одно следующее видео для аккаунта."""
        item = self._next_for(username)
        if not item:
            self.log(f"[Publisher] Нет видео в очереди для {username}")
            return False
        video = item["video"]
        if not Path(video).exists():
            self.log(f"[Publisher] Файл не найден: {video}")
            return False
        ok = self.automation.publish_video(
            username, video, item["caption"], item["banner"], data_dir
        )
        if ok:
            self.log(f"[Publisher] Опубликовано: {username} — {Path(video).name}")
            try:
                self.notifier.notify("VORTEX Studio",
                                     f"Видео опубликовано: {username}")
            except Exception:
                pass
        else:
            self.log(f"[Publisher] Не удалось опубликовать: {username}")
            # Возвращаем в очередь (в конец)
            self.queue.append(item)
        return ok

    def process_tick(self, data_dir):
        """
        Вызывается из планировщика при наступлении лучшего времени.
        Публикует по одному видео на каждый активный аккаунт.
        """
        for acc in self.accounts.list():
            uname = acc.get("username")
            if not uname:
                continue
            self.publish_next(uname, data_dir)
