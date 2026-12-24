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
