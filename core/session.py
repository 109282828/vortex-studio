import json
from datetime import datetime
from pathlib import Path


class SessionStore:
    """Хранит сессии аккаунтов (когда стартовала, когда обновлялась)."""

    def __init__(self, data_dir=None):
        self.dir = Path(data_dir or "data")
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / "sessions.json"
        self.data = {}
        self._load()

    def _load(self):
        if self.file.exists():
            try:
                with open(self.file, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                self.data = {}

    def _save(self):
        try:
            tmp = self.file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            tmp.replace(self.file)
        except Exception:
            pass

    def start(self, username):
        self.data[username] = {
            "started": datetime.now().isoformat(timespec="seconds"),
            "last_seen": datetime.now().isoformat(timespec="seconds"),
        }
        self._save()

    def touch(self, username):
        if username in self.data:
            self.data[username]["last_seen"] = datetime.now().isoformat(timespec="seconds")
            self._save()

    def duration(self, username):
        info = self.data.get(username)
        if not info:
            return "—"
        try:
            start = datetime.fromisoformat(info["started"])
            delta = datetime.now() - start
            h = int(delta.total_seconds() // 3600)
            m = int((delta.total_seconds() % 3600) // 60)
            return f"{h}ч {m}м"
        except Exception:
            return "—"

    def info(self, username):
        return self.data.get(username, {})
