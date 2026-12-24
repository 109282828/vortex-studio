import json
import time
from pathlib import Path

PAIRS = ["USD/JPY OTC", "EUR/USD OTC", "GBP/USD OTC", "USD/CHF OTC",
         "AUD/USD OTC", "EUR/JPY OTC", "USD/CAD OTC", "NZD/USD OTC"]


class TradingAI:
    def __init__(self, log_cb=None, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/trading")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.errors_file = self.data_dir / "errors.json"
        self.results_file = self.data_dir / "results.json"
        self.errors = self._load(self.errors_file)
        self.results = self._load(self.results_file)
        self.strategies = [
            "отбой от уровня",
            "пробой канала",
            "тренд по EMA",
            "RSI-дивергенция",
            "уровень Фибоначчи",
            "объёмный всплеск",
        ]

    def _load(self, path):
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save(self, path, data):
        try:
            tmp = path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            tmp.replace(path)
        except Exception:
            pass

    def remember_error(self, text):
        self.errors.append({"text": text, "time": time.time()})
        self._save(self.errors_file, self.errors)

    def record_result(self, name, direction, amount, profit, pair, strategy):
        self.results.append({
            "name": name,
            "direction": direction,
            "amount": amount,
            "profit": profit,
            "pair": pair,
            "strategy": strategy,
            "time": time.time(),
        })
        self.results = self.results[-500:]
        self._save(self.results_file, self.results)

    def pick_pair(self):
        return "USD/JPY OTC"

    def pick_strategy(self):
        return self.strategies[0]

    def decide(self, market_data):
        if not market_data or "price" not in market_data:
            return None
        price = float(market_data.get("price") or 0)
        prev = float(market_data.get("prev") or price)
        if price <= 0:
            return None
        direction = "long" if price >= prev else "short"
        return {
            "pair": self.pick_pair(),
            "strategy": self.pick_strategy(),
            "direction": direction,
        }
