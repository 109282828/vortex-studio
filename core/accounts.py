from config import load_config, save_config
import datetime


class AccountsManager:
    def __init__(self):
        self.cfg = load_config()

    def _accounts(self):
        return self.cfg.setdefault("accounts", [])

    def list(self):
        return self.cfg.get("accounts", [])

    def get(self, username):
        for a in self._accounts():
            if a.get("username") == username:
                return a
        return None

    def add(self, username, topic, language, interval,
            nickname="", bio="", avatar="", email="", password=""):
        if len(self._accounts()) >= 100:
            return None
        acc = {
            "username": username,
            "nickname": nickname or username,
            "bio": bio,
            "avatar": avatar,
            "email": email,
            "password": password,
            "topic": topic or "—",
            "language": language or "Русский",
            "interval": interval or 3,
            "best_time": "авто",
            "banner": "",
            "status": "ожидание",
            "profile_applied": False,
            "session_started": datetime.datetime.now().isoformat(timespec="seconds"),
            "notes": "",
            "created": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        self._accounts().append(acc)
        save_config(self.cfg)
        return acc

    def remove(self, username):
        self.cfg["accounts"] = [a for a in self._accounts() if a.get("username") != username]
        save_config(self.cfg)

    def update(self, username, **fields):
        acc = self.get(username)
        if not acc:
            return False
        for k, v in fields.items():
            acc[k] = v
        save_config(self.cfg)
        return True

    def set_banner(self, username, path):
        return self.update(username, banner=path)

    def set_status(self, username, status):
        return self.update(username, status=status)

    def set_best_time(self, username, best_time):
        return self.update(username, best_time=best_time)

    def set_profile_applied(self, username, applied=True):
        return self.update(username, profile_applied=applied)

    def session_duration(self, username):
        acc = self.get(username)
        if not acc:
            return "—"
        started = acc.get("session_started")
        if not started:
            return "—"
        try:
            start = datetime.datetime.fromisoformat(started)
            delta = datetime.datetime.now() - start
            hours = int(delta.total_seconds() // 3600)
            minutes = int((delta.total_seconds() % 3600) // 60)
            return f"{hours}ч {minutes}м"
        except Exception:
            return "—"

    def account_link(self, username):
        return f"https://www.tiktok.com/@{username.lstrip('@')}"

    def count(self):
        return len(self._accounts())
