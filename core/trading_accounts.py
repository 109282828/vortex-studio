from config import load_config, save_config
import datetime


class TradingAccountsManager:
    """До 30 аккаунтов для вкладки «График»."""

    def __init__(self):
        self.cfg = load_config()

    def _accounts(self):
        return self.cfg.setdefault("trading_accounts", [])

    def list(self):
        return self.cfg.get("trading_accounts", [])

    def get(self, name):
        for a in self._accounts():
            if a.get("name") == name:
                return a
        return None

    def add(self, name, broker_url, email, password,
            withdraw_amount=0, wallet="", mode="demo"):
        if len(self._accounts()) >= 30:
            return None
        acc = {
            "name": name,
            "broker_url": broker_url,
            "email": email,
            "password": password,
            "withdraw_amount": withdraw_amount,
            "wallet": wallet,
            "mode": mode,       # demo / real
            "status": "обучение",
            "session_started": datetime.datetime.now().isoformat(timespec="seconds"),
            "errors": [],
            "created": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        self._accounts().append(acc)
        save_config(self.cfg)
        return acc

    def remove(self, name):
        self.cfg["trading_accounts"] = [a for a in self._accounts() if a.get("name") != name]
        save_config(self.cfg)

    def update(self, name, **fields):
        acc = self.get(name)
        if not acc:
            return False
        for k, v in fields.items():
            acc[k] = v
        save_config(self.cfg)
        return True

    def count(self):
        return len(self._accounts())

    def session_duration(self, name):
        acc = self.get(name)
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
