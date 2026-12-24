from config import load_config, save_config
import datetime


class AccountsManager:
    def __init__(self):
        self.cfg = load_config()

    def list(self):
        return self.cfg.get("accounts", [])

    def add(self, username, topic, language, interval):
        acc = {
            "username": username,
            "topic": topic,
            "language": language,
            "interval": interval,
            "best_time": "авто",
            "banner": "",
            "status": "прогрев 24ч",
            "created": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        self.cfg.setdefault("accounts", []).append(acc)
        save_config(self.cfg)
        return acc

    def remove(self, username):
        self.cfg["accounts"] = [a for a in self.cfg.get("accounts", []) if a["username"] != username]
        save_config(self.cfg)

    def get(self, username):
        for a in self.cfg.get("accounts", []):
            if a.get("username") == username:
                return a
        return None

    def set_banner(self, username, banner_path):
        acc = self.get(username)
        if acc is not None:
            acc["banner"] = banner_path
            save_config(self.cfg)
            return True
        return False

    def set_status(self, username, status):
        acc = self.get(username)
        if acc is not None:
            acc["status"] = status
            save_config(self.cfg)
            return True
        return False

    def set_best_time(self, username, best_time):
        acc = self.get(username)
        if acc is not None:
            acc["best_time"] = best_time
            save_config(self.cfg)
            return True
        return False
