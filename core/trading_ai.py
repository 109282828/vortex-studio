import random
import time
import json
from pathlib import Path

PAIRS = ["USD/JPY OTC", "EUR/USD OTC", "GBP/USD OTC", "USD/CHF OTC",
         "AUD/USD OTC", "EUR/JPY OTC", "USD/CAD OTC", "NZD/USD OTC"]
BTC_FORBIDDEN = ["BTC", "BTC-PERP", "XBT"]


class TradingAI:
    def __init__(self, log_cb=None, data_dir=None):
        self.log = log_cb or (lambda m: None)
        self.data_dir = Path(data_dir or "data/trading")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.errors_file = self.data_dir / "errors.json"
        self.errors = self._load_errors()
        self.strategies = [
            "отбой от уровня", "пробой канала", "тренд по EMA",
            "RSI-дивиргенция", "уровень Фибоначчи", "объёмный всплеск"
        ]

    def _load_errors(self):
        if self.errors_file.exists():
            try:
                with open(self.errors_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_errors(self):
        try:
            tmp = self.errors_file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.errors, f, ensure_ascii=False, indent=2)
            tmp.replace(self.errors_file)
        except Exception:
            pass

    def remember_error(self, text):
        self.errors.append({"text": text, "time": time.time()})
        self._save_errors()

    def pick_pair(self):
        # Приоритет USD/JPY OTC, BTC исключён
        if random.random() < 0.5:
            return "USD/JPY OTC"
        return random.choice([p for p in PAIRS if p != "USD/JPY OTC"])

    def pick_strategy(self):
        return random.choice(self.strategies)

    def simulate_step(self):
        pair = self.pick_pair()
        strategy = self.pick_strategy()
        success = random.random() > 0.35
        profit = round(random.uniform(1.5, 12.0), 2) if success else round(-random.uniform(0.5, 5.0), 2)
        return {
            "pair": pair,
            "strategy": strategy,
            "success": success,
            "profit": profit,
        }
