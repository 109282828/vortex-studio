import json
from datetime import datetime
from pathlib import Path


class Publisher:
    def __init__(self, automation, accounts_manager, scheduler,
                 notifier, log_cb=None, queue_dir=None):
        self.automation = automation
        self.accounts = accounts_manager
        self.scheduler = scheduler
        self.notifier = notifier
        self.log = log_cb or (lambda m: None)
        self.queue_dir = Path(queue_dir or "data/queue")
        self.queue_dir.mkdir(parents=True, exist_ok=True)
        self.queue_file = self.queue_dir / "queue.json"
        self.queue = self._load()

    def _load(self):
        if self.queue_file.exists():
            try:
                with open(self.queue_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save(self):
        try:
            tmp = self.queue_file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.queue, f, ensure_ascii=False, indent=2)
            tmp.replace(self.queue_file)
        except Exception as e:
            self.log(f"[Publisher] Ошибка сохранения очереди: {e}")

    def enqueue(self, username, video_path, caption, banner_path=None):
        item = {
            "username": username,
            "video": str(video_path),
            "caption": caption,
            "banner": str(banner_path) if banner_path else None,
            "added": datetime.now().isoformat(timespec="seconds"),
        }
        self.queue.append(item)
        self._save()
        self.log(f"[Publisher] В очередь: {username} → {Path(video_path).name}")
        return item

    def _next_for(self, username):
        for i, it in enumerate(self.queue):
            if it["username"] == username:
                return self.queue.pop(i)
        return None

    def publish_next(self, username, data_dir):
        item = self._next_for(username)
        if not item:
            self.log(f"[Publisher] Нет видео в очереди для {username}")
            return False
        video = item["video"]
        if not Path(video).exists():
            self.log(f"[Publisher] Файл не найден: {video}")
            self._save()
            return False
        ok = self.automation.publish_video(
            username, video, item["caption"], item["banner"], data_dir
        )
        if ok:
            self.log(f"[Publisher] Опубликовано: {username} — {Path(video).name}")
            try:
                self.notifier.notify("VORTEX Studio", f"Видео опубликовано: {username}")
            except Exception:
                pass
        else:
            self.log(f"[Publisher] Не удалось опубликовать: {username}")
            self.queue.append(item)
        self._save()
        return ok

    def process_tick(self, data_dir):
        for acc in self.accounts.list():
            uname = acc.get("username")
            if not uname:
                continue
            self.publish_next(uname, data_dir)
